"""HipExoRuntime — real BLE I/O + CSV logging + Qt signals.

A thin runtime that the v1/v2/v3 alternative GUIs share. Functionally
equivalent to the slice of ``GUI.py`` that talks to the Teensy (downlink
build, uplink parse, throttled write); the rest of that 10K-line file
(plots, gait analyzer, Pi remote, splash, etc.) is left alone.

Usage
-----
>>> rt = HipExoRuntime()
>>> rt.telemetry.connect(lambda d: print(d['angle_L_deg']))
>>> rt.connection_changed.connect(lambda ok: print('conn', ok))
>>> rt.list_ports()
>>> rt.connect_serial('/dev/cu.usbmodem...')
>>> rt.set_algorithm('Policy')
>>> rt.set_max_torque(15.0)
>>> rt.set_power(True)
>>> rt.send_logtag('trial_1')
>>> rt.disconnect_serial()

Demo mode
---------
If no port is supplied (or connect fails), call ``rt.start_demo()`` to
push a synthetic telemetry stream so the UI still animates. This is the
default for an unattended boot of any v1/v2/v3 demo.
"""
from __future__ import annotations

import csv
import datetime as _dt
import math
import os
import threading
import time
from typing import Optional

try:
    from PyQt5.QtCore import QObject, QTimer, pyqtSignal, QThread
except ImportError as _e:
    raise SystemExit(f"PyQt5 required: {_e}")

try:
    import serial
    import serial.tools.list_ports as _list_ports
    HAVE_SERIAL = True
except ImportError:
    HAVE_SERIAL = False

from . import protocol as P

class _SerialReader(QThread):
    """Background thread: poll serial, parse frames, emit ``frame``.

    Lives on its own QThread so the UI never blocks on read().
    """
    frame = pyqtSignal(dict)
    closed = pyqtSignal(str)

    def __init__(self, ser):
        super().__init__()
        self.ser = ser
        self._stop = threading.Event()
        self._buf = bytearray()

    def run(self):
        while not self._stop.is_set():
            try:
                avail = self.ser.in_waiting if self.ser else 0
            except (OSError, IOError, AttributeError) as e:
                self.closed.emit(f"read error: {e}")
                return
            if avail:
                try:
                    chunk = self.ser.read(avail)
                except (OSError, IOError) as e:
                    self.closed.emit(f"read error: {e}")
                    return
                if chunk:
                    self._buf.extend(chunk)
                    self._drain()
            else:

                self.msleep(2)

    def _drain(self):
        while True:
            head_idx = self._buf.find(P.BLE_HEADER)
            if head_idx < 0:
                if len(self._buf) > 2:
                    del self._buf[:-2]
                return
            if head_idx > 0:
                del self._buf[:head_idx]
            if len(self._buf) < P.BLE_FRAME_LEN:
                return
            payload = bytes(self._buf[3:P.BLE_FRAME_LEN])
            del self._buf[:P.BLE_FRAME_LEN]
            d = P.parse_uplink(payload)
            if d is not None:
                self.frame.emit(d)

    def stop(self):
        self._stop.set()

class HipExoRuntime(QObject):
    """Application-facing runtime. Owns the serial handle and emits Qt
    signals on every uplink. Methods are safe to call from the UI thread.
    """

    telemetry = pyqtSignal(dict)
    connection_changed = pyqtSignal(bool)      # connected True/False
    log_event = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.ser = None
        self.reader: Optional[_SerialReader] = None
        self._last_write = 0.0
        self._csv_file = None
        self._csv_writer = None

        self.algo_id = P.ALGO_ASSIST
        self.max_torque_Nm = 0.0
        self.power_on = False
        self.brand = 0
        self.dir_bits = 0x03
        self.input_fc_Hz = 12.0
        self.torque_fc_Hz = 12.0

        self._demo_timer = QTimer(self)
        self._demo_timer.timeout.connect(self._demo_tick)
        self._demo_t = 0.0

        self._retx_timer = QTimer(self)
        self._retx_timer.timeout.connect(self._retx_tick)
        self._retx_timer.start(1000)

        self._last_telem = {}

    # ---------------------------------------------------------------- ports
    @staticmethod
    def list_ports() -> list[dict]:
        """Enumerate USB serial ports (Teensy / CP210x / FTDI etc.)."""
        if not HAVE_SERIAL:
            return []
        out = []
        for p in _list_ports.comports():
            out.append({
                'device': p.device,
                'description': p.description or '',
                'vid': p.vid, 'pid': p.pid,
                'manufacturer': getattr(p, 'manufacturer', '') or '',
            })
        return out

    # ---------------------------------------------------------------- connect
    def connect_serial(self, port_path: str, baud: int = 1_000_000) -> bool:
        """Open serial port + start the reader thread."""
        if self.ser:
            self.disconnect_serial()
        if not HAVE_SERIAL:
            self.error.emit("pyserial not installed: pip install pyserial")
            return False
        try:
            self.ser = serial.Serial(
                port=port_path, baudrate=baud,
                timeout=0, write_timeout=0.05,
            )
        except (serial.SerialException, OSError) as e:
            self.error.emit(f"open failed: {e}")
            self.ser = None
            return False

        if self._demo_timer.isActive():
            self._demo_timer.stop()
        self.reader = _SerialReader(self.ser)
        self.reader.frame.connect(self._on_frame)
        self.reader.closed.connect(self._on_reader_closed)
        self.reader.start()
        self.log_event.emit(f"connected · {port_path} @ {baud}")
        self.connection_changed.emit(True)

        self._send_params()
        return True

    def disconnect_serial(self) -> None:
        if self.reader is not None:
            self.reader.stop()
            self.reader.wait(500)
            self.reader = None
        if self.ser is not None:
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None
        self.connection_changed.emit(False)
        self.log_event.emit("disconnected")

    def _on_reader_closed(self, msg: str):
        self.error.emit(msg)
        self.disconnect_serial()

    # ---------------------------------------------------------------- frame
    def _on_frame(self, d: dict):
        self._last_telem = d
        self.telemetry.emit(d)
        if self._csv_writer is not None:
            try:
                self._csv_writer.writerow([
                    f"{time.time():.4f}",
                    f"{d['angle_L_deg']:.3f}", f"{d['angle_R_deg']:.3f}",
                    f"{d['tau_L_Nm']:.3f}",    f"{d['tau_R_Nm']:.3f}",
                    f"{d['cmd_L_Nm']:.3f}",    f"{d['cmd_R_Nm']:.3f}",
                    f"{d['gait_freq_hz_Hz']:.3f}",
                    d['active_algo'], d['max_torque_rx_Nm'],
                    f"{d['motor_pos_L_deg']:.2f}", f"{d['motor_pos_R_deg']:.2f}",
                    d['motor_rpm_L'], d['motor_rpm_R'],
                    d['imu_ok'], d['sd_ok'],
                ])
            except Exception as e:
                self.error.emit(f"csv write: {e}")
                self.stop_logging()

    # ---------------------------------------------------------------- commands
    def set_algorithm(self, algo):
        if isinstance(algo, str):
            self.algo_id = P.NAME_TO_ALGO.get(algo, self.algo_id)
        else:
            self.algo_id = int(algo)
        self._send_params()
        self.log_event.emit(f"algorithm -> {P.ALGO_NAMES.get(self.algo_id, '?')}")

    def set_max_torque(self, nm: float):
        self.max_torque_Nm = float(max(0.0, min(30.0, nm)))
        self._send_params()
        self.log_event.emit(f"max torque -> {self.max_torque_Nm:.1f} Nm")

    def set_power(self, on: bool):
        self.power_on = bool(on)
        self._send_params()
        self.log_event.emit(f"power -> {'ON' if on else 'OFF'}")

    def request_imu_init(self):
        """Send a single params frame with imu_init flag set, then clear."""
        if not self.ser:
            return
        frame = P.wrap_frame(P.build_params_payload(
            algo_id=self.algo_id, max_torque_Nm=self.max_torque_Nm,
            power_on=self.power_on, brand=self.brand, dir_bits=self.dir_bits,
            imu_init_request=True,
            input_fc_Hz=self.input_fc_Hz, torque_fc_Hz=self.torque_fc_Hz,
        ))
        self._throttled_write(frame)
        self.log_event.emit("IMU init requested")

    def send_logtag(self, tag: str, persist: bool = False) -> bool:
        if not self.ser:
            self.log_event.emit("not connected -- log tag dropped")
            return False
        payload = P.build_logtag_payload(tag, persist)
        self._throttled_write(P.wrap_frame(payload))
        self.log_event.emit(f"logtag -> {tag!r} (persist={persist})")
        return True

    # ---------------------------------------------------------------- params
    def _send_params(self) -> None:
        if not self.ser:
            return
        frame = P.wrap_frame(P.build_params_payload(
            algo_id=self.algo_id,
            max_torque_Nm=self.max_torque_Nm,
            power_on=self.power_on,
            brand=self.brand, dir_bits=self.dir_bits,
            input_fc_Hz=self.input_fc_Hz, torque_fc_Hz=self.torque_fc_Hz,
        ))
        self._throttled_write(frame)

    def _retx_tick(self):

        self._send_params()

    def _throttled_write(self, frame: bytes) -> None:
        if self.ser is None:
            return
        now = time.time()
        wait = P.BLE_WRITE_MIN_INTERVAL_S - (now - self._last_write)
        if wait > 0:
            time.sleep(wait)
        try:
            self.ser.write(frame)
            self._last_write = time.time()
        except (serial.SerialException, OSError) as e:
            self.error.emit(f"write: {e}")
            self.disconnect_serial()

    # ---------------------------------------------------------------- CSV
    def start_logging(self, dirpath: str = "./output") -> Optional[str]:
        """Open a CSV file in *dirpath* and stream every uplink row.
        Returns the path or None on error.
        """
        try:
            os.makedirs(dirpath, exist_ok=True)
            ts = _dt.datetime.now().strftime("%Y%m%d-%H%M%S")
            path = os.path.join(dirpath, f"hipexo_{ts}.csv")
            f = open(path, 'w', newline='')
            w = csv.writer(f)
            w.writerow([
                'wall_time', 'angle_L_deg', 'angle_R_deg',
                'tau_L_Nm', 'tau_R_Nm', 'cmd_L_Nm', 'cmd_R_Nm',
                'gait_freq_hz_Hz', 'active_algo', 'max_torque_rx_Nm',
                'motor_pos_L_deg', 'motor_pos_R_deg',
                'motor_rpm_L', 'motor_rpm_R',
                'imu_ok', 'sd_ok',
            ])
            self._csv_file = f
            self._csv_writer = w
            self.log_event.emit(f"logging -> {path}")
            return path
        except OSError as e:
            self.error.emit(f"csv open: {e}")
            return None

    def stop_logging(self) -> None:
        if self._csv_file is not None:
            try: self._csv_file.close()
            except Exception: pass
        self._csv_file = None
        self._csv_writer = None
        self.log_event.emit("logging stopped")

    # ---------------------------------------------------------------- demo
    def start_demo(self):
        if self.ser:
            return
        self._demo_t = 0.0
        self._demo_timer.start(10)  # 100 Hz
        self.log_event.emit("demo mode (synthetic walking gait)")
        self.connection_changed.emit(True)  # UI shows "connected"

    def stop_demo(self):
        self._demo_timer.stop()
        if not self.ser:
            self.connection_changed.emit(False)

    def _demo_tick(self):
        self._demo_t += 0.01
        phi = 2 * math.pi * 1.0 * self._demo_t
        a_L = 25 * math.sin(phi) + 5 * math.sin(2 * phi)
        a_R = 25 * math.sin(phi + math.pi) + 5 * math.sin(2 * phi + math.pi)
        t_L = -0.35 * a_L + 2 * math.sin(phi - 0.4)
        t_R = -0.35 * a_R + 2 * math.sin(phi + math.pi - 0.4)
        d = {
            't_cs': int(self._demo_t * 100) & 0xFFFF,
            'angle_L_deg': a_L, 'angle_R_deg': a_R,
            'tau_L_Nm': t_L, 'tau_R_Nm': t_R,
            'cmd_L_Nm': t_L * (self.max_torque_Nm / 15.0 if self.power_on else 0.0),
            'cmd_R_Nm': t_R * (self.max_torque_Nm / 15.0 if self.power_on else 0.0),
            'max_torque_rx_Nm': self.max_torque_Nm if self.power_on else 0.0,
            'gait_freq_hz_Hz': 1.0,
            'imu_ok': True, 'sd_ok': True, 'tag_ok': True,
            'brand': 0, 'active_algo': self.algo_id,
            'tag_char': '', 'temp_L': 32, 'temp_R': 32,
            'motor_cur_L_A': 0.0, 'motor_cur_R_A': 0.0,
            'motor_pos_L_deg': a_L * 0.8, 'motor_pos_R_deg': a_R * 0.8,
            'motor_rpm_L': int(a_L * 4), 'motor_rpm_R': int(a_R * 4),
        }
        self._on_frame(d)

    # ---------------------------------------------------------------- state
    def latest(self) -> dict:
        return dict(self._last_telem)

    def is_connected(self) -> bool:
        return self.ser is not None or self._demo_timer.isActive()
