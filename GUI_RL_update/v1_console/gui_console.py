#!/usr/bin/env python3
"""Hip-Exo Console — v1 design exploration. **Real BLE I/O.**

Connects to a Teensy 4.1 over USB-CDC, parses the same 128-byte BLE-frame
protocol as the original ``GUI.py``, and sends downlink commands using the
shared ``_runtime`` package. If no serial port is selected (or pyserial
isn't installed), it falls back to a synthetic demo so the UI still moves.

Run:
    cd GUI_RL_update/v1_console
    pip install pyqt5 pyqtgraph pyserial
    python gui_console.py
"""
from __future__ import annotations

import math
import os
import sys
import time
from dataclasses import dataclass

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from PyQt5.QtCore import (
        Qt, QTimer, QPropertyAnimation, QEasingCurve, QRect, QPointF,
        QSize,
    )
    from PyQt5.QtGui import (
        QColor, QPainter, QPen, QBrush, QFont, QLinearGradient, QRadialGradient,
        QKeySequence,
    )
    from PyQt5.QtWidgets import (
        QApplication, QWidget, QPushButton, QLabel, QHBoxLayout, QVBoxLayout,
        QFrame, QSizePolicy, QStackedWidget, QLineEdit, QSlider, QComboBox,
        QButtonGroup, QShortcut, QFileDialog,
    )
except ImportError as e:
    sys.stderr.write(f"PyQt5 required: pip install pyqt5\n{e}\n")
    sys.exit(1)

try:
    import pyqtgraph as pg
    HAVE_PG = True
except ImportError:
    HAVE_PG = False

from _runtime.runtime import HipExoRuntime
from _runtime import protocol as P
from _runtime import pi_actions

# =============================================================================
#  Palette
# =============================================================================
class Pal:
    bg_top    = "#1A1B22"
    bg_bot    = "#0E0F14"
    card      = "#22232C"
    card_hi   = "#2C2D38"
    line      = "#3A3B47"
    text      = "#F5F5F7"
    text2     = "#A1A1A6"
    text3     = "#6E6E73"
    accent    = "#FFB02E"
    accent_hi = "#FFD37A"
    stop      = "#FF453A"
    ok        = "#30D158"
    info      = "#0A84FF"
    L_color   = "#5AC8FA"
    R_color   = "#FF9F0A"

# =============================================================================
#  Mini widgets
# =============================================================================
class StatusDot(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(14, 14)
        self._color = QColor(Pal.text3)
        self._pulse = 0.0
        self._t = QTimer(self); self._t.timeout.connect(self._tick)

    def set_state(self, state):
        if state == 'ok':       self._color = QColor(Pal.ok);     self._t.start(40)
        elif state == 'busy':   self._color = QColor(Pal.accent); self._t.start(40)
        elif state == 'err':    self._color = QColor(Pal.stop);   self._t.start(40)
        else:                   self._color = QColor(Pal.text3);  self._t.stop(); self._pulse = 0.0
        self.update()

    def _tick(self):
        self._pulse = (self._pulse + 0.08) % (2 * math.pi); self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        r = 4 + 1.5 * math.sin(self._pulse)
        cx, cy = self.width()/2, self.height()/2
        glow = QRadialGradient(cx, cy, 7)
        c = self._color
        glow.setColorAt(0.0, QColor(c.red(), c.green(), c.blue(), 120))
        glow.setColorAt(1.0, QColor(c.red(), c.green(), c.blue(), 0))
        p.setBrush(glow); p.setPen(Qt.NoPen); p.drawEllipse(QPointF(cx, cy), 7, 7)
        p.setBrush(self._color); p.drawEllipse(QPointF(cx, cy), r, r)

class BigActionButton(QPushButton):
    def __init__(self, parent=None):
        super().__init__("POWER ON", parent)
        self.setMinimumSize(300, 110)
        self.setCursor(Qt.PointingHandCursor)
        self._running = False
        self._hover_t = 0.0; self._pulse_t = 0.0
        self._timer = QTimer(self); self._timer.timeout.connect(self._tick); self._timer.start(33)
        self.setFont(QFont("Helvetica Neue", 30, QFont.Bold))
        self.setStyleSheet("border: none; background: transparent; color: white;")

    def set_running(self, running):
        self._running = running
        self.setText("POWER OFF" if running else "POWER ON")
        self.update()

    def _tick(self):
        target = 1.0 if self.underMouse() else 0.0
        self._hover_t += (target - self._hover_t) * 0.18
        self._pulse_t = (self._pulse_t + 0.045) % (2 * math.pi)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(8, 8, -8, -8)
        if not self._running:
            pulse_alpha = int(40 + 30 * math.sin(self._pulse_t))
            p.setPen(QPen(QColor(255, 176, 46, pulse_alpha), 3)); p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(rect.adjusted(-6, -6, 6, 6), 28, 28)
        grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
        if self._running:
            grad.setColorAt(0, QColor(Pal.stop)); grad.setColorAt(1, QColor("#C9302C"))
        else:
            grad.setColorAt(0, QColor("#FFC555")); grad.setColorAt(1, QColor(Pal.accent))
        p.setBrush(QBrush(grad)); p.setPen(Qt.NoPen); p.drawRoundedRect(rect, 22, 22)
        p.setPen(QPen(QColor(255, 255, 255, 35), 1)); p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(rect.adjusted(1, 1, -1, -1), 21, 21)
        p.setPen(QColor("white")); p.setFont(self.font())
        p.drawText(rect, Qt.AlignCenter, self.text())

class AlgoPill(QPushButton):
    def __init__(self, label, parent=None):
        super().__init__(label, parent)
        self.setCheckable(True); self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(34); self.setMinimumWidth(80)
        self.setFont(QFont("Helvetica Neue", 12, QFont.DemiBold))
        self.setStyleSheet(f"""
            QPushButton {{ background: {Pal.card_hi}; color: {Pal.text2};
                           border: 1px solid {Pal.line}; border-radius: 17px;
                           padding: 0 18px; }}
            QPushButton:hover {{ color: {Pal.text}; border-color: {Pal.accent}; }}
            QPushButton:checked {{ background: {Pal.accent}; color: #1A1B22;
                                   border-color: {Pal.accent}; }}
        """)

class MetricCard(QFrame):
    def __init__(self, label, unit, color=Pal.text, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"QFrame {{ background: {Pal.card}; border: 1px solid {Pal.line}; border-radius: 12px; }}")
        self.setMinimumSize(180, 88)
        lay = QVBoxLayout(self); lay.setContentsMargins(14, 10, 14, 10); lay.setSpacing(2)
        self.lbl_top = QLabel(label.upper())
        self.lbl_top.setStyleSheet(f"color:{Pal.text3}; font-size:10px; letter-spacing:1.5px; font-weight:600; background:transparent; border:0;")
        self.lbl_value = QLabel("—")
        self.lbl_value.setStyleSheet(f"color:{color}; font-size:32px; font-weight:300; background:transparent; border:0;")
        self.lbl_unit = QLabel(unit)
        self.lbl_unit.setStyleSheet(f"color:{Pal.text3}; font-size:11px; background:transparent; border:0;")
        lay.addWidget(self.lbl_top); lay.addWidget(self.lbl_value); lay.addWidget(self.lbl_unit); lay.addStretch(1)

    def set_value(self, value, fmt="{:+.1f}"):
        try: self.lbl_value.setText(fmt.format(value))
        except Exception: self.lbl_value.setText(str(value))

# =============================================================================

# =============================================================================
class SettingsDrawer(QFrame):
    def __init__(self, rt: HipExoRuntime, parent):
        super().__init__(parent)
        self.rt = rt
        self.setStyleSheet(f"""
            QFrame {{ background: {Pal.card}; border-left: 1px solid {Pal.line}; }}
            QLabel {{ color: {Pal.text}; background: transparent; }}
        """)
        self.setFixedWidth(380)
        lay = QVBoxLayout(self); lay.setContentsMargins(24, 24, 24, 24); lay.setSpacing(14)
        title = QLabel("Settings")
        title.setStyleSheet(f"color:{Pal.text}; font-size:22px; font-weight:600;")
        lay.addWidget(title)
        sub = QLabel("These changes go straight to the device.")
        sub.setStyleSheet(f"color:{Pal.text3}; font-size:12px;"); lay.addWidget(sub)
        lay.addSpacing(4)

        lay.addWidget(self._fld("Serial port (Teensy USB)"))
        port_row = QHBoxLayout(); port_row.setSpacing(6)
        self.cmb_port = QComboBox(); self.cmb_port.setMinimumHeight(30)
        self.cmb_port.setStyleSheet(self._line_qss())
        self._refresh_ports()
        port_row.addWidget(self.cmb_port, 1)
        self.btn_rescan = QPushButton("↻"); self.btn_rescan.setFixedSize(34, 30)
        self.btn_rescan.setCursor(Qt.PointingHandCursor)
        self.btn_rescan.setStyleSheet(self._bn_qss()); self.btn_rescan.clicked.connect(self._refresh_ports)
        port_row.addWidget(self.btn_rescan)
        self.btn_connect = QPushButton("Connect"); self.btn_connect.setFixedHeight(30)
        self.btn_connect.setCursor(Qt.PointingHandCursor); self.btn_connect.setStyleSheet(self._bn_qss(accent=True))
        self.btn_connect.clicked.connect(self._on_connect_clicked)
        port_row.addWidget(self.btn_connect)
        lay.addLayout(port_row)

        lay.addWidget(self._fld("Max torque"))
        self.sb_tau = QSlider(Qt.Horizontal); self.sb_tau.setRange(0, 250); self.sb_tau.setValue(150)
        self.sb_tau.setStyleSheet(self._sld_qss())
        self.lbl_tau = QLabel("15.0 Nm")
        self.lbl_tau.setStyleSheet(f"color:{Pal.accent}; font-size:14px; font-weight:600;")
        row = QHBoxLayout(); row.addWidget(self.sb_tau, 1); row.addWidget(self.lbl_tau)
        lay.addLayout(row)
        self.sb_tau.valueChanged.connect(self._on_tau_changed)

        lay.addWidget(self._fld("IMU-Free mode (motor-only, Pi)"))
        imu_row = QHBoxLayout(); imu_row.setSpacing(6)
        self.btn_imu = QPushButton("Off"); self.btn_imu.setCheckable(True)
        self.btn_imu.setCursor(Qt.PointingHandCursor); self.btn_imu.setFixedHeight(34)
        self.btn_imu.setStyleSheet(self._toggle_qss())
        self.btn_signL = QPushButton("L:+1"); self.btn_signL.setFixedHeight(34); self.btn_signL.setFixedWidth(58)
        self.btn_signR = QPushButton("R:+1"); self.btn_signR.setFixedHeight(34); self.btn_signR.setFixedWidth(58)
        for b in (self.btn_signL, self.btn_signR):
            b.setStyleSheet(self._toggle_qss()); b.setCursor(Qt.PointingHandCursor)
        self._sign_L = 1; self._sign_R = 1
        self.btn_signL.clicked.connect(lambda: self._flip_sign('L'))
        self.btn_signR.clicked.connect(lambda: self._flip_sign('R'))
        imu_row.addWidget(self.btn_imu, 1); imu_row.addWidget(self.btn_signL); imu_row.addWidget(self.btn_signR)
        lay.addLayout(imu_row)
        self.btn_imu_apply = QPushButton("Push to Pi via SSH"); self.btn_imu_apply.setFixedHeight(30)
        self.btn_imu_apply.setStyleSheet(self._bn_qss(accent=True)); self.btn_imu_apply.setCursor(Qt.PointingHandCursor)
        self.btn_imu_apply.clicked.connect(self._on_imu_push)
        lay.addWidget(self.btn_imu_apply)
        self.lbl_imu_status = QLabel("local — press Push to send.")
        self.lbl_imu_status.setStyleSheet(f"color:{Pal.text3}; font-size:10px;")
        lay.addWidget(self.lbl_imu_status)

        lay.addWidget(self._fld("Log tag (saved to CSV / SD)"))
        log_row = QHBoxLayout(); log_row.setSpacing(6)
        self.le_log = QLineEdit(); self.le_log.setPlaceholderText("e.g. walk_trial_1")
        self.le_log.setStyleSheet(self._line_qss())
        self.btn_log = QPushButton("Send"); self.btn_log.setFixedHeight(30)
        self.btn_log.setCursor(Qt.PointingHandCursor); self.btn_log.setStyleSheet(self._bn_qss())
        self.btn_log.clicked.connect(self._on_send_logtag)
        log_row.addWidget(self.le_log, 1); log_row.addWidget(self.btn_log)
        lay.addLayout(log_row)

        lay.addWidget(self._fld("Local CSV mirror"))
        csv_row = QHBoxLayout(); csv_row.setSpacing(6)
        self.btn_csv_start = QPushButton("Start logging"); self.btn_csv_stop = QPushButton("Stop")
        for b in (self.btn_csv_start, self.btn_csv_stop):
            b.setFixedHeight(30); b.setStyleSheet(self._bn_qss()); b.setCursor(Qt.PointingHandCursor)
        self.btn_csv_start.clicked.connect(self._on_csv_start)
        self.btn_csv_stop.clicked.connect(self._on_csv_stop)
        csv_row.addWidget(self.btn_csv_start, 1); csv_row.addWidget(self.btn_csv_stop)
        lay.addLayout(csv_row)
        self.lbl_csv_path = QLabel("not logging")
        self.lbl_csv_path.setStyleSheet(f"color:{Pal.text3}; font-size:10px;")
        lay.addWidget(self.lbl_csv_path)

        lay.addStretch(1)
        foot = QLabel('For every knob run<br><span style="color:#FFB02E; font-family:Menlo">python ../GUI.py</span>')
        foot.setTextFormat(Qt.RichText); foot.setWordWrap(True)
        foot.setStyleSheet(f"color:{Pal.text3}; font-size:11px; line-height:1.5;")
        lay.addWidget(foot)

    # ---- helpers --------------------------------------------------
    @staticmethod
    def _fld(text):
        l = QLabel(text)
        l.setStyleSheet(f"color:{Pal.text2}; font-size:10px; letter-spacing:1px; font-weight:600;")
        return l

    @staticmethod
    def _sld_qss():
        return f"""
        QSlider::groove:horizontal {{ background: {Pal.bg_bot}; height: 6px; border-radius: 3px; }}
        QSlider::handle:horizontal {{ background: {Pal.accent}; width: 18px; height: 18px;
                                       border-radius: 9px; margin: -6px 0; }}
        QSlider::sub-page:horizontal {{ background: {Pal.accent}; border-radius: 3px; }}
        """

    @staticmethod
    def _toggle_qss():
        return f"""
        QPushButton {{ background: {Pal.bg_bot}; color: {Pal.text2};
                       border: 1px solid {Pal.line}; border-radius: 8px;
                       font-size: 13px; font-weight: 600; }}
        QPushButton:hover {{ color: {Pal.text}; }}
        QPushButton:checked {{ background: {Pal.accent}; color:
        """

    @staticmethod
    def _line_qss():
        return f"""
        QLineEdit, QComboBox {{ background: {Pal.bg_bot}; color: {Pal.text};
                                 border: 1px solid {Pal.line}; border-radius: 6px;
                                 padding: 4px 8px; font-size: 12px; }}
        QLineEdit:focus, QComboBox:focus {{ border-color: {Pal.accent}; }}
        """

    @staticmethod
    def _bn_qss(accent=False):
        bg = Pal.accent if accent else Pal.card_hi
        fg = "#1A1B22" if accent else Pal.text
        return f"""
        QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {Pal.line};
                       border-radius: 6px; padding: 4px 12px; font-size: 12px; font-weight: 600; }}
        QPushButton:hover {{ border-color: {Pal.accent}; }}
        QPushButton:disabled {{ color: {Pal.text3}; }}
        """

    def _refresh_ports(self):
        self.cmb_port.clear()
        for p in self.rt.list_ports():
            label = f"{p['device']}  ·  {p['description']}"
            self.cmb_port.addItem(label, p['device'])
        if self.cmb_port.count() == 0:
            self.cmb_port.addItem("(no ports — use demo mode)", "")

    def _on_connect_clicked(self):
        if self.rt.is_connected() and self.rt.ser is not None:
            self.rt.disconnect_serial()
            self.btn_connect.setText("Connect")
        else:
            dev = self.cmb_port.currentData()
            if not dev:
                self.rt.start_demo(); self.btn_connect.setText("Stop demo")
                return
            ok = self.rt.connect_serial(dev)
            if ok: self.btn_connect.setText("Disconnect")

    def _on_tau_changed(self, v):
        nm = v / 10.0
        self.lbl_tau.setText(f"{nm:.1f} Nm")
        self.rt.set_max_torque(nm)

    def _flip_sign(self, side):
        if side == 'L':
            self._sign_L = -self._sign_L
            self.btn_signL.setText(f"L:{'+1' if self._sign_L>0 else '-1'}")
            self.btn_signL.setChecked(self._sign_L < 0)
        else:
            self._sign_R = -self._sign_R
            self.btn_signR.setText(f"R:{'+1' if self._sign_R>0 else '-1'}")
            self.btn_signR.setChecked(self._sign_R < 0)
        self.lbl_imu_status.setText("local — press Push to send.")
        self.lbl_imu_status.setStyleSheet(f"color:{Pal.accent}; font-size:10px; font-weight:600;")

    def _on_imu_push(self):
        self.btn_imu_apply.setEnabled(False)
        self.lbl_imu_status.setText("pushing...")
        QApplication.processEvents()
        ok, msg = pi_actions.push_imu_free_state(
            enabled=self.btn_imu.isChecked(),
            sign_L=self._sign_L, sign_R=self._sign_R,
        )
        self.btn_imu_apply.setEnabled(True)
        if ok:
            self.lbl_imu_status.setText(f"pushed: en={int(self.btn_imu.isChecked())} L={self._sign_L:+d} R={self._sign_R:+d}")
            self.lbl_imu_status.setStyleSheet(f"color:{Pal.ok}; font-size:10px; font-weight:600;")
            self.btn_imu.setText("On" if self.btn_imu.isChecked() else "Off")
        else:
            self.lbl_imu_status.setText(f"err: {msg[:120]}")
            self.lbl_imu_status.setStyleSheet(f"color:{Pal.stop}; font-size:10px; font-weight:600;")

    def _on_send_logtag(self):
        ok = self.rt.send_logtag(self.le_log.text())
        if not ok:
            self.le_log.setStyleSheet(self._line_qss() + f" QLineEdit {{ border-color: {Pal.stop}; }}")

    def _on_csv_start(self):
        p = self.rt.start_logging(os.path.expanduser("~/hipexo_logs"))
        self.lbl_csv_path.setText(f"-> {p}" if p else "csv open failed")

    def _on_csv_stop(self):
        self.rt.stop_logging(); self.lbl_csv_path.setText("not logging")

# =============================================================================
#  Main window
# =============================================================================
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hip-Exo Console — v1 (real I/O)")
        self.resize(1380, 820)
        self.setStyleSheet(f"QWidget {{ background: {Pal.bg_top}; }}")
        self.rt = HipExoRuntime()
        self.t0 = None
        self.buf_n = 600
        self.t_buf  = [0.0] * self.buf_n
        self.aL_buf = [0.0] * self.buf_n
        self.aR_buf = [0.0] * self.buf_n
        self.tL_buf = [0.0] * self.buf_n
        self.tR_buf = [0.0] * self.buf_n
        self._build_ui()
        self.rt.telemetry.connect(self._on_telem)
        self.rt.connection_changed.connect(self._on_conn)
        self.rt.error.connect(lambda m: self._set_status(f"err: {m}", 'err'))
        self.rt.log_event.connect(lambda m: self._set_status(m, 'busy'))
        QShortcut(QKeySequence(Qt.Key_Space), self, activated=self._toggle_power)
        QShortcut(QKeySequence("Ctrl+,"), self, activated=self._toggle_drawer)
        QShortcut(QKeySequence("Esc"), self, activated=self._close_drawer)

    # ---- UI ---------------------------------------------------------
    def _build_ui(self):
        outer = QVBoxLayout(self); outer.setContentsMargins(0,0,0,0); outer.setSpacing(0)
        topbar = QFrame(); topbar.setFixedHeight(56)
        topbar.setStyleSheet(f"background: {Pal.bg_bot}; border-bottom: 1px solid {Pal.line};")
        tb = QHBoxLayout(topbar); tb.setContentsMargins(24, 0, 18, 0); tb.setSpacing(12)
        self.dot = StatusDot(); tb.addWidget(self.dot)
        self.lbl_conn = QLabel("Disconnected")
        self.lbl_conn.setStyleSheet(f"color:{Pal.text}; font-size:13px; font-weight:600;")
        tb.addWidget(self.lbl_conn)
        sep = QLabel("·"); sep.setStyleSheet(f"color:{Pal.text3};"); tb.addWidget(sep)
        self.lbl_status = QLabel("Idle"); self.lbl_status.setStyleSheet(f"color:{Pal.text2}; font-size:13px;")
        tb.addWidget(self.lbl_status)
        tb.addStretch(1)
        self.lbl_clock = QLabel("00:00")
        self.lbl_clock.setStyleSheet(f"color:{Pal.text}; font-size:13px; font-family:Menlo; font-weight:600;")
        tb.addWidget(self.lbl_clock)
        self.btn_gear = QPushButton("⚙"); self.btn_gear.setFixedSize(38, 38); self.btn_gear.setCursor(Qt.PointingHandCursor)
        self.btn_gear.setStyleSheet(f"""
            QPushButton {{ background: {Pal.card_hi}; color: {Pal.text};
                           border: 1px solid {Pal.line}; border-radius: 19px; font-size: 18px; }}
            QPushButton:hover {{ background: {Pal.card}; color: {Pal.accent}; }}
        """)
        self.btn_gear.clicked.connect(self._toggle_drawer); tb.addWidget(self.btn_gear)
        outer.addWidget(topbar)

        body = QHBoxLayout(); body.setContentsMargins(24, 22, 24, 22); body.setSpacing(22)
        outer.addLayout(body, 1)
        plotcol = QVBoxLayout(); plotcol.setSpacing(12); body.addLayout(plotcol, 1)

        metrics = QHBoxLayout(); metrics.setSpacing(12)
        self.m_aL = MetricCard("L angle", "deg", Pal.L_color)
        self.m_aR = MetricCard("R angle", "deg", Pal.R_color)
        self.m_tL = MetricCard("L torque", "Nm", Pal.accent)
        self.m_tR = MetricCard("R torque", "Nm", Pal.accent)
        for m in (self.m_aL, self.m_aR, self.m_tL, self.m_tR):
            metrics.addWidget(m)
        plotcol.addLayout(metrics)

        plot_card = QFrame(); plot_card.setStyleSheet(
            f"QFrame {{ background: {Pal.card}; border-radius: 14px; border: 1px solid {Pal.line}; }}")
        pl = QVBoxLayout(plot_card); pl.setContentsMargins(14,14,14,14); pl.setSpacing(8)
        if HAVE_PG:
            pg.setConfigOption('background', Pal.card); pg.setConfigOption('foreground', Pal.text2)
            self.pw_a = pg.PlotWidget(); self._cfg_pw(self.pw_a, 'Hip angle  (deg)', (-50, 50))
            self.cv_aL = self.pw_a.plot(pen=pg.mkPen(Pal.L_color, width=2))
            self.cv_aR = self.pw_a.plot(pen=pg.mkPen(Pal.R_color, width=2))
            self.pw_t = pg.PlotWidget(); self._cfg_pw(self.pw_t, 'Torque  (Nm)', (-20, 20))
            self.pw_t.setLabel('bottom', 'time (s)')
            self.cv_tL = self.pw_t.plot(pen=pg.mkPen(Pal.L_color, width=2))
            self.cv_tR = self.pw_t.plot(pen=pg.mkPen(Pal.R_color, width=2))
            pl.addWidget(self.pw_a, 1); pl.addWidget(self.pw_t, 1)
        else:
            warn = QLabel("install pyqtgraph for live plots"); warn.setAlignment(Qt.AlignCenter)
            warn.setStyleSheet(f"color:{Pal.text2}"); pl.addWidget(warn, 1)
        plotcol.addWidget(plot_card, 1)

        # action column
        actioncol = QVBoxLayout(); actioncol.setSpacing(14); body.addLayout(actioncol, 0)
        actioncol.addWidget(self._sec_label("ALGORITHM"))
        self.algo_grp = QButtonGroup(self)
        for nm in ["Assist", "Basic", "Policy", "Osc", "IMU-Free", "Signal"]:
            b = AlgoPill(nm)
            if nm == "Assist": b.setChecked(True)
            b.clicked.connect(lambda _, n=nm: self.rt.set_algorithm(n))
            self.algo_grp.addButton(b); actioncol.addWidget(b)
        actioncol.addSpacing(10)
        sep2 = QFrame(); sep2.setFrameShape(QFrame.HLine); sep2.setStyleSheet(f"color:{Pal.line};")
        actioncol.addWidget(sep2); actioncol.addSpacing(8)
        self.btn_action = BigActionButton(); self.btn_action.clicked.connect(self._toggle_power)
        actioncol.addWidget(self.btn_action, 0, Qt.AlignCenter)
        actioncol.addSpacing(6)
        hint = QLabel("⌨︎  Space power · ⌘, settings · Esc close")
        hint.setStyleSheet(f"color:{Pal.text3}; font-size:11px;"); hint.setAlignment(Qt.AlignCenter)
        actioncol.addWidget(hint); actioncol.addStretch(1)

        # Drawer
        self.drawer = SettingsDrawer(self.rt, self)
        self.drawer.move(self.width(), 56); self.drawer.setFixedHeight(self.height() - 56)
        self.drawer.raise_()
        self._drawer_anim = QPropertyAnimation(self.drawer, b"geometry", self)
        self._drawer_anim.setDuration(220); self._drawer_anim.setEasingCurve(QEasingCurve.OutCubic)
        self._drawer_open = False

        # Periodic plot redraw
        self._render_timer = QTimer(self); self._render_timer.timeout.connect(self._render); self._render_timer.start(50)

    def _cfg_pw(self, pw, label, yrange):
        pw.setMouseEnabled(x=False, y=False); pw.setMenuEnabled(False)
        pw.hideButtons(); pw.showGrid(x=False, y=True, alpha=0.18)
        pw.setLabel('left', label); pw.setYRange(*yrange)
        pw.getPlotItem().setContentsMargins(0, 4, 0, 0)

    def _sec_label(self, text):
        l = QLabel(text)
        l.setStyleSheet(f"color:{Pal.text3}; font-size:10px; letter-spacing:1.5px; font-weight:600;")
        return l

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.drawer.setFixedHeight(self.height() - 56)
        if self._drawer_open:
            self.drawer.move(self.width() - self.drawer.width(), 56)
        else:
            self.drawer.move(self.width(), 56)

    # ---- behaviour --------------------------------------------------
    def _on_telem(self, d):
        t = d['t_cs'] / 100.0
        self.t_buf  = self.t_buf[1:]  + [t]
        self.aL_buf = self.aL_buf[1:] + [d['angle_L_deg']]
        self.aR_buf = self.aR_buf[1:] + [d['angle_R_deg']]
        self.tL_buf = self.tL_buf[1:] + [d['tau_L_Nm']]
        self.tR_buf = self.tR_buf[1:] + [d['tau_R_Nm']]
        self.m_aL.set_value(d['angle_L_deg']); self.m_aR.set_value(d['angle_R_deg'])
        self.m_tL.set_value(d['tau_L_Nm']);    self.m_tR.set_value(d['tau_R_Nm'])

    def _render(self):
        if HAVE_PG and self.rt.is_connected():
            self.cv_aL.setData(self.t_buf, self.aL_buf); self.cv_aR.setData(self.t_buf, self.aR_buf)
            self.cv_tL.setData(self.t_buf, self.tL_buf); self.cv_tR.setData(self.t_buf, self.tR_buf)
        if self.rt.power_on and self.t0 is not None:
            elapsed = time.time() - self.t0
            self.lbl_clock.setText(f"{int(elapsed)//60:02d}:{int(elapsed)%60:02d}")

    def _on_conn(self, ok):
        self.lbl_conn.setText("Connected · Teensy" if (ok and self.rt.ser) else
                              ("Demo mode" if (ok and not self.rt.ser) else "Disconnected"))
        self.dot.set_state('ok' if ok else 'idle')

    def _set_status(self, msg, kind):
        self.lbl_status.setText(msg)
        col = Pal.text2 if kind == 'busy' else (Pal.stop if kind == 'err' else Pal.text)
        self.lbl_status.setStyleSheet(f"color:{col}; font-size:13px;")

    def _toggle_power(self):
        new_on = not self.rt.power_on
        self.rt.set_power(new_on)
        self.btn_action.set_running(new_on)
        if new_on:
            self.t0 = time.time()
        else:
            self.t0 = None
            self.lbl_clock.setText("00:00")

    def _toggle_drawer(self):
        if self._drawer_open: self._close_drawer()
        else: self._open_drawer()

    def _open_drawer(self):
        self._drawer_open = True
        self._drawer_anim.stop()
        self._drawer_anim.setStartValue(QRect(self.width(), 56, self.drawer.width(), self.height() - 56))
        self._drawer_anim.setEndValue(QRect(self.width() - self.drawer.width(), 56, self.drawer.width(), self.height() - 56))
        self._drawer_anim.start()

    def _close_drawer(self):
        if not self._drawer_open: return
        self._drawer_open = False
        self._drawer_anim.stop()
        self._drawer_anim.setStartValue(self.drawer.geometry())
        self._drawer_anim.setEndValue(QRect(self.width(), 56, self.drawer.width(), self.height() - 56))
        self._drawer_anim.start()

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Hip-Exo Console")
    w = MainWindow(); w.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
