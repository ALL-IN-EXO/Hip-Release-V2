import serial
from serial.tools import list_ports
import struct
import time
import csv
import json
import bisect
from math import *
import math
from collections import deque
import configparser
import shlex
import re
from PyQt5 import QtWidgets, QtCore, QtGui
import pyqtgraph as pg
from PyQt5.QtWidgets import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
import sys
import os
import subprocess
import tempfile
import shutil
import threading
import queue
from datetime import datetime
import glob
import random

from gait_analyzer import GaitAnalyzerPage
"""
Hip-Exo GUI — Apple HIG Design
-------------------------------------
Apple Human Interface Guidelines inspired:
- SF Pro typography, 8pt grid spacing
- iOS toggle switches, segmented controls
- Card containers with shadows
- Pill status badges, connection dot
- Vibrancy-style dark/light themes
"""

DBG_PHASE1 = (os.environ.get("HIPEXO_DBG", "1") != "0")
_DBG_LOGFILE = None

def _dbg_log(msg: str):
    if not DBG_PHASE1:
        return
    print(msg, flush=True)
    global _DBG_LOGFILE
    if _DBG_LOGFILE is None:
        try:
            log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "debug_logs")
            os.makedirs(log_dir, exist_ok=True)
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            _DBG_LOGFILE = open(
                os.path.join(log_dir, f"phase1_{ts}.log"),
                "a", buffering=1, encoding="utf-8"
            )
            _DBG_LOGFILE.write(
                f"# Phase1 debug log started {datetime.now().isoformat()}\n"
            )
        except Exception as _e:
            print(f"[DBG] cannot open log file: {_e!r}", flush=True)
            _DBG_LOGFILE = False  # disable further attempts
    if _DBG_LOGFILE and _DBG_LOGFILE is not False:
        try:
            _DBG_LOGFILE.write(
                f"{datetime.now().strftime('%H:%M:%S.%f')[:-3]} {msg}\n"
            )
        except Exception:
            pass

BLE_WRITE_MIN_INTERVAL_S = 0.050
_LAST_BLE_WRITE_TS = 0.0

def _throttled_ble_write(ser, data):
    """节流写: 保证相邻两次 BLE write 之间 >= BLE_WRITE_MIN_INTERVAL_S."""
    global _LAST_BLE_WRITE_TS
    now = time.monotonic()
    elapsed = now - _LAST_BLE_WRITE_TS
    if elapsed < BLE_WRITE_MIN_INTERVAL_S:
        time.sleep(BLE_WRITE_MIN_INTERVAL_S - elapsed)
    ser.write(data)
    _LAST_BLE_WRITE_TS = time.monotonic()

BLE_FRAME_LEN   = 128
BLE_HEADER      = bytes([0xA5, 0x5A, BLE_FRAME_LEN])
BLE_PAYLOAD_LEN = BLE_FRAME_LEN - 3

ALGO_ASSIST      = 0
ALGO_BASIC = 1
ALGO_POLICY      = 2
ALGO_SIGNAL    = 3
ALGO_OSC    = 4
ALGO_AUTO    = 5
ALGO_NAMES = {ALGO_ASSIST: "Assist", ALGO_BASIC: "Basic", ALGO_POLICY: "Policy",
              ALGO_SIGNAL: "Signal", ALGO_OSC: "Osc", ALGO_AUTO: "Auto"}

_SEG_TO_ALGO = [ALGO_ASSIST, ALGO_BASIC, ALGO_POLICY, ALGO_OSC, ALGO_AUTO, ALGO_SIGNAL]
_ALGO_TO_SEG = {a: i for i, a in enumerate(_SEG_TO_ALGO)}

# GUI-only mask switch:

SOGI_RL_UI_MASK_ENABLE = 0

RPI_PT_MAGIC0 = 0x52  # 'R'
RPI_PT_MAGIC1 = 0x4C  # 'L'
RPI_PT_VERSION = 0x01
RPI_STATUS_VERSION_LEGACY = 0x02
RPI_STATUS_VERSION_PER_LEG = 0x03
RPI_AUTO_FLAG_ENABLE = 0x01
RPI_AUTO_FLAG_MOTION_VALID_L = 0x02
RPI_AUTO_FLAG_MOTION_VALID_R = 0x04
RPI_AUTO_FLAG_METHOD_BO = 0x08

TELEM_EXT_OFFSET = 98
TELEM_EXT_LEN = 27
TELEM_EXT_MAGIC0 = 0x58  # 'X'
TELEM_EXT_MAGIC1 = 0x54  # 'T'
TELEM_EXT_VERSION = 0x01
TELEM_EXT_FLAG_VALID = 0x01
TELEM_EXT_FLAG_PHYS_VALID = 0x02
TELEM_EXT_FLAG_CTRL_VALID = 0x04
TELEM_EXT_FLAG_SYNC_VALID = 0x08
TELEM_EXT_FLAG_SYNC_FROM_PI = 0x10

MOTOR_CUR_SCALE_A = 0.5   # int8 * 0.5A
MOTOR_RPM_SCALE = 50.0    # int8 * 50rpm
MOTOR_RPM_HIRES_SCALE = 1.0
MOTOR_POS_SCALE_DEG = 0.1 # int16 * 0.1deg

PLOT_PAGE_MAIN = 0
PLOT_PAGE_MOTOR = 1
PLOT_PAGE_FULL = 2
PLOT_PAGE_GAIT = 3

RL_FILTER_TYPES = [
    ("Butterworth", 1),
    ("Bessel", 2),
    ("Chebyshev2", 3),
]

RPI_RL_TMUX_SESSION = "hip_rl"
RPI_RL_POLL_INTERVAL_S = 1.0
RPI_RL_SSH_TIMEOUT_S = 8.0

CONN_TIMEOUT_S = 2.0
AUTO_CONNECT_COOLDOWN_S = 2.0
AUTO_CONNECT_ADAFRUIT_VIDS = {0x239A}

REPLAY_AUTO_COMPUTE = "__AUTO_COMPUTE__"
REPLAY_POWER_COLUMNS = {"L_pwr_W", "R_pwr_W"}
REPLAY_PROGRESS_STEPS = 10000
REPLAY_OPTIONAL_COLUMNS = {"L_vel_dps", "R_vel_dps", "L_pwr_W", "R_pwr_W"}
REPLAY_TIME_CANDIDATES = [
    "teensy_t_s_unwrapped", "teensy_t_unwrapped_s", "t_unwrapped_s",
    "teensy_t_ms_unwrapped",
    "wall_elapsed_s", "t_s", "time_s", "timestamp_s",
    "Time_ms", "time_ms",
    "teensy_t_cs_u16", "t_cs",
]
REPLAY_PLOT_COLUMN_ALIASES = {
    "L_angle_deg": ["L_angle_deg", "L_angle", "left_angle_deg", "imu_LTx", "sync_LTx"],
    "R_angle_deg": ["R_angle_deg", "R_angle", "right_angle_deg", "imu_RTx", "sync_RTx"],
    "L_cmd_Nm": ["L_cmd_Nm", "L_cmd", "left_cmd_Nm", "L_command_actuator", "sync_L_cmd_Nm", "sync_L_cmd"],
    "R_cmd_Nm": ["R_cmd_Nm", "R_cmd", "right_cmd_Nm", "R_command_actuator", "sync_R_cmd_Nm", "sync_R_cmd"],
    "L_est_Nm": ["L_est_Nm", "L_est", "left_est_Nm", "L_torque_meas", "filtered_LExoTorque", "raw_LExoTorque", "L_command_actuator"],
    "R_est_Nm": ["R_est_Nm", "R_est", "right_est_Nm", "R_torque_meas", "filtered_RExoTorque", "raw_RExoTorque", "R_command_actuator"],
    "L_vel_dps": ["L_vel_dps", "L_vel", "left_vel_dps", "imu_Lvel", "sync_Lvel"],
    "R_vel_dps": ["R_vel_dps", "R_vel", "right_vel_dps", "imu_Rvel", "sync_Rvel"],
    "L_pwr_W": ["L_pwr_W", "L_pwr", "left_pwr_W", "sync_ctrl_pwr_L", "phys_L_pwr_W", "ctrl_L_pwr_W", "L_pwr"],
    "R_pwr_W": ["R_pwr_W", "R_pwr", "right_pwr_W", "sync_ctrl_pwr_R", "phys_R_pwr_W", "ctrl_R_pwr_W", "R_pwr"],
}

class AppleColors:
    """Apple HIG system colors"""
    # Light mode
    class Light:
        bg          = '#f2f2f7'

        app_bg_hi   = '#ffffff'
        app_bg_lo   = '#e6eaf2'
        card        = '#ffffff'
        text        = '#1c1c1e'
        text2       = '#8e8e93'
        separator   = '#c6c6c8'
        blue        = '#007aff'
        green       = '#34c759'
        red         = '#ff3b30'
        orange      = '#ff9500'
        yellow      = '#ffcc00'
        teal        = '#5ac8fa'
        purple      = '#af52de'
        fill        = '#e5e5ea'
        group_bg    = '#ffffff'
        plot_bg     = '#ffffff'
        plot_fg     = '#1c1c1e'
        grid        = '#e5e5ea'

    # Dark mode
    class Dark:

        # macOS-Sonoma-wallpaper soft highlight.
        bg          = '#0c0e14'
        app_bg_hi   = '#1c2238'
        app_bg_lo   = '#080a10'
        card        = '#1c1c1e'
        text        = '#ffffff'
        text2       = '#8e8e93'
        separator   = '#38383a'
        blue        = '#0a84ff'
        green       = '#30d158'
        red         = '#ff453a'
        orange      = '#ff9f0a'
        yellow      = '#ffd60a'
        teal        = '#64d2ff'
        purple      = '#bf5af2'
        fill        = '#2c2c2e'
        group_bg    = '#1c1c1e'
        plot_bg     = '#1c1c1e'
        plot_fg     = '#ffffff'
        grid        = '#38383a'

C = AppleColors.Dark

def _build_qss(c):
    """Build Apple-style QSS from a color palette"""
    return f"""
* {{
    font-family: -apple-system, 'SF Pro Display', 'Helvetica Neue', 'Segoe UI', sans-serif;
}}
QWidget {{
    background-color: {c.bg};
    color: {c.text};
    font-size: 13px;
}}
QGroupBox {{
    background-color: {c.card};
    border: none;
    border-radius: 12px;
    margin-top: 8px;
    padding: 10px 10px 8px 10px;
    font-size: 13px;
    font-weight: 600;
    color: {c.text};
}}
QGroupBox::title {{
    subcontrol-position: top left;
    padding: 4px 12px;
    color: {c.text2};
    font-size: 12px;
    font-weight: 500;
}}
QPushButton {{
    background-color: {c.fill};
    color: {c.text};
    border: none;
    border-radius: 8px;
    padding: 6px 14px;
    font-size: 13px;
    font-weight: 500;
}}
QPushButton:hover {{
    background-color: {c.separator};
}}
QPushButton:pressed {{
    background-color: {c.separator};
    opacity: 0.7;
}}
QComboBox {{
    background-color: {c.fill};
    color: {c.text};
    border: 1px solid {c.separator};
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 13px;
    min-height: 22px;
    combobox-popup: 0;
}}
QComboBox:hover {{
    border: 1px solid #007aff;
}}
QComboBox:focus {{
    border: 1px solid #007aff;
}}
/* No chevron — the bordered box itself is the affordance, hover turns it
   Apple-blue. The arrow ate text width and looked clunky (see v7.10.2). */
QComboBox::drop-down {{
    border: none;
    width: 0;
}}
QComboBox::down-arrow {{
    image: none;
    width: 0;
    height: 0;
    border: none;
}}
QComboBox QAbstractItemView {{
    background-color: #ffffff;
    color: #111111;
    border: 1px solid {c.separator};
    border-radius: 8px;
    selection-background-color: #dfe8ff;
    selection-color: #000000;
    padding: 4px;
    outline: none;
}}
QComboBox QAbstractItemView::item {{
    min-height: 22px;
    padding: 4px 8px;
}}
QSpinBox, QDoubleSpinBox {{
    background-color: {c.fill};
    color: {c.text};
    border: none;
    border-radius: 8px;
    padding: 4px 8px;
    font-size: 13px;
    min-height: 22px;
}}
QSpinBox::up-button, QDoubleSpinBox::up-button,
QSpinBox::down-button, QDoubleSpinBox::down-button {{
    border: none;
    width: 16px;
}}
QLineEdit {{
    background-color: {c.fill};
    color: {c.text};
    border: none;
    border-radius: 8px;
    padding: 5px 10px;
    font-size: 13px;
    selection-background-color: {c.blue};
}}
QCheckBox {{
    color: {c.text};
    font-size: 13px;
    spacing: 6px;
}}
QCheckBox::indicator {{
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 2px solid {c.separator};
    background-color: {c.card};
}}
QCheckBox::indicator:checked {{
    background-color: {c.blue};
    border-color: {c.blue};
}}
QLabel {{
    color: {c.text};
    background: transparent;
}}
QScrollBar:vertical {{
    background: transparent;
    width: 8px;
    border: none;
}}
QScrollBar::handle:vertical {{
    background: {c.separator};
    border-radius: 4px;
    min-height: 20px;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
/* MainWindow gets a soft macOS-Sonoma-style radial gradient (objectName=AppRoot)
   so the background isn't pure black; nested widgets keep solid c.bg via the
   generic QWidget rule. */
QWidget#AppRoot {{
    background: qradialgradient(cx:0.2, cy:0.15, radius:1.4,
                                fx:0.2, fy:0.15,
                                stop:0 {c.app_bg_hi},
                                stop:1 {c.app_bg_lo});
}}
QToolTip {{
    color: #f5f5f7;
    background-color: rgba(28, 28, 30, 245);
    border: 1px solid #8e8e93;
    border-radius: 6px;
    padding: 6px 8px;
    font-size: 12px;
}}
"""

class ToggleSwitch(QWidget):
    """iOS-style toggle switch with animation"""
    toggled = pyqtSignal(bool)

    def __init__(self, checked=False, on_color=None, parent=None):
        super().__init__(parent)
        self._checked = checked
        self._on_color = on_color or '#34c759'
        self._off_color = '#e5e5ea'
        self._handle_color = '#ffffff'
        self._anim_pos = 1.0 if checked else 0.0
        self.setFixedSize(51, 31)
        self.setCursor(Qt.PointingHandCursor)

        self._anim = QPropertyAnimation(self, b"handle_pos")
        self._anim.setDuration(200)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)

    def get_handle_pos(self):
        return self._anim_pos

    def set_handle_pos(self, val):
        self._anim_pos = val
        self.update()

    handle_pos = pyqtProperty(float, get_handle_pos, set_handle_pos)

    def isChecked(self):
        return self._checked

    def setChecked(self, val):
        if self._checked == val:
            return
        self._checked = val
        self._animate()
        self.toggled.emit(val)

    def _animate(self):
        self._anim.stop()
        self._anim.setStartValue(self._anim_pos)
        self._anim.setEndValue(1.0 if self._checked else 0.0)
        self._anim.start()

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self._checked = not self._checked
            self._animate()
            self.toggled.emit(self._checked)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        r = h / 2

        # Track
        t = self._anim_pos
        off_c = QColor(self._off_color)
        on_c = QColor(self._on_color)
        track_color = QColor(
            int(off_c.red()   + (on_c.red()   - off_c.red())   * t),
            int(off_c.green() + (on_c.green() - off_c.green()) * t),
            int(off_c.blue()  + (on_c.blue()  - off_c.blue())  * t),
        )
        p.setPen(Qt.NoPen)
        p.setBrush(track_color)
        p.drawRoundedRect(0, 0, w, h, r, r)

        # Handle
        margin = 2
        handle_d = h - 2 * margin
        handle_x = margin + t * (w - handle_d - 2 * margin)
        p.setBrush(QColor(self._handle_color))
        # Subtle shadow
        p.setPen(Qt.NoPen)
        shadow = QColor(0, 0, 0, 30)
        p.setBrush(shadow)
        p.drawEllipse(QRectF(handle_x, margin + 1, handle_d, handle_d))
        p.setBrush(QColor(self._handle_color))
        p.drawEllipse(QRectF(handle_x, margin, handle_d, handle_d))
        p.end()

class SegmentedControl(QWidget):
    """iOS-style segmented control"""
    currentIndexChanged = pyqtSignal(int)

    def __init__(self, items, parent=None):
        super().__init__(parent)
        self._items = items
        self._index = 0
        self._buttons = []
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)
        self.setFixedHeight(32)

        for i, text in enumerate(items):
            btn = QPushButton(text)
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setFixedHeight(28)
            btn.clicked.connect(lambda checked, idx=i: self._on_click(idx))
            self._buttons.append(btn)
            layout.addWidget(btn)

        self._buttons[0].setChecked(True)
        self._update_style()

    def _on_click(self, idx):
        if idx == self._index:
            self._buttons[idx].setChecked(True)
            return
        self._index = idx
        for i, b in enumerate(self._buttons):
            b.setChecked(i == idx)
        self._update_style()
        self.currentIndexChanged.emit(idx)

    def currentIndex(self):
        return self._index

    def setCurrentIndex(self, idx):
        if 0 <= idx < len(self._buttons):
            self._on_click(idx)

    def _update_style(self):
        c = C
        for i, b in enumerate(self._buttons):
            is_sel = (i == self._index)
            # Determine border radius
            is_first = (i == 0)
            is_last  = (i == len(self._buttons) - 1)
            if is_first and is_last:
                radius = "8px"
            elif is_first:
                radius = "8px 0px 0px 8px"
            elif is_last:
                radius = "0px 8px 8px 0px"
            else:
                radius = "0px"

            if is_sel:
                b.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {c.blue};
                        color: white;
                        border: none;
                        border-radius: {radius};
                        font-size: 13px;
                        font-weight: 600;
                        padding: 4px 12px;
                    }}
                """)
            else:
                b.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {c.fill};
                        color: {c.text};
                        border: none;
                        border-radius: {radius};
                        font-size: 13px;
                        font-weight: 400;
                        padding: 4px 12px;
                    }}
                    QPushButton:hover {{
                        background-color: {c.separator};
                    }}
                """)

    def update_palette(self):
        self._update_style()

class PillBadge(QLabel):
    """iOS-style pill status badge"""
    def __init__(self, text="", color="#34c759", parent=None):
        super().__init__(text, parent)
        self._color = color
        self.setAlignment(Qt.AlignCenter)
        self.setFixedHeight(22)
        self._refresh_style()

    def set_color(self, color):
        self._color = color
        self._refresh_style()

    def _refresh_style(self):

        qc = QColor(self._color)
        lum = 0.299 * qc.red() + 0.587 * qc.green() + 0.114 * qc.blue()
        text_c = '#ffffff' if lum < 160 else '#000000'
        self.setStyleSheet(f"""
            background-color: {self._color};
            color: {text_c};
            border-radius: 11px;
            padding: 2px 10px;
            font-size: 11px;
            font-weight: 600;
        """)

class FitStackedWidget(QStackedWidget):
    """QStackedWidget variant whose sizeHint reflects only the *current* page,
    not the largest of all pages. Used for the algorithm parameter stack so
    panels with fewer params (EG/Samsung) don't get stretched out vertically
    to match the tallest panel (RL/SOGI). The card containing the stack will
    re-shrink on `currentChanged`."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.currentChanged.connect(self._on_current_changed)

        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)

    def _on_current_changed(self, _idx):

        w = self.currentWidget()
        if w is not None:
            w.adjustSize()
        self.updateGeometry()
        p = self.parentWidget()
        while p is not None:
            p.updateGeometry()
            p = p.parentWidget()

    def sizeHint(self):
        w = self.currentWidget()
        if w is not None:
            return w.sizeHint()
        return super().sizeHint()

    def minimumSizeHint(self):
        w = self.currentWidget()
        if w is not None:
            return w.minimumSizeHint()
        return super().minimumSizeHint()

class CardFrame(QFrame):
    """Apple-style card with rounded corners"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.NoFrame)
        self._apply_style()

    def _apply_style(self):
        self.setStyleSheet(f"""
            CardFrame {{
                background-color: {C.card};
                border-radius: 12px;
                border: none;
            }}
        """)
        # Drop shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setXOffset(0)
        shadow.setYOffset(2)
        shadow.setColor(QColor(0, 0, 0, 25))
        self.setGraphicsEffect(shadow)

    def update_palette(self):
        self._apply_style()

class ConnectionDot(QWidget):
    """Colored dot indicator for connection status"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(12, 12)
        self._color = '#8e8e93'  # gray = idle

    def set_state(self, state):
        """state: 'idle', 'connected', 'warning', 'error'"""
        colors = {
            'idle':      '#8e8e93',
            'connected': C.green,
            'warning':   C.orange,
            'error':     C.red,
        }
        self._color = colors.get(state, '#8e8e93')
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        # Glow
        glow = QColor(self._color)
        glow.setAlpha(50)
        p.setBrush(glow)
        p.drawEllipse(0, 0, 12, 12)
        # Dot
        p.setBrush(QColor(self._color))
        p.drawEllipse(2, 2, 8, 8)
        p.end()

# ============== LabeledSliderRow ==============
class LabeledSliderRow(QWidget):
    """Standard tunable-parameter widget: [Label | Slider | NumericInput | Units].

    The slider is the wheel-tunable surface (drag, click, mouse wheel). The
    numeric input is for direct entry / readout. They sync bidirectionally.
    Per CLAUDE.md §"GUI input widget conventions", the spinbox does NOT
    accept mouse wheel — only the slider does.

    Exposes a QDoubleSpinBox-compatible API: `value()`, `setValue(v)`,
    `valueChanged(float)`, `setEnabled(bool)`, `setToolTip(str)`. Drop-in
    replacement for a bare spinbox in most layouts.
    """
    valueChanged = QtCore.pyqtSignal(float)

    def __init__(self, label, mn, mx, step, default, decimals=2,
                 units="", label_width=140, value_width=72, parent=None):
        super().__init__(parent)
        self._mn = float(mn)
        self._mx = float(mx)
        self._step = float(step) if step > 0 else 0.01
        self._decimals = int(decimals)
        self._n_steps = max(1, int(round((self._mx - self._mn) / self._step)))
        self._syncing = False

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)

        self.lbl = QLabel(label)
        if label_width > 0:
            self.lbl.setMinimumWidth(label_width)
        lay.addWidget(self.lbl, 0)

        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, self._n_steps)
        self.slider.setValue(self._value_to_slider(default))

        self.slider.valueChanged.connect(self._on_slider_changed)
        lay.addWidget(self.slider, 1)

        if decimals > 0:
            self.spin = QDoubleSpinBox()
            self.spin.setDecimals(decimals)
        else:
            self.spin = QSpinBox()
        self.spin.setRange(int(mn), int(mx))
        self.spin.setSingleStep(int(step))
        self.spin.setValue(int(default) if decimals == 0 else default)
        self.spin.setFixedWidth(value_width)
        self.spin.setFocusPolicy(Qt.StrongFocus)
        self.spin.installEventFilter(self)  # block wheel
        self.spin.valueChanged.connect(self._on_spin_changed)

        self.spin._event_logged = True
        self.slider._event_logged = True
        lay.addWidget(self.spin, 0)

        if units:
            unit_lbl = QLabel(units)
            unit_lbl.setMinimumWidth(28)
            unit_lbl.setStyleSheet("color:#8e8e93;")
            lay.addWidget(unit_lbl, 0)

    def _value_to_slider(self, v):
        return int(round((float(v) - self._mn) / self._step))

    def _slider_to_value(self, sv):
        return self._mn + sv * self._step

    def _on_slider_changed(self, sv):
        if self._syncing:
            return
        v = self._slider_to_value(sv)
        self._syncing = True
        self.spin.setValue(int(v) if isinstance(self.spin, QSpinBox) else v)
        self._syncing = False
        self.valueChanged.emit(float(v))

    def _on_spin_changed(self, v):
        if self._syncing:
            return
        self._syncing = True
        self.slider.setValue(self._value_to_slider(v))
        self._syncing = False
        self.valueChanged.emit(float(v))

    def value(self):
        return self.spin.value()

    def setValue(self, v):
        self._syncing = True
        try:
            self.spin.setValue(v)
        except Exception:
            pass
        try:
            self.slider.setValue(self._value_to_slider(v))
        except Exception:
            pass
        self._syncing = False

    def setEnabled(self, enabled):
        super().setEnabled(enabled)
        self.lbl.setEnabled(enabled)
        self.slider.setEnabled(enabled)
        self.spin.setEnabled(enabled)

    def setToolTip(self, tip):
        super().setToolTip("")
        self.lbl.setToolTip("")
        self.slider.setToolTip("")
        self.spin.setToolTip("")

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Wheel and obj is self.spin:
            event.ignore()
            return True
        return super().eventFilter(obj, event)

# ============== Helper ==============
def find_available_ports():

    return [p["device"] for p in list_available_port_infos()]

def list_available_port_infos():
    infos = []
    for p in list_ports.comports():
        infos.append({
            "device": str(getattr(p, "device", "") or ""),
            "description": str(getattr(p, "description", "") or ""),
            "manufacturer": str(getattr(p, "manufacturer", "") or ""),
            "hwid": str(getattr(p, "hwid", "") or ""),
            "vid": (int(p.vid) if getattr(p, "vid", None) is not None else None),
            "pid": (int(p.pid) if getattr(p, "pid", None) is not None else None),
        })
    infos.sort(key=lambda it: it["device"])
    return infos

_section_labels = []

def _make_section_label(text):
    """Apple-style section header"""
    lbl = QLabel(text)
    lbl.setStyleSheet(f"""
        color: {C.text2};
        font-size: 12px;
        font-weight: 500;
        text-transform: uppercase;
        padding: 4px 0px;
        background: transparent;
    """)
    _section_labels.append(lbl)
    return lbl

APP_TITLE_BASE = "Hip-Exo Controller"
_CHANGELOG_RELEASE_RE = re.compile(r"^\s*##\s*\[(v\d+(?:\.\d+)*)\]\s*(?:[-—–]|$)")

def _latest_release_version_from_changelog():
    """
    Read latest released version from Docs/CHANGELOG.md.
    Source tree and packaged-app locations are both supported.
    """
    candidates = []
    gui_dir = os.path.abspath(os.path.dirname(__file__))
    candidates.append(os.path.abspath(os.path.join(gui_dir, "..", "Docs", "CHANGELOG.md")))
    candidates.append(os.path.abspath(os.path.join(os.getcwd(), "Docs", "CHANGELOG.md")))

    meipass_dir = getattr(sys, "_MEIPASS", None)
    if meipass_dir:
        candidates.append(os.path.join(meipass_dir, "Docs", "CHANGELOG.md"))

    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    candidates.append(os.path.abspath(os.path.join(exe_dir, "..", "Resources", "Docs", "CHANGELOG.md")))

    seen = set()
    for path in candidates:
        if not path or path in seen:
            continue
        seen.add(path)
        if not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8", errors="ignore") as fh:
                for line in fh:
                    m = _CHANGELOG_RELEASE_RE.match(line)
                    if m:
                        return m.group(1)
        except Exception:
            continue
    return "v0.0.0"

class CyberpunkSplash(QWidget):
    """Animated launch splash drawn entirely with QPainter — no image assets.
    5 procedural Blade-Runner-style scenes (chosen at random per launch):
       0  NEON RAIN     — deep blue night, cyan windows, magenta haze, falling rain
       1  AMBER SUNSET  — rust horizon, distant spires, dust motes, sun disc
       2  CITY METROPOLIS — dense window grid, slow flying cruiser, god rays
       3  ORANGE STORM  — black sky, vertical light beams, red sirens, heavy snow
       4  PIXEL ARCADE  — 8-bit dithered sky, blocky towers, bright stars, CRT scanlines
    Common HUD overlay (corner brackets, sweeping scan, title, status, progress)
    is the same across all variants so the splash always feels like the same product.
    """

    DURATION_MS  = 5000
    SIZE         = (820, 520)    # w, h
    COLOR_ORANGE = QColor(255, 110, 32)
    COLOR_CYAN   = QColor(0, 217, 255)
    COLOR_MAGENTA= QColor(255, 45, 110)
    COLOR_DIM    = QColor(180, 200, 220, 110)
    NUM_VARIANTS = 5

    STATUS_PHASES = [
        "BOOT … POWER RAIL OK",
        "BLE LINK … HANDSHAKE",
        "IMU CLUSTER … 6/6 ACTIVE",
        "TEENSY BRIDGE … 100 Hz",
        "MOTOR DRIVERS … ARMED",
        "RPI NEURAL CORE … STANDBY",
        "GAIT ESTIMATOR … LOCK",
        "POWER LIMITS … VERIFIED",
        "READY",
    ]

    def __init__(self, version_str, parent=None, variant=None):
        super().__init__(parent,
                         Qt.FramelessWindowHint | Qt.SplashScreen | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self._version = version_str

        self._variant = (variant if variant is not None
                         else random.randint(0, self.NUM_VARIANTS - 1))
        self._rng = random.Random(0xC0FFEE ^ (self._variant * 99991))
        w, h = self.SIZE
        self.resize(w, h)
        try:
            scr = QApplication.primaryScreen().availableGeometry()
            self.move(scr.center().x() - w // 2, scr.center().y() - h // 2)
        except Exception:
            pass

        self._build_scene(w, h)
        self._t0 = time.monotonic()
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(33)  # ~30 fps

    def _build_scene(self, w, h):
        rng = self._rng

        self._buildings = []

        self._particles = []

        if self._variant in (0, 2, 3, 4):

            n_buildings = {0: 14, 2: 22, 3: 12, 4: 10}[self._variant]
            for _ in range(n_buildings):
                bw = rng.randint(28, 80)
                bh = rng.randint(int(h * 0.30), int(h * 0.65))
                bx = rng.randint(-20, w + 20 - bw)
                by = h - bh

                windows = []
                cell = 5 if self._variant == 4 else 4
                for wy in range(by + 12, h - 8, cell + 2):
                    for wx in range(bx + 4, bx + bw - 4, cell + 2):
                        lit = rng.random() < (0.55 if self._variant == 2 else 0.40)
                        flicker = rng.random()  # for animation
                        windows.append((wx, wy, lit, flicker))

                depth = rng.random()
                self._buildings.append((bx, by, bw, bh, windows, depth))

            self._buildings.sort(key=lambda b: -b[5])

        if self._variant == 0:  # neon rain
            for _ in range(60):
                self._particles.append([
                    rng.uniform(0, w), rng.uniform(0, h),
                    rng.uniform(-15, -5), rng.uniform(280, 460),  # vx, vy (px/s)
                    rng.uniform(8, 16), rng.uniform(0.3, 0.8),
                ])
        elif self._variant == 1:  # amber dust motes
            for _ in range(50):
                self._particles.append([
                    rng.uniform(0, w), rng.uniform(h * 0.4, h),
                    rng.uniform(-15, 15), rng.uniform(-25, -8),
                    rng.uniform(2, 4), rng.uniform(0.3, 0.7),
                ])
        elif self._variant == 3:  # heavy storm snow
            for _ in range(120):
                self._particles.append([
                    rng.uniform(0, w), rng.uniform(0, h),
                    rng.uniform(-40, -10), rng.uniform(180, 340),
                    rng.uniform(2, 3), rng.uniform(0.4, 0.85),
                ])
        elif self._variant == 4:  # arcade stars
            for _ in range(70):
                self._particles.append([
                    rng.uniform(0, w), rng.uniform(0, h * 0.55),
                    0, 0,                                        # static stars
                    rng.uniform(2, 3), rng.uniform(0.5, 1.0),
                ])

    def elapsed(self):
        return (time.monotonic() - self._t0) * 1000.0

    def _on_tick(self):
        if self.elapsed() >= self.DURATION_MS:
            self._timer.stop()
            self.close()
            return
        self.update()

    # -- paint ---------------------------------------------------------------
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, False)  # pixel-art crispness
        w, h = self.width(), self.height()
        t_ms = self.elapsed()

        # Rounded clip
        body = QPainterPath()
        body.addRoundedRect(0, 0, w, h, 14, 14)
        p.setClipPath(body)

        # Variant-specific background scene.
        bg_fn = (
            self._paint_bg_neon_rain,
            self._paint_bg_amber_sunset,
            self._paint_bg_metropolis,
            self._paint_bg_orange_storm,
            self._paint_bg_pixel_arcade,
        )[self._variant]
        bg_fn(p, w, h, t_ms)

        self._paint_overlay(p, w, h, t_ms)
        p.end()

    def _maybe_lightning_flash(self, p, w, h, t_ms, color, period_ms=2200):

        cycle = (t_ms % period_ms)
        if cycle > 80:
            return
        intensity = (1.0 - cycle / 80.0) * 0.55
        c = QColor(color)
        c.setAlpha(int(255 * intensity))
        p.fillRect(0, 0, w, h, c)

    def _paint_bg_neon_rain(self, p, w, h, t_ms):

        g = QtGui.QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, QColor(6, 12, 32))
        g.setColorAt(0.55, QColor(12, 6, 28))
        g.setColorAt(1.0, QColor(0, 0, 8))
        p.fillRect(0, 0, w, h, g)
        # Magenta horizon haze
        haze = QtGui.QLinearGradient(0, h * 0.35, 0, h * 0.75)
        haze.setColorAt(0.0, QColor(255, 45, 110, 0))
        haze.setColorAt(0.5, QColor(255, 45, 110, 50))
        haze.setColorAt(1.0, QColor(255, 45, 110, 0))
        p.fillRect(0, int(h * 0.35), w, int(h * 0.4), haze)

        for bx, by, bw, bh, windows, depth in self._buildings:
            tone = int(8 + depth * 30)
            p.fillRect(bx, by, bw, bh, QColor(tone, tone + 4, tone + 12))
            for wx, wy, lit, flicker in windows:
                if not lit:
                    continue
                pulse = 0.6 + 0.4 * math.sin(t_ms * 0.003 + flicker * 6.28)
                color = QColor(int(0 * pulse), int(217 * pulse), int(255 * pulse))
                if flicker < 0.25:  # some are magenta
                    color = QColor(int(255 * pulse), int(45 * pulse), int(110 * pulse))
                p.fillRect(wx, wy, 4, 4, color)
        # Rain particles
        dt = 0.033
        for q in self._particles:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            if q[1] > h:
                q[1] = -10
                q[0] = self._rng.uniform(0, w)
            color = QColor(120, 200, 255, int(255 * q[5]))
            p.setPen(QPen(color, 1))
            p.drawLine(int(q[0]), int(q[1]), int(q[0] - q[2] * 0.04), int(q[1] - q[3] * 0.03))
        # Distant top haze
        top_haze = QtGui.QLinearGradient(0, 0, 0, h * 0.2)
        top_haze.setColorAt(0.0, QColor(0, 217, 255, 35))
        top_haze.setColorAt(1.0, QColor(0, 217, 255, 0))
        p.fillRect(0, 0, w, int(h * 0.2), top_haze)

        cruiser_t = ((t_ms + 1300) % 9000) / 9000.0
        cx = int(w + 30 - (w + 60) * cruiser_t)
        cy = int(h * 0.28 + 6 * math.sin(t_ms * 0.0014))
        p.fillRect(cx - 8, cy - 1, 16, 3, QColor(40, 60, 90))
        p.fillRect(cx - 9, cy + 2, 18, 1, QColor(255, 200, 100, 220))
        # Distant lightning flash
        self._maybe_lightning_flash(p, w, h, t_ms, QColor(160, 200, 255), period_ms=3300)

    def _paint_bg_amber_sunset(self, p, w, h, t_ms):

        g = QtGui.QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, QColor(60, 18, 8))
        g.setColorAt(0.45, QColor(220, 110, 40))
        g.setColorAt(0.65, QColor(140, 60, 20))
        g.setColorAt(1.0, QColor(20, 8, 4))
        p.fillRect(0, 0, w, h, g)
        # Sun disc
        sun_x, sun_y, sun_r = int(w * 0.62), int(h * 0.42), 60
        sun_g = QtGui.QRadialGradient(sun_x, sun_y, sun_r * 2)
        sun_g.setColorAt(0.0, QColor(255, 200, 120, 220))
        sun_g.setColorAt(0.4, QColor(255, 130, 60, 120))
        sun_g.setColorAt(1.0, QColor(255, 80, 20, 0))
        p.setBrush(sun_g)
        p.setPen(Qt.NoPen)
        p.drawEllipse(sun_x - sun_r * 2, sun_y - sun_r * 2, sun_r * 4, sun_r * 4)

        rng = random.Random(0xBA5E)
        for layer, alpha in ((0.85, 80), (1.0, 220)):
            y_baseline = int(h * 0.55 + (1 - layer) * 30)
            x = -10
            while x < w + 10:
                bw = rng.randint(8, 22)
                bh = int(rng.randint(30, 110) * layer)
                color = QColor(0, 0, 0, alpha)
                p.fillRect(x, y_baseline - bh, bw, bh, color)
                x += bw + rng.randint(2, 8)
        # Dust motes drifting
        dt = 0.033
        for q in self._particles:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            if q[1] < 0:
                q[1] = h + 5
                q[0] = self._rng.uniform(0, w)
            color = QColor(255, 200, 130, int(255 * q[5]))
            p.fillRect(int(q[0]), int(q[1]), int(q[4]), int(q[4]), color)

        walker_t = (t_ms % 11000) / 11000.0
        wx = int(w * 0.15 + (w * 0.5) * walker_t)
        wy = int(h * 0.66)

        p.fillRect(wx, wy - 9, 3, 3, QColor(0, 0, 0))         # head
        p.fillRect(wx - 1, wy - 6, 5, 5, QColor(0, 0, 0))     # body+coat

        leg_phase = int(walker_t * 18) % 2
        p.fillRect(wx, wy - 1, 1, 4, QColor(0, 0, 0))
        p.fillRect(wx + 2 - leg_phase, wy - 1, 1, 4, QColor(0, 0, 0))

        car_t = (t_ms % 14000) / 14000.0
        cx = int(w * 0.45 + (w * 0.4) * car_t)
        cy = int(h * 0.62 + 2 * math.sin(t_ms * 0.001))
        p.fillRect(cx, cy, 5, 2, QColor(20, 12, 8))
        p.fillRect(cx - 1, cy + 2, 7, 1, QColor(255, 100, 30, 200))  # tail glow

    def _paint_bg_metropolis(self, p, w, h, t_ms):
        g = QtGui.QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, QColor(2, 14, 28))
        g.setColorAt(1.0, QColor(0, 4, 12))
        p.fillRect(0, 0, w, h, g)
        # God rays
        for ray_i, rx in enumerate((w * 0.18, w * 0.55, w * 0.82)):
            ray = QtGui.QLinearGradient(rx, 0, rx, h)
            phase = math.sin(t_ms * 0.0008 + ray_i) * 0.5 + 0.5
            ray.setColorAt(0.0, QColor(180, 220, 255, int(40 * phase)))
            ray.setColorAt(1.0, QColor(180, 220, 255, 0))
            p.fillRect(int(rx - 50), 0, 100, h, ray)

        for bx, by, bw, bh, windows, depth in self._buildings:
            tone = int(4 + depth * 22)
            p.fillRect(bx, by, bw, bh, QColor(tone, tone + 4, tone + 14))
            for wx, wy, lit, flicker in windows:
                if not lit:
                    continue
                pulse = 0.7 + 0.3 * math.sin(t_ms * 0.002 + flicker * 6.28)
                p.fillRect(wx, wy, 4, 4,
                           QColor(int(255 * pulse), int(220 * pulse), int(160 * pulse)))

        cruiser_t = (t_ms % 6000) / 6000.0
        cx = int(-40 + (w + 80) * cruiser_t)
        cy = int(h * 0.22 + 8 * math.sin(t_ms * 0.002))
        p.fillRect(cx - 9, cy - 2, 18, 5, QColor(40, 60, 80))
        p.fillRect(cx - 11, cy, 22, 2, QColor(255, 200, 100))
        # Headlight glow
        hg = QtGui.QRadialGradient(cx + 10, cy, 16)
        hg.setColorAt(0.0, QColor(255, 220, 140, 200))
        hg.setColorAt(1.0, QColor(255, 220, 140, 0))
        p.setBrush(hg); p.setPen(Qt.NoPen)
        p.drawEllipse(cx - 4, cy - 14, 28, 28)

        cr2_t = ((t_ms + 2400) % 9000) / 9000.0
        c2x = int(w + 30 - (w + 60) * cr2_t)
        c2y = int(h * 0.32 + 4 * math.cos(t_ms * 0.0024))
        p.fillRect(c2x - 6, c2y - 1, 12, 3, QColor(50, 70, 100))
        p.fillRect(c2x - 8, c2y, 16, 1, QColor(180, 220, 255, 200))

        tx = int(w * 0.78); ty_top = int(h * 0.10)
        p.fillRect(tx, ty_top, 1, int(h * 0.25), QColor(60, 70, 90))

        if (int(t_ms / 500) % 2) == 0:
            blink = QtGui.QRadialGradient(tx, ty_top, 8)
            blink.setColorAt(0.0, QColor(255, 50, 50, 240))
            blink.setColorAt(1.0, QColor(255, 50, 50, 0))
            p.setBrush(blink); p.setPen(Qt.NoPen)
            p.drawEllipse(tx - 6, ty_top - 6, 12, 12)

        self._maybe_lightning_flash(p, w, h, t_ms, QColor(180, 200, 255), period_ms=4500)

    def _paint_bg_orange_storm(self, p, w, h, t_ms):
        p.fillRect(0, 0, w, h, QColor(2, 4, 8))

        for col_i, bx in enumerate((w * 0.15, w * 0.40, w * 0.65, w * 0.86)):
            phase = (math.sin(t_ms * 0.001 + col_i * 1.7) + 1) * 0.5
            beam = QtGui.QLinearGradient(bx, 0, bx, h * 0.85)
            beam.setColorAt(0.0, QColor(255, 180, 60, int(140 * phase)))
            beam.setColorAt(0.6, QColor(255, 110, 30, int(80 * phase)))
            beam.setColorAt(1.0, QColor(255, 110, 30, 0))
            p.fillRect(int(bx - 50), 0, 100, int(h * 0.85), beam)

        for bx, by, bw, bh, _windows, _depth in self._buildings:
            p.fillRect(bx, by, bw, bh, QColor(0, 0, 0))
        # Pulsing red sirens
        siren_pulse = (math.sin(t_ms * 0.012) + 1) * 0.5
        for sx, sy in ((w * 0.3, h * 0.7), (w * 0.55, h * 0.65), (w * 0.78, h * 0.72)):
            sg = QtGui.QRadialGradient(int(sx), int(sy), 16)
            sg.setColorAt(0.0, QColor(255, 30, 30, int(220 * siren_pulse)))
            sg.setColorAt(1.0, QColor(255, 30, 30, 0))
            p.setBrush(sg); p.setPen(Qt.NoPen)
            p.drawEllipse(int(sx) - 8, int(sy) - 8, 16, 16)

        dt = 0.033
        for q in self._particles:
            q[0] += q[2] * dt
            q[1] += q[3] * dt
            if q[1] > h:
                q[1] = -10
                q[0] = self._rng.uniform(0, w)
            color = QColor(255, 220, 200, int(255 * q[5]))
            p.fillRect(int(q[0]), int(q[1]), int(q[4]), int(q[4]), color)

        sweep_t = (t_ms % 4500) / 4500.0

        ang = (sweep_t * 60.0 - 30.0) * math.pi / 180.0
        ox, oy = w * 0.85, h * 0.05
        cone_len = h * 0.95
        cone_half = 60

        x_end = ox + cone_len * math.sin(ang)
        y_end = oy + cone_len * math.cos(ang)
        nx, ny = -math.cos(ang), math.sin(ang)
        path = QPainterPath()
        path.moveTo(ox, oy)
        path.lineTo(x_end + nx * cone_half, y_end + ny * cone_half)
        path.lineTo(x_end - nx * cone_half, y_end - ny * cone_half)
        path.closeSubpath()
        cone_color = QColor(255, 230, 150, 35)
        p.setBrush(cone_color); p.setPen(Qt.NoPen)
        p.drawPath(path)

        chop_pulse = (math.sin(t_ms * 0.025) + 1) * 0.5
        chop = QtGui.QRadialGradient(ox, oy, 8)
        chop.setColorAt(0.0, QColor(255, 220, 100, int(220 * chop_pulse)))
        chop.setColorAt(1.0, QColor(255, 220, 100, 0))
        p.setBrush(chop); p.setPen(Qt.NoPen)
        p.drawEllipse(int(ox - 6), int(oy - 6), 12, 12)

        self._maybe_lightning_flash(p, w, h, t_ms, QColor(255, 200, 150), period_ms=2400)

    def _paint_bg_pixel_arcade(self, p, w, h, t_ms):

        for y in range(0, h, 4):
            t = y / h
            r = int(20 * (1 - t) + 70 * t)
            g = int(8 * (1 - t) + 20 * t)
            b = int(40 * (1 - t) + 90 * t)
            p.fillRect(0, y, w, 4, QColor(r, g, b))
        # Stars (pixel-perfect dots)
        for q in self._particles:
            twinkle = 0.6 + 0.4 * math.sin(t_ms * 0.004 + q[0] * 0.13)
            p.fillRect(int(q[0]), int(q[1]), int(q[4]), int(q[4]),
                       QColor(255, 255, 255, int(220 * q[5] * twinkle)))

        for bx, by, bw, bh, windows, depth in self._buildings:
            tone = int(10 + depth * 35)
            p.fillRect(bx, by, bw, bh, QColor(tone + 30, tone, tone + 50))
            for wx, wy, lit, flicker in windows:
                if not lit:
                    continue
                pal = (QColor(0, 217, 255), QColor(255, 100, 200), QColor(255, 220, 80))
                color = pal[int(flicker * 100) % 3]
                pulse = 0.7 + 0.3 * math.sin(t_ms * 0.005 + flicker * 6.28)
                color = QColor(int(color.red() * pulse),
                               int(color.green() * pulse),
                               int(color.blue() * pulse))
                p.fillRect(wx, wy, 5, 5, color)

        star_t = (t_ms % 3000) / 3000.0
        if star_t < 0.35:
            sx = int(w * 0.05 + (w * 0.9) * (star_t / 0.35))
            sy = int(h * 0.10 + (h * 0.20) * (star_t / 0.35))
            for k in range(0, 14):
                a = max(0, 220 - k * 18)
                p.fillRect(sx - k, sy - k // 2, 2, 2, QColor(255, 240, 240, a))

        ufo_t = (t_ms % 8000) / 8000.0
        ux = int(-30 + (w + 60) * ufo_t)
        uy = int(h * 0.42 + 6 * math.sin(t_ms * 0.003))

        p.fillRect(ux - 7, uy + 1, 14, 3, QColor(150, 120, 200))
        p.fillRect(ux - 5, uy - 2, 10, 3, QColor(80, 220, 255))
        for off in (-4, 0, 4):
            blink_on = (int((t_ms + off * 80) / 250) % 2) == 0
            if blink_on:
                p.fillRect(ux + off - 1, uy + 4, 2, 2, QColor(255, 60, 60))
        # CRT scanlines
        p.setOpacity(0.18)
        for y in range(0, h, 3):
            p.fillRect(0, y, w, 1, QColor(0, 0, 0))
        p.setOpacity(1.0)

    def _paint_overlay(self, p, w, h, t_ms):

        p.setRenderHint(QPainter.Antialiasing, True)

        top_y0, top_y1 = 80, 230
        top_scrim = QtGui.QLinearGradient(0, top_y0, 0, top_y1)
        top_scrim.setColorAt(0.0, QColor(0, 0, 0, 0))
        top_scrim.setColorAt(0.4, QColor(0, 0, 0, 175))
        top_scrim.setColorAt(0.7, QColor(0, 0, 0, 175))
        top_scrim.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(0, top_y0, w, top_y1 - top_y0, top_scrim)

        bot_y0, bot_y1 = h - 150, h - 24
        bot_scrim = QtGui.QLinearGradient(0, bot_y0, 0, bot_y1)
        bot_scrim.setColorAt(0.0, QColor(0, 0, 0, 0))
        bot_scrim.setColorAt(0.3, QColor(0, 0, 0, 180))
        bot_scrim.setColorAt(0.7, QColor(0, 0, 0, 180))
        bot_scrim.setColorAt(1.0, QColor(0, 0, 0, 0))
        p.fillRect(0, bot_y0, w, bot_y1 - bot_y0, bot_scrim)

        accent = (
            self.COLOR_CYAN,         # 0 neon rain
            self.COLOR_ORANGE,       # 1 amber sunset
            QColor(255, 220, 160),
            self.COLOR_ORANGE,       # 3 orange storm
            QColor(255, 100, 200),
        )[self._variant]

        # Sweeping orange scanline
        sweep_phase = (t_ms % 2200) / 2200.0
        scan_y = int(sweep_phase * h)
        p.setOpacity(0.45)
        p.setPen(QPen(self.COLOR_ORANGE, 1))
        p.drawLine(0, scan_y, w, scan_y)
        p.setOpacity(0.16)
        p.drawLine(0, scan_y + 2, w, scan_y + 2)
        p.setOpacity(1.0)

        # HUD corner brackets
        p.setPen(QPen(self.COLOR_CYAN, 2))
        b, m = 24, 18
        for cx, cy, dx, dy in (
            (m, m, +1, +1), (w - m, m, -1, +1),
            (m, h - m, +1, -1), (w - m, h - m, -1, -1)
        ):
            p.drawLine(cx, cy, cx + dx * b, cy)
            p.drawLine(cx, cy, cx, cy + dy * b)

        title_alpha = max(0.0, min(1.0, t_ms / 500.0))
        title_font = QFont("Helvetica Neue", 40)
        title_font.setWeight(QFont.Black)
        title_font.setLetterSpacing(QFont.AbsoluteSpacing, 5)
        p.setFont(title_font)
        title_text = "HIP-EXO CONTROLLER"
        title_y_off = 130

        outline = QColor(0, 0, 0)
        outline.setAlpha(int(220 * title_alpha))
        p.setPen(outline)
        for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2),
                       (-2, -2), (2, 2), (-2, 2), (2, -2)):
            p.drawText(QRect(ox, oy + title_y_off, w, 60),
                       Qt.AlignHCenter, title_text)
        for r, a in ((10, 28), (6, 45), (3, 90)):
            glow = QColor(accent); glow.setAlpha(int(a * title_alpha))
            p.setPen(glow)
            for dx, dy in ((-r, 0), (r, 0), (0, -r), (0, r)):
                p.drawText(QRect(dx, dy + title_y_off, w, 60),
                           Qt.AlignHCenter, title_text)
        core = QColor(accent); core.setAlpha(int(255 * title_alpha))
        p.setPen(core)
        p.drawText(QRect(0, title_y_off, w, 60), Qt.AlignHCenter, title_text)

        sub_alpha = max(0.0, min(1.0, (t_ms - 350) / 450.0))
        sub_font = QFont("Menlo", 11)
        sub_font.setLetterSpacing(QFont.AbsoluteSpacing, 2)
        p.setFont(sub_font)
        sub_color = QColor(self.COLOR_CYAN); sub_color.setAlpha(int(220 * sub_alpha))
        p.setPen(sub_color)
        subtitle = f"NEURAL HIP-ASSIST SYSTEM   //   {self._version}   //   NEXUS-7 RUNTIME"
        p.drawText(QRect(0, title_y_off + 80, w, 22), Qt.AlignHCenter, subtitle)

        status_alpha = max(0.0, min(1.0, (t_ms - 800) / 500.0))
        n_phases = len(self.STATUS_PHASES)
        phase_idx = min(n_phases - 1, int((t_ms / self.DURATION_MS) * n_phases))
        status_text = "▌ " + self.STATUS_PHASES[phase_idx]
        st_font = QFont("Menlo", 13)
        st_font.setWeight(QFont.DemiBold)
        p.setFont(st_font)
        if phase_idx == n_phases - 1:
            st_color = QColor(120, 255, 150)
        else:
            st_color = QColor(self.COLOR_CYAN)
        st_color.setAlpha(int(255 * status_alpha))
        p.setPen(st_color)
        p.drawText(QRect(0, h - 130, w, 22), Qt.AlignHCenter, status_text)

        bar_w = int(w * 0.62)
        bar_h = 6
        bar_x = (w - bar_w) // 2
        bar_y = h - 92
        p.fillRect(bar_x, bar_y, bar_w, bar_h,
                   QColor(255, 255, 255, int(35 * status_alpha)))
        prog = max(0.0, min(1.0, (t_ms - 700) / (self.DURATION_MS - 700)))
        fill_w = int(bar_w * prog)
        gradf = QtGui.QLinearGradient(bar_x, bar_y, bar_x + fill_w, bar_y)
        c1 = QColor(self.COLOR_ORANGE); c1.setAlpha(int(255 * status_alpha))
        c2 = QColor(self.COLOR_MAGENTA); c2.setAlpha(int(255 * status_alpha))
        gradf.setColorAt(0.0, c1)
        gradf.setColorAt(1.0, c2)
        p.fillRect(bar_x, bar_y, fill_w, bar_h, gradf)

        hint_alpha = max(0.0, min(1.0, (t_ms - 1500) / 500.0))
        hint_color = QColor(self.COLOR_DIM)
        hint_color.setAlpha(int(self.COLOR_DIM.alpha() * hint_alpha))
        p.setPen(hint_color)
        hint_font = QFont("Menlo", 9)
        hint_font.setLetterSpacing(QFont.AbsoluteSpacing, 1)
        p.setFont(hint_font)
        scene_names = ("NEON RAIN", "AMBER SUNSET", "METROPOLIS",
                       "ORANGE STORM", "PIXEL ARCADE")
        p.drawText(QRect(0, h - 46, w, 14), Qt.AlignHCenter,
                   f"© ALL-IN-EXO · CLOSED-LOOP HIP ASSIST · INTERNAL BUILD · "
                   f"SCN-{self._variant + 1:02d} {scene_names[self._variant]}")

class _PullLatestCsvThread(QThread):
    # ok, message, local_path
    finished_with_result = pyqtSignal(bool, str, str)

    stage_changed = pyqtSignal(str)

    def __init__(self, profile, remote_dir, local_dir, parent=None):
        super().__init__(parent)
        self._profile = dict(profile)
        self._remote_dir = str(remote_dir).rstrip("/")
        self._local_dir = str(local_dir)

    def _build_ssh_argv(self):
        prof = self._profile
        argv = [
            "ssh",
            "-p", str(prof["port"]),
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", "LogLevel=ERROR",
            "-o", "ConnectTimeout=8",
        ]
        if prof.get("identity_file"):
            argv.extend(["-i", str(prof["identity_file"])])
        argv.append(f"{prof['user']}@{prof['host']}")
        return argv

    def _build_scp_argv(self, remote_path, local_path):
        prof = self._profile
        argv = [
            "scp",
            "-P", str(prof["port"]),
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", "LogLevel=ERROR",
            "-o", "ConnectTimeout=8",
            "-q",
        ]
        if prof.get("identity_file"):
            argv.extend(["-i", str(prof["identity_file"])])
        argv.append(f"{prof['user']}@{prof['host']}:{remote_path}")
        argv.append(local_path)
        return argv

    def _maybe_wrap_sshpass(self, argv):
        password = self._profile.get("password")
        if not password:
            return argv, None
        if shutil.which("sshpass") is None:
            return argv, "sshpass not found; install sshpass or use SSH key login"
        return ["sshpass", "-p", str(password)] + argv, None

    def run(self):
        try:
            os.makedirs(self._local_dir, exist_ok=True)
        except Exception as exc:
            self.finished_with_result.emit(False, f"mkdir local failed: {exc}", "")
            return

        remote_glob = f"{self._remote_dir}/output/*.csv"

        remote_body = (
            f"shopt -s nullglob; "
            f"files=({shlex.quote(self._remote_dir)}/output/*.csv); "
            f"if [ ${{#files[@]}} -eq 0 ]; then echo '__ERR__:no csv'; exit 10; fi; "
            f"stat -c '%Y\t%s\t%n' \"${{files[@]}}\" | sort -nr | head -1"
        )
        ssh_argv = self._build_ssh_argv()
        ssh_argv.append(f"bash -lc {shlex.quote(remote_body)}")
        ssh_argv, wrap_err = self._maybe_wrap_sshpass(ssh_argv)
        if wrap_err:
            self.finished_with_result.emit(False, wrap_err, "")
            return

        self.stage_changed.emit(
            f"[1/2] SSH → {self._profile['user']}@{self._profile['host']} "
            f"— finding latest CSV in <remote>/output/")
        try:
            proc = subprocess.run(
                ssh_argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, timeout=20.0, check=False)
        except subprocess.TimeoutExpired:
            self.finished_with_result.emit(False, "ssh find timeout (>20s)", "")
            return
        except Exception as exc:
            self.finished_with_result.emit(False, f"ssh launch error: {exc}", "")
            return

        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "").strip().splitlines()
            err_line = err[-1] if err else f"rc={proc.returncode}"
            if "__ERR__:no csv" in (proc.stdout or ""):
                err_line = f"no .csv in {self._remote_dir}/output/"
            self.finished_with_result.emit(False, err_line[:160], "")
            return

        line = (proc.stdout or "").strip().splitlines()
        if not line:
            self.finished_with_result.emit(False, "empty find result", "")
            return
        parts = line[-1].split("\t")
        if len(parts) < 3:
            self.finished_with_result.emit(False, f"unparseable: {line[-1][:80]}", "")
            return
        try:
            mtime = int(parts[0]); size = int(parts[1])
        except ValueError:
            self.finished_with_result.emit(False, f"bad metadata: {line[-1][:80]}", "")
            return
        remote_path = parts[2]
        basename = os.path.basename(remote_path)
        size_mb = size / (1024.0 * 1024.0)

        local_path = os.path.join(self._local_dir, basename)
        scp_argv = self._build_scp_argv(remote_path, local_path)
        scp_argv, wrap_err = self._maybe_wrap_sshpass(scp_argv)
        if wrap_err:
            self.finished_with_result.emit(False, wrap_err, "")
            return

        self.stage_changed.emit(
            f"[2/2] SCP → downloading {basename} ({size_mb:.1f} MB) to data_pi/ …")

        try:
            proc = subprocess.run(
                scp_argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, timeout=600.0, check=False)
        except subprocess.TimeoutExpired:
            self.finished_with_result.emit(False, "scp timeout (>600s)", "")
            return
        except Exception as exc:
            self.finished_with_result.emit(False, f"scp launch error: {exc}", "")
            return

        if proc.returncode != 0:
            err = (proc.stderr or proc.stdout or "").strip().splitlines()
            err_line = err[-1] if err else f"scp rc={proc.returncode}"
            self.finished_with_result.emit(False, err_line[:160], "")
            return

        msg = f"{basename} ({size_mb:.1f} MB)"
        self.finished_with_result.emit(True, msg, local_path)

class _PiLoginProbeThread(QThread):
    """Lightweight SSH probe.  Runs `ssh <profile> echo __OK__` with a
    short timeout and reports back (ok, latency_s, message)."""
    finished_with_result = pyqtSignal(bool, float, str)

    def __init__(self, profile, parent=None):
        super().__init__(parent)
        self._profile = dict(profile)

    def run(self):
        prof = self._profile
        argv = [
            "ssh",
            "-p", str(prof["port"]),
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", "LogLevel=ERROR",
            "-o", "ConnectTimeout=6",
            "-o", "BatchMode=" + ("no" if prof.get("password") else "yes"),
        ]
        if prof.get("identity_file"):
            argv.extend(["-i", str(prof["identity_file"])])
        argv.append(f"{prof['user']}@{prof['host']}")
        argv.append("echo __OK__")

        password = prof.get("password")
        if password:
            if shutil.which("sshpass") is None:
                self.finished_with_result.emit(
                    False, 0.0, "sshpass not found (install or use SSH key)")
                return
            argv = ["sshpass", "-p", str(password)] + argv

        t0 = time.time()
        try:
            proc = subprocess.run(
                argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                text=True, timeout=8.0, check=False)
        except subprocess.TimeoutExpired:
            self.finished_with_result.emit(
                False, time.time() - t0, "timeout (>8s) — host unreachable?")
            return
        except Exception as exc:
            self.finished_with_result.emit(
                False, time.time() - t0, f"ssh launch error: {exc}")
            return

        elapsed = time.time() - t0
        if proc.returncode == 0 and "__OK__" in (proc.stdout or ""):
            self.finished_with_result.emit(True, elapsed, "OK")
            return

        err_lines = (proc.stderr or proc.stdout or "").strip().splitlines()
        cause = err_lines[-1] if err_lines else f"rc={proc.returncode}"

        low = cause.lower()
        if "permission denied" in low:
            cause = "permission denied (check user / key / password)"
        elif "connection refused" in low:
            cause = "connection refused (sshd down? wrong port?)"
        elif "no route to host" in low or "host is down" in low:
            cause = "no route to host (check IP / network)"
        elif "name or service not known" in low or "could not resolve" in low:
            cause = "DNS / hostname not resolved"
        self.finished_with_result.emit(False, elapsed, cause[:140])

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self._app_version = _latest_release_version_from_changelog()
        self.setWindowTitle(f"{APP_TITLE_BASE} {self._app_version}")
        self.resize(1440, 860)

        # self.setObjectName("AppRoot")
        # self.setAttribute(Qt.WA_StyledBackground, True)

        self.ser = None
        self.connected = False
        self._dark_mode = True

        # Data buffers
        self.win_size = 200
        self._init_buffers()

        self._render_dirty = False
        self._last_render_ts = 0.0
        self._render_fps_normal = 24.0
        self._last_render_values = None
        self._prev_L_angle = 0.0
        self._prev_R_angle = 0.0
        self._prev_wall_time = 0.0

        # Control state
        self._imu_init_request = False
        self._motor_init_request = False
        self._dir_bits = 0x03
        self._visual_sign_L = 1
        self._visual_sign_R = 1
        self._brand_request = 0
        self._brand_pending = 2
        self._current_brand = 0
        self._algo_select = ALGO_ASSIST
        self._algo_pending = ALGO_ASSIST
        self._algo_active_rx = None
        self._algo_apply_waiting_ack = False
        self._algo_apply_sent_ts = 0.0
        self._algo_dirty = False
        self._rl_dirty = False
        self._algo_last_applied_sig = None
        self._rl_last_applied_sig = None
        self._current_tag = ""
        self._last_rx_tag_char = ""
        self._tag_started_at = None
        self._last_rx_tag_text = ""
        self._align_mark_counter = 1
        self._align_events_pending = []
        self._uplink_prev_t_cs = None
        self._uplink_wrap_count = 0
        self._uplink_t_unwrapped_s = 0.0
        self._csv_sample_idx = 0
        self._csv_session_id = datetime.now().strftime("%Y%m%d_%H%M%S")
        self._csv_start_wall_time = time.time()
        self._last_gait_freq_hz = None
        self._last_gait_period_ms = None
        self._signal_source_mode = "Auto"

        self._power_source_mode = "Auto"
        self._signal_source_active = "Raw"
        self._power_source_active = "Physical"
        self._pwr_band_scale_right = 5.0
        self._pwr_band_scale_left = 5.0

        self._pwr_vel_abs_limit_dps = 900.0
        self._pwr_vel_jump_limit_dps = 500.0
        self._pwr_vel_good_L = 0.0
        self._pwr_vel_good_R = 0.0
        self._pwr_glitch_count_L = 0
        self._pwr_glitch_count_R = 0
        self._rl_cfg_tx_seq = 0
        self._rl_last_tx_ts = 0.0
        self._rl_status_ui_last_ts = 0.0
        self._rl_status_ui_min_interval_s = 0.25  # ~4 Hz
        self._replay_status_last_ts = 0.0
        self._replay_status_min_interval_s = 0.12  # ~8 Hz
        self._replay_budget_ms = 5.0
        self._power_overlay_min_interval_s = 0.25  # ~4 Hz
        self._power_overlay_local_min_abs_w = 0.05
        self._power_overlay_left_sig = None
        self._power_overlay_right_sig = None
        self._power_overlay_left_last_ts = 0.0
        self._power_overlay_right_last_ts = 0.0
        self._plot_page = PLOT_PAGE_MAIN
        self._sogi_rl_ui_mask_enable = bool(SOGI_RL_UI_MASK_ENABLE)

        self._raw_ang_L = 0.0
        self._raw_ang_R = 0.0
        self._raw_vel_L = 0.0
        self._raw_vel_R = 0.0
        self._raw_cmd_L = 0.0
        self._raw_cmd_R = 0.0
        self._sync_ang_L = 0.0
        self._sync_ang_R = 0.0
        self._sync_vel_L = 0.0
        self._sync_vel_R = 0.0
        self._sync_cmd_L = 0.0
        self._sync_cmd_R = 0.0
        self._phys_pwr_L = 0.0
        self._phys_pwr_R = 0.0
        self._ctrl_pwr_L = 0.0
        self._ctrl_pwr_R = 0.0
        self._sync_sample_id = 0
        self._sync_from_pi = False
        self._telem_ext_valid = False
        self._telem_phys_valid = False
        self._telem_ctrl_valid = False
        self._telem_sync_valid = False
        self._motor_cur_L_A = 0.0
        self._motor_cur_R_A = 0.0
        self._motor_rpm_L = 0.0
        self._motor_rpm_R = 0.0
        self._motor_pos_L_deg = 0.0
        self._motor_pos_R_deg = 0.0
        self._motor_telem_valid = False
        self._motor_cur_valid = False
        self._motor_rpm_valid = False
        self._motor_pos_valid = False

        self._rpi_nn_type = -1

        self._rpi_dnn_model = ""

        self._sam_auto_delay_enable = False
        self._eg_auto_delay_enable  = False
        self._rpi_status_version = 0
        self._rpi_filter_source = 0     # 0=base, 1=runtime_override
        self._rpi_filter_type_code = 0
        self._rpi_filter_order = 2
        self._rpi_enable_mask = 0
        self._rpi_cutoff_hz = 0.0
        self._rpi_scale = 1.0

        self._rpi_delay_ms_L = 0.0
        self._rpi_delay_ms_R = 0.0
        self._rpi_auto_delay_enable = False
        self._rpi_auto_method_bo = False
        self._rpi_auto_motion_valid_L = False
        self._rpi_auto_motion_valid_R = False
        self._rpi_power_ratio_L = 0.0
        self._rpi_power_ratio_R = 0.0
        self._rpi_pos_per_s_L = 0.0
        self._rpi_pos_per_s_R = 0.0
        self._rpi_neg_per_s_L = 0.0
        self._rpi_neg_per_s_R = 0.0
        self._rpi_best_delay_ms_L = 0.0
        self._rpi_best_delay_ms_R = 0.0

        self._rpi_delay_ms = 0.0
        self._rpi_auto_motion_valid = False
        self._rpi_power_ratio = 0.0
        self._rpi_pos_per_s = 0.0
        self._rpi_neg_per_s = 0.0
        self._rpi_best_delay_ms = 0.0
        self._rpi_status_valid = False
        self._rpi_last_rx_time = 0.0
        self._rpi_online = False

        self._imufree_phi_L_deg = 0.0
        self._imufree_phi_R_deg = 0.0
        self._imufree_ratio_L = 0.0
        self._imufree_ratio_R = 0.0
        self._imufree_auto_enable = False
        self._imufree_motion_valid_L = False
        self._imufree_motion_valid_R = False
        self._imufree_mirror_active = True

        self._rpi_delay_max_ms = 1000.0
        self._rpi_power_abs_max_w = 200.0
        self._rpi_delay_jump_guard_ms = 300.0

        self._pi_rl_tmux_session = RPI_RL_TMUX_SESSION
        self._pi_rl_remote_running = False
        self._pi_rl_remote_nn = ""
        self._pi_rl_remote_last_error = ""
        self._pi_rl_remote_last_poll_ts = 0.0
        self._pi_rl_poll_inflight = False
        self._pi_rl_cmd_inflight = False
        self._pi_rl_remote_status_sig = None
        self._async_job_next_id = 1
        self._async_job_result_q = queue.Queue()
        self._async_job_active = {}

        # Connection health
        self._last_rx_time = 0.0
        self._conn_healthy = False
        self._imu34_counter = 0
        self._imu_ok_state_cache = [None] * 6
        self._imu_batt_cache = [None] * 6
        self._imu_batt_style_cache = [None] * 6
        self._rx_buf = bytearray()
        self._last_port_scan = 0.0
        self._port_infos = []
        self._auto_connect_enabled = True
        self._auto_connect_cooldown_s = AUTO_CONNECT_COOLDOWN_S
        self._last_auto_connect_try_ts = 0.0
        self._last_auto_connect_port = ""
        self._last_connected_port = ""
        self._last_auto_connect_err_sig = None

        # Screenshot & recording
        self._capture_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "captures")
        self._recording = False
        self._record_tmp_dir = None
        self._record_frame_idx = 0
        self._record_timer = None
        self._record_start_time = 0.0
        self._record_status_last_ts = 0.0
        self._record_fps = 15
        self._record_ext = "jpg"
        self._record_jpg_quality = 90
        self._record_queue_max = 10
        self._record_queue = None
        self._record_writer_thread = None
        self._record_drop_count = 0
        self._record_saved_count = 0
        self._ffmpeg_path = self._resolve_ffmpeg_path()
        self._replay_mode = False
        self._replay_paused = False
        self._replay_samples = []
        self._replay_idx = 0
        self._replay_play_t = 0.0
        self._replay_last_wall_time = 0.0
        self._replay_speed = 1.0
        self._replay_csv_path = ""
        self._replay_time_axis = []
        self._replay_finished = False
        self._replay_slider_internal = False
        self._replay_slider_dragging = False
        self._replay_mapping_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "mapping.json")
        self._replay_col_mapping = self._load_replay_mapping()

        self._cards = []
        self._segmented_ctrls = []
        self._combo_boxes = []
        self._ui_ready = False

        self._build_layout()
        self._init_controls_font_zoom()
        self._set_pi_rl_remote_state("Pi RL Remote: idle", C.text2, force=True)
        self._reload_pi_profiles_ui()
        self._update_rl_filter_state_label()
        self._update_teensy_prefilter_ui_state()
        self._update_brand_apply_label()
        self._update_apply_buttons_state()
        self._build_plots()
        self._apply_plot_visibility()
        self._build_value_displays()
        self._set_plot_page(PLOT_PAGE_MAIN)

        self._maxT_before_off = 15.0
        self.sb_max_torque_cfg.setValue(0.0)
        self._set_power_ui(False)
        self._algo_last_applied_sig = self._get_algo_cfg_signature()
        self._rl_last_applied_sig = self._get_rl_cfg_signature()
        self._ui_ready = True
        self._update_apply_buttons_state()

        log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        os.makedirs(log_dir, exist_ok=True)
        filename = datetime.now().strftime("%Y%m%d_%H%M%S") + ".csv"
        self.csv_path = os.path.join(log_dir, filename)
        self._csv_file = open(self.csv_path, 'w', newline='')
        self._csv_writer = csv.writer(self._csv_file)
        self._csv_writer.writerow([
            't_s', 'L_angle_deg', 'R_angle_deg',
            'teensy_t_cs_u16', 'teensy_t_s_unwrapped',
            'L_cmd_Nm', 'R_cmd_Nm', 'L_est_Nm', 'R_est_Nm',
            'L_vel_dps', 'R_vel_dps', 'L_pwr_W', 'R_pwr_W',
            'signal_source_mode', 'signal_source_active',
            'power_source_mode', 'power_source_active',
            'raw_L_angle_deg', 'raw_R_angle_deg',
            'raw_L_vel_dps', 'raw_R_vel_dps',
            'raw_L_cmd_Nm', 'raw_R_cmd_Nm',
            'sync_L_angle_deg', 'sync_R_angle_deg',
            'sync_L_vel_dps', 'sync_R_vel_dps',
            'sync_L_cmd_Nm', 'sync_R_cmd_Nm',
            'phys_L_pwr_W', 'phys_R_pwr_W',
            'ctrl_L_pwr_W', 'ctrl_R_pwr_W',
            'motor_cur_L_A', 'motor_cur_R_A',
            'motor_rpm_L', 'motor_rpm_R',
            'motor_pos_L_deg', 'motor_pos_R_deg',
            'motor_telem_valid', 'motor_cur_valid', 'motor_rpm_valid', 'motor_pos_valid',
            'sync_sample_id', 'sync_from_pi',
            'gait_freq_hz_Hz', 'gait_period_ms',
            't_unwrapped_s', 'wall_time_s', 'wall_elapsed_s',
            'csv_sample_idx', 'csv_session_id',
            'algo_name', 'gui_tag', 'rx_tag_char', 'rx_tag_text',
            'align_event',
            'rl_cfg_tx_seq',
            'rpi_online', 'rpi_status_version', 'rpi_nn_type',
            'rpi_delay_ms_L', 'rpi_delay_ms_R',
            'rpi_power_ratio_L', 'rpi_power_ratio_R',
            'rpi_pos_per_s_L', 'rpi_pos_per_s_R',
            'rpi_neg_per_s_L', 'rpi_neg_per_s_R',

            'imufree_phi_L_deg', 'imufree_phi_R_deg',
            'imufree_ratio_L', 'imufree_ratio_R',
            'imufree_auto_enable',
            'imufree_motion_valid_L', 'imufree_motion_valid_R',
            'imufree_mirror_active',
        ])
        self._csv_last_flush = 0.0

        for sb in self.findChildren((QDoubleSpinBox, QSpinBox)):
            sb.setFocusPolicy(Qt.StrongFocus)
            sb.installEventFilter(self)

        # CSV write rate.
        self._instrument_gui_event_logging()

        self._apply_theme()

        self._update_pi_broadcast_hint()

        self.timer = QtCore.QTimer(self)
        self.timer.setInterval(20)
        self.timer.timeout.connect(self._update_everything)
        self.timer.start()

        self._setup_hamster_overlay()

        try:
            self._preset_refresh_combo()
        except Exception:
            pass

    def _init_buffers(self):
        n = self.win_size
        self.t_buffer    = deque([0.0]*n, maxlen=n)
        self.L_IMU_buf   = deque([0.0]*n, maxlen=n)
        self.R_IMU_buf   = deque([0.0]*n, maxlen=n)
        self.L_tau_buf   = deque([0.0]*n, maxlen=n)
        self.R_tau_buf   = deque([0.0]*n, maxlen=n)
        self.L_tau_d_buf = deque([0.0]*n, maxlen=n)
        self.R_tau_d_buf = deque([0.0]*n, maxlen=n)
        self.L_vel_buf   = deque([0.0]*n, maxlen=n)
        self.R_vel_buf   = deque([0.0]*n, maxlen=n)
        self.L_pwr_buf   = deque([0.0]*n, maxlen=n)
        self.R_pwr_buf   = deque([0.0]*n, maxlen=n)
        self.motor_cur_L_buf = deque([0.0]*n, maxlen=n)
        self.motor_cur_R_buf = deque([0.0]*n, maxlen=n)
        self.motor_rpm_L_buf = deque([0.0]*n, maxlen=n)
        self.motor_rpm_R_buf = deque([0.0]*n, maxlen=n)
        self.motor_pos_L_buf = deque([0.0]*n, maxlen=n)
        self.motor_pos_R_buf = deque([0.0]*n, maxlen=n)

    # ================================================================ UI BUILD
    def _build_layout(self):
        main = QHBoxLayout(self)
        main.setContentsMargins(12, 10, 12, 10)
        main.setSpacing(12)

        self.main_splitter = QSplitter(Qt.Horizontal)
        self.main_splitter.setChildrenCollapsible(False)
        self.main_splitter.setHandleWidth(6)
        self.main_splitter.setOpaqueResize(True)

        # Left panel (scrollable)
        scroll = QScrollArea()

        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setStyleSheet("QScrollArea { background: transparent; border: none; }")
        scroll.setMinimumWidth(300)
        left_widget = QWidget()
        left_widget.setStyleSheet("background: transparent;")
        left_widget.setMinimumWidth(480)
        self.controls_root = left_widget
        left = QVBoxLayout(left_widget)
        left.setContentsMargins(0, 0, 8, 0)
        left.setSpacing(8)
        scroll.setWidget(left_widget)
        self.main_splitter.addWidget(scroll)

        plots_container = QWidget()
        plots = QVBoxLayout(plots_container)
        plots.setContentsMargins(0, 0, 0, 0)
        plots.setSpacing(12)
        plots_container.setMinimumWidth(360)
        self.main_splitter.addWidget(plots_container)
        self.right_root_layout = plots

        self.main_splitter.setStretchFactor(0, 0)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setSizes([480, 1200])
        main.addWidget(self.main_splitter, 1)
        self.plot_pages = QStackedWidget()
        plots.addWidget(self.plot_pages, 1)

        self.plot_page_main = QWidget()
        self.plot_page_main_lay = QVBoxLayout(self.plot_page_main)
        self.plot_page_main_lay.setContentsMargins(0, 0, 0, 0)
        self.plot_page_main_lay.setSpacing(12)
        self.plot_pages.addWidget(self.plot_page_main)

        self.plot_page_motor = QWidget()
        self.plot_page_motor_lay = QVBoxLayout(self.plot_page_motor)
        self.plot_page_motor_lay.setContentsMargins(0, 0, 0, 0)
        self.plot_page_motor_lay.setSpacing(12)
        self.plot_pages.addWidget(self.plot_page_motor)

        self.plot_page_full = QWidget()
        self.plot_page_full_lay = QVBoxLayout(self.plot_page_full)
        self.plot_page_full_lay.setContentsMargins(0, 0, 0, 0)
        self.plot_page_full_lay.setSpacing(12)
        self.plot_pages.addWidget(self.plot_page_full)

        self.plot_page_gait = GaitAnalyzerPage(self)
        self.plot_pages.addWidget(self.plot_page_gait)

        self.plot_pages.setCurrentIndex(PLOT_PAGE_MAIN)

        conn_card = CardFrame()
        self._cards.append(conn_card)
        conn_lay = QHBoxLayout(conn_card)
        conn_lay.setContentsMargins(12, 8, 12, 8)
        conn_lay.setSpacing(8)

        self.conn_dot = ConnectionDot()
        conn_lay.addWidget(self.conn_dot)

        self.cmb_port = QComboBox()
        self.cmb_port.addItems(find_available_ports())
        self.cmb_port.setFixedWidth(140)
        self.cmb_port.setToolTip("")
        self._setup_combo(self.cmb_port)
        conn_lay.addWidget(self.cmb_port)

        self.btn_connect = QPushButton("Connect")
        self.btn_connect.setFixedHeight(32)
        self.btn_connect.setCursor(Qt.PointingHandCursor)
        self.btn_connect.setToolTip("")
        self.btn_connect.clicked.connect(self._connect_clicked)
        conn_lay.addWidget(self.btn_connect)

        conn_lay.addStretch(1)

        self.btn_refresh_ports = QPushButton("Refresh")
        self.btn_refresh_ports.setFixedHeight(28)
        self.btn_refresh_ports.setCursor(Qt.PointingHandCursor)
        self.btn_refresh_ports.setToolTip("")
        self.btn_refresh_ports.clicked.connect(self._on_refresh_ports_clicked)
        conn_lay.addWidget(self.btn_refresh_ports)

        # Theme toggle
        self.lbl_theme_icon = QLabel("Dark")
        self.lbl_theme_icon.setStyleSheet(f"color:{C.text2}; font-size:12px; background:transparent;")
        conn_lay.addWidget(self.lbl_theme_icon)
        self.sw_theme = ToggleSwitch(checked=True, on_color='#5856d6')
        self.sw_theme.toggled.connect(self._on_theme_toggled)
        conn_lay.addWidget(self.sw_theme)

        left.addWidget(conn_card)

        self.btn_power = QPushButton("POWER OFF")
        self.btn_power.setCheckable(True)
        self.btn_power.setChecked(False)
        self.btn_power.setMinimumHeight(56)
        self.btn_power.setCursor(Qt.PointingHandCursor)
        self.btn_power.toggled.connect(self._on_power_toggled)
        left.addWidget(self.btn_power)

        algo_card = CardFrame()
        self._cards.append(algo_card)
        algo_lay = QVBoxLayout(algo_card)
        algo_lay.setContentsMargins(12, 10, 12, 10)
        algo_lay.setSpacing(6)

        algo_header = QHBoxLayout()
        algo_header.addWidget(_make_section_label("ALGORITHM"))
        self.badge_algo = PillBadge("Assist", C.green)
        algo_header.addWidget(self.badge_algo)
        algo_header.addStretch(1)
        algo_lay.addLayout(algo_header)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(6)
        _lbl_preset = QLabel("Preset:")
        _lbl_preset.setStyleSheet(
            f"color:{C.text2}; font-size:11px; background:transparent;")
        preset_row.addWidget(_lbl_preset)
        self.cmb_preset = QComboBox()
        self.cmb_preset.setMinimumWidth(140)
        self.cmb_preset.setToolTip("")
        self._setup_combo(self.cmb_preset)
        self.cmb_preset.activated.connect(self._on_preset_selected)
        preset_row.addWidget(self.cmb_preset, 1)
        self.btn_preset_save = QPushButton("Save")
        self.btn_preset_save.setFixedHeight(24)
        self.btn_preset_save.setStyleSheet("font-size:11px; padding:2px 10px;")
        self.btn_preset_save.setToolTip("")
        self.btn_preset_save.clicked.connect(self._on_preset_save_clicked)
        preset_row.addWidget(self.btn_preset_save)
        self.btn_preset_save_as = QPushButton("Save As…")
        self.btn_preset_save_as.setFixedHeight(24)
        self.btn_preset_save_as.setStyleSheet("font-size:11px; padding:2px 10px;")
        self.btn_preset_save_as.setToolTip("")
        self.btn_preset_save_as.clicked.connect(self._on_preset_save_as_clicked)
        preset_row.addWidget(self.btn_preset_save_as)
        self.btn_preset_delete = QPushButton("Delete")
        self.btn_preset_delete.setFixedHeight(24)
        self.btn_preset_delete.setStyleSheet("font-size:11px; padding:2px 10px;")
        self.btn_preset_delete.setToolTip("")
        self.btn_preset_delete.clicked.connect(self._on_preset_delete_clicked)
        preset_row.addWidget(self.btn_preset_delete)
        algo_lay.addLayout(preset_row)

        self.seg_algo = SegmentedControl(["Assist", "Basic", "Policy", "Osc", "Auto", "Signal"])
        self.seg_algo.currentIndexChanged.connect(self._on_algo_selected)
        self._segmented_ctrls.append(self.seg_algo)
        algo_lay.addWidget(self.seg_algo)

        self.btn_algo_confirm = QPushButton("Apply Algorithm")
        self.btn_algo_confirm.setCursor(Qt.PointingHandCursor)
        self.btn_algo_confirm.setFixedHeight(36)
        self.btn_algo_confirm.setToolTip("")
        self.btn_algo_confirm.clicked.connect(self._on_algo_confirm)
        algo_lay.addWidget(self.btn_algo_confirm)

        self.lbl_pi_broadcast_hint = QLabel(
            "ℹ  Data can be broadcasted to Pi · ensure RL_controller_torch.py is running"
        )

        self.lbl_pi_broadcast_hint.setStyleSheet(
            "color: #ff9f0a; font-size: 11px; font-weight: 600; "
            "background: transparent; padding-top: 4px;"
        )
        self.lbl_pi_broadcast_hint.setWordWrap(True)
        self.lbl_pi_broadcast_hint.setToolTip("")
        algo_lay.addWidget(self.lbl_pi_broadcast_hint)

        left.addWidget(algo_card)

        param_card = CardFrame()
        self._cards.append(param_card)
        param_lay = QVBoxLayout(param_card)
        param_lay.setContentsMargins(12, 10, 12, 10)
        param_lay.setSpacing(9)

        param_lay.addWidget(_make_section_label("PARAMETERS"))

        max_torque_tip = (
            "Maximum output torque clamp (Nm).\n"
            "This is the top-level safety limit sent to controller."
        )

        # widget conventions".
        def make_dspin(val=0.0, mn=-20, mx=20, step=0.01, dec=2, tip="", on_change=None):
            sb = QDoubleSpinBox()
            sb.setDecimals(dec); sb.setSingleStep(step)
            sb.setRange(mn, mx); sb.setValue(val)
            sb.setToolTip("")
            if on_change is None:
                on_change = self._on_algo_staged_control_changed
            if on_change is not None:
                sb.valueChanged.connect(on_change)
            return sb

        self.sb_max_torque_cfg = LabeledSliderRow(
            "Max Torque (Nm)", 0.0, 30.0, 0.1, 15.0, decimals=1, units="Nm")
        self.sb_max_torque_cfg.setToolTip("")
        self.sb_max_torque_cfg.valueChanged.connect(self._on_algo_staged_control_changed)

        self.sb_max_torque_cfg.valueChanged.connect(self._sync_power_btn_from_torque)
        param_lay.addWidget(self.sb_max_torque_cfg)

        _in_fc_tip = (
            "Teensy input Butterworth cutoff frequency (Hz).\n"
            "Applied to angle+velocity right after IMU read, before local algorithm calculations.\n"
            "Bypassed in RL mode and in EG/Samsung legacy internal-LPF mode."
        )
        _in_alpha_tip = (
            "Teensy input LPF alpha (0~1), y[n]=y[n-1]+alpha*(x[n]-y[n-1]).\n"
            "Smaller alpha = smoother but larger lag; larger alpha = faster but noisier.\n"
            "Bypassed in RL mode and in EG/Samsung legacy internal-LPF mode."
        )

        filt_grid = QGridLayout()
        filt_grid.setHorizontalSpacing(8)
        filt_grid.setVerticalSpacing(6)
        filt_grid.setColumnStretch(3, 1)  # slider column expands

        lbl_filt_fc = QLabel("Input Filter")
        lbl_filt_fc.setToolTip("")
        lbl_filt_fc.setMinimumWidth(140)
        filt_grid.addWidget(lbl_filt_fc, 0, 0)
        self.chk_input_filter_enable = QCheckBox("Enable")
        self.chk_input_filter_enable.setChecked(False)
        self.chk_input_filter_enable.setToolTip("")
        self.chk_input_filter_enable.stateChanged.connect(self._on_algo_staged_control_changed)
        filt_grid.addWidget(self.chk_input_filter_enable, 0, 1)
        self.cmb_filter_type = QComboBox()
        self.cmb_filter_type.addItems(["LPF", "Butterworth"])
        self._setup_combo(self.cmb_filter_type)
        self.cmb_filter_type.setCurrentIndex(1)   # default Butterworth
        self.cmb_filter_type.setFixedWidth(110)
        self.cmb_filter_type.setToolTip("")
        self.cmb_filter_type.currentIndexChanged.connect(self._on_input_filter_type_changed)
        filt_grid.addWidget(self.cmb_filter_type, 0, 2)
        self.sb_filter_fc = LabeledSliderRow(
            "fc (Hz)", 0.3, 49.9, 0.1, 5.0, decimals=1, units="Hz",
            label_width=60)
        self.sb_filter_fc.setToolTip("")
        self.sb_filter_fc.valueChanged.connect(self._on_algo_staged_control_changed)
        self.sb_input_filter_alpha = LabeledSliderRow(
            "alpha", 0.01, 1.00, 0.01, 0.20, decimals=2, units="",
            label_width=60)
        self.sb_input_filter_alpha.setToolTip("")
        self.sb_input_filter_alpha.valueChanged.connect(self._on_algo_staged_control_changed)
        self.sb_input_filter_alpha.hide()

        in_param_stack = QWidget()
        in_param_stack_lay = QVBoxLayout(in_param_stack)
        in_param_stack_lay.setContentsMargins(0, 0, 0, 0)
        in_param_stack_lay.setSpacing(0)
        in_param_stack_lay.addWidget(self.sb_filter_fc)
        in_param_stack_lay.addWidget(self.sb_input_filter_alpha)
        filt_grid.addWidget(in_param_stack, 0, 3)

        self._gui_ang_filt_L = 0.0
        self._gui_ang_filt_R = 0.0
        self._gui_vel_filt_L = 0.0
        self._gui_vel_filt_R = 0.0
        torque_filter_tip_fc = (
            "Teensy pre-motor Butterworth cutoff frequency (Hz).\n"
            "This is the final global torque filter before motor output (non-RL algorithms)."
        )
        torque_filter_tip_alpha = (
            "Teensy pre-motor LPF alpha (0~1), y[n]=y[n-1]+alpha*(x[n]-y[n-1]).\n"
            "Smaller alpha = smoother but larger lag; larger alpha = faster but noisier."
        )

        self.lbl_tf_fc = QLabel("Torque Filter (Teensy)")
        self.lbl_tf_fc.setToolTip("")
        self.lbl_tf_fc.setMinimumWidth(140)
        filt_grid.addWidget(self.lbl_tf_fc, 1, 0)
        self.chk_torque_filter_enable = QCheckBox("Enable")
        self.chk_torque_filter_enable.setChecked(True)
        self.chk_torque_filter_enable.setToolTip("")
        self.chk_torque_filter_enable.stateChanged.connect(self._on_algo_staged_control_changed)
        filt_grid.addWidget(self.chk_torque_filter_enable, 1, 1)
        self.cmb_torque_filter_type = QComboBox()
        self.cmb_torque_filter_type.addItems(["LPF", "Butterworth"])
        self._setup_combo(self.cmb_torque_filter_type)
        self.cmb_torque_filter_type.setCurrentIndex(1)
        self.cmb_torque_filter_type.setFixedWidth(110)
        self.cmb_torque_filter_type.setToolTip("")
        self.cmb_torque_filter_type.currentIndexChanged.connect(self._on_torque_filter_type_changed)
        filt_grid.addWidget(self.cmb_torque_filter_type, 1, 2)
        self.sb_torque_filter_fc = LabeledSliderRow(
            "fc (Hz)", 0.3, 49.9, 0.1, 5.0, decimals=1, units="Hz",
            label_width=60)
        self.sb_torque_filter_fc.setToolTip("")
        self.sb_torque_filter_fc.valueChanged.connect(self._on_algo_staged_control_changed)
        self.sb_torque_filter_alpha = LabeledSliderRow(
            "alpha", 0.01, 1.00, 0.01, 0.20, decimals=2, units="",
            label_width=60)
        self.sb_torque_filter_alpha.setToolTip("")
        self.sb_torque_filter_alpha.valueChanged.connect(self._on_algo_staged_control_changed)
        self.sb_torque_filter_alpha.hide()
        tf_param_stack = QWidget()
        tf_param_stack_lay = QVBoxLayout(tf_param_stack)
        tf_param_stack_lay.setContentsMargins(0, 0, 0, 0)
        tf_param_stack_lay.setSpacing(0)
        tf_param_stack_lay.addWidget(self.sb_torque_filter_fc)
        tf_param_stack_lay.addWidget(self.sb_torque_filter_alpha)
        filt_grid.addWidget(tf_param_stack, 1, 3)

        param_lay.addLayout(filt_grid)
        self._on_input_filter_type_changed(self.cmb_filter_type.currentIndex())
        self._on_torque_filter_type_changed(self.cmb_torque_filter_type.currentIndex())

        # Separator
        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(f"background-color: {C.separator}; max-height:1px; border:none;")
        param_lay.addWidget(sep)

        self.algo_stack = FitStackedWidget()
        param_lay.addWidget(self.algo_stack)

        eg_panel = QWidget()
        eg_panel.setStyleSheet("background:transparent;")
        eg_grid = QGridLayout(eg_panel)
        eg_grid.setSpacing(4)
        eg_tip_r_gain = "Right-leg assist gain multiplier."
        eg_tip_l_gain = "Left-leg assist gain multiplier."
        eg_tip_gate_k = "Gate sharpness. Higher value means steeper on/off transition."
        eg_tip_gate_on = "Gate-on threshold for positive-power region."
        eg_tip_scale_all = "Global EG torque scale applied to both sides."
        eg_tip_ext_frac_l = "Left extension phase fraction (0.0~0.5 of gait cycle)."
        eg_tip_ext_frac_r = "Right extension phase fraction (0.0~0.5 of gait cycle)."
        eg_tip_e_gain = "Extension channel gain."
        eg_tip_delay_idx = (
            "delay_idx phase index (0..99), auto-scaled by gait frequency "
            "(not fixed ms)."
        )
        eg_tip_legacy_path = (
            "Legacy EG A/B mode (old firmware reproduction):\n"
            "1) delay scaling: only shrink when gait_freq_hz > 0.7Hz + min 5 samples\n"
            "2) gate input uses x_prev path\n"
            "3) enable EG internal LPF (0.85/0.15)\n"
            "When ON, Teensy unified pre-motor filter is bypassed for EG to avoid double filtering."
        )
        self.sb_flex_factor  = make_dspin(1.0, -2, 2, 0.01, 2, eg_tip_r_gain)
        self.sb_ext_factor   = make_dspin(1.0, -2, 2, 0.01, 2, eg_tip_l_gain)
        self.sb_gate_k            = make_dspin(1.0, 0, 10, 0.1, 2, eg_tip_gate_k)
        self.sb_gate_p_on         = make_dspin(8, 0, 50, 1, 2, eg_tip_gate_on)
        self.sb_scale_all         = make_dspin(0.20, -1.0, 1.0, 0.01, 2, eg_tip_scale_all)
        self.sb_ext_phase_frac_L  = make_dspin(0.300, 0.0, 0.500, 0.001, 3, eg_tip_ext_frac_l)
        self.sb_ext_phase_frac_R  = make_dspin(0.300, 0.0, 0.500, 0.001, 3, eg_tip_ext_frac_r)
        self.sb_e_gain          = make_dspin(0.50, -3.0, 3.0, 0.01, 2, eg_tip_e_gain)
        self.sb_delay_idx = QSpinBox()
        self.sb_delay_idx.setRange(0, 99); self.sb_delay_idx.setValue(40)
        self.sb_delay_idx.setToolTip("")
        self.sb_delay_idx.valueChanged.connect(self._on_algo_staged_control_changed)

        eg_labels = ["R Gain", "L Gain", "gate_k", "gate_p_on",
                     "scale_all", "ext_frac_L", "ext_frac_R", "e_gain", "Delay idx(phase)"]
        eg_spins  = [self.sb_flex_factor, self.sb_ext_factor,
                     self.sb_gate_k, self.sb_gate_p_on, self.sb_scale_all,
                     self.sb_ext_phase_frac_L, self.sb_ext_phase_frac_R,
                     self.sb_e_gain, self.sb_delay_idx]
        eg_tips = [eg_tip_r_gain, eg_tip_l_gain, eg_tip_gate_k, eg_tip_gate_on,
                   eg_tip_scale_all, eg_tip_ext_frac_l, eg_tip_ext_frac_r,
                   eg_tip_e_gain, eg_tip_delay_idx]

        eg_grid.setHorizontalSpacing(8)
        eg_grid.setVerticalSpacing(4)
        for i, (lb, sb, tip) in enumerate(zip(eg_labels, eg_spins, eg_tips)):
            r, c = divmod(i, 3)
            cell = QWidget()
            cell_lay = QHBoxLayout(cell)
            cell_lay.setContentsMargins(0, 0, 0, 0)
            cell_lay.setSpacing(4)
            lbl = QLabel(lb)
            lbl.setStyleSheet(f"color:{C.text2}; font-size:11px; background:transparent;")
            lbl.setToolTip("")
            sb.setMinimumWidth(56)
            sb.setMaximumWidth(72)
            cell_lay.addWidget(lbl, 1)
            cell_lay.addWidget(sb, 0)
            eg_grid.addWidget(cell, r, c)
        _eg_next_row = ((len(eg_labels) - 1) // 3) + 1
        self.sb_eg_post_delay = make_dspin(0, 0, 1500, 10, 0)
        self.sb_eg_post_delay.setToolTip("")

        # CHANGELOG v7.13.0.
        self.chk_eg_auto_delay = QCheckBox("Auto Delay")
        self.chk_eg_auto_delay.setChecked(False)
        self.chk_eg_auto_delay.setToolTip("")
        self.chk_eg_auto_delay.stateChanged.connect(self._on_eg_auto_delay_toggled)
        self.btn_eg_reset = QPushButton("Reset")
        self.btn_eg_reset.setMinimumWidth(64)
        self.btn_eg_reset.setVisible(False)
        self.btn_eg_reset.setEnabled(False)
        self.btn_eg_reset.setToolTip("")
        self.btn_eg_reset.clicked.connect(self._on_eg_reset_clicked)
        self.lbl_eg_auto_delay_state = QLabel("L=-- idx  R=-- idx")
        self.lbl_eg_auto_delay_state.setStyleSheet(
            f"color:{C.purple}; font-size:11px; background:transparent;")
        _lbl_pd = QLabel("Post Delay (ms)")
        _lbl_pd.setStyleSheet(f"color:{C.text2}; font-size:11px; background:transparent;")
        _lbl_pd.setToolTip("")
        eg_grid.addWidget(_lbl_pd, _eg_next_row, 0, 1, 2)
        eg_grid.addWidget(self.sb_eg_post_delay, _eg_next_row, 2)
        eg_grid.addWidget(self.chk_eg_auto_delay, _eg_next_row + 1, 0)
        eg_grid.addWidget(self.btn_eg_reset, _eg_next_row + 1, 1)
        eg_grid.addWidget(self.lbl_eg_auto_delay_state, _eg_next_row + 2, 0, 1, 3)

        eg_grid.setRowStretch(eg_grid.rowCount(), 1)
        eg_panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self._algo_stack_idx_eg = self.algo_stack.addWidget(eg_panel)

        sam_panel = QWidget()
        sam_panel.setStyleSheet("background:transparent;")
        sam_grid = QGridLayout(sam_panel)
        sam_grid.setSpacing(4)
        k_gain_tip = (
            "Samsung controller gain κ (kappa).\n"
            "τ = κ · y(t − Δt),  y = sin(q_R) − sin(q_L)\n"
            "\n"
            "Paper reference (Lim et al., TRO 2019, §II.B):\n"
            "  Recommended κ ≈ 3 – 5 for swing-leg dynamics.\n"
            "  Higher values give stronger assist torque but reduce\n"
            "  closed-loop stability margin — sweep up gradually."
        )
        sam_delay_tip = (
            "Samsung torque delay Δt (ms) — single scalar applied to y(t).\n"
            "\n"
            "Paper reference (Lim et al., TRO 2019, §II.B + Fig. 3):\n"
            "  Δt nominal      = 400 ms   (paper test value)\n"
            "  Δt empirical opt ≈ 130 ms   (Fig. 3 closed-loop sweep)\n"
            "  Useful range    = 0 – 500 ms   (above this, instability)\n"
            "\n"
            "Auto Delay ON: optimized by Teensy-local DelayOptimizer\n"
            "(L/R independent; Samsung averages them since y is a single\n"
            "shared signal). Default 250 ms is a conservative middle\n"
            "ground between paper nominal and empirical optimum."
        )
        sam_legacy_tip = (
            "Samsung legacy internal LPF placeholder switch.\n"
            "Current stage only reserves protocol/UI bit (no internal Samsung LPF math yet).\n"
            "When ON, Teensy input filter controls are bypassed/disabled."
        )

        self.sb_k_gain = make_dspin(10.0, 0, 20, 0.1, 1, k_gain_tip)

        self.sb_sam_delay = make_dspin(250, 0, 1500, 10, 0, sam_delay_tip)

        self.chk_sam_auto_delay = QCheckBox("Auto Delay")
        self.chk_sam_auto_delay.setChecked(False)
        self.chk_sam_auto_delay.setToolTip("")
        self.chk_sam_auto_delay.stateChanged.connect(self._on_sam_auto_delay_toggled)
        self.btn_sam_reset = QPushButton("Reset")
        self.btn_sam_reset.setMinimumWidth(64)
        self.btn_sam_reset.setVisible(False)
        self.btn_sam_reset.setEnabled(False)
        self.btn_sam_reset.setToolTip("")
        self.btn_sam_reset.clicked.connect(self._on_sam_reset_clicked)
        self.lbl_sam_auto_delay_state = QLabel("L=-- ms  R=-- ms")
        self.lbl_sam_auto_delay_state.setStyleSheet(
            f"color:{C.purple}; font-size:11px; background:transparent;")
        lbl_k_gain = QLabel("Kappa")
        lbl_k_gain.setToolTip("")
        sam_grid.addWidget(lbl_k_gain, 0, 0)
        sam_grid.addWidget(self.sb_k_gain, 0, 1)
        lbl_sam_delay = QLabel("Delay (ms)")
        lbl_sam_delay.setToolTip("")
        sam_grid.addWidget(lbl_sam_delay, 1, 0)
        sam_grid.addWidget(self.sb_sam_delay, 1, 1)
        sam_grid.addWidget(self.chk_sam_auto_delay, 2, 0)
        sam_grid.addWidget(self.btn_sam_reset, 2, 1)
        sam_grid.addWidget(self.lbl_sam_auto_delay_state, 3, 0, 1, 2)
        sam_grid.setRowStretch(sam_grid.rowCount(), 1)
        sam_panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self._algo_stack_idx_sam = self.algo_stack.addWidget(sam_panel)

        rl_panel = QWidget()
        rl_panel.setStyleSheet("background:transparent;")
        rl_lay = QGridLayout(rl_panel)
        rl_lay.setSpacing(6)

        self.lbl_rpi_nn_type = QLabel("RPi: waiting...")
        self.lbl_rpi_nn_type.setStyleSheet(
            f"color:{C.orange}; font-size:13px; font-weight:600; background:transparent;")
        rl_lay.addWidget(self.lbl_rpi_nn_type, 0, 0, 1, 2)

        self.lbl_rpi_current_filter = QLabel("Current: -")
        self.lbl_rpi_current_filter.setWordWrap(True)
        self.lbl_rpi_current_filter.setStyleSheet(
            f"color:{C.teal}; font-size:12px; background:transparent;")
        rl_lay.addWidget(self.lbl_rpi_current_filter, 1, 0, 1, 2)

        self.sb_rl_scale = make_dspin(1.00, 0.00, 20.00, 0.01, 2,
                                      "RL torque scale (L/R same)",
                                      on_change=self._on_rl_scale_changed)
        self.lbl_rl_scale = QLabel("RL Scale (L/R)")
        self.lbl_rl_scale.setToolTip("")
        rl_lay.addWidget(self.lbl_rl_scale, 2, 0)

        self.lbl_rl_scale_live = QLabel("--")
        self.lbl_rl_scale_live.setStyleSheet(
            f"color:{C.teal}; font-size:13px; font-weight:600; background:transparent;")
        self.lbl_rl_scale_live.setToolTip("")
        self.lbl_rl_scale_live.setAlignment(Qt.AlignCenter)
        self.rl_scale_stack = QStackedWidget()
        self.rl_scale_stack.setFixedWidth(72)
        self.rl_scale_stack.addWidget(self.sb_rl_scale)         # idx 0: manual
        self.rl_scale_stack.addWidget(self.lbl_rl_scale_live)
        self.sb_rl_scale.setFixedWidth(72)

        self.chk_rl_auto_scale = QCheckBox("Auto")
        self.chk_rl_auto_scale.setChecked(False)
        self.chk_rl_auto_scale.setToolTip("")
        self.chk_rl_auto_scale.stateChanged.connect(self._on_rl_staged_control_changed)
        self.chk_rl_auto_scale.toggled.connect(self._on_rl_auto_scale_toggled)

        self.cmb_rl_auto_scale_metric = QComboBox()
        self.cmb_rl_auto_scale_metric.addItems(["Peak", "RMS"])
        self._setup_combo(self.cmb_rl_auto_scale_metric)
        self.cmb_rl_auto_scale_metric.setFixedWidth(76)
        self.cmb_rl_auto_scale_metric.setToolTip("")
        self.cmb_rl_auto_scale_metric.currentIndexChanged.connect(
            self._on_rl_staged_control_changed)

        self.sb_rl_auto_scale_target = make_dspin(
            15.0, 0.5, 30.0, 0.5, 1,
            "Target value (Nm) for the metric selected on the left.",
            on_change=self._on_rl_staged_control_changed)
        self.sb_rl_auto_scale_target.setFixedWidth(64)

        scale_row = QHBoxLayout()
        scale_row.setContentsMargins(0, 0, 0, 0)
        scale_row.setSpacing(6)
        scale_row.addWidget(self.rl_scale_stack)
        scale_row.addStretch(1)
        scale_row.addWidget(self.chk_rl_auto_scale)
        scale_row.addWidget(self.cmb_rl_auto_scale_metric)
        _arrow_lbl = QLabel("→")
        _arrow_lbl.setStyleSheet("color:#8e8e93;")
        scale_row.addWidget(_arrow_lbl)
        scale_row.addWidget(self.sb_rl_auto_scale_target)

        _nm_lbl = QLabel("Nm")
        _nm_lbl.setStyleSheet("color:#8e8e93;")
        _nm_lbl.setMinimumWidth(28)
        scale_row.addWidget(_nm_lbl)

        self._on_rl_auto_scale_toggled(False)
        rl_lay.addLayout(scale_row, 2, 1)

        self.sb_rl_torque_delay = LabeledSliderRow(
            "ms", 0.0, 1000.0, 10.0, 0.0, decimals=0, units="ms",
            label_width=30)
        self.sb_rl_torque_delay.setToolTip("")
        self.sb_rl_torque_delay.valueChanged.connect(self._on_rl_staged_control_changed)
        self.lbl_rl_torque_delay_auto = QLabel("L=--.- ms | R=--.- ms")
        self.lbl_rl_torque_delay_auto.setStyleSheet(
            f"color:{C.text2}; font-size:13px; background:transparent;"
        )
        self.lbl_rl_torque_delay_auto.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.rl_delay_stack = QStackedWidget()
        self.rl_delay_stack.addWidget(self.sb_rl_torque_delay)
        self.rl_delay_stack.addWidget(self.lbl_rl_torque_delay_auto)
        self.lbl_rl_delay = QLabel("Torque Delay (ms)")
        self.lbl_rl_delay.setToolTip("")
        rl_lay.addWidget(self.lbl_rl_delay, 3, 0)
        rl_lay.addWidget(self.rl_delay_stack, 3, 1)

        self.cmb_rl_filter_type = QComboBox()
        self.cmb_rl_filter_type.addItems([x[0] for x in RL_FILTER_TYPES])
        self._setup_combo(self.cmb_rl_filter_type)
        self.cmb_rl_filter_type.currentIndexChanged.connect(self._on_rl_staged_control_changed)
        self.cmb_rl_filter_type.setToolTip("")
        self.lbl_rl_filter_type = QLabel("Filter Type")
        self.lbl_rl_filter_type.setToolTip("")
        rl_lay.addWidget(self.lbl_rl_filter_type, 4, 0)
        rl_lay.addWidget(self.cmb_rl_filter_type, 4, 1)

        self.sb_rl_cutoff_hz = LabeledSliderRow(
            "Hz", 0.5, 30.0, 0.5, 5.0, decimals=1, units="Hz",
            label_width=30)
        self.sb_rl_cutoff_hz.setToolTip("")
        self.sb_rl_cutoff_hz.valueChanged.connect(self._on_rl_staged_control_changed)
        self.lbl_rl_cutoff = QLabel("Filter Cutoff (Hz)")
        self.lbl_rl_cutoff.setToolTip("")
        rl_lay.addWidget(self.lbl_rl_cutoff, 5, 0)
        rl_lay.addWidget(self.sb_rl_cutoff_hz, 5, 1)

        filt_row = QHBoxLayout()
        self.chk_rl_vr_filter = QCheckBox("Input Filter")
        self.chk_rl_torque_filter = QCheckBox("Torque")
        self.chk_rl_auto_delay = QCheckBox("Auto Delay")
        self.chk_rl_vr_filter.setToolTip("")
        self.chk_rl_torque_filter.setToolTip("")
        self.chk_rl_auto_delay.setToolTip("")
        self.chk_rl_vr_filter.setChecked(True)
        self.chk_rl_torque_filter.setChecked(True)
        self.chk_rl_auto_delay.setChecked(False)
        self.chk_rl_vr_filter.stateChanged.connect(self._update_rl_filter_state_label)
        self.chk_rl_vr_filter.stateChanged.connect(self._on_rl_staged_control_changed)
        self.chk_rl_torque_filter.stateChanged.connect(self._update_rl_filter_state_label)
        self.chk_rl_torque_filter.stateChanged.connect(self._on_rl_staged_control_changed)
        self.chk_rl_auto_delay.stateChanged.connect(self._on_rl_auto_delay_toggled)
        self.chk_rl_auto_delay.stateChanged.connect(self._on_rl_staged_control_changed)
        filt_row.addWidget(self.chk_rl_vr_filter)
        filt_row.addWidget(self.chk_rl_torque_filter)
        filt_row.addWidget(self.chk_rl_auto_delay)
        filt_row.addStretch(1)
        self.lbl_rl_filter_en = QLabel("Filter Enable")
        self.lbl_rl_filter_en.setToolTip("")
        rl_lay.addWidget(self.lbl_rl_filter_en, 6, 0)
        rl_lay.addLayout(filt_row, 6, 1)

        self.cmb_rl_auto_method = QComboBox()
        self.cmb_rl_auto_method.addItems(["Grid (Legacy)", "Bayes (BO)"])
        self._setup_combo(self.cmb_rl_auto_method)
        self.cmb_rl_auto_method.setCurrentIndex(0)
        self.cmb_rl_auto_method.setToolTip("")
        self.cmb_rl_auto_method.currentIndexChanged.connect(self._update_rl_filter_state_label)
        self.cmb_rl_auto_method.currentIndexChanged.connect(self._on_rl_staged_control_changed)
        self.lbl_rl_auto_method = QLabel("Auto Method")
        self.lbl_rl_auto_method.setToolTip("")
        rl_lay.addWidget(self.lbl_rl_auto_method, 7, 0)
        rl_lay.addWidget(self.cmb_rl_auto_method, 7, 1)

        self.btn_apply_rl = QPushButton("Apply RL Settings")
        self.btn_apply_rl.setStyleSheet(
            f"background-color:{C.blue}; color:white; font-weight:600; "
            f"border-radius:8px; padding:8px 16px; font-size:13px;")
        self.btn_apply_rl.clicked.connect(self._on_apply_rl_clicked)
        rl_lay.addWidget(self.btn_apply_rl, 8, 0, 1, 2)

        # ----------------------------------------------------------------

        profile_row = QHBoxLayout()
        self.cmb_pi_profile = QComboBox()
        self._setup_combo(self.cmb_pi_profile)
        self.cmb_pi_profile.setToolTip("")
        self.cmb_pi_profile.currentIndexChanged.connect(self._on_pi_profile_changed)

        self.dot_pi_login = ConnectionDot()
        self.dot_pi_login.set_state("idle")
        self.dot_pi_login.setToolTip("")

        self.lbl_pi_login = QLabel("Login: not tested")
        self.lbl_pi_login.setStyleSheet(
            f"color:{C.text2}; font-size:11px; background:transparent;")
        self.lbl_pi_login.setToolTip("")

        self.btn_pi_test_login = QPushButton("Signal")
        self.btn_pi_test_login.setCursor(Qt.PointingHandCursor)
        self.btn_pi_test_login.setFixedHeight(24)
        self.btn_pi_test_login.setStyleSheet(
            "font-size:10px; padding:1px 8px;")
        self.btn_pi_test_login.setToolTip("")
        self.btn_pi_test_login.clicked.connect(self._on_pi_test_login_clicked)

        self.btn_pi_profile_cfg = QPushButton("Configure Pi...")
        self.btn_pi_profile_cfg.setToolTip("")
        self.btn_pi_profile_cfg.clicked.connect(self._on_configure_pi_clicked)
        profile_row.addWidget(self.cmb_pi_profile, 1)
        profile_row.addWidget(self.dot_pi_login, 0)
        profile_row.addWidget(self.lbl_pi_login, 0)
        profile_row.addWidget(self.btn_pi_test_login, 0)
        profile_row.addWidget(self.btn_pi_profile_cfg, 0)
        self.lbl_pi_profile = QLabel("Pi Profile")
        self.lbl_pi_profile.setToolTip("")
        rl_lay.addWidget(self.lbl_pi_profile, 9, 0)
        rl_lay.addLayout(profile_row, 9, 1)
        # Login-probe state.
        self._pi_login_probe_in_flight = False
        self._pi_login_last_state = "idle"

        rl_remote_row = QVBoxLayout()
        rl_remote_row.setContentsMargins(0, 0, 0, 0)
        rl_remote_row.setSpacing(4)
        rl_remote_top = QHBoxLayout()
        rl_remote_top.setContentsMargins(0, 0, 0, 0)
        rl_remote_top.setSpacing(6)
        rl_remote_bot = QHBoxLayout()
        rl_remote_bot.setContentsMargins(0, 0, 0, 0)
        rl_remote_bot.setSpacing(6)
        self.btn_pi_rl_start_legdcp = QPushButton("Start LegDcp")
        self.btn_pi_rl_start_legdcp.setToolTip("")
        self.btn_pi_rl_start_legdcp.clicked.connect(
            lambda: self._on_pi_rl_start_clicked("lstm_leg_dcp")
        )
        self.btn_pi_rl_start_pd = QPushButton("Start LSTM-PD")
        self.btn_pi_rl_start_pd.setToolTip("")
        self.btn_pi_rl_start_pd.clicked.connect(
            lambda: self._on_pi_rl_start_clicked("lstm_pd")
        )
        self.btn_pi_rl_start_pf = QPushButton("Start PF-IMU")
        self.btn_pi_rl_start_pf.setToolTip("")
        self.btn_pi_rl_start_pf.clicked.connect(
            lambda: self._on_pi_rl_start_clicked("pf_imu")
        )
        self.btn_pi_rl_start_myo1966 = QPushButton("Start Myo-1966")
        self.btn_pi_rl_start_myo1966.setToolTip("")
        self.btn_pi_rl_start_myo1966.clicked.connect(
            lambda: self._on_pi_rl_start_clicked("myoassist_1966080")
        )
        self.btn_pi_rl_start_myo2293 = QPushButton("Start Myo-2293")
        self.btn_pi_rl_start_myo2293.setToolTip("")
        self.btn_pi_rl_start_myo2293.clicked.connect(
            lambda: self._on_pi_rl_start_clicked("myoassist_2293760")
        )
        self.btn_pi_rl_stop = QPushButton("Stop Pi RL")
        self.btn_pi_rl_stop.setToolTip("")
        self.btn_pi_rl_stop.clicked.connect(self._on_pi_rl_stop_clicked)
        rl_remote_top.addWidget(self.btn_pi_rl_start_legdcp, 1)
        rl_remote_top.addWidget(self.btn_pi_rl_start_pd, 1)
        rl_remote_top.addWidget(self.btn_pi_rl_start_pf, 1)
        rl_remote_bot.addWidget(self.btn_pi_rl_start_myo1966, 1)
        rl_remote_bot.addWidget(self.btn_pi_rl_start_myo2293, 1)
        rl_remote_bot.addWidget(self.btn_pi_rl_stop, 1)
        rl_remote_row.addLayout(rl_remote_top)
        rl_remote_row.addLayout(rl_remote_bot)
        self.lbl_pi_remote = QLabel("Pi RL Remote")
        self.lbl_pi_remote.setToolTip("")
        rl_lay.addWidget(self.lbl_pi_remote, 10, 0)
        rl_lay.addLayout(rl_remote_row, 10, 1)

        # GUI stays responsive.
        pi_tools_row = QHBoxLayout()
        pi_tools_row.setContentsMargins(0, 0, 0, 0)
        pi_tools_row.setSpacing(6)
        self.btn_pi_pull_latest = QPushButton("Pull Latest CSV")
        self.btn_pi_pull_latest.setCursor(Qt.PointingHandCursor)
        self.btn_pi_pull_latest.setFixedHeight(26)
        self.btn_pi_pull_latest.setStyleSheet(
            "font-size:11px; padding:2px 12px; font-weight:600;")
        self.btn_pi_pull_latest.setToolTip("")
        self.btn_pi_pull_latest.clicked.connect(self._on_pi_pull_latest_clicked)
        pi_tools_row.addWidget(self.btn_pi_pull_latest)

        self.btn_pi_reveal_last = QPushButton("📂")
        self.btn_pi_reveal_last.setCursor(Qt.PointingHandCursor)
        self.btn_pi_reveal_last.setFixedHeight(26)
        self.btn_pi_reveal_last.setFixedWidth(34)
        self.btn_pi_reveal_last.setStyleSheet(
            "font-size:13px; padding:2px 4px;")
        self.btn_pi_reveal_last.setEnabled(False)
        self.btn_pi_reveal_last.setToolTip("")
        self.btn_pi_reveal_last.clicked.connect(self._on_pi_reveal_last_clicked)
        self._pi_last_pulled_path = ""
        pi_tools_row.addWidget(self.btn_pi_reveal_last)
        pi_tools_row.addStretch(1)
        self.lbl_pi_tools = QLabel("Pi Tools")
        self.lbl_pi_tools.setToolTip("")
        rl_lay.addWidget(self.lbl_pi_tools, 11, 0)
        rl_lay.addLayout(pi_tools_row, 11, 1)

        self.lbl_pi_rl_remote_state = QLabel("Pi RL Remote: idle")
        self.lbl_pi_rl_remote_state.setWordWrap(True)
        self.lbl_pi_rl_remote_state.setToolTip("")
        self.lbl_pi_rl_remote_state.setStyleSheet(
            f"color:{C.text2}; font-size:11px; background:transparent; padding-top:1px;"
        )
        rl_lay.addWidget(self.lbl_pi_rl_remote_state, 12, 0, 1, 2)

        self.lbl_rl_filter_state = QLabel("")
        self.lbl_rl_filter_state.setWordWrap(True)
        self.lbl_rl_filter_state.setStyleSheet(
            f"color:{C.text2}; font-size:11px; background:transparent; padding-top:2px;"
        )
        rl_lay.addWidget(self.lbl_rl_filter_state, 13, 0, 1, 2)

        self.lbl_rl_auto_state = QLabel("Auto Delay: waiting for RPi status...")
        self.lbl_rl_auto_state.setWordWrap(True)
        self.lbl_rl_auto_state.setStyleSheet(
            f"color:{C.purple}; font-size:11px; background:transparent; padding-top:1px;"
        )
        rl_lay.addWidget(self.lbl_rl_auto_state, 14, 0, 1, 2)

        # =============================================================

        # =============================================================

        self.lbl_imu_free = QLabel("IMU-Free")
        self.lbl_imu_free.setToolTip("")

        self._imu_free_enabled = False
        self._imu_free_sign_L = 1
        self._imu_free_sign_R = 1
        self._imu_free_dirty = False

        imu_free_row = QHBoxLayout()
        imu_free_row.setContentsMargins(0, 0, 0, 0)
        imu_free_row.setSpacing(8)

        self.chk_imu_free = QCheckBox("Enable")
        self.chk_imu_free.setChecked(False)
        self.chk_imu_free.setToolTip("")
        self.chk_imu_free.toggled.connect(self._on_imu_free_toggled)
        imu_free_row.addWidget(self.chk_imu_free, 0)

        self.btn_imu_free_sign_L = QPushButton("L: +1")
        self.btn_imu_free_sign_L.setCheckable(True)
        self.btn_imu_free_sign_L.setChecked(False)
        self.btn_imu_free_sign_L.setFixedHeight(24)
        self.btn_imu_free_sign_L.setFixedWidth(58)
        self.btn_imu_free_sign_L.setStyleSheet(
            "font-size:11px; padding:1px 6px; font-weight:600;")
        self.btn_imu_free_sign_L.setToolTip("")
        self.btn_imu_free_sign_L.clicked.connect(
            lambda: self._on_imu_free_sign_toggle('L'))
        imu_free_row.addWidget(self.btn_imu_free_sign_L, 0)

        self.btn_imu_free_sign_R = QPushButton("R: +1")
        self.btn_imu_free_sign_R.setCheckable(True)
        self.btn_imu_free_sign_R.setChecked(False)
        self.btn_imu_free_sign_R.setFixedHeight(24)
        self.btn_imu_free_sign_R.setFixedWidth(58)
        self.btn_imu_free_sign_R.setStyleSheet(
            "font-size:11px; padding:1px 6px; font-weight:600;")
        self.btn_imu_free_sign_R.setToolTip("")
        self.btn_imu_free_sign_R.clicked.connect(
            lambda: self._on_imu_free_sign_toggle('R'))
        imu_free_row.addWidget(self.btn_imu_free_sign_R, 0)

        self.btn_imu_free_apply = QPushButton("Apply to Pi")
        self.btn_imu_free_apply.setFixedHeight(24)
        self.btn_imu_free_apply.setStyleSheet(
            "font-size:11px; padding:1px 10px; font-weight:600;")
        self.btn_imu_free_apply.setToolTip("")
        self.btn_imu_free_apply.clicked.connect(self._on_imu_free_apply_clicked)
        imu_free_row.addWidget(self.btn_imu_free_apply, 0)

        self.lbl_imu_free_status = QLabel("(local — press Apply to push)")
        self.lbl_imu_free_status.setStyleSheet(
            f"color:{C.text2}; font-size:10px; background:transparent;")
        self.lbl_imu_free_status.setToolTip("")
        imu_free_row.addWidget(self.lbl_imu_free_status, 1)

        rl_lay.addWidget(self.lbl_imu_free, 15, 0)
        rl_lay.addLayout(imu_free_row, 15, 1)

        self._sogi_mask_rl_noop_widgets = [
            self.sb_rl_torque_delay,
            self.cmb_rl_filter_type,
            self.sb_rl_cutoff_hz,
            self.chk_rl_vr_filter,
            self.chk_rl_torque_filter,
            self.chk_rl_auto_delay,
            self.cmb_rl_auto_method,
            self.btn_apply_rl,
            self.cmb_pi_profile,
            self.btn_pi_profile_cfg,
            self.btn_pi_rl_start_legdcp,
            self.btn_pi_rl_start_pd,
            self.btn_pi_rl_start_pf,
            self.btn_pi_rl_start_myo1966,
            self.btn_pi_rl_start_myo2293,
            self.btn_pi_rl_stop,
        ]
        self._rl_scale_tooltip_default = self.sb_rl_scale.toolTip()
        rl_panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self._algo_stack_idx_rl = self.algo_stack.addWidget(rl_panel)

        sogi_panel = QWidget()
        sogi_panel.setStyleSheet("background:transparent;")
        sogi_grid = QGridLayout(sogi_panel)
        sogi_grid.setSpacing(4)
        sogi_a_tip = (
            "SOGI torque amplitude A_gain (Nm).\n"
            "Peak of tau = A * sin(phi + lead). Tune per subject."
        )
        sogi_lead_tip = (
            "Phase lead (deg) applied to the SOGI output.\n"
            "Compensates control-chain delay. Typical range 0~40°."
        )
        sogi_ampmin_tip = (
            "Amplitude watchdog threshold (deg/s).\n"
            "When instantaneous amp falls below this, torque is gated off (standing/stop)."
        )
        sogi_amp_on_tip = (
            "STOPPED -> MOVING threshold (deg/s).\n"
            "Requires amp to stay above this level for move_on_sec."
        )
        sogi_amp_off_tip = (
            "MOVING -> STOPPED threshold (deg/s).\n"
            "Requires amp to stay below this level for move_off_sec."
        )
        sogi_move_on_tip = (
            "Required duration above amp_on before entering MOVING (s).\n"
            "Lower value starts assist faster; higher value is more robust to noise."
        )
        sogi_move_off_tip = (
            "Required duration below amp_off before entering STOPPED (s).\n"
            "Lower value makes torque decay faster after motion stops."
        )

        self.sb_sogi_A = LabeledSliderRow(
            "A_gain (Nm)", 0.0, 15.0, 0.1, 5.0, decimals=1, units="Nm",
            label_width=110)
        self.sb_sogi_A.setToolTip("")
        self.sb_sogi_A.valueChanged.connect(self._on_algo_staged_control_changed)

        self.sb_sogi_lead    = make_dspin(20.0, -90.0, 90.0, 1.0, 1, sogi_lead_tip)
        self.sb_sogi_amp_min = make_dspin(20.0, 0.0, 500.0, 1.0, 1, sogi_ampmin_tip)
        self.sb_sogi_amp_on  = make_dspin(22.0, 0.0, 500.0, 0.5, 1, sogi_amp_on_tip)
        self.sb_sogi_amp_off = make_dspin(18.0, 0.0, 500.0, 0.5, 1, sogi_amp_off_tip)
        self.sb_sogi_move_on = make_dspin(0.15, 0.0, 2.0, 0.01, 2, sogi_move_on_tip)
        self.sb_sogi_move_off = make_dspin(0.20, 0.0, 2.0, 0.01, 2, sogi_move_off_tip)

        sogi_grid.setHorizontalSpacing(8)
        sogi_grid.setVerticalSpacing(4)

        sogi_grid.addWidget(self.sb_sogi_A, 0, 0, 1, 2)

        sogi_secondary = [
            ("Phi lead (°)",     self.sb_sogi_lead,    sogi_lead_tip),
            ("amp_min (deg/s)",  self.sb_sogi_amp_min, sogi_ampmin_tip),
            ("amp_on (deg/s)",   self.sb_sogi_amp_on,  sogi_amp_on_tip),
            ("amp_off (deg/s)",  self.sb_sogi_amp_off, sogi_amp_off_tip),
            ("move_on (s)",      self.sb_sogi_move_on, sogi_move_on_tip),
            ("move_off (s)",     self.sb_sogi_move_off,sogi_move_off_tip),
        ]
        for i, (lb, sb, tip) in enumerate(sogi_secondary):
            r = 1 + (i // 2)
            c = i % 2
            cell = QWidget()
            cell_lay = QHBoxLayout(cell)
            cell_lay.setContentsMargins(0, 0, 0, 0)
            cell_lay.setSpacing(4)
            lbl = QLabel(lb)
            lbl.setStyleSheet(f"color:{C.text2}; font-size:11px; background:transparent;")
            lbl.setToolTip("")
            sb.setMinimumWidth(60)
            sb.setMaximumWidth(80)
            sb.setToolTip("")
            cell_lay.addWidget(lbl, 1)
            cell_lay.addWidget(sb, 0)
            sogi_grid.addWidget(cell, r, c)
        sogi_grid.setRowStretch(sogi_grid.rowCount(), 1)
        sogi_panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self._algo_stack_idx_sogi = self.algo_stack.addWidget(sogi_panel)

        imufree_panel = QWidget()
        imufree_panel.setStyleSheet("background:transparent;")
        imufree_grid = QGridLayout(imufree_panel)
        imufree_grid.setSpacing(4)
        imufree_amp_tip = (
            "IMU Free sin-wave amplitude (Nm). Peak of tau = A * sin(phi + phi_off).\n"
            "Only user knob; phase is searched automatically when Auto Phase is ON."
        )
        imufree_phase_tip = (
            "Manual base phase offset (deg). Applied when Auto Phase is OFF.\n"
            "Auto Phase ON: this is the cold-start seed; live phase is optimized."
        )
        imufree_mirror_tip = (
            "Tie L/R phase (recommended). One phase offset is optimized and applied\n"
            "to BOTH legs in motor frame.\n"
            "\n"
            "Why this still gives antiphase hip assist: motors are mounted mirrored\n"
            "on this hardware, so the same motor-frame command direction produces\n"
            "OPPOSITE-direction hip-frame torque on L vs R. During walking the two\n"
            "hips move antiphase — this geometry naturally aligns assist with each\n"
            "leg's own velocity. Verified empirically from the CSV recording\n"
            "(corr(motor_rpm_L, motor_rpm_R) = +0.79 during walking; both motor\n"
            "shafts rotate the same way at the same time, hips do not).\n"
            "\n"
            "Uncheck only for per-leg independent phase optimization (e.g. when one\n"
            "leg's motor is replaced or remounted with different polarity)."
        )
        imufree_auto_tip = (
            "Auto Phase: grid-search PPR (positive-power ratio) over candidate phases.\n"
            "Cold-start does a 24-cand sweep over [0,360°) on first lock (≤2 gait cycles),\n"
            "then steady-state ±60° local scan at 1 Hz with 3 s dwell."
        )
        self.sb_imufree_amp = make_dspin(8.0, 0.0, 25.0, 0.1, 1, imufree_amp_tip)
        self.sb_imufree_amp.valueChanged.connect(self._on_algo_staged_control_changed)
        self.sb_imufree_phase = make_dspin(0.0, -360.0, 360.0, 1.0, 1, imufree_phase_tip)
        self.sb_imufree_phase.valueChanged.connect(self._on_algo_staged_control_changed)
        self.chk_imufree_mirror = QCheckBox("Tie L/R phase")
        self.chk_imufree_mirror.setChecked(True)
        self.chk_imufree_mirror.setToolTip("")
        self.chk_imufree_mirror.stateChanged.connect(self._on_algo_staged_control_changed)
        self.chk_imufree_auto = QCheckBox("Auto Phase")
        self.chk_imufree_auto.setChecked(True)
        self.chk_imufree_auto.setToolTip("")
        self.chk_imufree_auto.stateChanged.connect(self._on_algo_staged_control_changed)
        self.lbl_imufree_state = QLabel("φ̂_L=-- °  φ̂_R=-- °  ratio L=--  R=--")
        self.lbl_imufree_state.setStyleSheet(
            f"color:{C.purple}; font-size:11px; background:transparent;")
        imufree_grid.addWidget(QLabel("Amplitude (Nm)"), 0, 0)
        imufree_grid.addWidget(self.sb_imufree_amp, 0, 1)
        imufree_grid.addWidget(QLabel("Base Phase (°)"), 1, 0)
        imufree_grid.addWidget(self.sb_imufree_phase, 1, 1)
        imufree_grid.addWidget(self.chk_imufree_mirror, 2, 0, 1, 2)
        imufree_grid.addWidget(self.chk_imufree_auto, 3, 0, 1, 2)
        imufree_grid.addWidget(self.lbl_imufree_state, 4, 0, 1, 2)
        imufree_panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self._algo_stack_idx_imufree = self.algo_stack.addWidget(imufree_panel)

        test_panel = QWidget()
        test_panel.setStyleSheet("background:transparent;")
        test_lay = QVBoxLayout(test_panel)
        test_lay.setContentsMargins(0, 0, 0, 0)
        test_lay.setSpacing(6)

        wf_row = QHBoxLayout()
        wf_row.setContentsMargins(0, 0, 0, 0)
        wf_row.setSpacing(8)
        wf_lbl = QLabel("Waveform")
        wf_lbl.setMinimumWidth(110)
        wf_row.addWidget(wf_lbl)
        self.cmb_test_waveform = QComboBox()
        self.cmb_test_waveform.addItems(["Constant", "Sin Wave"])
        self._setup_combo(self.cmb_test_waveform)
        self.cmb_test_waveform.currentIndexChanged.connect(self._on_test_waveform_changed)
        wf_row.addWidget(self.cmb_test_waveform, 1)
        test_lay.addLayout(wf_row)

        self.sb_test_amplitude = LabeledSliderRow(
            "Amplitude (Nm)", -15.0, 15.0, 0.1, 0.0, decimals=1, units="Nm",
            label_width=110)
        self.sb_test_amplitude.setToolTip("")
        self.sb_test_amplitude.valueChanged.connect(self._on_algo_staged_control_changed)
        test_lay.addWidget(self.sb_test_amplitude)
        self.sb_test_freq = LabeledSliderRow(
            "Frequency (Hz)", 0.1, 10.0, 0.1, 1.0, decimals=1, units="Hz",
            label_width=110)
        self.sb_test_freq.setToolTip("")
        self.sb_test_freq.valueChanged.connect(self._on_algo_staged_control_changed)
        test_lay.addWidget(self.sb_test_freq)

        # toggle code (`self.lbl_test_freq.setVisible(...)`).
        self.lbl_test_freq = self.sb_test_freq
        self.sb_test_freq.setVisible(False)
        test_lay.addStretch(1)
        test_panel.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self._algo_stack_idx_test = self.algo_stack.addWidget(test_panel)

        left.addWidget(param_card)

        # Hidden EG defaults
        self.output_scale_def = 0.00
        self.offL_def = 0
        self.offR_def = 0
        self.lead_frac_def = 0.060

        log_card = CardFrame()
        self._cards.append(log_card)
        log_lay = QVBoxLayout(log_card)
        log_lay.setContentsMargins(12, 10, 12, 10)
        log_lay.setSpacing(6)

        log_lay.addWidget(_make_section_label("LOG TAG"))
        tag_row = QHBoxLayout()
        self.edt_label = QLineEdit()
        self.edt_label.setPlaceholderText("Enter label (max 10 chars)")
        self.edt_label.setMaxLength(10)
        self.edt_label.returnPressed.connect(self._send_logtag)
        tag_row.addWidget(self.edt_label, 1)

        self.sw_persist = ToggleSwitch(checked=False, on_color=C.blue)
        tag_row.addWidget(QLabel("Persist"))
        tag_row.addWidget(self.sw_persist)
        log_lay.addLayout(tag_row)

        send_row = QHBoxLayout()
        btn_send = QPushButton("Send Label")
        btn_send.setCursor(Qt.PointingHandCursor)
        btn_send.clicked.connect(self._send_logtag)
        btn_send.setFixedHeight(32)
        send_row.addWidget(btn_send)

        self.btn_auto_mile = QPushButton("Auto Mile")
        self.btn_auto_mile.setCursor(Qt.PointingHandCursor)
        self.btn_auto_mile.setFixedHeight(32)
        self.btn_auto_mile.clicked.connect(self._auto_cycle_mile)
        self.btn_auto_mile.setToolTip("")
        send_row.addWidget(self.btn_auto_mile)
        self._mile_values = ['sit-to-stand', 'walk', 'run', 'squat']
        self._mile_index = 0

        self.btn_align_mark = QPushButton("Align Mark")
        self.btn_align_mark.setCursor(Qt.PointingHandCursor)
        self.btn_align_mark.setFixedHeight(32)
        self.btn_align_mark.clicked.connect(self._on_align_mark_clicked)
        self.btn_align_mark.setToolTip("")
        send_row.addWidget(self.btn_align_mark)

        log_lay.addLayout(send_row)
        left.addWidget(log_card)

        plot_card = CardFrame()
        self._cards.append(plot_card)
        plot_card_vlay = QVBoxLayout(plot_card)
        plot_card_vlay.setContentsMargins(12, 6, 12, 6)
        plot_card_vlay.setSpacing(4)

        self.lbl_replay_banner = QLabel("● REPLAY MODE — viewing recorded CSV")
        self.lbl_replay_banner.setAlignment(Qt.AlignCenter)
        self.lbl_replay_banner.setStyleSheet(
            "background-color:#ff9f0a; color:#1c1c1e; font-weight:700; "
            "font-size:12px; padding:5px 12px; border-radius:8px; "
            "letter-spacing:1px;")
        self.lbl_replay_banner.setVisible(False)
        plot_card_vlay.addWidget(self.lbl_replay_banner)

        row1 = QHBoxLayout(); row1.setSpacing(6)

        trace_defs = [
            ("Angle", "#34c759"),
            ("Cmd",   "#007aff"),
            ("Est",   "#ff3b30"),
            ("Vel",   "#5ac8fa"),
            ("Pwr",   "#af52de"),
        ]
        self.chk_plot_angle = None
        self.chk_plot_cmd   = None
        self.chk_plot_est   = None
        self.chk_plot_vel   = None
        self.chk_plot_pwr   = None
        self.chk_plot_mcur  = None
        self.chk_plot_mrpm  = None
        self.chk_plot_mpos  = None
        chk_refs = []
        self._main_trace_widgets = []
        for label, color in trace_defs:
            dot = QLabel()
            dot.setFixedSize(8, 8)
            dot.setStyleSheet(f"background:{color}; border-radius:4px; border:none;")
            row1.addWidget(dot)
            chk = QCheckBox(label)
            chk.setChecked(label in ("Angle", "Cmd"))
            chk.setStyleSheet(f"QCheckBox {{ color: {color}; font-weight:600; font-size:12px; }}"
                              f"QCheckBox::indicator:checked {{ background-color:{color}; border-color:{color}; }}")
            chk.stateChanged.connect(self._apply_plot_visibility)
            row1.addWidget(chk)
            chk_refs.append(chk)
            self._main_trace_widgets.extend([dot, chk])
        self.chk_plot_angle, self.chk_plot_cmd, self.chk_plot_est, self.chk_plot_vel, self.chk_plot_pwr = chk_refs
        self.chk_plot_est.setToolTip("")

        vsep_motor = QFrame(); vsep_motor.setFrameShape(QFrame.VLine)
        vsep_motor.setStyleSheet(f"background-color:{C.separator}; max-width:1px; border:none;")
        vsep_motor.setFixedHeight(20)
        row1.addWidget(vsep_motor)
        self._motor_trace_separator = vsep_motor

        motor_trace_defs = [
            ("M-cur", "#30d158", "Show motor current overlay in Full Plots."),
            ("M-RPM", "#ff9f0a", "Show motor RPM overlay in Full Plots."),
            ("M-pos", "#64d2ff", "Show motor position overlay in Full Plots."),
        ]
        motor_chk_refs = []
        self._motor_trace_widgets = []
        for label, color, tip in motor_trace_defs:
            dot = QLabel()
            dot.setFixedSize(8, 8)
            dot.setStyleSheet(f"background:{color}; border-radius:4px; border:none;")
            row1.addWidget(dot)
            chk = QCheckBox(label)
            chk.setChecked(False)
            chk.setToolTip("")
            chk.setStyleSheet(
                f"QCheckBox {{ color: {color}; font-weight:600; font-size:12px; }}"
                f"QCheckBox::indicator:checked {{ background-color:{color}; border-color:{color}; }}"
            )
            chk.stateChanged.connect(self._apply_plot_visibility)
            row1.addWidget(chk)
            motor_chk_refs.append(chk)
            self._motor_trace_widgets.extend([dot, chk])
        self.chk_plot_mcur, self.chk_plot_mrpm, self.chk_plot_mpos = motor_chk_refs

        raw_data_note_tip = (
            "显示数据来源说明（当前 GUI 曲线）:\n"
            "1) Angle 曲线: 来自 Teensy BLE 上行 payload[5..8]，即 imu.LTx / imu.RTx。\n"
            "   imu.LTx/RTx = IMU Euler-X(AngleXLeft/Right) - 零偏(offL/offR)。\n"
            "2) Vel 曲线: 优先来自 payload[40..43]，即 imu.LTAVx / imu.RTAVx（deg/s）。\n"
            "3) 若 payload[40..51] 全 0，GUI 才回退到 d(angle)/dt 差分速度。\n"
            "4) GUI 不对 Angle/Vel 做 LPF/IIR/Butterworth 滤波。\n"
            "5) GUI 不再本地计算功率；Pwr 仅来自 Teensy/Pi 上报值。\n"
            "6) 这里“原始数据”指 IMU 模块输出值（可包含模块自身配置滤波），\n"
            "   不是 Teensy 的 LTx_filtered/RTx_filtered 控制链路。"
        )
        self.note_raw_data = QFrame()
        self.note_raw_data.setFixedSize(16, 16)
        self.note_raw_data.setToolTip("")
        self.note_raw_data.setStyleSheet(
            f"background:{C.fill}; border:1px solid {C.teal}; border-radius:4px;")
        row1.addWidget(self.note_raw_data)

        vsep1 = QFrame(); vsep1.setFrameShape(QFrame.VLine)
        vsep1.setStyleSheet(f"background-color:{C.separator}; max-width:1px; border:none;")
        vsep1.setFixedHeight(20)
        row1.addWidget(vsep1)

        self.btn_clear_buf = QPushButton("Clear")
        self.btn_clear_buf.setCursor(Qt.PointingHandCursor)
        self.btn_clear_buf.setFixedHeight(24)
        self.btn_clear_buf.setToolTip("")
        self.btn_clear_buf.clicked.connect(self._clear_buffers)
        row1.addWidget(self.btn_clear_buf)

        lbl_w = QLabel("Win:")
        lbl_w.setStyleSheet("font-size:12px; background:transparent;")
        lbl_w.setToolTip("")
        row1.addWidget(lbl_w)
        self.sb_win_size = QSpinBox()
        self.sb_win_size.setRange(50, 2000)
        self.sb_win_size.setValue(self.win_size)
        self.sb_win_size.setFixedWidth(70)
        self.sb_win_size.setFixedHeight(24)
        self.sb_win_size.setToolTip("")
        self.sb_win_size.valueChanged.connect(self._on_win_size_changed)
        row1.addWidget(self.sb_win_size)

        lbl_a = QLabel("Auto")
        lbl_a.setStyleSheet("font-size:12px; background:transparent;")
        lbl_a.setToolTip("")
        row1.addWidget(lbl_a)
        self.sw_auto_scroll = ToggleSwitch(checked=True, on_color=C.blue)
        self.sw_auto_scroll.setToolTip("")
        row1.addWidget(self.sw_auto_scroll)
        row1.addStretch(1)

        self.btn_plot_page = QPushButton("Motor Data")
        self.btn_plot_page.setCursor(Qt.PointingHandCursor)
        self.btn_plot_page.setFixedHeight(24)
        self.btn_plot_page.setToolTip("")
        self.btn_plot_page.clicked.connect(self._toggle_plot_page)
        row1.addWidget(self.btn_plot_page)

        self.btn_gait_view = QPushButton("Gait Analysis")
        self.btn_gait_view.setCheckable(True)
        self.btn_gait_view.setCursor(Qt.PointingHandCursor)
        self.btn_gait_view.setFixedHeight(24)
        self.btn_gait_view.setToolTip("")
        self.btn_gait_view.toggled.connect(self._toggle_gait_view)
        row1.addWidget(self.btn_gait_view)

        self._fx_mode = 0

        plot_card_vlay.addLayout(row1)

        row2 = QHBoxLayout(); row2.setSpacing(6)

        def _dir_btn(text, tip):
            b = QPushButton(text)
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(38, 24)
            b.setStyleSheet("font-size:11px; padding:2px 6px;")
            b.setToolTip("")
            return b

        lbl_md = QLabel("Motor:")
        lbl_md.setStyleSheet("font-size:12px; background:transparent;")
        row2.addWidget(lbl_md)
        self.btn_toggle_L = _dir_btn("L+", "Real L direction (actuator only, plot sign unchanged)")
        self.btn_toggle_R = _dir_btn("R+", "Real R direction (actuator only, plot sign unchanged)")
        self.btn_toggle_L.clicked.connect(self._toggle_left_dir)
        self.btn_toggle_R.clicked.connect(self._toggle_right_dir)
        row2.addWidget(self.btn_toggle_L)
        row2.addWidget(self.btn_toggle_R)

        lbl_vis = QLabel("Visual:")
        lbl_vis.setStyleSheet("font-size:12px; background:transparent;")
        row2.addWidget(lbl_vis)
        self.btn_visual_L = _dir_btn("VL+", "Visual L torque sign (plot only)")
        self.btn_visual_R = _dir_btn("VR+", "Visual R torque sign (plot only)")
        self.btn_visual_L.clicked.connect(self._toggle_visual_L)
        self.btn_visual_R.clicked.connect(self._toggle_visual_R)
        row2.addWidget(self.btn_visual_L)
        row2.addWidget(self.btn_visual_R)

        self.badge_original = PillBadge("Original", C.green)
        row2.addWidget(self.badge_original)

        lbl_data_src = QLabel("Data:")
        lbl_data_src.setStyleSheet("font-size:12px; background:transparent;")
        lbl_data_src.setToolTip("")
        row2.addWidget(lbl_data_src)
        self.cmb_signal_source = QComboBox()
        self.cmb_signal_source.addItems(["Auto", "Raw", "Sync"])
        self.cmb_signal_source.setCurrentText("Auto")
        self.cmb_signal_source.setFixedWidth(76)
        self.cmb_signal_source.setFixedHeight(24)
        self.cmb_signal_source.setToolTip("")
        self._setup_combo(self.cmb_signal_source)
        self.cmb_signal_source.currentTextChanged.connect(self._on_signal_source_changed)
        row2.addWidget(self.cmb_signal_source)

        lbl_pwr_src = QLabel("Power:")
        lbl_pwr_src.setStyleSheet("font-size:12px; background:transparent;")
        lbl_pwr_src.setToolTip("")
        row2.addWidget(lbl_pwr_src)
        self.cmb_power_source = QComboBox()
        self.cmb_power_source.addItem("Auto", "Auto")
        self.cmb_power_source.addItem("Physical (Teensy)", "Physical")
        self.cmb_power_source.addItem("Control (Pi)", "Control")
        self.cmb_power_source.setCurrentIndex(0)
        self.cmb_power_source.setFixedWidth(146)
        self.cmb_power_source.setFixedHeight(24)
        self.cmb_power_source.setToolTip("")
        self._setup_combo(self.cmb_power_source)
        self.cmb_power_source.currentIndexChanged.connect(self._on_power_source_changed)
        row2.addWidget(self.cmb_power_source)

        vsep_cap = QFrame(); vsep_cap.setFrameShape(QFrame.VLine)
        vsep_cap.setStyleSheet(f"background-color:{C.separator}; max-width:1px; border:none;")
        vsep_cap.setFixedHeight(20)
        row2.addWidget(vsep_cap)

        self.btn_screenshot = QPushButton("Screenshot")
        self.btn_screenshot.setCursor(Qt.PointingHandCursor)
        self.btn_screenshot.setFixedHeight(26)
        self.btn_screenshot.setStyleSheet(f"""
            QPushButton {{
                font-size:11px; padding:2px 10px; font-weight:600;
                background-color:{C.teal}; color:white;
                border:none; border-radius:8px;
            }}
            QPushButton:hover {{ background-color:#4ab8ea; }}
        """)
        self.btn_screenshot.setToolTip("")
        self.btn_screenshot.clicked.connect(self._take_screenshot)
        row2.addWidget(self.btn_screenshot)

        self.btn_record = QPushButton("Record")
        self.btn_record.setCursor(Qt.PointingHandCursor)
        self.btn_record.setFixedHeight(26)
        self._apply_record_idle_style()
        self.btn_record.setToolTip("")
        self.btn_record.clicked.connect(self._toggle_recording)
        row2.addWidget(self.btn_record)

        row2.addStretch(1)
        plot_card_vlay.addLayout(row2)

        replay_row = QHBoxLayout(); replay_row.setSpacing(6)
        replay_row.setContentsMargins(0, 0, 0, 0)
        lbl_replay = QLabel("Replay:")
        lbl_replay.setStyleSheet("color:#8e8e93; font-size:11px;")
        replay_row.addWidget(lbl_replay)

        self.btn_replay_load = QPushButton("Load CSV")
        self.btn_replay_load.setCursor(Qt.PointingHandCursor)
        self.btn_replay_load.setFixedHeight(26)
        self.btn_replay_load.setStyleSheet(
            "font-size:11px; padding:2px 8px; font-weight:600;")
        self.btn_replay_load.setToolTip("")
        self.btn_replay_load.clicked.connect(self._on_load_replay_csv)
        replay_row.addWidget(self.btn_replay_load)

        self.btn_replay_pause = QPushButton("Pause")
        self.btn_replay_pause.setCursor(Qt.PointingHandCursor)
        self.btn_replay_pause.setCheckable(True)
        self.btn_replay_pause.setFixedHeight(26)
        self.btn_replay_pause.setEnabled(False)
        self.btn_replay_pause.setStyleSheet(
            "font-size:11px; padding:2px 8px; font-weight:600;")
        self.btn_replay_pause.setToolTip("")
        self.btn_replay_pause.toggled.connect(self._on_replay_pause_toggled)
        replay_row.addWidget(self.btn_replay_pause)

        self.cmb_replay_speed = QComboBox()
        self.cmb_replay_speed.addItems(["0.2x", "0.5x", "1x", "2x", "4x", "8x"])
        self.cmb_replay_speed.setCurrentText("1x")
        self.cmb_replay_speed.setFixedWidth(70)
        self.cmb_replay_speed.setFixedHeight(24)
        self.cmb_replay_speed.setToolTip("")
        self._setup_combo(self.cmb_replay_speed)
        self.cmb_replay_speed.currentIndexChanged.connect(self._on_replay_speed_changed)
        replay_row.addWidget(self.cmb_replay_speed)

        self.btn_replay_rw = QPushButton("<<5s")
        self.btn_replay_rw.setCursor(Qt.PointingHandCursor)
        self.btn_replay_rw.setFixedHeight(26)
        self.btn_replay_rw.setEnabled(False)
        self.btn_replay_rw.setStyleSheet(
            "font-size:11px; padding:2px 8px; font-weight:600;")
        self.btn_replay_rw.setToolTip("")
        self.btn_replay_rw.clicked.connect(self._on_replay_rewind)
        replay_row.addWidget(self.btn_replay_rw)

        self.btn_replay_ff = QPushButton(">>5s")
        self.btn_replay_ff.setCursor(Qt.PointingHandCursor)
        self.btn_replay_ff.setFixedHeight(26)
        self.btn_replay_ff.setEnabled(False)
        self.btn_replay_ff.setStyleSheet(
            "font-size:11px; padding:2px 8px; font-weight:600;")
        self.btn_replay_ff.setToolTip("")
        self.btn_replay_ff.clicked.connect(self._on_replay_fast_forward)
        replay_row.addWidget(self.btn_replay_ff)

        self.btn_replay_stop = QPushButton("Stop")
        self.btn_replay_stop.setCursor(Qt.PointingHandCursor)
        self.btn_replay_stop.setFixedHeight(26)
        self.btn_replay_stop.setEnabled(False)
        self.btn_replay_stop.setStyleSheet(
            "font-size:11px; padding:2px 8px; font-weight:600;")
        self.btn_replay_stop.setToolTip("")
        self.btn_replay_stop.clicked.connect(self._on_replay_stop_clicked)
        replay_row.addWidget(self.btn_replay_stop)

        replay_row.addStretch(1)
        plot_card_vlay.addLayout(replay_row)

        row3 = QHBoxLayout(); row3.setSpacing(8)
        self.lbl_replay_progress_cur = QLabel("--:--")
        self.lbl_replay_progress_cur.setStyleSheet(
            f"font-size:11px; color:{C.text2}; background:transparent; min-width:56px;")
        self.lbl_replay_progress_cur.setToolTip("")
        row3.addWidget(self.lbl_replay_progress_cur)

        self.sld_replay_progress = QSlider(Qt.Horizontal)
        self.sld_replay_progress.setRange(0, REPLAY_PROGRESS_STEPS)
        self.sld_replay_progress.setValue(0)
        self.sld_replay_progress.setEnabled(False)
        self.sld_replay_progress.setToolTip("")
        self.sld_replay_progress.sliderPressed.connect(self._on_replay_slider_pressed)
        self.sld_replay_progress.sliderReleased.connect(self._on_replay_slider_released)
        self.sld_replay_progress.sliderMoved.connect(self._on_replay_slider_moved)
        row3.addWidget(self.sld_replay_progress, 1)

        self.lbl_replay_progress_total = QLabel("/ --:--")
        self.lbl_replay_progress_total.setStyleSheet(
            f"font-size:11px; color:{C.text2}; background:transparent; min-width:64px;")
        self.lbl_replay_progress_total.setToolTip("")
        row3.addWidget(self.lbl_replay_progress_total)

        self.lbl_replay_progress_rows = QLabel("[--/--]")
        self.lbl_replay_progress_rows.setStyleSheet(
            f"font-size:11px; color:{C.text2}; background:transparent;")
        self.lbl_replay_progress_rows.setToolTip("")
        row3.addWidget(self.lbl_replay_progress_rows)

        plot_card_vlay.addLayout(row3)

        self._plot_card = plot_card
        self.right_root_layout.insertWidget(0, self._plot_card)

        hw_card = CardFrame()
        self._cards.append(hw_card)
        hw_lay = QVBoxLayout(hw_card)
        hw_lay.setContentsMargins(12, 10, 12, 10)
        hw_lay.setSpacing(6)

        hw_lay.addWidget(_make_section_label("HARDWARE"))

        # IMU row
        imu_row = QHBoxLayout()
        self.btn_imu_init = QPushButton("IMU Init")
        self.btn_imu_init.setCursor(Qt.PointingHandCursor)
        self.btn_imu_init.setFixedHeight(28)
        self.btn_imu_init.clicked.connect(self._on_click_imu_init)
        imu_row.addWidget(self.btn_imu_init)

        self.lbl_imus = []
        for name in ["L", "R", "1", "2", "3", "4"]:
            lbl = QLabel(f"{name}:-")
            lbl.setStyleSheet(f"color:{C.text2}; font-size:11px; font-weight:500; background:transparent;")
            lbl.setFixedWidth(55)
            self.lbl_imus.append(lbl)
            imu_row.addWidget(lbl)
        imu_row.addStretch(1)
        hw_lay.addLayout(imu_row)

        # IMU battery row
        batt_row = QHBoxLayout()
        self.lbl_imu_batt_title = QLabel("Battery")
        self.lbl_imu_batt_title.setToolTip("")
        self.lbl_imu_batt_title.setStyleSheet(
            f"color:{C.text2}; font-size:11px; font-weight:600; background:transparent;"
        )
        self.lbl_imu_batt_title.setFixedWidth(76)
        batt_row.addWidget(self.lbl_imu_batt_title)
        self.lbl_imu_batts = []
        for name in ["L", "R", "1", "2", "3", "4"]:
            lbl = QLabel(f"{name}:--")
            lbl.setToolTip("")
            lbl.setStyleSheet(f"color:{C.text2}; font-size:11px; font-weight:500; background:transparent;")
            lbl.setFixedWidth(55)
            self.lbl_imu_batts.append(lbl)
            batt_row.addWidget(lbl)
        batt_row.addStretch(1)
        hw_lay.addLayout(batt_row)

        # Motor row
        motor_row = QHBoxLayout()
        self.btn_motor_init = QPushButton("Motor Init")
        self.btn_motor_init.setCursor(Qt.PointingHandCursor)
        self.btn_motor_init.setFixedHeight(28)
        self.btn_motor_init.setToolTip("")
        self.btn_motor_init.clicked.connect(self._on_click_motor_init)
        motor_row.addWidget(self.btn_motor_init)

        lbl_brand = QLabel("Brand:")
        lbl_brand.setToolTip("")
        motor_row.addWidget(lbl_brand)
        self.cmb_motor_brand = QComboBox()
        self.cmb_motor_brand.addItems(["SIG", "TMOTOR"])
        self.cmb_motor_brand.setCurrentIndex(1)  # default TMOTOR
        self.cmb_motor_brand.setFixedWidth(116)
        self.cmb_motor_brand.setToolTip("")
        self._setup_combo(self.cmb_motor_brand)
        self.cmb_motor_brand.currentIndexChanged.connect(self._on_brand_changed)
        motor_row.addWidget(self.cmb_motor_brand)

        self.btn_brand_apply = QPushButton("Apply SIG")
        self.btn_brand_apply.setCursor(Qt.PointingHandCursor)
        self.btn_brand_apply.setFixedHeight(28)
        self.btn_brand_apply.setToolTip("")
        self.btn_brand_apply.clicked.connect(self._on_brand_confirm)
        motor_row.addWidget(self.btn_brand_apply)

        self.badge_brand = PillBadge("Current:-", C.fill)
        self.badge_brand.setToolTip("")
        motor_row.addWidget(self.badge_brand)
        self.lbl_temp_L = QLabel("")
        self.lbl_temp_L.setStyleSheet(f"color:{C.text2}; font-size:11px; background:transparent;")
        self.lbl_temp_R = QLabel("")
        self.lbl_temp_R.setStyleSheet(f"color:{C.text2}; font-size:11px; background:transparent;")
        motor_row.addWidget(self.lbl_temp_L)
        motor_row.addWidget(self.lbl_temp_R)
        motor_row.addStretch(1)
        hw_lay.addLayout(motor_row)

        # SD status
        sd_row = QHBoxLayout()
        self.badge_sd = PillBadge("SD: -", C.fill)
        sd_row.addWidget(self.badge_sd)
        sd_row.addStretch(1)
        hw_lay.addLayout(sd_row)

        left.addWidget(hw_card)

        readout_card = CardFrame()
        self._cards.append(readout_card)
        readout_grid = QGridLayout(readout_card)
        readout_grid.setContentsMargins(12, 8, 12, 8)
        readout_grid.setSpacing(4)

        def _ro_lbl(txt, color, size=13, bold=False):
            l = QLabel(txt)
            w = 700 if bold else 400
            l.setStyleSheet(f"font-size:{size}px; font-weight:{w}; background:transparent; color:{color};")
            return l

        self.lbl_Lang = _ro_lbl("L: 0.0 deg", '#34c759', 13, True)
        self.lbl_Rang = _ro_lbl("R: 0.0 deg", '#34c759', 13, True)
        self.lbl_Lcmd = _ro_lbl("L cmd: 0.0 Nm", '#007aff')
        self.lbl_Rcmd = _ro_lbl("R cmd: 0.0 Nm", '#007aff')
        self.lbl_Ltau = _ro_lbl("L est: 0.0 Nm", '#ff3b30')
        self.lbl_Rtau = _ro_lbl("R est: 0.0 Nm", '#ff3b30')
        _est_tooltip = (
            "实测力矩 (est) — 来自 Teensy MotorIO::get_torque_meas()\n"
            "\n"
            "SIG 侧: 带符号. 来自 ODrive 的 torque_measured_Nm × gear_ratio.\n"
            "\n"
            "TMOTOR 侧: 仅幅值 (绝对值), 不代表方向. 原因: VESC 伺服模式\n"
            "0x29 帧的 'Iq' 字段符号实测不可靠 — 2026-05-13 锁轴阶跃测试\n"
            "(±1.0/±0.5 Nm 4 个段, spd≈0):\n"
            "  +1.0 Nm: cur 100% 为正 (✓)\n"
            "  -1.0 Nm: cur 100% 为正 (✗, 与 cmd 反号)\n"
            "  ±0.5 Nm: 主峰符号匹配 cmd, 但 ~20-25% 样本符号相反 (双峰)\n"
            "如需 TMOTOR 侧的方向, 请参照 Cmd 的符号.\n"
            "详见 Docs/CHANGELOG.md (2026-05-13 调查记录)."
        )
        self.lbl_Ltau.setToolTip("")
        self.lbl_Rtau.setToolTip("")
        self.lbl_Lpwr = _ro_lbl("L pwr: 0.0 W", '#af52de')
        self.lbl_Rpwr = _ro_lbl("R pwr: 0.0 W", '#af52de')

        readout_grid.addWidget(self.lbl_Lang, 0, 0)
        readout_grid.addWidget(self.lbl_Rang, 0, 1)
        readout_grid.addWidget(self.lbl_Lcmd, 1, 0)
        readout_grid.addWidget(self.lbl_Rcmd, 1, 1)
        readout_grid.addWidget(self.lbl_Ltau, 2, 0)
        readout_grid.addWidget(self.lbl_Rtau, 2, 1)
        readout_grid.addWidget(self.lbl_Lpwr, 3, 0)
        readout_grid.addWidget(self.lbl_Rpwr, 3, 1)

        left.addWidget(readout_card)
        left.addStretch(1)

        self.lbl_status = QLabel("Ready")
        self.lbl_status.setStyleSheet(f"""
            color: {C.text2};
            font-size: 11px;
            padding: 4px 0;
            background: transparent;
        """)
        left.addWidget(self.lbl_status)

        self.plot_layout = self.plot_page_main_lay

    def _setup_combo(self, combo: QComboBox):

        combo.setView(QListView(combo))
        self._combo_boxes.append(combo)

    def _refresh_ports(self):
        self._port_infos = list_available_port_infos()
        ports = [p["device"] for p in self._port_infos]
        selected = self.cmb_port.currentText()
        self.cmb_port.blockSignals(True)
        self.cmb_port.clear()
        if ports:
            self.cmb_port.addItems(ports)
            idx = self.cmb_port.findText(selected)
            self.cmb_port.setCurrentIndex(idx if idx >= 0 else 0)
        self.cmb_port.blockSignals(False)
        self._last_port_scan = time.time()
        return len(ports)

    def _score_auto_connect_port(self, info):
        dev = str(info.get("device", "") or "")
        dev_l = dev.lower()
        desc_l = str(info.get("description", "") or "").lower()
        mfg_l = str(info.get("manufacturer", "") or "").lower()
        hwid_l = str(info.get("hwid", "") or "").lower()
        blob = " ".join((desc_l, mfg_l, hwid_l))

        score = 0
        if info.get("vid") in AUTO_CONNECT_ADAFRUIT_VIDS:
            score += 120
        if "adafruit" in blob:
            score += 120
        if dev == self._last_connected_port and dev:
            score += 200
        if dev == self._last_auto_connect_port and dev:
            score += 40
        if "usbmodem" in dev_l:
            score += 15
        if "usbserial" in dev_l:
            score += 8

        if ("bluetooth" in dev_l) or ("bluetooth" in blob):
            score -= 60
        return score

    def _pick_auto_connect_port(self):
        if not self._port_infos:
            return ""
        best_port = ""
        best_score = -10**9
        for info in self._port_infos:
            dev = str(info.get("device", "") or "")
            if not dev:
                continue
            score = self._score_auto_connect_port(info)
            if score > best_score:
                best_score = score
                best_port = dev

        return best_port if best_score >= 12 else ""

    def _on_refresh_ports_clicked(self):
        n_ports = self._refresh_ports()
        self.lbl_status.setText(f"Ports refreshed ({n_ports})")

    def _set_pi_rl_remote_buttons_enabled(self, enabled):
        for btn_name in (
            "btn_pi_rl_start_legdcp",
            "btn_pi_rl_start_pd",
            "btn_pi_rl_start_pf",
            "btn_pi_rl_start_myo1966",
            "btn_pi_rl_start_myo2293",
            "btn_pi_rl_stop",
        ):
            btn = getattr(self, btn_name, None)
            if btn is not None:
                btn.setEnabled(bool(enabled))

    def _set_pi_rl_remote_state(self, text, color=None, force=False):
        if not hasattr(self, "lbl_pi_rl_remote_state"):
            return
        if color is None:
            color = C.text2
        sig = (str(text), str(color))
        if (not force) and sig == self._pi_rl_remote_status_sig:
            return
        self._pi_rl_remote_status_sig = sig
        self.lbl_pi_rl_remote_state.setStyleSheet(
            f"color:{color}; font-size:11px; background:transparent; padding-top:1px;"
        )
        self.lbl_pi_rl_remote_state.setText(str(text))

    def _infer_pi_rl_remote_color(self, text):
        t = (text or "").lower()
        if "running" in t:
            if ("traceback" in t) or ("error" in t) or ("failed" in t):
                return C.orange
            return C.green
        if ("error" in t) or ("failed" in t):
            return C.red
        if ("starting" in t) or ("stopping" in t) or ("unknown" in t):
            return C.orange
        return C.text2

    def _app_user_config_dir(self):
        home = os.path.expanduser("~")
        if sys.platform == "darwin":
            return os.path.join(home, "Library", "Application Support", "HipExoController")
        if os.name == "nt":
            base = os.environ.get("APPDATA") or os.path.join(home, "AppData", "Roaming")
            return os.path.join(base, "HipExoController")
        return os.path.join(home, ".config", "HipExoController")

    def _legacy_rpi_profile_conf_path(self):
        return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "tools", "rpi_profiles.conf"))

    def _rpi_profile_conf_path(self):
        return os.path.join(self._app_user_config_dir(), "rpi_profiles.conf")

    def _ensure_rpi_profile_store(self):
        cfg_dir = self._app_user_config_dir()
        cfg_path = self._rpi_profile_conf_path()
        try:
            os.makedirs(cfg_dir, exist_ok=True)
        except Exception as exc:
            return False, f"cannot create config dir: {cfg_dir} ({exc})"

        if os.path.isfile(cfg_path):
            return True, None

        legacy = self._legacy_rpi_profile_conf_path()
        try:
            if os.path.isfile(legacy):
                shutil.copy2(legacy, cfg_path)
            else:
                with open(cfg_path, "w", encoding="utf-8") as f:
                    f.write("[active]\n")
                    f.write("profile = \n")
        except Exception as exc:
            return False, f"cannot initialize profile file: {cfg_path} ({exc})"
        return True, None

    def _load_rpi_profiles_cfg(self):
        ok, err = self._ensure_rpi_profile_store()
        if not ok:
            return None, err
        cfg_path = self._rpi_profile_conf_path()
        cfg = configparser.ConfigParser()
        try:
            cfg.read(cfg_path, encoding="utf-8")
        except Exception as exc:
            return None, f"failed to read profile config: {exc}"
        if not cfg.has_section("active"):
            cfg.add_section("active")
            cfg.set("active", "profile", "")
        return cfg, None

    def _save_rpi_profiles_cfg(self, cfg):
        cfg_path = self._rpi_profile_conf_path()
        try:
            os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
            with open(cfg_path, "w", encoding="utf-8") as f:
                cfg.write(f)
        except Exception as exc:
            return False, f"failed to write profile config: {exc}"
        return True, None

    @staticmethod
    def _profile_section_names(cfg):
        return [s for s in cfg.sections() if s.lower() != "active"]

    @staticmethod
    def _active_profile_name(cfg):
        if cfg.has_section("active"):
            return (cfg.get("active", "profile", fallback="") or "").strip()
        return ""

    def _set_active_profile_name(self, profile_name):
        cfg, err = self._load_rpi_profiles_cfg()
        if err:
            return False, err
        if not cfg.has_section("active"):
            cfg.add_section("active")
        cfg.set("active", "profile", str(profile_name or "").strip())
        return self._save_rpi_profiles_cfg(cfg)

    def _reload_pi_profiles_ui(self, select_name=None):
        if not hasattr(self, "cmb_pi_profile"):
            return
        cfg, err = self._load_rpi_profiles_cfg()
        self.cmb_pi_profile.blockSignals(True)
        self.cmb_pi_profile.clear()
        if err:
            self.cmb_pi_profile.addItem("Config Error", "")
            self.cmb_pi_profile.blockSignals(False)
            self._set_pi_rl_remote_state(f"Pi RL Remote: {err}", C.red, force=True)
            return

        names = self._profile_section_names(cfg)
        active = self._active_profile_name(cfg)
        if not names:
            self.cmb_pi_profile.addItem("Not Configured", "")
            self.cmb_pi_profile.blockSignals(False)
            self._set_pi_rl_remote_state(
                "Pi RL Remote: Not Configured (click Configure Pi...)",
                C.orange,
                force=True,
            )
            return

        names_sorted = sorted(names)
        for n in names_sorted:
            self.cmb_pi_profile.addItem(n, n)
        target = (select_name or active or names_sorted[0]).strip()
        idx = self.cmb_pi_profile.findData(target)
        if idx < 0:
            idx = 0
            target = str(self.cmb_pi_profile.itemData(0) or self.cmb_pi_profile.itemText(0))
        self.cmb_pi_profile.setCurrentIndex(idx)
        self.cmb_pi_profile.blockSignals(False)

        self._set_active_profile_name(target)

        self._reset_pi_login_indicator(reason="profiles reloaded")

        QTimer.singleShot(50, lambda: self._kick_pi_login_probe(reason="auto on reload"))

    def _on_pi_profile_changed(self, _idx):
        if not hasattr(self, "cmb_pi_profile"):
            return
        profile_name = (self.cmb_pi_profile.currentData() or "").strip()
        if not profile_name:
            return
        self._set_active_profile_name(profile_name)

        self._reset_pi_login_indicator(reason="profile changed")
        self._kick_pi_login_probe(reason="auto")

    def _on_configure_pi_clicked(self, _checked=False, auto_prompt=False):
        cfg, err = self._load_rpi_profiles_cfg()
        if err:
            self._set_pi_rl_remote_state(f"Pi RL Remote: {err}", C.red, force=True)
            QMessageBox.warning(self, "Configure Pi", f"Failed to load profile config:\n{err}")
            return False

        dlg = QDialog(self)
        dlg.setWindowTitle("Configure Pi Profiles")
        dlg.setModal(True)
        dlg.resize(720, 430)

        lay = QVBoxLayout(dlg)
        path_label = QLabel(f"Profile store: {self._rpi_profile_conf_path()}")
        path_label.setWordWrap(True)
        path_label.setStyleSheet(f"color:{C.text2}; font-size:11px;")
        path_label.setToolTip("")
        lay.addWidget(path_label)

        profile_sel_row = QHBoxLayout()
        lbl_profile = QLabel("Profile")
        lbl_profile.setToolTip("")
        profile_sel_row.addWidget(lbl_profile)
        cmb_profiles = QComboBox()
        cmb_profiles.setView(QListView(cmb_profiles))
        cmb_profiles.setToolTip("")
        profile_sel_row.addWidget(cmb_profiles, 1)
        btn_new = QPushButton("New")
        btn_new.setToolTip("")
        btn_delete = QPushButton("Delete")
        btn_delete.setToolTip("")
        profile_sel_row.addWidget(btn_new)
        profile_sel_row.addWidget(btn_delete)
        lay.addLayout(profile_sel_row)

        form = QFormLayout()
        le_name = QLineEdit()
        le_name.setPlaceholderText("e.g. lab-pi5")
        le_name.setToolTip("")
        le_host = QLineEdit()
        le_host.setPlaceholderText("e.g. 192.168.1.50")
        le_host.setToolTip("")
        sb_port = QSpinBox()
        sb_port.setRange(1, 65535)
        sb_port.setValue(22)
        sb_port.setToolTip("")
        le_user = QLineEdit()
        le_user.setPlaceholderText("e.g. pi")
        le_user.setToolTip("")
        le_remote_dir = QLineEdit()
        le_remote_dir.setPlaceholderText("e.g. ~/Desktop/RPi_Unified")
        le_remote_dir.setToolTip("")

        auth_row = QHBoxLayout()
        cmb_auth = QComboBox()
        cmb_auth.setView(QListView(cmb_auth))
        cmb_auth.addItem("SSH Key", "key")
        cmb_auth.addItem("Password", "password")
        cmb_auth.setToolTip("")
        auth_row.addWidget(cmb_auth, 1)
        chk_set_active = QCheckBox("Set as active profile")
        chk_set_active.setChecked(True)
        chk_set_active.setToolTip("")
        auth_row.addWidget(chk_set_active, 0)

        identity_row = QHBoxLayout()
        le_identity = QLineEdit()
        le_identity.setPlaceholderText("e.g. ~/.ssh/id_ed25519")
        le_identity.setToolTip("")
        btn_browse_id = QPushButton("Browse...")
        btn_browse_id.setToolTip("")
        identity_row.addWidget(le_identity, 1)
        identity_row.addWidget(btn_browse_id, 0)

        le_password = QLineEdit()
        le_password.setEchoMode(QLineEdit.Password)
        le_password.setPlaceholderText("Optional (requires sshpass on local machine)")
        le_password.setToolTip("")

        lbl_name = QLabel("Profile Name")
        lbl_name.setToolTip("")
        lbl_host = QLabel("Host")
        lbl_host.setToolTip("")
        lbl_port = QLabel("Port")
        lbl_port.setToolTip("")
        lbl_user = QLabel("User")
        lbl_user.setToolTip("")
        lbl_remote_dir = QLabel("Remote Dir")
        lbl_remote_dir.setToolTip("")
        lbl_auth = QLabel("Auth")
        lbl_auth.setToolTip("")
        lbl_identity = QLabel("Identity File")
        lbl_identity.setToolTip("")
        lbl_password = QLabel("Password")
        lbl_password.setToolTip("")

        form.addRow(lbl_name, le_name)
        form.addRow(lbl_host, le_host)
        form.addRow(lbl_port, sb_port)
        form.addRow(lbl_user, le_user)
        form.addRow(lbl_remote_dir, le_remote_dir)
        form.addRow(lbl_auth, auth_row)
        form.addRow(lbl_identity, identity_row)
        form.addRow(lbl_password, le_password)
        lay.addLayout(form)

        info = QLabel(
            "Start/Stop Pi RL uses local SSH from this GUI app. "
            "Keep at least one valid profile configured."
        )
        info.setWordWrap(True)
        info.setStyleSheet(f"color:{C.text2}; font-size:11px;")
        info.setToolTip("")
        lay.addWidget(info)

        action_row = QHBoxLayout()
        btn_save = QPushButton("Save Profile")
        btn_save.setToolTip("")
        btn_save.setStyleSheet(
            f"background-color:{C.blue}; color:white; font-weight:600; border-radius:8px; padding:6px 14px;"
        )
        action_row.addWidget(btn_save)
        action_row.addStretch(1)
        btn_close = QPushButton("Close")
        btn_close.setToolTip("")
        btn_close.clicked.connect(dlg.accept)
        action_row.addWidget(btn_close)
        lay.addLayout(action_row)

        new_tag = "__new__"

        def _apply_auth_mode_ui():
            mode = str(cmb_auth.currentData() or "key")
            use_key = (mode == "key")
            le_identity.setEnabled(use_key)
            btn_browse_id.setEnabled(use_key)
            le_password.setEnabled(not use_key)

        def _clear_form_defaults():
            le_name.clear()
            le_host.clear()
            sb_port.setValue(22)
            le_user.clear()
            le_remote_dir.setText("~/Desktop/RPi_Unified")
            cmb_auth.setCurrentIndex(0)
            le_identity.clear()
            le_password.clear()
            chk_set_active.setChecked(True)
            _apply_auth_mode_ui()

        def _populate_from_profile(profile_name):
            if not profile_name or (not cfg.has_section(profile_name)):
                _clear_form_defaults()
                btn_delete.setEnabled(False)
                return
            sec = cfg[profile_name]
            le_name.setText(profile_name)
            le_host.setText((sec.get("host") or "").strip())
            try:
                port_v = int((sec.get("port") or "22").strip())
            except Exception:
                port_v = 22
            sb_port.setValue(max(1, min(65535, port_v)))
            le_user.setText((sec.get("user") or "").strip())
            le_remote_dir.setText((sec.get("remote_dir") or "").strip())
            identity_file = (sec.get("identity_file") or "").strip()
            password = (sec.get("password") or "").strip()
            if password and (not identity_file):
                cmb_auth.setCurrentIndex(1)
            else:
                cmb_auth.setCurrentIndex(0)
            le_identity.setText(identity_file)
            le_password.setText(password)
            chk_set_active.setChecked(self._active_profile_name(cfg) == profile_name)
            _apply_auth_mode_ui()
            btn_delete.setEnabled(True)

        def _refresh_profiles_combo(select_name=""):
            names = sorted(self._profile_section_names(cfg))
            cmb_profiles.blockSignals(True)
            cmb_profiles.clear()
            for nm in names:
                cmb_profiles.addItem(nm, nm)
            cmb_profiles.addItem("New Profile...", new_tag)
            target = (select_name or "").strip()
            if not target:
                target = self._active_profile_name(cfg)
            idx = cmb_profiles.findData(target)
            if idx < 0:
                idx = cmb_profiles.findData(new_tag) if not names else 0
            cmb_profiles.setCurrentIndex(max(0, idx))
            cmb_profiles.blockSignals(False)
            current = str(cmb_profiles.currentData() or "")
            _populate_from_profile("" if current == new_tag else current)

        def _current_selected_profile():
            sel = str(cmb_profiles.currentData() or "").strip()
            if sel == new_tag:
                return ""
            return sel

        def _collect_profile_from_form(for_save=True):
            profile_name = le_name.text().strip()
            if for_save and (not profile_name):
                return None, "profile name is required"
            if profile_name.lower() == "active":
                return None, "profile name 'active' is reserved"
            sec_map = {
                "host": le_host.text().strip(),
                "user": le_user.text().strip(),
                "remote_dir": le_remote_dir.text().strip(),
                "port": str(int(sb_port.value())),
                "identity_file": le_identity.text().strip() if (str(cmb_auth.currentData() or "key") == "key") else "",
                "password": le_password.text().strip() if (str(cmb_auth.currentData() or "key") == "password") else "",
            }
            parsed, parse_err = self._validate_profile_entry(profile_name, sec_map, validate_identity=False)
            if parse_err:
                return None, parse_err
            auth_mode = str(cmb_auth.currentData() or "key")
            if auth_mode == "key" and parsed.get("identity_file"):
                id_path = str(parsed.get("identity_file"))
                if not os.path.isfile(id_path):
                    return None, f"identity_file not found: {id_path}"
            return parsed, None

        def _save_profile():
            parsed, parse_err = _collect_profile_from_form(for_save=True)
            if parse_err:
                QMessageBox.warning(dlg, "Configure Pi", parse_err)
                return

            new_name = str(parsed["profile_name"]).strip()
            old_name = _current_selected_profile()
            if old_name and (old_name != new_name) and cfg.has_section(new_name):
                QMessageBox.warning(
                    dlg,
                    "Configure Pi",
                    f"profile '{new_name}' already exists. Choose another name.",
                )
                return

            if old_name and (old_name != new_name) and cfg.has_section(old_name):
                cfg.remove_section(old_name)
            if not cfg.has_section(new_name):
                cfg.add_section(new_name)
            sec = cfg[new_name]
            sec["host"] = str(parsed["host"])
            sec["port"] = str(int(parsed["port"]))
            sec["user"] = str(parsed["user"])
            sec["remote_dir"] = str(parsed["remote_dir"])
            if parsed.get("identity_file"):
                sec["identity_file"] = str(parsed["identity_file"])
                sec["password"] = ""
            else:
                sec["identity_file"] = ""
                sec["password"] = str(le_password.text().strip())

            if not cfg.has_section("active"):
                cfg.add_section("active")
            if chk_set_active.isChecked() or (not self._active_profile_name(cfg)):
                cfg.set("active", "profile", new_name)

            ok, save_err = self._save_rpi_profiles_cfg(cfg)
            if not ok:
                QMessageBox.warning(dlg, "Configure Pi", save_err or "failed to save profile")
                return
            _refresh_profiles_combo(select_name=new_name)
            self._reload_pi_profiles_ui(select_name=new_name)
            self._set_pi_rl_remote_state(
                f"Pi RL Remote: profile [{new_name}] saved",
                C.green,
                force=True,
            )

        def _delete_profile():
            profile_name = _current_selected_profile()
            if not profile_name:
                return
            reply = QMessageBox.question(
                dlg,
                "Delete Profile",
                f"Delete Pi profile '{profile_name}'?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            if reply != QMessageBox.Yes:
                return
            if cfg.has_section(profile_name):
                cfg.remove_section(profile_name)
            names = sorted(self._profile_section_names(cfg))
            if not cfg.has_section("active"):
                cfg.add_section("active")
            active_name = self._active_profile_name(cfg)
            if (not names) or (active_name == profile_name):
                cfg.set("active", "profile", names[0] if names else "")
            ok, save_err = self._save_rpi_profiles_cfg(cfg)
            if not ok:
                QMessageBox.warning(dlg, "Configure Pi", save_err or "failed to save profile")
                return
            next_name = names[0] if names else ""
            _refresh_profiles_combo(select_name=next_name)
            self._reload_pi_profiles_ui(select_name=next_name)
            self._set_pi_rl_remote_state(
                f"Pi RL Remote: profile [{profile_name}] deleted",
                C.orange,
                force=True,
            )

        def _on_profile_choice_changed(_idx):
            selected = str(cmb_profiles.currentData() or "")
            _populate_from_profile("" if selected == new_tag else selected)

        def _switch_to_new_profile():
            idx = cmb_profiles.findData(new_tag)
            if idx < 0:
                _refresh_profiles_combo(select_name="")
                idx = cmb_profiles.findData(new_tag)
            if idx >= 0:
                cmb_profiles.setCurrentIndex(idx)
                _clear_form_defaults()
                le_name.setFocus()

        def _browse_identity():
            path, _ = QFileDialog.getOpenFileName(
                dlg,
                "Select SSH private key",
                os.path.expanduser("~/.ssh"),
                "All Files (*)",
            )
            if path:
                le_identity.setText(path)

        cmb_auth.currentIndexChanged.connect(_apply_auth_mode_ui)
        cmb_profiles.currentIndexChanged.connect(_on_profile_choice_changed)
        btn_save.clicked.connect(_save_profile)
        btn_new.clicked.connect(_switch_to_new_profile)
        btn_delete.clicked.connect(_delete_profile)
        btn_browse_id.clicked.connect(_browse_identity)

        _refresh_profiles_combo()
        if auto_prompt and (not self._profile_section_names(cfg)):
            QMessageBox.information(
                dlg,
                "Configure Pi",
                "No Pi profile is configured yet.\nPlease create one to start RL remotely.",
            )
            _switch_to_new_profile()

        dlg.exec_()
        self._reload_pi_profiles_ui()

        profile, load_err = self._load_rpi_ssh_profile()
        return bool(profile and (load_err is None))

    def _validate_profile_entry(self, profile_name, sec, validate_identity=True):
        host = (sec.get("host") or "").strip()
        user = (sec.get("user") or "").strip()
        remote_dir = (sec.get("remote_dir") or "").strip()
        password = (sec.get("password") or "").strip()
        port_txt = (sec.get("port") or "22").strip()
        identity_file = (sec.get("identity_file") or "").strip()

        if not host or not user or not remote_dir:
            return None, f"profile [{profile_name}] missing host/user/remote_dir"
        try:
            port = int(port_txt)
        except ValueError:
            return None, f"profile [{profile_name}] invalid port: {port_txt}"
        if not (1 <= port <= 65535):
            return None, f"profile [{profile_name}] port out of range: {port}"
        if identity_file:
            identity_file = os.path.expanduser(identity_file)
            if validate_identity and (not os.path.isfile(identity_file)):
                return None, f"profile [{profile_name}] identity_file not found: {identity_file}"
        else:
            identity_file = None

        return {
            "profile_name": profile_name,
            "host": host,
            "user": user,
            "remote_dir": remote_dir,
            "password": password or None,
            "port": port,
            "identity_file": identity_file,
        }, None

    def _load_rpi_ssh_profile(self, profile_name=None):
        cfg, err = self._load_rpi_profiles_cfg()
        if err:
            return None, err

        names = self._profile_section_names(cfg)
        if not names:
            return None, "no Pi profile configured"

        if profile_name is None and hasattr(self, "cmb_pi_profile"):
            profile_name = (self.cmb_pi_profile.currentData() or "").strip()
        if not profile_name:
            profile_name = self._active_profile_name(cfg)
        if not profile_name or (not cfg.has_section(profile_name)):
            profile_name = names[0]

        sec = cfg[profile_name]
        return self._validate_profile_entry(profile_name, sec, validate_identity=True)

    def _build_ssh_command(self, remote_body, profile=None):
        if profile is None:
            profile, err = self._load_rpi_ssh_profile()
            if err:
                return None, None, err

        ssh_cmd = [
            "ssh",
            "-p", str(profile["port"]),
            "-o", "StrictHostKeyChecking=accept-new",
            "-o", "LogLevel=ERROR",
        ]
        if profile.get("identity_file"):
            ssh_cmd.extend(["-i", str(profile["identity_file"])])
        ssh_cmd.append(f"{profile['user']}@{profile['host']}")
        ssh_cmd.append(f"bash -lc {shlex.quote(remote_body)}")

        password = profile.get("password")
        if password:
            if shutil.which("sshpass") is None:
                return None, profile, "sshpass not found; install sshpass or use SSH key login"
            ssh_cmd = ["sshpass", "-p", str(password)] + ssh_cmd

        return ssh_cmd, profile, None

    def _dispatch_async_job(self, job_type, cmd, timeout_s=RPI_RL_SSH_TIMEOUT_S, meta=None):
        if meta is None:
            meta = {}
        job_id = int(self._async_job_next_id)
        self._async_job_next_id += 1
        self._async_job_active[job_id] = {"type": str(job_type), "meta": dict(meta)}

        def _worker():
            t0 = time.time()
            result = {
                "job_id": job_id,
                "type": str(job_type),
                "meta": dict(meta),
                "returncode": -999,
                "stdout": "",
                "stderr": "",
                "elapsed_s": 0.0,
            }
            try:
                proc = subprocess.run(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    timeout=float(timeout_s),
                    check=False,
                )
                result["returncode"] = int(proc.returncode)
                result["stdout"] = proc.stdout or ""
                result["stderr"] = proc.stderr or ""
            except subprocess.TimeoutExpired as exc:
                result["returncode"] = -124
                result["stdout"] = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
                result["stderr"] = (exc.stderr or "") if isinstance(exc.stderr, str) else "timeout"
            except Exception as exc:
                result["returncode"] = -999
                result["stderr"] = str(exc)
            result["elapsed_s"] = max(0.0, time.time() - t0)
            self._async_job_result_q.put(result)

        threading.Thread(target=_worker, daemon=True).start()
        return job_id

    @staticmethod
    def _first_nonempty_line(*texts):
        for txt in texts:
            if not txt:
                continue
            for ln in str(txt).splitlines():
                ln = ln.strip()
                if ln:
                    return ln
        return ""

    def _build_pi_rl_start_body(self, profile, nn_type):
        session_q = shlex.quote(self._pi_rl_tmux_session)
        remote_dir = str(profile["remote_dir"]).rstrip("/")
        remote_dir_q = shlex.quote(remote_dir)
        rl_script_q = shlex.quote(f"{remote_dir}/RL_controller_torch.py")
        nn_q = shlex.quote(str(nn_type))
        run_body = (
            f"cd {remote_dir_q} && "
            f"source ~/venvs/pytorch-env/bin/activate && "
            f"python RL_controller_torch.py --nn {nn_q}"
        )
        return (
            "set -e; "
            "if ! command -v tmux >/dev/null 2>&1; then echo '__ERR__:tmux not found'; exit 101; fi; "
            f"if [ ! -d {remote_dir_q} ]; then echo '__ERR__:remote_dir missing'; exit 102; fi; "
            f"if [ ! -f {rl_script_q} ]; then echo '__ERR__:RL_controller_torch.py missing'; exit 103; fi; "
            "if [ ! -f ~/venvs/pytorch-env/bin/activate ]; then echo '__ERR__:venv activate missing'; exit 104; fi; "
            f"tmux kill-session -t {session_q} 2>/dev/null || true; "
            f"tmux new-session -d -s {session_q} bash -lc {shlex.quote(run_body)}; "
            "sleep 0.25; "
            f"if tmux has-session -t {session_q} 2>/dev/null; then echo '__OK__:started'; else echo '__ERR__:tmux start failed'; exit 105; fi"
        )

    def _build_pi_rl_stop_body(self):
        session_q = shlex.quote(self._pi_rl_tmux_session)
        return f"tmux kill-session -t {session_q} 2>/dev/null || true; echo '__OK__:stopped'"

    def _build_pi_rl_poll_body(self):
        session_q = shlex.quote(self._pi_rl_tmux_session)
        return (

            "echo \"__MODEL__:$(head -n1 ~/.hipexo_active_model 2>/dev/null)\"; "
            f"if tmux has-session -t {session_q} 2>/dev/null; then "
            "echo '__STATE__:RUNNING'; "
            f"tmux capture-pane -pt {session_q} -S -120; "
            "else "
            "echo '__STATE__:STOPPED'; "
            "fi"
        )

    def _on_pi_rl_start_clicked(self, nn_type):
        if self._pi_rl_cmd_inflight:
            return
        nn_type = str(nn_type).strip()
        if nn_type not in (
            "lstm_leg_dcp", "lstm_pd", "pf_imu",
            "myoassist_1966080", "myoassist_2293760"
        ):
            self._set_pi_rl_remote_state(f"Pi RL Remote: unsupported nn '{nn_type}'", C.red, force=True)
            return

        if nn_type == "lstm_pd":
            self.sb_rl_scale.setValue(0.40)
            self._set_rl_delay_spinbox_value(200.0)
        elif nn_type == "lstm_leg_dcp":
            self.sb_rl_scale.setValue(1.00)
            self._set_rl_delay_spinbox_value(100.0)
        elif nn_type == "pf_imu":
            self.sb_rl_scale.setValue(1.00)
            self._set_rl_delay_spinbox_value(0.0)
        elif nn_type in ("myoassist_1966080", "myoassist_2293760"):
            self.sb_rl_scale.setValue(1.00)
            self._set_rl_delay_spinbox_value(0.0)
        self._update_rl_filter_state_label()
        profile, err = self._load_rpi_ssh_profile()
        if err and ("no pi profile configured" in str(err).lower()):
            self._set_pi_rl_remote_state(
                "Pi RL Remote: no profile configured, opening Configure Pi...",
                C.orange,
                force=True,
            )
            ok = self._on_configure_pi_clicked(auto_prompt=True)
            if ok:
                profile, err = self._load_rpi_ssh_profile()
        if err or profile is None:
            self._set_pi_rl_remote_state(f"Pi RL Remote: {err}", C.red, force=True)
            return
        ssh_cmd, profile, err = self._build_ssh_command(
            self._build_pi_rl_start_body(profile, nn_type),
            profile=profile,
        )
        if err:
            self._set_pi_rl_remote_state(f"Pi RL Remote: {err}", C.red, force=True)
            return

        self._pi_rl_cmd_inflight = True
        self._set_pi_rl_remote_buttons_enabled(False)
        self._set_pi_rl_remote_state(
            f"Pi RL Remote: starting {nn_type} on [{profile['profile_name']}]...",
            C.orange,
            force=True,
        )
        self._queue_align_event(f"pi_rl_start_req:{nn_type}")
        self._dispatch_async_job(
            "pi_rl_start",
            ssh_cmd,
            timeout_s=RPI_RL_SSH_TIMEOUT_S,
            meta={"nn_type": nn_type, "profile_name": profile["profile_name"]},
        )

    def _reset_pi_login_indicator(self, reason="reset"):
        if not hasattr(self, "dot_pi_login"):
            return
        self.dot_pi_login.set_state("idle")
        self.lbl_pi_login.setText("Login: not tested")
        self.lbl_pi_login.setStyleSheet(
            f"color:{C.text2}; font-size:11px; background:transparent;")
        self.lbl_pi_login.setToolTip("")
        self._pi_login_last_state = "idle"

    def _kick_pi_login_probe(self, reason="manual"):

        if not hasattr(self, "dot_pi_login"):
            return
        if getattr(self, "_pi_login_probe_in_flight", False):
            return
        profile, err = self._load_rpi_ssh_profile()
        if err or profile is None:
            self.dot_pi_login.set_state("error")
            self.lbl_pi_login.setText("Login: no profile")
            self.lbl_pi_login.setStyleSheet(
                f"color:{C.red}; font-size:11px; font-weight:600; "
                f"background:transparent;")
            self.lbl_pi_login.setToolTip("")
            self._pi_login_last_state = "error"
            return

        self._pi_login_probe_in_flight = True
        self.dot_pi_login.set_state("warning")
        self.lbl_pi_login.setText(
            f"Login: testing [{profile['profile_name']}] …")
        self.lbl_pi_login.setStyleSheet(
            f"color:{C.orange}; font-size:11px; font-weight:600; "
            f"background:transparent;")
        self.lbl_pi_login.setToolTip("")
        if hasattr(self, "btn_pi_test_login"):
            self.btn_pi_test_login.setEnabled(False)

        thread = _PiLoginProbeThread(profile, self)
        thread.finished_with_result.connect(
            lambda ok, lat, msg, name=profile['profile_name']:
                self._on_pi_login_probe_result(ok, lat, msg, name))
        thread.finished.connect(thread.deleteLater)
        self._pi_login_probe_thread = thread
        thread.start()

    def _on_pi_test_login_clicked(self):
        self._kick_pi_login_probe(reason="user clicked Test")

    def _on_pi_login_probe_result(self, ok, latency_s, message, profile_name):
        self._pi_login_probe_in_flight = False
        if hasattr(self, "btn_pi_test_login"):
            self.btn_pi_test_login.setEnabled(True)
        if not hasattr(self, "dot_pi_login"):
            return

        cur_name = ""
        if hasattr(self, "cmb_pi_profile"):
            cur_name = (self.cmb_pi_profile.currentData() or "").strip()
        if cur_name and profile_name and cur_name != profile_name:
            return

        if ok:
            self.dot_pi_login.set_state("connected")
            self.lbl_pi_login.setText(
                f"Login: ✓ OK ({latency_s*1000:.0f} ms)")
            self.lbl_pi_login.setStyleSheet(
                f"color:{C.green}; font-size:11px; font-weight:600; "
                f"background:transparent;")
            self.lbl_pi_login.setToolTip("")
            self._pi_login_last_state = "connected"
            self._queue_align_event(
                f"pi_login_probe:ok={profile_name} latency_ms="
                f"{int(latency_s*1000)}")
        else:
            self.dot_pi_login.set_state("error")
            self.lbl_pi_login.setText(f"Login: ✗ FAILED — {message[:60]}")
            self.lbl_pi_login.setStyleSheet(
                f"color:{C.red}; font-size:11px; font-weight:600; "
                f"background:transparent;")
            self.lbl_pi_login.setToolTip("")
            self._pi_login_last_state = "error"
            self._queue_align_event(
                f"pi_login_probe:err={profile_name} cause={message[:60]}")

    def _on_pi_pull_latest_clicked(self):

        if getattr(self, "_pi_pull_in_flight", False):
            return

        # fails.  Visible markers:

        self.btn_pi_pull_latest.setText("▶ Pulling…")
        self.btn_pi_pull_latest.setStyleSheet(
            f"font-size:11px; padding:2px 12px; font-weight:600;"
            f" background:{C.orange}; color:white; border-radius:4px;")
        self._set_pi_rl_remote_state(
            "Pi Tools: ▶ click registered → preparing SSH request…",
            C.orange, force=True)
        QApplication.processEvents()

        profile, err = self._load_rpi_ssh_profile()
        if err or profile is None:
            self._reset_pi_pull_button_style()
            self._set_pi_rl_remote_state(
                f"Pi Tools: ✗ {err or 'no profile'}", C.red, force=True)
            return
        local_dir = os.path.abspath(os.path.join(
            os.path.dirname(__file__), "..", "data_pi"))
        remote_dir = (profile.get("remote_dir") or "").rstrip("/")
        if not remote_dir:
            self._reset_pi_pull_button_style()
            self._set_pi_rl_remote_state(
                "Pi Tools: ✗ profile missing remote_dir", C.red, force=True)
            return

        self._pi_pull_in_flight = True
        self.btn_pi_pull_latest.setEnabled(False)
        self._set_pi_rl_remote_state(
            f"Pi Tools: ▶ request sent to [{profile['profile_name']}] "
            f"({profile['user']}@{profile['host']}:{profile['port']}) — "
            f"waiting for Pi…",
            C.orange, force=True)
        self._queue_align_event(
            f"pi_pull_latest:req profile={profile['profile_name']}")

        self._pi_pull_thread = _PullLatestCsvThread(profile, remote_dir, local_dir, self)
        self._pi_pull_thread.stage_changed.connect(self._on_pi_pull_latest_stage)
        self._pi_pull_thread.finished_with_result.connect(self._on_pi_pull_latest_finished)
        self._pi_pull_thread.finished.connect(self._pi_pull_thread.deleteLater)
        self._pi_pull_thread.start()

    def _on_pi_pull_latest_stage(self, stage_text):

        self._set_pi_rl_remote_state(
            f"Pi Tools: {stage_text}", C.orange, force=True)

        tag = stage_text.split(" ", 1)[0] if stage_text else "stage"
        self._queue_align_event(f"pi_pull_latest:stage={tag}")

    def _reset_pi_pull_button_style(self):
        self.btn_pi_pull_latest.setText("Pull Latest CSV")
        self.btn_pi_pull_latest.setStyleSheet(
            "font-size:11px; padding:2px 12px; font-weight:600;")
        self.btn_pi_pull_latest.setEnabled(True)

    def _on_pi_pull_latest_finished(self, ok, message, local_path):
        self._pi_pull_in_flight = False
        self._reset_pi_pull_button_style()
        if ok:
            # Strong success feedback:

            self._set_pi_rl_remote_state(
                f"Pi Tools: ✓ pulled {message}  →  {local_path}",
                C.green, force=True)
            self._queue_align_event(
                f"pi_pull_latest:ok={message} dst={local_path}")
            self._pi_last_pulled_path = local_path
            self.btn_pi_reveal_last.setEnabled(True)
            self.btn_pi_reveal_last.setToolTip("")

            self._reveal_in_finder(local_path)
        else:
            self._set_pi_rl_remote_state(
                f"Pi Tools: ✗ pull failed — {message}", C.red, force=True)
            self._queue_align_event(f"pi_pull_latest:err={message[:60]}")

    def _on_pi_reveal_last_clicked(self):
        path = getattr(self, "_pi_last_pulled_path", "") or ""
        if not path or not os.path.exists(path):
            self._set_pi_rl_remote_state(
                "Pi Tools: ✗ last pulled file no longer exists",
                C.red, force=True)
            return
        self._reveal_in_finder(path)

    def _reveal_in_finder(self, path):

        try:
            if sys.platform == "darwin":
                subprocess.Popen(["open", "-R", path])
            elif sys.platform.startswith("linux"):
                subprocess.Popen(["xdg-open", os.path.dirname(path)])
            elif sys.platform.startswith("win"):
                subprocess.Popen(["explorer", "/select,", path])
        except Exception as exc:

            print(f"[pi_pull_latest] reveal_in_finder failed: {exc}")

    def _on_pi_rl_stop_clicked(self):
        if self._pi_rl_cmd_inflight:
            return
        ssh_cmd, profile, err = self._build_ssh_command(self._build_pi_rl_stop_body())
        if err:
            self._set_pi_rl_remote_state(f"Pi RL Remote: {err}", C.red, force=True)
            return
        self._pi_rl_cmd_inflight = True
        self._set_pi_rl_remote_buttons_enabled(False)
        self._set_pi_rl_remote_state(
            f"Pi RL Remote: stopping on [{profile['profile_name']}]...",
            C.orange,
            force=True,
        )
        self._queue_align_event("pi_rl_stop_req")
        self._dispatch_async_job(
            "pi_rl_stop",
            ssh_cmd,
            timeout_s=RPI_RL_SSH_TIMEOUT_S,
            meta={"profile_name": profile["profile_name"]},
        )

    # ============================================================
    # IMU-Free Mode handlers
    # ============================================================
    def _imu_free_paint_dirty(self):
        """Recolor Apply button + status label based on dirty state."""
        if not hasattr(self, 'btn_imu_free_apply'):
            return
        if self._imu_free_dirty:
            self.btn_imu_free_apply.setStyleSheet(
                f"font-size:11px; padding:1px 10px; font-weight:600; "
                f"background:{C.orange}; color:#1c1d24;")
            self.lbl_imu_free_status.setText(
                "(local — press Apply to push)")
            self.lbl_imu_free_status.setStyleSheet(
                f"color:{C.orange}; font-size:10px; background:transparent; "
                f"font-weight:600;")
        else:
            self.btn_imu_free_apply.setStyleSheet(
                "font-size:11px; padding:1px 10px; font-weight:600;")
            self.lbl_imu_free_status.setStyleSheet(
                f"color:{C.text2}; font-size:10px; background:transparent;")

    def _on_imu_free_toggled(self, checked: bool):
        self._imu_free_enabled = bool(checked)
        self._imu_free_dirty = True
        self._imu_free_paint_dirty()

    def _on_imu_free_sign_toggle(self, side: str):

        if side == 'L':
            self._imu_free_sign_L = -self._imu_free_sign_L
            self.btn_imu_free_sign_L.setText(f"L: {'+1' if self._imu_free_sign_L > 0 else '-1'}")
            self.btn_imu_free_sign_L.setChecked(self._imu_free_sign_L < 0)
        else:
            self._imu_free_sign_R = -self._imu_free_sign_R
            self.btn_imu_free_sign_R.setText(f"R: {'+1' if self._imu_free_sign_R > 0 else '-1'}")
            self.btn_imu_free_sign_R.setChecked(self._imu_free_sign_R < 0)
        self._imu_free_dirty = True
        self._imu_free_paint_dirty()

    def _build_pi_imu_free_apply_body(self):
        """Remote shell snippet: write ~/.hipexo_imu_free.json on Pi.

        Use printf so we don't depend on a particular shell quoting style;
        the JSON is small (sub-100 bytes), no need for a heredoc.
        """

        payload = (
            f'{{"enabled": {1 if self._imu_free_enabled else 0}, '
            f'"sign_L": {int(self._imu_free_sign_L)}, '
            f'"sign_R": {int(self._imu_free_sign_R)}}}'
        )

        return (
            f"printf '%s\\n' {shlex.quote(payload)} > ~/.hipexo_imu_free.json "
            f"&& echo '__OK__:imu_free_applied' "
            f"|| echo '__ERR__:write_failed'"
        )

    def _on_imu_free_apply_clicked(self):
        if self._pi_rl_cmd_inflight:
            self.lbl_imu_free_status.setText("(busy — try again)")
            return
        ssh_cmd, profile, err = self._build_ssh_command(
            self._build_pi_imu_free_apply_body())
        if err:
            self.lbl_imu_free_status.setText(f"err: {err}")
            self.lbl_imu_free_status.setStyleSheet(
                f"color:{C.red}; font-size:10px; background:transparent; font-weight:600;")
            return
        self._pi_rl_cmd_inflight = True
        self.btn_imu_free_apply.setEnabled(False)
        self.lbl_imu_free_status.setText(
            f"pushing to [{profile['profile_name']}]...")
        self.lbl_imu_free_status.setStyleSheet(
            f"color:{C.orange}; font-size:10px; background:transparent; font-weight:600;")
        self._queue_align_event("imu_free_apply_req")
        self._dispatch_async_job(
            "imu_free_apply",
            ssh_cmd,
            timeout_s=RPI_RL_SSH_TIMEOUT_S,
            meta={
                "profile_name": profile["profile_name"],
                "enabled": int(self._imu_free_enabled),
                "sign_L": int(self._imu_free_sign_L),
                "sign_R": int(self._imu_free_sign_R),
            },
        )

    def _on_imu_free_apply_finished(self, result: dict):
        """Called from the async-job dispatcher when imu_free_apply finishes."""
        self._pi_rl_cmd_inflight = False
        self.btn_imu_free_apply.setEnabled(True)
        rc = int(result.get('returncode', -1))
        out = str(result.get('stdout', ''))
        if rc == 0 and '__OK__:imu_free_applied' in out:
            self._imu_free_dirty = False
            meta = result.get('meta', {}) or {}
            self.lbl_imu_free_status.setText(
                f"pushed: en={meta.get('enabled', 0)} "
                f"L={meta.get('sign_L', 1):+d} R={meta.get('sign_R', 1):+d}")
            self.lbl_imu_free_status.setStyleSheet(
                f"color:{C.green}; font-size:10px; background:transparent; font-weight:600;")
            self._queue_align_event("imu_free_apply_ok")
            self._imu_free_paint_dirty()
        else:
            err_short = (str(result.get('stderr', '')) or out).strip().splitlines()
            err_msg = err_short[-1] if err_short else f"rc={rc}"
            self.lbl_imu_free_status.setText(f"err: {err_msg[:80]}")
            self.lbl_imu_free_status.setStyleSheet(
                f"color:{C.red}; font-size:10px; background:transparent; font-weight:600;")
            self._queue_align_event("imu_free_apply_err")

    def _parse_pi_rl_poll_output(self, stdout_text):
        out = stdout_text or ""
        lines = out.splitlines()

        dnn_model = ""
        for raw_ln in lines:
            ls = raw_ln.strip()
            if ls.startswith("__MODEL__:"):
                dnn_model = ls.split(":", 1)[1].strip()
                break

        state = "UNKNOWN"
        body_lines = []
        for i, raw_ln in enumerate(lines):
            ln = raw_ln.strip()
            if ln.startswith("__STATE__:"):
                state = ln.split(":", 1)[1].strip().upper()
                body_lines = lines[i + 1:]
                break
        if not body_lines:
            body_lines = lines

        nn_found = ""
        pat_nn = re.compile(r"NN_TYPE\s*=\s*([A-Za-z0-9_]+)")
        pat_arg = re.compile(r"--nn\s+([A-Za-z0-9_]+)")
        for ln in reversed(body_lines):
            m = pat_nn.search(ln)
            if m:
                nn_found = m.group(1)
                break
            m2 = pat_arg.search(ln)
            if m2:
                nn_found = m2.group(1)
                break

        err_hint = ""
        text_blob = "\n".join(body_lines)
        if "Traceback (most recent call last)" in text_blob:
            err_hint = "traceback detected"
        else:
            err_pat = re.compile(r"(error|exception|failed|not found|No module named)", re.IGNORECASE)
            for ln in reversed(body_lines):
                ls = ln.strip()
                if ls and err_pat.search(ls):
                    err_hint = ls[:140]
                    break
        return state, nn_found, err_hint, dnn_model

    def _drain_async_jobs(self):
        while True:
            try:
                res = self._async_job_result_q.get_nowait()
            except queue.Empty:
                break
            job_id = int(res.get("job_id", -1))
            self._async_job_active.pop(job_id, None)
            job_type = str(res.get("type", ""))
            rc = int(res.get("returncode", -999))
            out = str(res.get("stdout", "") or "")
            err = str(res.get("stderr", "") or "")
            meta = res.get("meta", {}) or {}

            if job_type == "pi_rl_start":
                self._pi_rl_cmd_inflight = False
                self._set_pi_rl_remote_buttons_enabled(True)
                nn_type = str(meta.get("nn_type", "") or "")
                prof = str(meta.get("profile_name", "") or "")
                if rc == 0 and "__OK__:started" in out:
                    self._pi_rl_remote_running = True
                    self._pi_rl_remote_nn = nn_type
                    self._pi_rl_remote_last_error = ""
                    self._set_pi_rl_remote_state(
                        f"Pi RL Remote: RUNNING ({nn_type}) on [{prof}]",
                        C.green,
                        force=True,
                    )
                    if nn_type == "lstm_pd":
                        nn_tag = "RLONPD"
                    elif nn_type == "pf_imu":
                        nn_tag = "RLONPF"
                    elif nn_type.startswith("myoassist_"):
                        nn_tag = "RLONMYO"
                    else:
                        nn_tag = "RLONLDC"
                    self._queue_align_event(f"pi_rl_started:{nn_type}", pi_tag=nn_tag)
                    self._pi_rl_remote_last_poll_ts = 0.0
                else:
                    msg = self._first_nonempty_line(out, err) or f"start failed (rc={rc})"
                    self._pi_rl_remote_running = False
                    self._pi_rl_remote_last_error = msg
                    self._set_pi_rl_remote_state(
                        f"Pi RL Remote: start failed | {msg}",
                        C.red,
                        force=True,
                    )
                    self._queue_align_event("pi_rl_start_failed")

            elif job_type == "imu_free_apply":

                self._on_imu_free_apply_finished({
                    'returncode': rc,
                    'stdout': out,
                    'stderr': err,
                    'meta': result.get('meta', {}) or {},
                })

            elif job_type == "pi_rl_stop":
                self._pi_rl_cmd_inflight = False
                self._set_pi_rl_remote_buttons_enabled(True)
                if rc == 0:
                    self._pi_rl_remote_running = False
                    self._pi_rl_remote_last_error = ""
                    self._set_pi_rl_remote_state("Pi RL Remote: STOPPED", C.text2, force=True)
                    self._queue_align_event("pi_rl_stopped", pi_tag="RLOFF")
                else:
                    msg = self._first_nonempty_line(out, err) or f"stop failed (rc={rc})"
                    self._pi_rl_remote_last_error = msg
                    self._set_pi_rl_remote_state(
                        f"Pi RL Remote: stop failed | {msg}",
                        C.red,
                        force=True,
                    )
                    self._queue_align_event("pi_rl_stop_failed")

            elif job_type == "pi_rl_poll":
                self._pi_rl_poll_inflight = False
                if rc != 0:
                    msg = self._first_nonempty_line(err, out) or f"poll failed (rc={rc})"
                    self._pi_rl_remote_last_error = msg
                    self._set_pi_rl_remote_state(
                        f"Pi RL Remote: poll error | {msg}",
                        C.red,
                    )
                    continue

                state, nn_found, err_hint, dnn_model = self._parse_pi_rl_poll_output(out)
                if nn_found:
                    self._pi_rl_remote_nn = nn_found

                if dnn_model != getattr(self, "_rpi_dnn_model", ""):
                    self._rpi_dnn_model = dnn_model
                    self._refresh_rpi_nn_label()
                if state == "RUNNING":
                    self._pi_rl_remote_running = True
                    if err_hint:
                        self._pi_rl_remote_last_error = err_hint
                        nn_txt = self._pi_rl_remote_nn if self._pi_rl_remote_nn else "--"
                        self._set_pi_rl_remote_state(
                            f"Pi RL Remote: RUNNING ({nn_txt}) | {err_hint}",
                            C.orange,
                        )
                    else:
                        self._pi_rl_remote_last_error = ""
                        nn_txt = self._pi_rl_remote_nn if self._pi_rl_remote_nn else "--"
                        self._set_pi_rl_remote_state(
                            f"Pi RL Remote: RUNNING ({nn_txt})",
                            C.green,
                        )
                elif state == "STOPPED":
                    self._pi_rl_remote_running = False
                    self._set_pi_rl_remote_state("Pi RL Remote: STOPPED", C.text2)
                else:
                    self._set_pi_rl_remote_state("Pi RL Remote: state unknown", C.orange)

    def _maybe_poll_pi_rl_remote(self, now=None, force=False):
        if now is None:
            now = time.time()
        if (not force) and (self._algo_select != ALGO_POLICY) and (not self._pi_rl_remote_running):
            return
        if self._pi_rl_cmd_inflight or self._pi_rl_poll_inflight:
            return
        if (not force) and (now - self._pi_rl_remote_last_poll_ts) < RPI_RL_POLL_INTERVAL_S:
            return

        ssh_cmd, profile, err = self._build_ssh_command(self._build_pi_rl_poll_body())
        self._pi_rl_remote_last_poll_ts = now
        if err:
            self._set_pi_rl_remote_state(f"Pi RL Remote: {err}", C.red)
            return

        self._pi_rl_poll_inflight = True
        self._dispatch_async_job(
            "pi_rl_poll",
            ssh_cmd,
            timeout_s=RPI_RL_SSH_TIMEOUT_S,
            meta={"profile_name": profile["profile_name"]},
        )

    def _build_rl_passthrough(self):
        """Pack RL runtime tuning payload for BLE payload[58:98]."""
        pt = bytearray(40)
        pt[0] = RPI_PT_MAGIC0
        pt[1] = RPI_PT_MAGIC1
        pt[2] = RPI_PT_VERSION
        pt[3] = 0x01

        filt_idx = max(0, min(self.cmb_rl_filter_type.currentIndex(), len(RL_FILTER_TYPES) - 1))
        _, filter_code = RL_FILTER_TYPES[filt_idx]
        pt[4] = filter_code & 0xFF
        pt[5] = 2
        en_mask = 0
        if self.chk_rl_vr_filter.isChecked():
            # Vel/Ref packed together
            en_mask |= 0x01
            en_mask |= 0x02
        if self.chk_rl_torque_filter.isChecked():
            en_mask |= 0x04
        pt[6] = en_mask & 0xFF

        struct.pack_into('<f', pt, 8, float(self.sb_rl_scale.value()))
        struct.pack_into('<f', pt, 12, float(self.sb_rl_torque_delay.value()))
        struct.pack_into('<f', pt, 16, float(self.sb_rl_cutoff_hz.value()))
        auto_flags = 0
        if self.chk_rl_auto_delay.isChecked():
            auto_flags |= RPI_AUTO_FLAG_ENABLE
        if hasattr(self, 'cmb_rl_auto_method') and self.cmb_rl_auto_method.currentIndex() == 1:
            auto_flags |= RPI_AUTO_FLAG_METHOD_BO
        pt[20] = auto_flags & 0xFF

        auto_scale_flags = 0
        if hasattr(self, 'chk_rl_auto_scale') and self.chk_rl_auto_scale.isChecked():
            auto_scale_flags |= 0x01
        if hasattr(self, 'cmb_rl_auto_scale_metric') and \
                self.cmb_rl_auto_scale_metric.currentIndex() == 1:
            auto_scale_flags |= 0x02
        pt[21] = auto_scale_flags & 0xFF
        target_peak = float(self.sb_rl_auto_scale_target.value()) \
            if hasattr(self, 'sb_rl_auto_scale_target') else 0.0
        struct.pack_into('<f', pt, 22, target_peak)
        return pt

    def _is_sogi_rl_ui_mask_active(self):
        return bool(
            getattr(self, "_sogi_rl_ui_mask_enable", False)
            and int(getattr(self, "_algo_pending", ALGO_ASSIST)) == ALGO_OSC
        )

    def _algo_ui_name(self, algo_id: int) -> str:
        if bool(getattr(self, "_sogi_rl_ui_mask_enable", False)) and int(algo_id) == ALGO_OSC:
            return "Policy"
        return ALGO_NAMES.get(int(algo_id), "?")

    def _algo_stack_index_for_pending(self):
        if self._is_sogi_rl_ui_mask_active():
            return int(getattr(self, "_algo_stack_idx_rl", _ALGO_TO_SEG.get(ALGO_POLICY, 0)))
        algo = int(getattr(self, "_algo_pending", ALGO_ASSIST))
        return int(_ALGO_TO_SEG.get(algo, 0))

    def _sync_sogi_A_from_rl_scale(self):
        if not hasattr(self, "sb_sogi_A") or not hasattr(self, "sb_rl_scale"):
            return
        v = float(self.sb_rl_scale.value())
        if abs(float(self.sb_sogi_A.value()) - v) < 1e-9:
            return
        self.sb_sogi_A.blockSignals(True)
        self.sb_sogi_A.setValue(v)
        self.sb_sogi_A.blockSignals(False)

    def _update_sogi_rl_ui_mask_state(self):
        if not hasattr(self, "sb_rl_scale"):
            return
        active = self._is_sogi_rl_ui_mask_active()
        if hasattr(self, "seg_algo") and hasattr(self.seg_algo, "_buttons") and len(self.seg_algo._buttons) >= 4:
            sogi_tab_name = "Policy" if bool(getattr(self, "_sogi_rl_ui_mask_enable", False)) else "Osc"
            if self.seg_algo._buttons[3].text() != sogi_tab_name:
                self.seg_algo._buttons[3].setText(sogi_tab_name)
        self.lbl_rl_scale.setText("RL Scale (L/R)")
        self.sb_rl_scale.setToolTip("")
        self.lbl_rl_scale.setToolTip("")
        if active:
            self._sync_sogi_A_from_rl_scale()

        for w in getattr(self, "_sogi_mask_rl_noop_widgets", []):
            if w is not None:
                w.setEnabled(not active)

        self.sb_rl_scale.setEnabled(True)

    def _get_algo_cfg_signature(self):
        return (
            round(float(self.sb_max_torque_cfg.value()), 3),
            int(self.chk_input_filter_enable.isChecked()),
            int(self.cmb_filter_type.currentIndex()),
            round(float(self.sb_filter_fc.value()), 3),
            round(float(self.sb_input_filter_alpha.value()), 3),
            int(self.chk_torque_filter_enable.isChecked()),
            int(self.cmb_torque_filter_type.currentIndex()),
            round(float(self.sb_torque_filter_fc.value()), 3),
            round(float(self.sb_torque_filter_alpha.value()), 3),
            round(float(self.sb_flex_factor.value()), 4),
            round(float(self.sb_ext_factor.value()), 4),
            round(float(self.sb_gate_k.value()), 4),
            round(float(self.sb_gate_p_on.value()), 4),
            round(float(self.sb_scale_all.value()), 4),
            round(float(self.sb_ext_phase_frac_L.value()), 4),
            round(float(self.sb_ext_phase_frac_R.value()), 4),
            round(float(self.sb_e_gain.value()), 4),
            int(self.sb_delay_idx.value()),
            round(float(self.sb_eg_post_delay.value()), 2),
            int(self.chk_eg_auto_delay.isChecked()),
            round(float(self.sb_k_gain.value()), 4),
            round(float(self.sb_sam_delay.value()), 2),
            int(self.chk_sam_auto_delay.isChecked()),
            round(float(self.sb_sogi_A.value()), 4),
            round(float(self.sb_sogi_lead.value()), 4),
            round(float(self.sb_sogi_amp_min.value()), 4),
            round(float(self.sb_sogi_amp_on.value()), 4),
            round(float(self.sb_sogi_amp_off.value()), 4),
            round(float(self.sb_sogi_move_on.value()), 4),
            round(float(self.sb_sogi_move_off.value()), 4),
            round(float(self.sb_test_amplitude.value()), 4),
            int(self.cmb_test_waveform.currentIndex()),
            round(float(self.sb_test_freq.value()), 4),
        )

    def _get_rl_cfg_signature(self):
        return (
            round(float(self.sb_rl_scale.value()), 4),
            round(float(self.sb_rl_torque_delay.value()), 3),
            round(float(self.sb_rl_cutoff_hz.value()), 3),
            int(self.cmb_rl_filter_type.currentIndex()),
            int(self.chk_rl_vr_filter.isChecked()),
            int(self.chk_rl_torque_filter.isChecked()),
            int(self.chk_rl_auto_delay.isChecked()),
            int(self.cmb_rl_auto_method.currentIndex()) if hasattr(self, "cmb_rl_auto_method") else 0,
        )

    def _set_apply_button_style(self, btn, dirty: bool, text_clean: str, text_dirty: str):
        if btn is None:
            return
        if dirty:
            btn.setEnabled(True)
            btn.setText(text_dirty)
            btn.setStyleSheet(
                f"background-color:{C.orange}; color:black; font-weight:700; "
                f"border-radius:8px; padding:8px 16px; font-size:13px;"
            )
        else:
            btn.setEnabled(False)
            btn.setText(text_clean)
            btn.setStyleSheet(
                f"background-color:{C.fill}; color:{C.text2}; font-weight:600; "
                f"border-radius:8px; padding:8px 16px; font-size:13px;"
            )

    def _update_apply_buttons_state(self):
        if not getattr(self, "_ui_ready", False):
            return
        cur_algo_sig = self._get_algo_cfg_signature()
        if self._algo_last_applied_sig is None:
            self._algo_last_applied_sig = cur_algo_sig
        algo_param_dirty = (cur_algo_sig != self._algo_last_applied_sig)

        algo_sync_mismatch = (
            self._algo_active_rx is not None
            and int(self._algo_active_rx) != int(self._algo_pending)
        )
        algo_waiting_ack = bool(getattr(self, "_algo_apply_waiting_ack", False))

        self._algo_dirty = (
            (self._algo_pending != self._algo_select)
            or algo_param_dirty
            or algo_sync_mismatch
            or algo_waiting_ack
        )
        self._set_apply_button_style(
            getattr(self, "btn_algo_confirm", None),
            self._algo_dirty,
            "Apply Algorithm",
            "● Apply Algorithm — PENDING",
        )

        cur_sig = self._get_rl_cfg_signature()
        if self._rl_last_applied_sig is None:
            self._rl_last_applied_sig = cur_sig
        self._rl_dirty = (cur_sig != self._rl_last_applied_sig)
        rl_btn_dirty = (self._algo_select == ALGO_POLICY) and self._rl_dirty and (not self._is_sogi_rl_ui_mask_active())
        self._set_apply_button_style(
            getattr(self, "btn_apply_rl", None),
            rl_btn_dirty,
            "Apply RL Settings",
            "● Apply RL Settings — PENDING",
        )
        self._update_sogi_rl_ui_mask_state()

    def _on_rl_scale_changed(self, *_args):

        if self._is_sogi_rl_ui_mask_active():
            self._sync_sogi_A_from_rl_scale()
            self._on_algo_staged_control_changed()
        self._on_rl_staged_control_changed()

    def _on_rl_staged_control_changed(self, *_args):
        if not getattr(self, "_ui_ready", False):
            return
        self._update_rl_filter_state_label()
        self._update_apply_buttons_state()

    def _on_algo_staged_control_changed(self, *_args):
        if not getattr(self, "_ui_ready", False):
            return
        self._update_apply_buttons_state()

    def _on_apply_rl_clicked(self):
        """Apply RL button: send staged RL params to RPi via BLE passthrough."""
        if self._is_sogi_rl_ui_mask_active():
            return

        _dbg_log(
            f"[_on_apply_rl_clicked ENTER] rl_dirty={self._rl_dirty} "
            f"connected={self.connected} algo_select={self._algo_select} "
            f"rl_sig={self._get_rl_cfg_signature()}"
        )
        if (not (self.connected and self.ser)) or (not self._rl_dirty):
            _dbg_log("[_on_apply_rl_clicked] EARLY RETURN (not connected or not dirty)")
            return
        self._queue_align_event("rl_apply", pi_tag="RLAPPLY")
        self._tx_params()
        self._rl_last_applied_sig = self._get_rl_cfg_signature()
        self._update_rl_filter_state_label()
        self._update_apply_buttons_state()

    def _on_rl_auto_delay_toggled(self, _state):
        self._update_rl_delay_input_mode()
        self._update_rl_filter_state_label()

    def _on_rl_auto_scale_toggled(self, checked):

        if hasattr(self, 'rl_scale_stack'):
            self.rl_scale_stack.setCurrentIndex(1 if checked else 0)
        if hasattr(self, 'cmb_rl_auto_scale_metric'):
            self.cmb_rl_auto_scale_metric.setEnabled(checked)
        if hasattr(self, 'sb_rl_auto_scale_target'):
            self.sb_rl_auto_scale_target.setEnabled(checked)
        if hasattr(self, 'lbl_rl_scale_live'):
            if checked:
                self.lbl_rl_scale_live.setText("…")
            else:
                self.lbl_rl_scale_live.setText("--")

    def _on_sam_auto_delay_toggled(self, _state):
        auto_on = self.chk_sam_auto_delay.isChecked()
        self._sam_auto_delay_enable = auto_on
        self.sb_sam_delay.setEnabled(not auto_on)

        self.btn_sam_reset.setVisible(auto_on)
        if auto_on:
            self.sb_sam_delay.setToolTip("")
        else:
            self.sb_sam_delay.setToolTip("")
        self._on_algo_staged_control_changed()

    def _on_sam_reset_clicked(self):
        """Reset Samsung Auto Delay: send falling+rising edge on auto_delay_enable to cold-start ADO."""
        if not self._sam_auto_delay_enable:
            return
        self._sam_auto_delay_enable = False
        self._tx_params()
        self._sam_auto_delay_enable = True
        self._tx_params()
        self._flash_reset_button(self.btn_sam_reset)

    def _on_eg_auto_delay_toggled(self, _state):
        auto_on = self.chk_eg_auto_delay.isChecked()
        self._eg_auto_delay_enable = auto_on
        self.sb_eg_post_delay.setEnabled(not auto_on)
        self.sb_delay_idx.setEnabled(not auto_on)

        self.btn_eg_reset.setVisible(auto_on)
        if auto_on:
            self.sb_eg_post_delay.setToolTip("")
            self.sb_delay_idx.setToolTip("")
        else:
            self.sb_eg_post_delay.setToolTip("")
            self.sb_delay_idx.setToolTip("")
        self._on_algo_staged_control_changed()

    def _on_eg_reset_clicked(self):
        """Reset EG Auto Delay: send falling+rising edge on auto_delay_enable to cold-start ADO."""
        if not self._eg_auto_delay_enable:
            return
        self._eg_auto_delay_enable = False
        self._tx_params()
        self._eg_auto_delay_enable = True
        self._tx_params()
        self._flash_reset_button(self.btn_eg_reset)

    def _flash_reset_button(self, btn):
        """Visual click feedback — green flash + ✓ text for 800 ms so the
        user knows the cold-start command actually went out."""
        try:
            orig_text = btn.text()
            orig_style = btn.styleSheet()
            btn.setText("✓ sent")
            btn.setStyleSheet(orig_style + (
                f"background-color:{C.green}; color:black; font-weight:700;"
            ))
            QTimer.singleShot(800, lambda: (
                btn.setText(orig_text),
                btn.setStyleSheet(orig_style),
            ))
        except Exception:
            pass

    def _set_rl_delay_spinbox_value(self, delay_ms: float):
        if not hasattr(self, "sb_rl_torque_delay"):
            return
        delay = max(0.0, min(1000.0, float(delay_ms)))
        if abs(float(self.sb_rl_torque_delay.value()) - delay) < 0.05:
            return
        self.sb_rl_torque_delay.blockSignals(True)
        self.sb_rl_torque_delay.setValue(delay)
        self.sb_rl_torque_delay.blockSignals(False)

    def _set_rl_delay_pair_text(self):
        if not hasattr(self, "lbl_rl_torque_delay_auto"):
            return
        if self._rpi_status_valid:
            txt = f"L={self._rpi_delay_ms_L:.1f} ms | R={self._rpi_delay_ms_R:.1f} ms"
        else:
            txt = "L=--.- ms | R=--.- ms"
        self.lbl_rl_torque_delay_auto.setText(txt)

    def _update_rl_delay_input_mode(self):
        """Auto Delay ON: lock delay input and mirror active delay from RPi status."""
        if (not hasattr(self, "sb_rl_torque_delay") or
                not hasattr(self, "chk_rl_auto_delay") or
                not hasattr(self, "rl_delay_stack")):
            return
        auto_on = self.chk_rl_auto_delay.isChecked()
        self.sb_rl_torque_delay.setEnabled(not auto_on)
        if auto_on:
            self.sb_rl_torque_delay.setToolTip("")
            if self._rpi_status_valid:
                self._set_rl_delay_spinbox_value(self._rpi_delay_ms)
            self._set_rl_delay_pair_text()
            self.rl_delay_stack.setCurrentIndex(1)
        else:
            self.sb_rl_torque_delay.setToolTip("")
            self.rl_delay_stack.setCurrentIndex(0)
        self._update_apply_buttons_state()

    _RPI_NN_NAMES = {
        0: "DNN",
        1: "LSTM",
        2: "LSTM-LegDcp",
        3: "LSTM-PD",
        4: "PF-IMU",
        5: "MyoAssist-1966",
        6: "MyoAssist-2293",
    }

    def _refresh_rpi_nn_label(self):
        """Set the green 'RPi: <nn>' chip text; for DNN, append the active model file if known."""
        if not hasattr(self, "lbl_rpi_nn_type"):
            return
        nn = self._rpi_nn_type
        if nn < 0:
            return
        nn_name = self._RPI_NN_NAMES.get(nn, f"Unknown({nn})")
        model = getattr(self, "_rpi_dnn_model", "") if nn == 0 else ""
        text = f"RPi: {nn_name} · {model}" if model else f"RPi: {nn_name}"
        self.lbl_rpi_nn_type.setText(text)
        self.lbl_rpi_nn_type.setStyleSheet(
            f"color:{C.green}; font-size:13px; font-weight:600; background:transparent;")

    def _update_rl_panel_for_nn_type(self):
        """根据 RPi 报告的 nn_type 调整 RL 面板控件可见性"""
        if not hasattr(self, "lbl_rpi_nn_type"):
            return

        if self._is_sogi_rl_ui_mask_active():
            self._update_sogi_rl_ui_mask_state()
            self._update_apply_buttons_state()
            return

        nn = self._rpi_nn_type
        self._refresh_rpi_nn_label()

        is_dnn = (nn == 0)
        vr_supported = (nn in (0, 4))

        self.lbl_rl_filter_type.setVisible(True)
        self.cmb_rl_filter_type.setVisible(True)
        self.lbl_rl_cutoff.setVisible(True)
        self.sb_rl_cutoff_hz.setVisible(True)

        self.chk_rl_vr_filter.setVisible(vr_supported)
        if not vr_supported:
            self.chk_rl_vr_filter.blockSignals(True)
            self.chk_rl_vr_filter.setChecked(False)
            self.chk_rl_vr_filter.blockSignals(False)

        if not is_dnn:
            self.chk_rl_torque_filter.blockSignals(True)
            self.chk_rl_torque_filter.setChecked(True)
            self.chk_rl_torque_filter.blockSignals(False)

        _presets = {
            0: dict(scale=0.30, delay=200.0, cutoff=5.0,  vr=True,  torque=True),
            1: dict(scale=1.00, delay=0.0,   cutoff=5.0,  vr=False, torque=True),
            2: dict(scale=1.00, delay=100.0, cutoff=5.0,  vr=False, torque=True),
            3: dict(scale=0.40, delay=200.0, cutoff=5.0,  vr=False, torque=True),
            4: dict(scale=1.00, delay=0.0,   cutoff=5.0,  vr=True,  torque=True),
            5: dict(scale=1.00, delay=0.0,   cutoff=5.0,  vr=False, torque=True),
            6: dict(scale=1.00, delay=0.0,   cutoff=5.0,  vr=False, torque=True),
        }
        # Only apply presets when the nn type actually changes (not on every reconnect).
        # _preset_was_applied_for_nn tracks which nn_type presets were last loaded for;
        # on a reconnect with the same nn, preserve the user's current slider values.
        _preset_nn = getattr(self, '_preset_was_applied_for_nn', -1)
        if nn != _preset_nn:
            preset = _presets.get(nn, _presets[1])
            self.sb_rl_scale.setValue(preset['scale'])
            self.sb_rl_torque_delay.setValue(preset['delay'])
            self.sb_rl_cutoff_hz.setValue(preset['cutoff'])

            self.cmb_rl_filter_type.blockSignals(True)
            self.cmb_rl_filter_type.setCurrentIndex(0)
            self.cmb_rl_filter_type.blockSignals(False)
            if vr_supported:
                self.chk_rl_vr_filter.setChecked(preset['vr'])
            self.chk_rl_torque_filter.blockSignals(True)
            self.chk_rl_torque_filter.setChecked(preset['torque'])
            self.chk_rl_torque_filter.blockSignals(False)
            self._preset_was_applied_for_nn = nn
            self._rl_last_applied_sig = self._get_rl_cfg_signature()

        self._update_rl_delay_input_mode()
        self._update_apply_buttons_state()

    def _on_input_filter_type_changed(self, _index):
        """Toggle Teensy input-filter parameter widget by filter type. The
        widget label ("fc (Hz)" / "alpha") now lives inside the LabeledSliderRow
        itself, so we just hide/show the alternative slider row."""
        is_butter = (self.cmb_filter_type.currentIndex() == 1)
        self.sb_filter_fc.setVisible(is_butter)
        self.sb_input_filter_alpha.setVisible(not is_butter)
        self._on_algo_staged_control_changed()

    def _on_torque_filter_type_changed(self, _index):
        """Toggle Teensy torque-filter parameter widget by filter type."""
        is_butter = (self.cmb_torque_filter_type.currentIndex() == 1)
        self.sb_torque_filter_fc.setVisible(is_butter)
        self.sb_torque_filter_alpha.setVisible(not is_butter)
        self._on_algo_staged_control_changed()

    def _update_teensy_prefilter_ui_state(self, algo_id=None):
        """Update Teensy filter UI availability by runtime path.

        Rules:
        - RL: input filter + Teensy torque prefilter disabled (Pi path governs runtime).
        - EG legacy internal LPF ON: input filter disabled.
        - Samsung legacy internal LPF placeholder ON: input filter disabled.
        - Non-RL: Teensy torque prefilter enabled.
        """
        if not hasattr(self, "sb_torque_filter_fc"):
            return
        if algo_id is None:
            algo_id = int(getattr(self, "_algo_select", ALGO_ASSIST))
        algo_id = int(algo_id)
        is_rl = (algo_id == ALGO_POLICY)

        input_locked = is_rl or (algo_id == ALGO_ASSIST) or (algo_id == ALGO_BASIC)
        torque_locked = is_rl

        # Input filter group
        for w in (
            getattr(self, "chk_input_filter_enable", None),
            getattr(self, "cmb_filter_type", None),
            getattr(self, "sb_filter_fc", None),
            getattr(self, "sb_input_filter_alpha", None),
            getattr(self, "lbl_input_param", None),
        ):
            if w is not None:
                w.setEnabled(not input_locked)
        if hasattr(self, "chk_input_filter_enable"):
            self.chk_input_filter_enable.setToolTip("")

        # Torque prefilter group
        for w in (
            getattr(self, "chk_torque_filter_enable", None),
            getattr(self, "cmb_torque_filter_type", None),
            getattr(self, "sb_torque_filter_fc", None),
            getattr(self, "sb_torque_filter_alpha", None),
            getattr(self, "lbl_torque_param", None),
        ):
            if w is not None:
                w.setEnabled(not torque_locked)

        if hasattr(self, "lbl_tf_fc"):
            self.lbl_tf_fc.setText("Torque Filter (Teensy)")

            self.lbl_tf_fc.setStyleSheet(
                f"color:{C.separator if torque_locked else C.text}; background:transparent;"
            )

    def _update_rpi_offline_ui(self):
        """RPi 超时断线时更新 UI"""
        if not hasattr(self, "lbl_rpi_nn_type"):
            return
        self._rpi_auto_method_bo = False
        self._rpi_dnn_model = ""
        self.lbl_rpi_nn_type.setText("RPi: Offline")
        self.lbl_rpi_nn_type.setStyleSheet(
            f"color:{C.red}; font-size:13px; font-weight:600; background:transparent;")
        self.lbl_rpi_current_filter.setText("RPi Active: no connection")
        if hasattr(self, "lbl_rl_auto_state"):
            self.lbl_rl_auto_state.setText("Auto Delay: no connection")
        self._update_power_strip_titles(force=True)

    def _update_rl_filter_state_label(self):
        if not hasattr(self, "lbl_rl_filter_state"):
            return
        self._update_rl_delay_input_mode()
        mask_active = self._is_sogi_rl_ui_mask_active()
        display_as_rl = (self._algo_select == ALGO_POLICY) or mask_active

        if self._rpi_status_valid:
            src = "Base" if self._rpi_filter_source == 0 else "Runtime Override"
            ftype_map = {0: "Preset", 1: "Butterworth", 2: "Bessel", 3: "Chebyshev2"}
            ftype = ftype_map.get(self._rpi_filter_type_code, "?")
            en_v = "ON" if (self._rpi_enable_mask & 0x01) else "OFF"
            en_r = "ON" if (self._rpi_enable_mask & 0x02) else "OFF"
            en_t = "ON" if (self._rpi_enable_mask & 0x04) else "OFF"
            auto_en = "ON" if self._rpi_auto_delay_enable else "OFF"
            method_rpi = "BO" if self._rpi_auto_method_bo else "Grid"

            if abs(self._rpi_delay_ms_L - self._rpi_delay_ms_R) < 0.5:
                delay_str = f"Delay={self._rpi_delay_ms_L:.0f}ms"
            else:
                delay_str = f"Delay L/R={self._rpi_delay_ms_L:.0f}/{self._rpi_delay_ms_R:.0f}ms"
            if self._rpi_nn_type == 0:  # DNN
                current_str = (
                    f"[{src}] {ftype} {self._rpi_cutoff_hz:.1f}Hz order={self._rpi_filter_order} | "
                    f"Input={('ON' if (en_v == 'ON' and en_r == 'ON') else 'OFF')} Torque={en_t} | "
                    f"Scale={self._rpi_scale:.2f} {delay_str} | Auto={auto_en}/{method_rpi}"
                )
            else:  # LSTM
                current_str = (
                    f"[{src}] Torque Filter={en_t}"
                )
                if en_t == "ON" and self._rpi_filter_type_code > 0:
                    current_str += f" {ftype} {self._rpi_cutoff_hz:.1f}Hz order={self._rpi_filter_order}"
                current_str += f" | Scale={self._rpi_scale:.2f} {delay_str} | Auto={auto_en}/{method_rpi}"
            self.lbl_rpi_current_filter.setText(f"RPi Active: {current_str}")
        else:
            self.lbl_rpi_current_filter.setText("RPi Active: waiting for status...")

        idx = max(0, min(self.cmb_rl_filter_type.currentIndex(), len(RL_FILTER_TYPES) - 1))
        filt_name = RL_FILTER_TYPES[idx][0]
        vr = "ON" if self.chk_rl_vr_filter.isChecked() else "OFF"
        tq = "ON" if self.chk_rl_torque_filter.isChecked() else "OFF"
        ad = "ON" if self.chk_rl_auto_delay.isChecked() else "OFF"
        method_gui = "BO" if (hasattr(self, 'cmb_rl_auto_method') and self.cmb_rl_auto_method.currentIndex() == 1) else "Grid"
        cutoff = float(self.sb_rl_cutoff_hz.value())
        delay = float(self.sb_rl_torque_delay.value())
        scale = float(self.sb_rl_scale.value())
        if display_as_rl:
            if self.connected and self.ser:
                state = (
                    f"GUI Sent(seq={self._rl_cfg_tx_seq}): "
                    f"{filt_name} {cutoff:.1f}Hz, Input={vr}, Torque={tq}, "
                    f"Scale={scale:.2f}, Delay={delay:.0f}ms, Auto={ad}/{method_gui}"
                )
            else:
                state = (
                    f"GUI Pending: "
                    f"{filt_name} {cutoff:.1f}Hz, Input={vr}, Torque={tq}, "
                    f"Scale={scale:.2f}, Delay={delay:.0f}ms, Auto={ad}/{method_gui}"
                )
        else:
            state = f"Algo={self._algo_ui_name(self._algo_select)}. Override sent only when RL active."
        self.lbl_rl_filter_state.setText(state)

        if hasattr(self, "lbl_rl_auto_state"):
            if self._rpi_status_valid:
                auto_state = "ON" if self._rpi_auto_delay_enable else "OFF"
                method_state = "BO" if self._rpi_auto_method_bo else "Grid"
                mL = "VALID" if self._rpi_auto_motion_valid_L else "HOLD"
                mR = "VALID" if self._rpi_auto_motion_valid_R else "HOLD"
                self.lbl_rl_auto_state.setText(
                    f"Auto Delay(RPi): {auto_state}/{method_state}\n"
                    f"  L: motion={mL} | ratio={self._rpi_power_ratio_L:.3f} | "
                    f"+P={self._rpi_pos_per_s_L:+.2f}W | -P={self._rpi_neg_per_s_L:+.2f}W | "
                    f"delay={self._rpi_delay_ms_L:.0f}ms | best={self._rpi_best_delay_ms_L:.0f}ms\n"
                    f"  R: motion={mR} | ratio={self._rpi_power_ratio_R:.3f} | "
                    f"+P={self._rpi_pos_per_s_R:+.2f}W | -P={self._rpi_neg_per_s_R:+.2f}W | "
                    f"delay={self._rpi_delay_ms_R:.0f}ms | best={self._rpi_best_delay_ms_R:.0f}ms"
                )
            else:
                self.lbl_rl_auto_state.setText("Auto Delay: waiting for RPi status...")

        if hasattr(self, "lbl_sam_auto_delay_state"):
            if not self._rpi_status_valid:
                self.lbl_sam_auto_delay_state.setText("L=-- ms  R=-- ms")
            else:
                mL = "V" if self._rpi_auto_motion_valid_L else "-"
                mR = "V" if self._rpi_auto_motion_valid_R else "-"
                base_ms = float(self.sb_sam_delay.value())
                oL = self._rpi_delay_ms_L - base_ms
                oR = self._rpi_delay_ms_R - base_ms
                if self._sam_auto_delay_enable:
                    self.lbl_sam_auto_delay_state.setText(
                        f"L:{oL:+.0f}ms({mL})  R:{oR:+.0f}ms({mR})")
                else:
                    self.lbl_sam_auto_delay_state.setText(
                        f"L:{self._rpi_delay_ms_L:.0f}ms  R:{self._rpi_delay_ms_R:.0f}ms")

        if hasattr(self, "lbl_eg_auto_delay_state"):
            if not self._rpi_status_valid:
                self.lbl_eg_auto_delay_state.setText("L=-- idx  R=-- idx")
            else:
                mL = "V" if self._rpi_auto_motion_valid_L else "-"
                mR = "V" if self._rpi_auto_motion_valid_R else "-"
                base_ms = float(self.sb_eg_post_delay.value())
                oL_idx = (self._rpi_delay_ms_L - base_ms) / 10.0
                oR_idx = (self._rpi_delay_ms_R - base_ms) / 10.0
                if self._eg_auto_delay_enable:
                    self.lbl_eg_auto_delay_state.setText(
                        f"L:{oL_idx:+.1f}idx({mL})  R:{oR_idx:+.1f}idx({mR})")
                else:
                    self.lbl_eg_auto_delay_state.setText(
                        f"L:{self._rpi_delay_ms_L/10:.1f}idx  R:{self._rpi_delay_ms_R/10:.1f}idx")

        if hasattr(self, "lbl_imufree_state"):
            mL = "V" if self._imufree_motion_valid_L else "-"
            mR = "V" if self._imufree_motion_valid_R else "-"
            self.lbl_imufree_state.setText(
                f"φ̂_L={self._imufree_phi_L_deg:+.1f}° ({mL})  "
                f"φ̂_R={self._imufree_phi_R_deg:+.1f}° ({mR})  "
                f"ratio L={self._imufree_ratio_L:.2f}  R={self._imufree_ratio_R:.2f}")

        self._update_power_strip_titles()

    def _maybe_update_rl_filter_state_label(self, now=None, force=False):
        if now is None:
            now = time.time()
        if (not force) and (now - self._rl_status_ui_last_ts) < self._rl_status_ui_min_interval_s:
            return
        self._update_rl_filter_state_label()
        self._rl_status_ui_last_ts = now

    # ================================================================ Test waveform
    def _on_test_waveform_changed(self, index):
        is_sin = (index == 1)
        self.lbl_test_freq.setVisible(is_sin)
        self.sb_test_freq.setVisible(is_sin)
        self._on_algo_staged_control_changed()

    # ================================================================ Algorithm
    def _on_algo_selected(self, index):
        if 0 <= index < len(_SEG_TO_ALGO):
            self._algo_pending = _SEG_TO_ALGO[index]
        else:
            self._algo_pending = ALGO_ASSIST
        self.algo_stack.setCurrentIndex(self._algo_stack_index_for_pending())
        self._update_sogi_rl_ui_mask_state()
        if self._is_sogi_rl_ui_mask_active():
            self._sync_sogi_A_from_rl_scale()
        self._update_rl_filter_state_label()
        self._update_apply_buttons_state()
        self._update_pi_broadcast_hint()

    def _update_pi_broadcast_hint(self):
        """Show the red 'Data broadcast to Pi' banner whenever the currently
        active algo (post-Apply) is not RL. Teensy auto-pushes a 100Hz state
        frame in that mode; the Pi only logs it if RL_controller_torch.py is
        running on the Pi side."""
        if not hasattr(self, 'lbl_pi_broadcast_hint'):
            return
        is_rl = (int(getattr(self, '_algo_select', ALGO_ASSIST)) == ALGO_POLICY)
        self.lbl_pi_broadcast_hint.setVisible(not is_rl)

    def _on_algo_confirm(self):

        _dbg_log(
            f"[_on_algo_confirm ENTER] select={self._algo_select} "
            f"pending={self._algo_pending} dirty={self._algo_dirty} "
            f"waiting_ack={getattr(self, '_algo_apply_waiting_ack', False)} "
            f"active_rx={self._algo_active_rx} connected={self.connected} "
            f"power_on={self.btn_power.isChecked()} "
            f"sb_maxT={float(self.sb_max_torque_cfg.value()):.2f}"
        )
        if not self._algo_dirty:
            _dbg_log("[_on_algo_confirm] EARLY RETURN (not dirty) -- click had no effect")
            return
        algo_changed = (self._algo_select != self._algo_pending)
        self._algo_select = self._algo_pending
        algo_name = ALGO_NAMES.get(self._algo_select, '?')
        print(f"[GUI] Algorithm CONFIRMED: {algo_name}")
        self.algo_stack.setCurrentIndex(self._algo_stack_index_for_pending())
        self._update_pi_broadcast_hint()
        self._update_sogi_rl_ui_mask_state()
        if self._is_sogi_rl_ui_mask_active():
            self._sync_sogi_A_from_rl_scale()
        self._update_teensy_prefilter_ui_state(self._algo_select)

        if algo_changed:
            self._rpi_status_valid = False
            self._rpi_online = False
            self._rpi_last_rx_time = 0.0
            self._rpi_status_version = 0
            self._rpi_nn_type = -1
            self._prev_rpi_nn_type = -1
            self._rpi_dnn_model = ""
        algo_tag_map = {
            "Assist": "ALG_EG",
            "Basic": "ALG_SAM",
            "Policy": "ALG_RL",
            "Osc": "ALG_SOGI",
            "Signal": "ALG_TEST",
        }
        if algo_changed:
            self._queue_align_event(f"algo_apply:{algo_name}", pi_tag=algo_tag_map.get(algo_name))
        else:
            self._queue_align_event(f"param_apply:{algo_name}")
        sent = False
        if self.connected and self.ser:
            self._tx_params()
            sent = True
        if sent:
            if algo_changed:
                self._algo_apply_waiting_ack = True
                self._algo_apply_sent_ts = time.time()
            else:
                self._algo_apply_waiting_ack = False
            self._algo_last_applied_sig = self._get_algo_cfg_signature()
        self._update_rl_filter_state_label()
        self._update_apply_buttons_state()

    # ================================================================ Callbacks
    def _on_brand_changed(self, index):
        self._brand_pending = index + 1
        self._update_brand_apply_label()
        target = "SIG" if self._brand_pending == 1 else "TMOTOR"
        self.lbl_status.setText(f"Brand selected: {target}. Click Apply {target}.")

    def _update_brand_apply_label(self):
        if not hasattr(self, "btn_brand_apply"):
            return
        target = "SIG" if self._brand_pending == 1 else "TMOTOR"
        if self._current_brand in (1, 2) and self._current_brand == self._brand_pending:
            self.btn_brand_apply.setText(f"{target} Active")
        else:
            self.btn_brand_apply.setText(f"Apply {target}")
        self._refresh_brand_apply_style()
        self._refresh_brand_combo_style()

    def _refresh_brand_apply_style(self):
        if not hasattr(self, "btn_brand_apply"):
            return
        active = (self._current_brand in (1, 2) and self._current_brand == self._brand_pending)
        bg = C.green if active else C.blue
        self.btn_brand_apply.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg};
                color: white; border: none; border-radius: 8px;
                font-weight: 700; font-size: 12px; padding: 4px 10px;
            }}
        """)

    def _refresh_brand_combo_style(self):
        if not hasattr(self, "cmb_motor_brand"):
            return
        pending_diff = (
            self._current_brand in (1, 2) and
            self._brand_pending in (1, 2) and
            self._brand_pending != self._current_brand
        )
        border = C.orange if pending_diff else C.blue
        bg = C.fill if pending_diff else C.card
        self.cmb_motor_brand.setStyleSheet(f"""
            QComboBox {{
                background-color: {bg};
                color: {C.text};
                border: 2px solid {border};
                border-radius: 8px;
                padding: 2px 10px;
                font-size: 13px;
                font-weight: 700;
            }}
            QComboBox::drop-down {{
                border: none;
                width: 0;
            }}
            QComboBox::down-arrow {{
                image: none;
                width: 0;
                height: 0;
                border: none;
            }}
        """)

    def _on_brand_confirm(self):
        target = "SIG" if self._brand_pending == 1 else "TMOTOR"
        if not (self.connected and self.ser):
            self.lbl_status.setText(f"Brand pending: {target} (connect first)")
            return
        if self._current_brand in (1, 2) and self._current_brand == self._brand_pending:
            self.lbl_status.setText(f"Brand already {target}")
            self._update_brand_apply_label()
            return

        self._brand_request = self._brand_pending
        for k in range(4):
            QTimer.singleShot(35 * k, self._tx_params)
        QTimer.singleShot(200, lambda: setattr(self, "_brand_request", 0))
        self.lbl_status.setText(f"Applying brand: {target} ...")

    def _pulse_motor_init_request(self):
        self._motor_init_request = True
        self._tx_params()
        if self.ser:
            self.ser.flush()
        QTimer.singleShot(100, lambda: setattr(self, "_motor_init_request", False))

    def _on_click_imu_init(self):
        if not (self.connected and self.ser): return
        self._imu_init_request = True
        self._tx_params()
        self.ser.flush()
        QTimer.singleShot(100, lambda: setattr(self, "_imu_init_request", False))

    def _on_click_motor_init(self):
        if not (self.connected and self.ser):
            return
        target = "SIG" if self._brand_pending == 1 else "TMOTOR"
        cur = "SIG" if self._current_brand == 1 else ("TMOTOR" if self._current_brand == 2 else "-")
        if self._brand_pending in (1, 2) and self._brand_pending != self._current_brand:

            self._brand_request = self._brand_pending
            for k in range(4):
                QTimer.singleShot(35 * k, self._tx_params)
            QTimer.singleShot(200, lambda: setattr(self, "_brand_request", 0))
            QTimer.singleShot(280, self._pulse_motor_init_request)
            self.lbl_status.setText(f"Motor Init: switch {cur}->{target}, then re-init")
            return
        self._pulse_motor_init_request()
        self.lbl_status.setText(f"Motor Init sent ({cur})")

    def _toggle_left_dir(self):
        self._dir_bits ^= 0x01
        self._update_dir_btns()
        self._tx_params()

    def _toggle_right_dir(self):
        self._dir_bits ^= 0x02
        self._update_dir_btns()
        self._tx_params()

    def _toggle_visual_L(self):
        self._visual_sign_L *= -1
        self._update_dir_btns()

    def _toggle_visual_R(self):
        self._visual_sign_R *= -1
        self._update_dir_btns()

    def _update_dir_btns(self):
        lp = "+" if (self._dir_bits & 0x01) else "-"
        rp = "+" if (self._dir_bits & 0x02) else "-"
        self.btn_toggle_L.setText(f"L{lp}")
        self.btn_toggle_R.setText(f"R{rp}")
        vl = "+" if self._visual_sign_L > 0 else "-"
        vr = "+" if self._visual_sign_R > 0 else "-"
        self.btn_visual_L.setText(f"VL{vl}")
        self.btn_visual_R.setText(f"VR{vr}")

        all_orig = (self._dir_bits == 0x03 and
                   self._visual_sign_L == 1 and self._visual_sign_R == 1)
        if all_orig:
            self.badge_original.setText("Original")
            self.badge_original.set_color(C.green)
        else:
            parts = []
            if not (self._dir_bits & 0x01): parts.append("L")
            if not (self._dir_bits & 0x02): parts.append("R")
            if self._visual_sign_L < 0: parts.append("vL")
            if self._visual_sign_R < 0: parts.append("vR")
            self.badge_original.setText("Mod:" + ",".join(parts))
            self.badge_original.set_color(C.orange)

    def _set_power_ui(self, on: bool):
        if on:
            self.btn_power.setChecked(True)
            self.btn_power.setText("POWER ON")
            self.btn_power.setStyleSheet(f"""
                QPushButton {{
                    font-size: 22px; font-weight: 700; padding: 14px 24px;
                    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                        stop:0 #3cd070, stop:1 {C.green});
                    color: white; border-radius: 14px; border: none;
                }}
                QPushButton:hover {{
                    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                        stop:0 #2fbf5f, stop:1 #28a745);
                }}
            """)
        else:
            self.btn_power.setChecked(False)
            self.btn_power.setText("POWER OFF")
            self.btn_power.setStyleSheet(f"""
                QPushButton {{
                    font-size: 22px; font-weight: 700; padding: 14px 24px;
                    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                        stop:0 #ff5555, stop:1 {C.red});
                    color: white; border-radius: 14px; border: none;
                }}
                QPushButton:hover {{
                    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
                        stop:0 #e53935, stop:1 #c62828);
                }}
            """)

    def _on_power_toggled(self, checked):

        _dbg_log(
            f"[_on_power_toggled ENTER] checked={checked} "
            f"sb_now={float(self.sb_max_torque_cfg.value()):.2f} "
            f"_maxT_before_off={self._maxT_before_off:.2f} "
            f"connected={self.connected} algo_select={self._algo_select}"
        )
        if checked:
            val = self._maxT_before_off if self._maxT_before_off > 0.0 else 15.0
            self.sb_max_torque_cfg.blockSignals(True)
            self.sb_max_torque_cfg.setValue(val)
            self.sb_max_torque_cfg.blockSignals(False)
            self._set_power_ui(True)
        else:
            self._maxT_before_off = float(self.sb_max_torque_cfg.value())
            self.sb_max_torque_cfg.blockSignals(True)
            self.sb_max_torque_cfg.setValue(0.0)
            self.sb_max_torque_cfg.blockSignals(False)
            self._set_power_ui(False)
        self._sync_power_btn_from_torque(float(self.sb_max_torque_cfg.value()))
        sent = bool(self.connected and self.ser)
        self._tx_params()
        if sent:
            self._algo_last_applied_sig = self._get_algo_cfg_signature()
        self._update_apply_buttons_state()

        _dbg_log(
            f"[_on_power_toggled EXIT]  sb_after={float(self.sb_max_torque_cfg.value()):.2f} "
            f"_maxT_before_off={self._maxT_before_off:.2f} "
            f"btn_checked={self.btn_power.isChecked()} sent={sent}"
        )
        
    def _sync_power_btn_from_torque(self, value):

        # back into _on_power_toggled.
        want_checked = value > 0.0
        if want_checked == self.btn_power.isChecked():
            return
        self.btn_power.blockSignals(True)
        self._set_power_ui(want_checked)
        self.btn_power.blockSignals(False)

    def _auto_cycle_mile(self):
        if not self._mile_values: return
        value = self._mile_values[self._mile_index]
        self.edt_label.setText(value)
        self.sw_persist.setChecked(True)
        self._send_logtag()
        self._mile_index = (self._mile_index + 1) % len(self._mile_values)
        self.btn_auto_mile.setText(f"Auto Mile ({self._mile_values[self._mile_index]})")

    def _on_align_mark_clicked(self):
        mark_id = int(self._align_mark_counter)
        self._align_mark_counter += 1
        event_name = f"manual_align:{mark_id:03d}"
        pi_tag = f"ALN{mark_id % 1000:03d}"
        self._queue_align_event(event_name, pi_tag=pi_tag)
        self.lbl_status.setText(f"Align mark inserted: {event_name} (pi_tag={pi_tag})")

    def _clear_buffers(self):
        self._init_buffers()
        self._prev_L_angle = 0.0
        self._prev_R_angle = 0.0
        self._prev_wall_time = 0.0
        self._pwr_vel_good_L = 0.0
        self._pwr_vel_good_R = 0.0
        self._pwr_glitch_count_L = 0
        self._pwr_glitch_count_R = 0
        self._render_dirty = True
        self._last_render_values = None
        self._last_render_ts = 0.0

    def _clear_layout_widgets(self, layout):
        if layout is None:
            return
        while layout.count():
            item = layout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.hide()

    def _main_plot_widget_order(self):
        widgets = []
        sp = getattr(self, "plot_main_splitter", None)
        if sp is not None:
            widgets.append(sp)
        else:
            for name in ("plot_left", "pwr_strip_right", "plot_right", "pwr_strip_left"):
                w = getattr(self, name, None)
                if w is not None:
                    widgets.append(w)
        v = getattr(self, "val_card", None)
        if v is not None:
            widgets.append(v)
        return widgets

    def _motor_plot_widget_order(self):
        widgets = []
        for name in ("motor_plot_current", "motor_plot_rpm", "motor_plot_pos", "lbl_motor_page_state"):
            w = getattr(self, name, None)
            if w is not None:
                widgets.append(w)
        return widgets

    def _init_controls_font_zoom(self):
        self._controls_font_scale = 1.0
        self._controls_font_min = 0.7
        self._controls_font_max = 2.2
        self._controls_font_step = 0.1
        self._font_zoom_shortcuts = []

        def _mk(seq, slot):
            sc = QShortcut(QKeySequence(seq), self)
            sc.setContext(Qt.ApplicationShortcut)
            sc.setAutoRepeat(True)
            sc.activated.connect(slot)
            self._font_zoom_shortcuts.append(sc)

        bigger = lambda: self._zoom_controls_font(self._controls_font_step)
        smaller = lambda: self._zoom_controls_font(-self._controls_font_step)
        reset = self._reset_controls_font

        for seq in ("Ctrl+=", "Ctrl++", "Ctrl+Shift+=", "Ctrl+Shift++"):
            _mk(seq, bigger)
        for seq in ("Ctrl+-", "Ctrl+_", "Ctrl+Shift+-"):
            _mk(seq, smaller)
        _mk("Ctrl+0", reset)

    def _zoom_controls_font(self, delta):
        cur = float(getattr(self, "_controls_font_scale", 1.0))
        new = max(self._controls_font_min, min(self._controls_font_max, cur + float(delta)))
        if abs(new - cur) < 1e-6:
            return
        self._controls_font_scale = new
        self._apply_controls_font_scale()

    def _reset_controls_font(self):
        self._controls_font_scale = 1.0
        self._apply_controls_font_scale()

    _FONT_SIZE_CSS_RE = re.compile(r'font-size\s*:\s*(\d+(?:\.\d+)?)\s*(px|pt)', re.IGNORECASE)

    def _apply_controls_font_scale(self):
        root = getattr(self, "controls_root", None)
        if root is None:
            return
        scale = float(getattr(self, "_controls_font_scale", 1.0))
        targets = [root] + root.findChildren(QWidget)

        def _scale_css(match):
            val = float(match.group(1))
            unit = match.group(2).lower()
            new_val = max(1.0, val * scale)
            if unit == 'px':
                return f"font-size:{int(round(new_val))}px"
            return f"font-size:{new_val:.1f}pt"

        for w in targets:
            f = w.font()
            orig_pt = w.property("_orig_font_pt")
            orig_px = w.property("_orig_font_px")
            if orig_pt is None and orig_px is None:
                pt = f.pointSizeF()
                px = f.pixelSize()
                if pt > 0:
                    w.setProperty("_orig_font_pt", float(pt))
                    orig_pt = pt
                elif px > 0:
                    w.setProperty("_orig_font_px", int(px))
                    orig_px = px
            if orig_pt is not None:
                new_f = QFont(f)
                new_f.setPointSizeF(max(1.0, float(orig_pt) * scale))
                w.setFont(new_f)
            elif orig_px is not None:
                new_f = QFont(f)
                new_f.setPixelSize(max(1, int(round(float(orig_px) * scale))))
                w.setFont(new_f)

            orig_ss = w.property("_orig_stylesheet")
            if orig_ss is None:
                orig_ss = w.styleSheet() or ""
                w.setProperty("_orig_stylesheet", orig_ss)
            if orig_ss and self._FONT_SIZE_CSS_RE.search(orig_ss):
                new_ss = self._FONT_SIZE_CSS_RE.sub(_scale_css, orig_ss)
                if new_ss != w.styleSheet():
                    w.setStyleSheet(new_ss)

    def _reflow_plot_widgets_for_page(self, idx):
        if not hasattr(self, "plot_page_main_lay"):
            return

        self._clear_layout_widgets(self.plot_page_main_lay)
        self._clear_layout_widgets(self.plot_page_motor_lay)
        self._clear_layout_widgets(self.plot_page_full_lay)

        def _add_widgets(dst_layout, widgets):
            for w in widgets:
                if w is None:
                    continue
                if isinstance(w, QLabel) or w is getattr(self, "val_card", None):
                    dst_layout.addWidget(w, 0)
                else:
                    dst_layout.addWidget(w, 1)
                w.show()

        main_widgets = self._main_plot_widget_order()
        motor_widgets = self._motor_plot_widget_order()
        if idx == PLOT_PAGE_MAIN:
            _add_widgets(self.plot_page_main_lay, main_widgets)
        elif idx == PLOT_PAGE_MOTOR:
            _add_widgets(self.plot_page_motor_lay, motor_widgets)
        else:

            _add_widgets(self.plot_page_full_lay, main_widgets)

    def _set_toolbar_visibility_for_page(self, idx):

        show_main  = idx in (PLOT_PAGE_MAIN, PLOT_PAGE_FULL)
        show_motor = idx in (PLOT_PAGE_MOTOR, PLOT_PAGE_FULL)
        in_gait    = (idx == PLOT_PAGE_GAIT)
        if in_gait:
            show_main = False
            show_motor = False
        for w in getattr(self, "_main_trace_widgets", []):
            w.setVisible(show_main)
        for w in getattr(self, "_motor_trace_widgets", []):
            w.setVisible(show_motor)
        sep = getattr(self, "_motor_trace_separator", None)
        if sep is not None:

            sep.setVisible(show_main and show_motor)

    def _set_plot_page(self, page_index):
        idx = int(page_index)
        if idx not in (PLOT_PAGE_MAIN, PLOT_PAGE_MOTOR, PLOT_PAGE_FULL):
            idx = PLOT_PAGE_MAIN
        self._plot_page = idx
        self._reflow_plot_widgets_for_page(idx)
        if hasattr(self, "plot_pages"):
            self.plot_pages.setCurrentIndex(idx)
        self._set_toolbar_visibility_for_page(idx)
        if hasattr(self, "btn_plot_page"):
            if idx == PLOT_PAGE_MAIN:
                self.btn_plot_page.setText("Motor Data")
                self.btn_plot_page.setStyleSheet("font-size:11px; padding:2px 8px; font-weight:600;")
            elif idx == PLOT_PAGE_MOTOR:
                self.btn_plot_page.setText("Full Plots")
                self.btn_plot_page.setStyleSheet(
                    f"font-size:11px; padding:2px 8px; font-weight:600; "
                    f"background-color:{C.orange}; color:black; border-radius:8px;"
                )
            else:
                self.btn_plot_page.setText("Main Plots")
                self.btn_plot_page.setStyleSheet(
                    f"font-size:11px; padding:2px 8px; font-weight:600; "
                    f"background-color:{C.orange}; color:black; border-radius:8px;"
                )
        self._render_dirty = True
        self._apply_plot_visibility()
        self._maybe_render_plot(force=True)

    def _toggle_plot_page(self):
        if self._plot_page == PLOT_PAGE_MAIN:
            self._set_plot_page(PLOT_PAGE_MOTOR)
        elif self._plot_page == PLOT_PAGE_MOTOR:
            self._set_plot_page(PLOT_PAGE_FULL)
        else:
            self._set_plot_page(PLOT_PAGE_MAIN)

    def _toggle_gait_view(self, checked):

        if checked:
            self._plot_page_before_gait = getattr(self, '_plot_page', PLOT_PAGE_MAIN)
            if hasattr(self, 'plot_pages'):
                self.plot_pages.setCurrentIndex(PLOT_PAGE_GAIT)
            if hasattr(self, 'btn_plot_page'):
                self.btn_plot_page.setEnabled(False)
            self._set_toolbar_visibility_for_page(PLOT_PAGE_GAIT)
            self.plot_page_gait.set_active(True)
        else:
            self.plot_page_gait.set_active(False)
            if hasattr(self, 'btn_plot_page'):
                self.btn_plot_page.setEnabled(True)
            self._set_plot_page(getattr(self, '_plot_page_before_gait', PLOT_PAGE_MAIN))

    PRESET_FIELDS = [
        # Common
        "sb_max_torque_cfg",
        "chk_input_filter_enable", "cmb_filter_type",
        "sb_filter_fc", "sb_input_filter_alpha",
        "chk_torque_filter_enable", "cmb_torque_filter_type",
        "sb_torque_filter_fc", "sb_torque_filter_alpha",
        # EG
        "sb_flex_factor", "sb_ext_factor",
        "sb_gate_k", "sb_gate_p_on", "sb_scale_all",
        "sb_ext_phase_frac_L", "sb_ext_phase_frac_R", "sb_e_gain",
        "sb_delay_idx", "sb_eg_post_delay",
        "chk_eg_auto_delay",
        # Samsung
        "sb_k_gain", "sb_sam_delay", "chk_sam_auto_delay",
        # SOGI
        "sb_sogi_A", "sb_sogi_lead",
        "sb_sogi_amp_min", "sb_sogi_amp_on", "sb_sogi_amp_off",
        "sb_sogi_move_on", "sb_sogi_move_off",
        # IMU Free
        "sb_imufree_amp", "sb_imufree_phase",
        "chk_imufree_mirror", "chk_imufree_auto",
        # Test
        "cmb_test_waveform", "sb_test_amplitude", "sb_test_freq",
        # RL
        "sb_rl_scale", "sb_rl_torque_delay",
        "cmb_rl_filter_type", "sb_rl_cutoff_hz",
        "chk_rl_vr_filter", "chk_rl_torque_filter",
        "chk_rl_auto_delay", "cmb_rl_auto_method",
        "chk_rl_auto_scale", "cmb_rl_auto_scale_metric",
        "sb_rl_auto_scale_target",
    ]

    def _preset_dir(self):
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)), "presets")
        os.makedirs(d, exist_ok=True)
        return d

    def _preset_list_files(self):
        try:
            d = self._preset_dir()
            files = [f for f in os.listdir(d) if f.endswith(".json")]
            return sorted(files, key=str.lower)
        except Exception:
            return []

    def _preset_collect(self):
        """Snapshot current widget state into a serializable dict."""
        data = {
            "version": 1,
            "algo": int(getattr(self, "_algo_pending", 0)),
            "fields": {},
        }
        for attr in self.PRESET_FIELDS:
            w = getattr(self, attr, None)
            if w is None:
                continue
            try:
                if hasattr(w, "value"):
                    data["fields"][attr] = float(w.value())
                elif hasattr(w, "isChecked"):
                    data["fields"][attr] = bool(w.isChecked())
                elif hasattr(w, "currentIndex"):
                    data["fields"][attr] = int(w.currentIndex())
            except Exception:
                pass
        return data

    def _preset_apply(self, data):
        """Stage preset into widgets — does NOT push to Teensy. The Apply
        Algorithm button will turn PENDING; user confirms to commit."""
        # Algorithm choice
        try:
            algo = int(data.get("algo", 0))
            seg_idx = _ALGO_TO_SEG.get(algo)
            if seg_idx is not None and hasattr(self, "seg_algo"):
                self.seg_algo.setCurrentIndex(seg_idx)
        except Exception:
            pass
        # All field values
        for attr, val in (data.get("fields") or {}).items():
            w = getattr(self, attr, None)
            if w is None:
                continue
            try:
                if hasattr(w, "setValue"):
                    w.setValue(val)
                elif hasattr(w, "setChecked"):
                    w.setChecked(bool(val))
                elif hasattr(w, "setCurrentIndex"):
                    w.setCurrentIndex(int(val))
            except Exception:
                pass

        try:
            self._on_algo_staged_control_changed()
        except Exception:
            pass

    def _preset_refresh_combo(self, select_name=None):
        if not hasattr(self, "cmb_preset"):
            return
        prev = select_name or self.cmb_preset.currentText()
        self.cmb_preset.blockSignals(True)
        self.cmb_preset.clear()
        self.cmb_preset.addItem("— select preset —")
        for fn in self._preset_list_files():
            self.cmb_preset.addItem(os.path.splitext(fn)[0])

        idx = self.cmb_preset.findText(prev)
        self.cmb_preset.setCurrentIndex(idx if idx >= 0 else 0)
        self.cmb_preset.blockSignals(False)

    def _preset_current_name(self):
        if not hasattr(self, "cmb_preset"):
            return None
        name = self.cmb_preset.currentText().strip()
        if not name or name.startswith("—"):
            return None
        return name

    def _on_preset_selected(self, _idx):
        name = self._preset_current_name()
        if not name:
            return
        path = os.path.join(self._preset_dir(), name + ".json")
        try:
            with open(path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
        except Exception as e:
            QMessageBox.warning(self, "Preset load failed", f"Could not read {path}\n\n{e}")
            return
        self._preset_apply(data)
        self._queue_align_event(f"preset:load={name}")

    def _on_preset_save_clicked(self):
        name = self._preset_current_name()
        if not name:
            QMessageBox.information(self, "No preset selected",
                "Pick a preset to overwrite, or use 'Save As…' to create a new one.")
            return
        if QMessageBox.question(self, "Overwrite preset?",
                                f"Overwrite '{name}' with current values?",
                                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        self._preset_save(name)

    def _on_preset_save_as_clicked(self):
        name, ok = QInputDialog.getText(self, "Save preset as…",
                                        "New preset name:", QLineEdit.Normal, "")
        if not ok:
            return
        name = name.strip()
        if not name:
            return

        bad = set('/\\:*?"<>|')
        clean = "".join(c for c in name if c not in bad).strip()
        if not clean:
            QMessageBox.warning(self, "Invalid name", "Preset name contains only invalid characters.")
            return
        self._preset_save(clean)

    def _preset_save(self, name):
        try:
            data = self._preset_collect()
            data["name"] = name
            path = os.path.join(self._preset_dir(), name + ".json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
        except Exception as e:
            QMessageBox.warning(self, "Preset save failed", str(e))
            return
        self._preset_refresh_combo(select_name=name)
        self._queue_align_event(f"preset:save={name}")

    def _on_preset_delete_clicked(self):
        name = self._preset_current_name()
        if not name:
            return
        if QMessageBox.question(self, "Delete preset?",
                                f"Permanently delete '{name}'?",
                                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        try:
            os.remove(os.path.join(self._preset_dir(), name + ".json"))
        except Exception as e:
            QMessageBox.warning(self, "Delete failed", str(e))
            return
        self._preset_refresh_combo()
        self._queue_align_event(f"preset:delete={name}")

    FX_MODE_NAMES = ("Off", "Synthwave", "Vaporwave", "Terminal")
    FX_PALETTES = {

        1: (QColor(255,  0, 200), 24, 90, 9),
        2: (QColor(  0, 245, 255), 28, 75, 11),  # Vaporwave: cyan haze
        3: (QColor( 80, 255, 130), 22, 95, 8),
    }

    _FX_CURVE_ATTRS = (
        "L_angle_line", "R_angle_line",
        "L_tau_d_line", "R_tau_d_line",
        "L_tau_line",   "R_tau_line",
        "L_vel_line",   "R_vel_line",
        "L_pwr_line",   "R_pwr_line",
        "right_leg_mcur_line", "right_leg_mrpm_line", "right_leg_mpos_line",
        "left_leg_mcur_line",  "left_leg_mrpm_line",  "left_leg_mpos_line",
        "pwr_strip_right_pos", "pwr_strip_right_neg",
        "pwr_strip_left_pos",  "pwr_strip_left_neg",
    )

    def _cycle_fx_mode(self):
        self._fx_mode = (self._fx_mode + 1) % len(self.FX_MODE_NAMES)
        if hasattr(self, "btn_fx_mode"):
            name = self.FX_MODE_NAMES[self._fx_mode]
            self.btn_fx_mode.setText(f"FX: {name}")
        self._apply_fx_mode()

    def _apply_fx_mode(self):
        mode = self._fx_mode

        if mode == 0:
            for btn in self.findChildren(QPushButton):
                btn.setGraphicsEffect(None)
        else:
            color, blur, _ca, _cw = self.FX_PALETTES[mode]
            for btn in self.findChildren(QPushButton):
                eff = QGraphicsDropShadowEffect(btn)
                eff.setBlurRadius(blur)
                eff.setOffset(0, 0)
                eff.setColor(color)
                btn.setGraphicsEffect(eff)

        for attr in self._FX_CURVE_ATTRS:
            line = getattr(self, attr, None)
            if line is None:
                continue
            try:
                if mode == 0:
                    line.setShadowPen(None)
                    continue

                _bc, _blur, alpha, width = self.FX_PALETTES[mode]
                base_pen = line.opts.get("pen", None) if hasattr(line, "opts") else None
                base_color = QColor(255, 255, 255)
                try:
                    if base_pen is not None:
                        base_color = QColor(pg.mkPen(base_pen).color())
                except Exception:
                    pass
                glow = QColor(base_color)
                glow.setAlpha(alpha)
                shadow_pen = pg.mkPen(glow, width=width)
                line.setShadowPen(shadow_pen)
            except Exception:
                pass

    def _on_signal_source_changed(self, text):
        self._signal_source_mode = str(text or "Auto")

    def _on_power_source_changed(self, _value):

        mode = self.cmb_power_source.currentData()
        if mode not in ("Auto", "Physical", "Control"):
            txt = str(self.cmb_power_source.currentText() or "")
            if "teensy" in txt.lower() or txt.lower().startswith("physical"):
                mode = "Physical"
            elif "pi" in txt.lower() or txt.lower().startswith("control"):
                mode = "Control"
            else:
                mode = "Auto"
        self._power_source_mode = str(mode)

    def _power_source_label(self, mode: str) -> str:
        mode = str(mode or "")
        if mode == "Physical":
            return "Physical(Teensy)"
        if mode == "Control":
            return "Control(Pi)"
        return mode

    def _resolve_live_sources(self, active_algo: int):
        signal_mode = str(self._signal_source_mode)
        power_mode = str(self._power_source_mode)

        sync_ok = bool(self._telem_sync_valid)
        sync_from_pi = bool(self._sync_from_pi)
        ctrl_ok = bool(self._telem_ctrl_valid)
        phys_ok = bool(self._telem_phys_valid)

        if signal_mode == "Raw":
            signal_active = "Raw"
        elif signal_mode == "Sync":
            signal_active = "Sync" if sync_ok else "Raw"
        else:
            if active_algo == ALGO_POLICY and sync_ok and sync_from_pi:
                signal_active = "Sync"
            else:
                signal_active = "Raw"

        if power_mode == "Physical":
            power_active = "Physical" if phys_ok else ("Control" if (ctrl_ok and sync_from_pi) else "None")
        elif power_mode == "Control":
            power_active = "Control" if (ctrl_ok and sync_from_pi) else ("Physical" if phys_ok else "None")
        else:
            # Auto power:

            # - otherwise: Physical(Teensy)
            if active_algo == ALGO_POLICY and sync_from_pi and ctrl_ok:
                power_active = "Control"
            elif phys_ok:
                power_active = "Physical"
            else:
                power_active = "None"

        self._signal_source_active = signal_active
        self._power_source_active = power_active

        if signal_active == "Sync":
            L_angle_disp = float(self._sync_ang_L)
            R_angle_disp = float(self._sync_ang_R)
            L_vel_disp = float(self._sync_vel_L)
            R_vel_disp = float(self._sync_vel_R)
            L_cmd_disp = float(self._sync_cmd_L)
            R_cmd_disp = float(self._sync_cmd_R)
        else:
            L_angle_disp = float(self._raw_ang_L)
            R_angle_disp = float(self._raw_ang_R)
            L_vel_disp = float(self._raw_vel_L)
            R_vel_disp = float(self._raw_vel_R)
            L_cmd_disp = float(self._raw_cmd_L)
            R_cmd_disp = float(self._raw_cmd_R)

        if power_active == "Control":
            L_pwr_disp = float(self._ctrl_pwr_L)
            R_pwr_disp = float(self._ctrl_pwr_R)
        elif power_active == "Physical":
            L_pwr_disp = float(self._phys_pwr_L)
            R_pwr_disp = float(self._phys_pwr_R)
        else:
            L_pwr_disp = 0.0
            R_pwr_disp = 0.0

        return (
            L_angle_disp, R_angle_disp, L_vel_disp, R_vel_disp,
            L_cmd_disp, R_cmd_disp, L_pwr_disp, R_pwr_disp,
            signal_active, power_active,
        )

    def _sanitize_power_velocity(self, vel_raw: float, prev_good: float):
        """Display-only velocity guard for power calculation."""
        v = float(vel_raw)
        if not isfinite(v):
            return float(prev_good), False
        if abs(v) > float(self._pwr_vel_abs_limit_dps):
            return float(prev_good), False
        if abs(v - float(prev_good)) > float(self._pwr_vel_jump_limit_dps):
            return float(prev_good), False
        return v, True

    def _append_data_point(
            self, t, L_angle, R_angle, L_tau, R_tau, L_tau_d, R_tau_d,
            L_vel, R_vel, gait_freq_hz, *, log_csv=True, power_override=None):
        self._last_gait_freq_hz = float(gait_freq_hz)
        self._last_gait_period_ms = (1000.0 / float(gait_freq_hz)) if float(gait_freq_hz) > 0.01 else 0.0
        vL, vR = self._visual_sign_L, self._visual_sign_R

        if self._replay_mode:
            mL = 1
            mR = 1
        else:
            mL = 1 if (self._dir_bits & 0x01) else -1
            mR = 1 if (self._dir_bits & 0x02) else -1
        self.t_buffer.append(float(t))

        self.L_IMU_buf.append(float(L_angle))
        self.R_IMU_buf.append(float(R_angle))
        self.L_tau_buf.append(float(L_tau) * mL * vL)
        self.R_tau_buf.append(float(R_tau) * mR * vR)
        self.L_tau_d_buf.append(float(L_tau_d) * mL * vL)
        self.R_tau_d_buf.append(float(R_tau_d) * mR * vR)
        self.L_vel_buf.append(float(L_vel))
        self.R_vel_buf.append(float(R_vel))

        if power_override is None:
            L_pwr = 0.0
            R_pwr = 0.0
        else:
            L_pwr = float(power_override[0])
            R_pwr = float(power_override[1])
            if not isfinite(L_pwr):
                L_pwr = 0.0
            if not isfinite(R_pwr):
                R_pwr = 0.0

        self.L_pwr_buf.append(L_pwr)
        self.R_pwr_buf.append(R_pwr)
        self.motor_cur_L_buf.append(float(self._motor_cur_L_A))
        self.motor_cur_R_buf.append(float(self._motor_cur_R_A))
        self.motor_rpm_L_buf.append(float(self._motor_rpm_L))
        self.motor_rpm_R_buf.append(float(self._motor_rpm_R))
        self.motor_pos_L_buf.append(float(self._motor_pos_L_deg))
        self.motor_pos_R_buf.append(float(self._motor_pos_R_deg))

        if hasattr(self, 'plot_page_gait') and self.plot_page_gait is not None:
            self.plot_page_gait.feed_sample(
                float(t),
                float(L_angle), float(R_angle),
                self.L_tau_d_buf[-1], self.R_tau_d_buf[-1],
                float(L_vel), float(R_vel),
                L_pwr, R_pwr,
            )

        if log_csv and hasattr(self, '_csv_writer'):
            now_wall = time.time()
            event_txt = ""
            if self._align_events_pending:
                event_txt = " | ".join(self._align_events_pending)
                self._align_events_pending.clear()
            rx_tag_text = self._last_rx_tag_text if self._last_rx_tag_text else self._last_rx_tag_char
            self._csv_writer.writerow([
                f'{float(t):.3f}',
                f'{float(L_angle):.3f}', f'{float(R_angle):.3f}',
                str(int(self._uplink_prev_t_cs) & 0xFFFF if self._uplink_prev_t_cs is not None else -1),
                f'{float(self._uplink_t_unwrapped_s):.3f}',
                f'{float(L_tau_d):.4f}', f'{float(R_tau_d):.4f}',
                f'{float(L_tau):.4f}',   f'{float(R_tau):.4f}',
                f'{float(L_vel):.3f}',   f'{float(R_vel):.3f}',
                f'{L_pwr:.4f}',   f'{R_pwr:.4f}',
                str(self._signal_source_mode),
                str(self._signal_source_active),
                str(self._power_source_mode),
                str(self._power_source_active),
                f'{float(self._raw_ang_L):.3f}', f'{float(self._raw_ang_R):.3f}',
                f'{float(self._raw_vel_L):.3f}', f'{float(self._raw_vel_R):.3f}',
                f'{float(self._raw_cmd_L):.4f}', f'{float(self._raw_cmd_R):.4f}',
                f'{float(self._sync_ang_L):.3f}', f'{float(self._sync_ang_R):.3f}',
                f'{float(self._sync_vel_L):.3f}', f'{float(self._sync_vel_R):.3f}',
                f'{float(self._sync_cmd_L):.4f}', f'{float(self._sync_cmd_R):.4f}',
                f'{float(self._phys_pwr_L):.4f}', f'{float(self._phys_pwr_R):.4f}',
                f'{float(self._ctrl_pwr_L):.4f}', f'{float(self._ctrl_pwr_R):.4f}',
                f'{float(self._motor_cur_L_A):.4f}', f'{float(self._motor_cur_R_A):.4f}',
                f'{float(self._motor_rpm_L):.3f}', f'{float(self._motor_rpm_R):.3f}',
                f'{float(self._motor_pos_L_deg):.3f}', f'{float(self._motor_pos_R_deg):.3f}',
                str(int(1 if self._motor_telem_valid else 0)),
                str(int(1 if self._motor_cur_valid else 0)),
                str(int(1 if self._motor_rpm_valid else 0)),
                str(int(1 if self._motor_pos_valid else 0)),
                str(int(self._sync_sample_id) & 0xFFFF),
                str(int(1 if self._sync_from_pi else 0)),
                f'{float(gait_freq_hz):.3f}',
                f'{(1000.0 / float(gait_freq_hz)):.3f}' if float(gait_freq_hz) > 0.01 else '0.000',
                f'{float(self._uplink_t_unwrapped_s):.3f}',
                f'{now_wall:.6f}',
                f'{(now_wall - float(self._csv_start_wall_time)):.3f}',
                str(int(self._csv_sample_idx)),
                str(self._csv_session_id),
                ALGO_NAMES.get(self._algo_select, "?"),
                str(self._current_tag),
                str(self._last_rx_tag_char),
                str(rx_tag_text),
                str(event_txt),
                str(int(self._rl_cfg_tx_seq)),
                str(int(1 if self._rpi_online else 0)),
                str(int(self._rpi_status_version)),
                str(int(self._rpi_nn_type)),
                f'{float(self._rpi_delay_ms_L):.3f}',
                f'{float(self._rpi_delay_ms_R):.3f}',
                f'{float(self._rpi_power_ratio_L):.6f}',
                f'{float(self._rpi_power_ratio_R):.6f}',
                f'{float(self._rpi_pos_per_s_L):.4f}',
                f'{float(self._rpi_pos_per_s_R):.4f}',
                f'{float(self._rpi_neg_per_s_L):.4f}',
                f'{float(self._rpi_neg_per_s_R):.4f}',
                f'{float(self._imufree_phi_L_deg):.2f}',
                f'{float(self._imufree_phi_R_deg):.2f}',
                f'{float(self._imufree_ratio_L):.4f}',
                f'{float(self._imufree_ratio_R):.4f}',
                str(int(1 if self._imufree_auto_enable else 0)),
                str(int(1 if self._imufree_motion_valid_L else 0)),
                str(int(1 if self._imufree_motion_valid_R else 0)),
                str(int(1 if self._imufree_mirror_active else 0)),
            ])
            self._csv_sample_idx += 1
            if now_wall - self._csv_last_flush > 1.0:
                self._csv_file.flush()
                self._csv_last_flush = now_wall

        self._last_render_values = (
            float(L_angle), float(R_angle),
            float(L_tau_d), float(R_tau_d),
            float(L_tau), float(R_tau),
            float(L_pwr), float(R_pwr),
        )
        self._render_dirty = True
        return L_pwr, R_pwr

    def _render_interval_s(self):
        return 1.0 / max(1.0, float(self._render_fps_normal))

    def _maybe_render_plot(self, now=None, force=False):
        if now is None:
            now = time.time()
        if not force and not self._render_dirty:
            return
        if (not force) and (now - self._last_render_ts) < self._render_interval_s():
            return
        self._render_plot_frame(now)

    def _render_plot_frame(self, now=None):
        if now is None:
            now = time.time()
        tl = list(self.t_buffer)
        if not tl:
            return

        R_IMU = list(self.R_IMU_buf)
        R_tau = list(self.R_tau_buf)
        R_tau_d = list(self.R_tau_d_buf)
        R_vel = list(self.R_vel_buf)
        R_pwr = list(self.R_pwr_buf)
        L_IMU = list(self.L_IMU_buf)
        L_tau = list(self.L_tau_buf)
        L_tau_d = list(self.L_tau_d_buf)
        L_vel = list(self.L_vel_buf)
        L_pwr = list(self.L_pwr_buf)
        mcurL = list(self.motor_cur_L_buf)
        mcurR = list(self.motor_cur_R_buf)
        mrpmL = list(self.motor_rpm_L_buf)
        mrpmR = list(self.motor_rpm_R_buf)
        mposL = list(self.motor_pos_L_buf)
        mposR = list(self.motor_pos_R_buf)

        self.L_angle_line.setData(tl, R_IMU)
        self.L_tau_line.setData(tl, R_tau)
        self.L_tau_d_line.setData(tl, R_tau_d)
        self.L_vel_line.setData(tl, R_vel)
        self.L_pwr_line.setData(tl, R_pwr)
        self.R_angle_line.setData(tl, L_IMU)
        self.R_tau_line.setData(tl, L_tau)
        self.R_tau_d_line.setData(tl, L_tau_d)
        self.R_vel_line.setData(tl, L_vel)
        self.R_pwr_line.setData(tl, L_pwr)
        self.motor_cur_L_line.setData(tl, mcurL)
        self.motor_cur_R_line.setData(tl, mcurR)
        self.motor_rpm_L_line.setData(tl, mrpmL)
        self.motor_rpm_R_line.setData(tl, mrpmR)
        self.motor_pos_L_line.setData(tl, mposL)
        self.motor_pos_R_line.setData(tl, mposR)

        self.right_leg_mcur_line.setData(tl, mcurL)
        self.right_leg_mrpm_line.setData(tl, mrpmL)
        self.right_leg_mpos_line.setData(tl, mposL)
        self.left_leg_mcur_line.setData(tl, mcurR)
        self.left_leg_mrpm_line.setData(tl, mrpmR)
        self.left_leg_mpos_line.setData(tl, mposR)
        self._update_power_strip(tl, R_pwr, 'right')
        self._update_power_strip(tl, L_pwr, 'left')

        if self.sw_auto_scroll.isChecked() and len(tl) > 1:
            x0 = tl[0]
            x1 = tl[-1]
            self.plot_left.getViewBox().setXRange(x0, x1, padding=0.02)
            self.plot_right.getViewBox().setXRange(x0, x1, padding=0.02)
            self.motor_plot_current.getViewBox().setXRange(x0, x1, padding=0.02)
            self.motor_plot_rpm.getViewBox().setXRange(x0, x1, padding=0.02)
            self.motor_plot_pos.getViewBox().setXRange(x0, x1, padding=0.02)

        if self._last_render_values is not None:
            (L_angle, R_angle, L_tau_d, R_tau_d,
             L_tau, R_tau, L_pwr_now, R_pwr_now) = self._last_render_values
            self.lbl_Lang.setText(f"L: {L_angle:.1f} deg")
            self.lbl_Rang.setText(f"R: {R_angle:.1f} deg")
            self.lbl_Lcmd.setText(f"L cmd: {L_tau_d:.1f} Nm")
            self.lbl_Rcmd.setText(f"R cmd: {R_tau_d:.1f} Nm")
            self.lbl_Ltau.setText(f"L est: {L_tau:.1f} Nm")
            self.lbl_Rtau.setText(f"R est: {R_tau:.1f} Nm")
            self.lbl_Lpwr.setText(f"L pwr: {L_pwr_now:.2f} W")
            self.lbl_Rpwr.setText(f"R pwr: {R_pwr_now:.2f} W")
            if hasattr(self, "lbl_motor_page_state"):
                if self._motor_telem_valid:
                    self.lbl_motor_page_state.setText(
                        f"Motor telem OK | "
                        f"L: {self._motor_cur_L_A:+.1f}A {self._motor_rpm_L:+.0f}rpm {self._motor_pos_L_deg:+.1f}deg  "
                        f"R: {self._motor_cur_R_A:+.1f}A {self._motor_rpm_R:+.0f}rpm {self._motor_pos_R_deg:+.1f}deg"
                    )
                else:
                    self.lbl_motor_page_state.setText("Motor telemetry: waiting...")

        self._render_dirty = False
        self._last_render_ts = now

    def _on_win_size_changed(self, val):
        self.win_size = val
        for attr in ['t_buffer', 'L_IMU_buf', 'R_IMU_buf', 'L_tau_buf', 'R_tau_buf',
                     'L_tau_d_buf', 'R_tau_d_buf', 'L_vel_buf', 'R_vel_buf',
                     'L_pwr_buf', 'R_pwr_buf',
                     'motor_cur_L_buf', 'motor_cur_R_buf',
                     'motor_rpm_L_buf', 'motor_rpm_R_buf',
                     'motor_pos_L_buf', 'motor_pos_R_buf']:
            old = getattr(self, attr)
            setattr(self, attr, deque(old, maxlen=val))
        self._render_dirty = True

    # ================================================================ Theme
    def _on_theme_toggled(self, checked):
        self._dark_mode = checked
        self.lbl_theme_icon.setText("Dark" if checked else "Light")
        self._apply_theme()

    def _apply_theme(self):
        global C
        C = AppleColors.Dark if self._dark_mode else AppleColors.Light

        qss = _build_qss(C)
        app = QtWidgets.QApplication.instance()
        if app is not None:
            app.setStyleSheet(qss)

            tip_pal = QPalette(QToolTip.palette())
            tip_pal.setColor(QPalette.ToolTipBase, QColor(28, 28, 30, 245))
            tip_pal.setColor(QPalette.ToolTipText, QColor("#f5f5f7"))
            QToolTip.setPalette(tip_pal)
            QToolTip.setFont(QFont("-apple-system", 12))
        self.setStyleSheet(qss)

        self._imu_ok_state_cache = [None] * 6
        self._imu_batt_style_cache = [None] * 6

        # Update cards
        for card in self._cards:
            card.update_palette()

        # Update segmented controls
        for seg in self._segmented_ctrls:
            seg.update_palette()

        for pw in [self.plot_left, self.plot_right]:
            pw.setBackground(C.plot_bg)

            pw.getPlotItem().getAxis('bottom').setPen(C.plot_fg)
            pw.getPlotItem().getAxis('bottom').setTextPen(C.plot_fg)

            pw.getPlotItem().getAxis('left').setPen(C.green)
            pw.getPlotItem().getAxis('left').setTextPen(C.green)
            pw.getPlotItem().getAxis('left').setLabel('Angle', units='deg', color=C.green)

            pw.getPlotItem().getAxis('right').setPen(C.blue)
            pw.getPlotItem().getAxis('right').setTextPen(C.blue)
            pw.getPlotItem().getAxis('right').setLabel('Torque', units='Nm', color=C.blue)
            pw.getPlotItem().titleLabel.setText(
                pw.getPlotItem().titleLabel.text, color=C.plot_fg)
            # Grid
            pw.getPlotItem().getAxis('left').setGrid(100)
            pw.getPlotItem().getAxis('bottom').setGrid(100)

        for ax in [self._ax_vel_L, self._ax_vel_R]:
            ax.setPen(C.teal)
            ax.setTextPen(C.teal)

        for ax in [self._ax_pwr_L, self._ax_pwr_R]:
            ax.setPen(C.purple)
            ax.setTextPen(C.purple)

        for ax in [getattr(self, '_ax_mcur_L', None), getattr(self, '_ax_mcur_R', None)]:
            if ax is None:
                continue
            ax.setPen(QColor("#30d158"))
            ax.setTextPen(QColor("#30d158"))
        for ax in [getattr(self, '_ax_mrpm_L', None), getattr(self, '_ax_mrpm_R', None)]:
            if ax is None:
                continue
            ax.setPen(QColor("#ff9f0a"))
            ax.setTextPen(QColor("#ff9f0a"))
        for ax in [getattr(self, '_ax_mpos_L', None), getattr(self, '_ax_mpos_R', None)]:
            if ax is None:
                continue
            ax.setPen(QColor("#64d2ff"))
            ax.setTextPen(QColor("#64d2ff"))

        # Compact power strips
        for strip in [self.pwr_strip_right, self.pwr_strip_left]:
            strip.setBackground(C.plot_bg)
            strip.getAxis('left').setPen(C.text2)
            strip.getAxis('left').setTextPen(C.text2)
            strip.getAxis('bottom').setPen(C.plot_fg)
            strip.getAxis('bottom').setTextPen(C.plot_fg)
        self._update_power_strip_titles(force=True)
        self.pwr_strip_right_zero.setPen(pg.mkPen(C.separator, width=1.2))
        self.pwr_strip_left_zero.setPen(pg.mkPen(C.separator, width=1.2))
        self.pwr_strip_right_pos.setPen(pg.mkPen(C.green, width=1.2))
        self.pwr_strip_left_pos.setPen(pg.mkPen(C.green, width=1.2))
        self.pwr_strip_right_neg.setPen(pg.mkPen(C.red, width=1.2))
        self.pwr_strip_left_neg.setPen(pg.mkPen(C.red, width=1.2))
        green_fill = QColor(C.green); green_fill.setAlpha(96)
        red_fill = QColor(C.red); red_fill.setAlpha(96)
        self.pwr_strip_right_fill_pos.setBrush(pg.mkBrush(green_fill))
        self.pwr_strip_left_fill_pos.setBrush(pg.mkBrush(green_fill))
        self.pwr_strip_right_fill_neg.setBrush(pg.mkBrush(red_fill))
        self.pwr_strip_left_fill_neg.setBrush(pg.mkBrush(red_fill))

        for pw in [getattr(self, 'motor_plot_current', None), getattr(self, 'motor_plot_rpm', None), getattr(self, 'motor_plot_pos', None)]:
            if pw is None:
                continue
            pw.setBackground(C.plot_bg)
            pw.getPlotItem().getAxis('bottom').setPen(C.plot_fg)
            pw.getPlotItem().getAxis('bottom').setTextPen(C.plot_fg)
            pw.getPlotItem().getAxis('left').setPen(C.plot_fg)
            pw.getPlotItem().getAxis('left').setTextPen(C.plot_fg)
            pw.getPlotItem().titleLabel.setText(pw.getPlotItem().titleLabel.text, color=C.plot_fg)
        if hasattr(self, 'lbl_motor_page_state'):
            self.lbl_motor_page_state.setStyleSheet(
                f"font-size:12px; color:{C.text2}; background:transparent; padding:2px 4px;")

        # Toggle colors
        self.sw_auto_scroll._on_color = C.blue
        self.sw_auto_scroll._off_color = C.fill
        self.sw_auto_scroll.update()
        self.sw_persist._on_color = C.blue
        self.sw_persist._off_color = C.fill
        self.sw_persist.update()
        self.sw_theme._off_color = C.fill
        self.sw_theme.update()
        self._set_plot_page(self._plot_page)

        for combo in self._combo_boxes:
            view = combo.view()
            if view is None:
                continue
            pal = view.palette()

            pal.setColor(QPalette.Base, QColor("#ffffff"))
            pal.setColor(QPalette.Text, QColor("#111111"))
            pal.setColor(QPalette.Highlight, QColor("#dfe8ff"))
            pal.setColor(QPalette.HighlightedText, QColor("#000000"))
            view.setPalette(pal)

        # Confirm button (accent)
        self.btn_algo_confirm.setStyleSheet(f"""
            QPushButton {{
                background-color: {C.blue};
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 14px;
                font-weight: 600;
                padding: 8px 16px;
            }}
            QPushButton:hover {{
                background-color: {C.blue};
                opacity: 0.85;
            }}
        """)

        self.btn_imu_init.setStyleSheet(f"""
            QPushButton {{
                background-color: {C.blue};
                color: white; border: none; border-radius: 8px;
                font-weight: 600; font-size: 12px; padding: 4px 10px;
            }}
        """)
        self.btn_motor_init.setStyleSheet(f"""
            QPushButton {{
                background-color: {C.orange};
                color: white; border: none; border-radius: 8px;
                font-weight: 600; font-size: 12px; padding: 4px 10px;
            }}
        """)
        self.btn_brand_apply.setStyleSheet(f"""
            QPushButton {{
                background-color: {C.blue};
                color: white; border: none; border-radius: 8px;
                font-weight: 600; font-size: 12px; padding: 4px 10px;
            }}
        """)
        self.btn_refresh_ports.setStyleSheet(f"""
            QPushButton {{
                background-color: {C.fill};
                color: {C.text};
                border: none;
                border-radius: 8px;
                font-weight: 600;
                font-size: 12px;
                padding: 4px 10px;
            }}
            QPushButton:hover {{
                background-color: {C.separator};
            }}
        """)
        if hasattr(self, "btn_pi_profile_cfg"):
            self.btn_pi_profile_cfg.setStyleSheet(f"""
                QPushButton {{
                    background-color: {C.fill};
                    color: {C.text};
                    border: none;
                    border-radius: 8px;
                    font-weight: 600;
                    font-size: 12px;
                    padding: 4px 10px;
                }}
                QPushButton:hover {{ background-color: {C.separator}; }}
            """)
        if hasattr(self, "btn_pi_rl_start_legdcp"):
            self.btn_pi_rl_start_legdcp.setStyleSheet(f"""
                QPushButton {{
                    background-color: {C.fill};
                    color: {C.text};
                    border: none;
                    border-radius: 8px;
                    font-weight: 600;
                    font-size: 12px;
                    padding: 4px 10px;
                }}
                QPushButton:hover {{ background-color: {C.separator}; }}
            """)
        if hasattr(self, "btn_pi_rl_start_pd"):
            self.btn_pi_rl_start_pd.setStyleSheet(f"""
                QPushButton {{
                    background-color: {C.fill};
                    color: {C.text};
                    border: none;
                    border-radius: 8px;
                    font-weight: 600;
                    font-size: 12px;
                    padding: 4px 10px;
                }}
                QPushButton:hover {{ background-color: {C.separator}; }}
            """)
        if hasattr(self, "btn_pi_rl_start_pf"):
            self.btn_pi_rl_start_pf.setStyleSheet(f"""
                QPushButton {{
                    background-color: {C.fill};
                    color: {C.text};
                    border: none;
                    border-radius: 8px;
                    font-weight: 600;
                    font-size: 12px;
                    padding: 4px 10px;
                }}
                QPushButton:hover {{ background-color: {C.separator}; }}
            """)
        if hasattr(self, "btn_pi_rl_start_myo1966"):
            self.btn_pi_rl_start_myo1966.setStyleSheet(f"""
                QPushButton {{
                    background-color: {C.fill};
                    color: {C.text};
                    border: none;
                    border-radius: 8px;
                    font-weight: 600;
                    font-size: 12px;
                    padding: 4px 10px;
                }}
                QPushButton:hover {{ background-color: {C.separator}; }}
            """)
        if hasattr(self, "btn_pi_rl_start_myo2293"):
            self.btn_pi_rl_start_myo2293.setStyleSheet(f"""
                QPushButton {{
                    background-color: {C.fill};
                    color: {C.text};
                    border: none;
                    border-radius: 8px;
                    font-weight: 600;
                    font-size: 12px;
                    padding: 4px 10px;
                }}
                QPushButton:hover {{ background-color: {C.separator}; }}
            """)
        if hasattr(self, "btn_pi_rl_stop"):
            self.btn_pi_rl_stop.setStyleSheet(f"""
                QPushButton {{
                    background-color: {C.red};
                    color: white;
                    border: none;
                    border-radius: 8px;
                    font-weight: 600;
                    font-size: 12px;
                    padding: 4px 10px;
                }}
                QPushButton:hover {{ background-color: #e02a20; }}
            """)
        if hasattr(self, "lbl_pi_rl_remote_state"):
            txt = self.lbl_pi_rl_remote_state.text()
            self._pi_rl_remote_status_sig = None
            self._set_pi_rl_remote_state(txt, self._infer_pi_rl_remote_color(txt), force=True)
        if hasattr(self, "note_raw_data"):
            self.note_raw_data.setStyleSheet(
                f"background:{C.fill}; border:1px solid {C.teal}; border-radius:4px;")
        if hasattr(self, "lbl_rl_filter_state"):
            self.lbl_rl_filter_state.setStyleSheet(
                f"color:{C.text2}; font-size:11px; background:transparent; padding-top:2px;"
            )
            self._update_rl_filter_state_label()
        if hasattr(self, "lbl_imu_batt_title"):
            self.lbl_imu_batt_title.setStyleSheet(
                f"color:{C.text2}; font-size:11px; font-weight:600; background:transparent;"
            )

        # Section labels
        for lbl in _section_labels:
            lbl.setStyleSheet(f"""
                color: {C.text2}; font-size: 12px; font-weight: 500;
                text-transform: uppercase; padding: 4px 0px; background: transparent;
            """)

        self.lbl_imu.setStyleSheet(f"font-size:13px; font-weight:400; background:transparent; color:{C.text2};")
        self.lbl_maxt.setStyleSheet(f"font-size:13px; font-weight:400; background:transparent; color:{C.text2};")
        self.lbl_tag_state.setStyleSheet(f"font-size:13px; font-weight:600; background:transparent; color:{C.text};")
        self.lbl_tag_timer.setStyleSheet(f"font-size:13px; font-weight:400; background:transparent; color:{C.text2};")
        self.lbl_tag_rx.setStyleSheet(f"font-size:13px; font-weight:400; background:transparent; color:{C.text2};")
        self.lbl_tag_gait.setStyleSheet(f"font-size:13px; font-weight:400; background:transparent; color:{C.text2};")
        self.lbl_replay_progress_cur.setStyleSheet(
            f"font-size:11px; color:{C.text2}; background:transparent; min-width:56px;")
        self.lbl_replay_progress_total.setStyleSheet(
            f"font-size:11px; color:{C.text2}; background:transparent; min-width:64px;")
        self.lbl_replay_progress_rows.setStyleSheet(
            f"font-size:11px; color:{C.text2}; background:transparent;")
        self.sld_replay_progress.setStyleSheet(f"""
            QSlider::groove:horizontal {{
                height: 6px;
                background: {C.fill};
                border-radius: 3px;
            }}
            QSlider::sub-page:horizontal {{
                background: {C.blue};
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                width: 12px;
                margin: -4px 0;
                background: {C.text};
                border-radius: 6px;
            }}
        """)
        self._set_replay_load_btn_active(self._replay_mode)

        # Re-apply power style
        self._set_power_ui(self.btn_power.isChecked())
        self._update_dir_btns()
        self._update_brand_apply_label()

    # ================================================================ Capture
    def _apply_record_idle_style(self):
        self.btn_record.setStyleSheet(f"""
            QPushButton {{
                font-size:11px; padding:2px 10px; font-weight:600;
                background-color:{C.purple}; color:white;
                border:none; border-radius:8px;
            }}
            QPushButton:hover {{ background-color:#9f42ce; }}
        """)

    def _take_screenshot(self):
        os.makedirs(self._capture_dir, exist_ok=True)
        fname = datetime.now().strftime("screenshot_%Y%m%d_%H%M%S.png")
        path = os.path.join(self._capture_dir, fname)
        pixmap = self.grab()
        pixmap.save(path, "PNG")

        self.btn_screenshot.setText("Saved!")
        self.btn_screenshot.setStyleSheet(f"""
            QPushButton {{
                font-size:11px; padding:2px 10px; font-weight:600;
                background-color:{C.green}; color:white;
                border:none; border-radius:8px;
            }}
        """)
        self.lbl_status.setText(f"Screenshot saved: {fname}")
        QTimer.singleShot(1500, self._reset_screenshot_btn)

    def _reset_screenshot_btn(self):
        self.btn_screenshot.setText("Screenshot")
        self.btn_screenshot.setStyleSheet(f"""
            QPushButton {{
                font-size:11px; padding:2px 10px; font-weight:600;
                background-color:{C.teal}; color:white;
                border:none; border-radius:8px;
            }}
            QPushButton:hover {{ background-color:#4ab8ea; }}
        """)

    def _toggle_recording(self):
        if self._recording:
            self._stop_recording()
        else:
            self._start_recording()

    def _resolve_ffmpeg_path(self):
        exe_name = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
        candidates = []

        # 1) Explicit override.
        env_path = os.environ.get("EXO_FFMPEG", "").strip()
        if env_path:
            candidates.append(env_path)

        if getattr(sys, "frozen", False):
            exe_dir = os.path.dirname(sys.executable)
            candidates.append(os.path.join(exe_dir, "bin", exe_name))
            candidates.append(os.path.join(exe_dir, exe_name))
            meipass = getattr(sys, "_MEIPASS", "")
            if meipass:
                candidates.append(os.path.join(meipass, "bin", exe_name))
                candidates.append(os.path.join(meipass, exe_name))

        base_dir = os.path.dirname(os.path.abspath(__file__))
        candidates.append(os.path.join(base_dir, "bin", exe_name))
        found = shutil.which("ffmpeg")
        if found:
            candidates.append(found)
        if os.name != "nt":
            candidates.extend(["/opt/homebrew/bin/ffmpeg", "/usr/local/bin/ffmpeg", "/usr/bin/ffmpeg"])
        try:
            import imageio_ffmpeg  # type: ignore
            candidates.append(imageio_ffmpeg.get_ffmpeg_exe())
        except Exception:
            pass

        seen = set()
        for p in candidates:
            if not p:
                continue
            norm = os.path.abspath(p)
            if norm in seen:
                continue
            seen.add(norm)
            if os.path.isfile(norm) and os.access(norm, os.X_OK):
                return norm
        return None

    def _record_writer_loop(self, target_dir, ext, jpg_quality):
        """Background writer: consume QImage frames and persist to disk."""
        idx = 0
        q = self._record_queue
        if q is None:
            return
        while True:
            item = q.get()
            if item is None:
                q.task_done()
                break
            out_path = os.path.join(target_dir, f"frame_{idx:06d}.{ext}")
            ok = False
            try:
                if ext.lower() in ("jpg", "jpeg"):
                    ok = bool(item.save(out_path, "JPG", int(jpg_quality)))
                else:
                    ok = bool(item.save(out_path))
            except Exception:
                ok = False
            if ok:
                idx += 1
                self._record_saved_count = idx
            else:
                self._record_drop_count += 1
            q.task_done()

    def _enqueue_record_frame(self, image):
        q = self._record_queue
        if q is None:
            return False
        try:
            q.put_nowait(image)
            return True
        except queue.Full:

            try:
                _old = q.get_nowait()
                q.task_done()
                self._record_drop_count += 1
            except queue.Empty:
                pass
            try:
                q.put_nowait(image)
                return True
            except queue.Full:
                self._record_drop_count += 1
                return False

    def _start_recording(self):
        os.makedirs(self._capture_dir, exist_ok=True)
        self._record_tmp_dir = tempfile.mkdtemp(prefix="gui_rec_")
        self._record_frame_idx = 0
        self._record_drop_count = 0
        self._record_saved_count = 0
        self._recording = True
        self._record_start_time = time.time()
        self._record_status_last_ts = 0.0
        self._record_queue = queue.Queue(maxsize=int(self._record_queue_max))
        self._record_writer_thread = threading.Thread(
            target=self._record_writer_loop,
            args=(self._record_tmp_dir, self._record_ext, int(self._record_jpg_quality)),
            name="hip-gui-record-writer",
            daemon=True,
        )
        self._record_writer_thread.start()
        self.btn_record.setText("Stop")
        self.btn_record.setStyleSheet(f"""
            QPushButton {{
                font-size:11px; padding:2px 10px; font-weight:600;
                background-color:{C.red}; color:white;
                border:none; border-radius:8px;
            }}
            QPushButton:hover {{ background-color:#e02a20; }}
        """)
        self._record_timer = QTimer(self)
        self._record_timer.setInterval(max(1, int(round(1000.0 / float(self._record_fps)))))
        self._record_timer.timeout.connect(self._capture_frame)
        self._record_timer.start()
        self.lbl_status.setText("Recording...")

    def _capture_frame(self):
        if not self._recording or not self._record_tmp_dir:
            return
        image = self.grab().toImage().copy()
        self._enqueue_record_frame(image)
        self._record_frame_idx += 1
        now = time.time()
        if now - self._record_status_last_ts >= 0.2:
            elapsed = now - self._record_start_time
            mm = int(elapsed // 60)
            ss = elapsed - mm * 60
            self.lbl_status.setText(
                f"Recording... {mm:02d}:{ss:04.1f}  "
                f"(cap:{self._record_frame_idx} save:{self._record_saved_count} drop:{self._record_drop_count})")
            self._record_status_last_ts = now

    def _stop_recording(self):
        self._recording = False
        if self._record_timer:
            self._record_timer.stop()
            self._record_timer = None
        self.btn_record.setText("Record")
        self._apply_record_idle_style()

        if self._record_queue is not None:
            pushed_stop = False
            while not pushed_stop:
                try:
                    self._record_queue.put(None, timeout=0.05)
                    pushed_stop = True
                except queue.Full:
                    QtWidgets.QApplication.processEvents(QEventLoop.AllEvents, 10)
                    time.sleep(0.01)
            deadline = time.time() + 8.0
            while getattr(self._record_queue, "unfinished_tasks", 0) > 0 and time.time() < deadline:
                QtWidgets.QApplication.processEvents(QEventLoop.AllEvents, 10)
                time.sleep(0.01)
        if self._record_writer_thread and self._record_writer_thread.is_alive():
            self._record_writer_thread.join(timeout=1.5)
        self._record_writer_thread = None
        self._record_queue = None

        if self._record_saved_count == 0:
            if self._record_tmp_dir:
                shutil.rmtree(self._record_tmp_dir, ignore_errors=True)
            self.lbl_status.setText("Recording cancelled (no frames)")
            self._record_tmp_dir = None
            return

        ts = datetime.now().strftime("recording_%Y%m%d_%H%M%S")
        mp4_path = os.path.join(self._capture_dir, ts + ".mp4")
        frame_pattern = os.path.join(self._record_tmp_dir, f"frame_%06d.{self._record_ext}")
        elapsed = time.time() - self._record_start_time
        dur_str = f"{int(elapsed // 60):02d}:{elapsed % 60:04.1f}"
        self._ffmpeg_path = self._resolve_ffmpeg_path()
        saved = int(self._record_saved_count)
        captured = int(self._record_frame_idx)
        dropped = int(self._record_drop_count)

        try:
            subprocess.run(
                [self._ffmpeg_path, "-y", "-hide_banner", "-loglevel", "error",
                 "-framerate", str(self._record_fps),
                 "-i", frame_pattern,
                 "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                 "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                 "-crf", "18", mp4_path],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=180)
            shutil.rmtree(self._record_tmp_dir, ignore_errors=True)
            msg = (f"Recording saved!\n\nFile: {ts}.mp4\nDuration: {dur_str}\n"
                   f"Captured: {captured}\nSaved: {saved}\nDropped: {dropped}")
            self.lbl_status.setText(f"Recording saved: {ts}.mp4 ({dur_str}, save:{saved}, drop:{dropped})")

            self.btn_record.setText("Saved!")
            self.btn_record.setStyleSheet(f"""
                QPushButton {{
                    font-size:11px; padding:2px 10px; font-weight:600;
                    background-color:{C.green}; color:white;
                    border:none; border-radius:8px;
                }}
            """)
            QTimer.singleShot(2000, self._reset_record_btn)
            QMessageBox.information(self, "Recording Saved", msg)
        except (FileNotFoundError, TypeError, subprocess.SubprocessError):
            fallback = os.path.join(self._capture_dir, ts)
            shutil.move(self._record_tmp_dir, fallback)
            msg = (f"ffmpeg not found, frames saved as images.\n\n"
                   f"Folder: {ts}/\nCaptured: {captured}\nSaved: {saved}\nDropped: {dropped}\nDuration: {dur_str}")
            self.lbl_status.setText(f"Frames saved: {ts}/ (save:{saved}, drop:{dropped})")
            QMessageBox.warning(self, "Recording Saved (frames)", msg)

        self._record_tmp_dir = None

    def _reset_record_btn(self):
        self.btn_record.setText("Record")
        self._apply_record_idle_style()

    # ================================================================ Replay
    def _load_replay_mapping(self):
        path = getattr(self, "_replay_mapping_path", "")
        if not path or not os.path.exists(path):
            return {}
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return {}
            clean = {}
            for k, v in data.items():
                if not isinstance(k, str) or not k:
                    continue
                if isinstance(v, str):
                    vv = v.strip()
                    if not vv:
                        continue

                    if k in REPLAY_POWER_COLUMNS and vv == REPLAY_AUTO_COMPUTE:
                        continue
                    clean[k] = [vv]
                    continue
                if isinstance(v, list):
                    candidates = []
                    for item in v:
                        if not isinstance(item, str):
                            continue
                        col = item.strip()
                        if not col:
                            continue
                        if k in REPLAY_POWER_COLUMNS and col == REPLAY_AUTO_COMPUTE:
                            continue
                        if col not in candidates:
                            candidates.append(col)
                    if candidates:
                        clean[k] = candidates
            return clean
        except (OSError, json.JSONDecodeError):
            return {}

    def _save_replay_mapping(self):
        serializable = {}
        for key in REPLAY_PLOT_COLUMN_ALIASES.keys():
            cands = self._get_replay_mapping_candidates(key)
            if isinstance(cands, list) and cands:
                serializable[key] = cands
        try:
            with open(self._replay_mapping_path, "w", encoding="utf-8") as f:
                json.dump(serializable, f, ensure_ascii=False, indent=2)
        except OSError as e:
            QMessageBox.warning(self, "Replay", f"映射保存失败:\n{e}")

    def _get_replay_mapping_candidates(self, key):
        mapped = self._replay_col_mapping.get(key, [])
        if isinstance(mapped, str):
            mapped = [mapped]
        if not isinstance(mapped, list):
            return []
        out = []
        for item in mapped:
            if not isinstance(item, str):
                continue
            col = item.strip()
            if not col:
                continue
            if key in REPLAY_POWER_COLUMNS and col == REPLAY_AUTO_COMPUTE:
                continue
            if col not in out:
                out.append(col)
        return out

    def _merge_replay_mapping_choice(self, key, mapped_value):
        if not isinstance(mapped_value, str):
            return
        col = mapped_value.strip()
        if not col:
            return
        existing = self._get_replay_mapping_candidates(key)
        existing = [x for x in existing if x != col]
        existing.insert(0, col)
        self._replay_col_mapping[key] = existing

    def _prompt_replay_column_mapping(self, headers, missing_keys):
        if not headers:
            return None

        dlg = QDialog(self)
        dlg.setWindowTitle("CSV 关键词映射")
        dlg.setModal(True)
        dlg.resize(560, 320)

        lay = QVBoxLayout(dlg)
        tip = QLabel(
            "检测到以下绘图关键词缺失，请选择 CSV 中对应列。\n"
            "功率列若缺失将按 0W 显示（不做本地估算）。\n\n"
            + ", ".join(missing_keys)
        )
        tip.setWordWrap(True)
        lay.addWidget(tip)

        form = QFormLayout()
        combos = {}
        for key in missing_keys:
            combo = QComboBox()
            for h in headers:
                combo.addItem(h, h)
            saved = self._replay_col_mapping.get(key, "")
            candidates = self._get_replay_mapping_candidates(key)
            if isinstance(candidates, list):
                for cand in candidates:
                    idx = combo.findData(cand)
                    if idx >= 0:
                        combo.setCurrentIndex(idx)
                        break
            form.addRow(f"{key} ->", combo)
            combos[key] = combo
        lay.addLayout(form)

        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        lay.addWidget(btns)

        if dlg.exec_() != QDialog.Accepted:
            return None

        resolved = {}
        for key, combo in combos.items():
            col = combo.currentData()
            if not isinstance(col, str) or not col.strip():
                QMessageBox.warning(self, "Replay", f"{key} 未选择映射列。")
                return None
            resolved[key] = col.strip()
        return resolved

    def _resolve_replay_plot_columns(self, fieldnames):
        headers = [h for h in (fieldnames or []) if isinstance(h, str) and h]
        if not headers:
            raise ValueError("CSV header missing")

        resolved = {}
        missing = []
        for key, aliases in REPLAY_PLOT_COLUMN_ALIASES.items():
            candidates = self._get_replay_mapping_candidates(key)
            if isinstance(candidates, list):
                hit = next((c for c in candidates if c in headers), None)
                if hit is not None:
                    resolved[key] = hit
                    continue
            found = None
            for alias in aliases:
                if alias in headers:
                    found = alias
                    break
            if found is not None:
                resolved[key] = found
            else:
                if key in REPLAY_OPTIONAL_COLUMNS:
                    resolved[key] = None
                else:
                    missing.append(key)

        if missing:
            user_map = self._prompt_replay_column_mapping(headers, missing)
            if user_map is None:
                raise ValueError("CSV 关键词映射已取消")
            for key, mapped in user_map.items():
                self._merge_replay_mapping_choice(key, mapped)
                resolved[key] = mapped
            self._save_replay_mapping()

        return resolved

    def _resolve_replay_time_key(self, headers):
        for key in REPLAY_TIME_CANDIDATES:
            if key in headers:
                return key
        return None

    def _format_replay_time(self, t_s):
        t = max(0.0, float(t_s))
        h = int(t // 3600.0)
        m = int((t % 3600.0) // 60.0)
        s = t - (h * 3600.0 + m * 60.0)
        if h > 0:
            return f"{h:d}:{m:02d}:{s:04.1f}"
        return f"{m:02d}:{s:04.1f}"

    def _set_replay_load_btn_active(self, active: bool):
        if active:
            self.btn_replay_load.setStyleSheet(f"""
                QPushButton {{
                    font-size:11px; padding:2px 8px; font-weight:700;
                    color:white; background-color:{C.green};
                    border:none; border-radius:8px;
                }}
                QPushButton:hover {{ background-color:#25b44d; }}
            """)
        else:
            self.btn_replay_load.setStyleSheet(f"""
                QPushButton {{
                    font-size:11px; padding:2px 8px; font-weight:600;
                    color:{C.text}; background-color:{C.fill};
                    border:none; border-radius:8px;
                }}
                QPushButton:hover {{ background-color:{C.separator}; }}
            """)

    def _set_replay_controls_active(self, active: bool):
        self.btn_replay_pause.setEnabled(active)
        self.btn_replay_rw.setEnabled(active)
        self.btn_replay_ff.setEnabled(active)
        self.btn_replay_stop.setEnabled(active)
        self.sld_replay_progress.setEnabled(active)
        if not active:
            self.btn_replay_pause.blockSignals(True)
            self.btn_replay_pause.setChecked(False)
            self.btn_replay_pause.blockSignals(False)
            self.btn_replay_pause.setText("Pause")
        self._set_replay_load_btn_active(bool(active))
        self._update_replay_progress_ui(force=True)

    def _set_replay_finished(self, finished: bool):
        self._replay_finished = bool(finished)
        if self._replay_finished:
            self._replay_paused = True
            self.btn_replay_pause.blockSignals(True)
            self.btn_replay_pause.setChecked(True)
            self.btn_replay_pause.blockSignals(False)
            self.btn_replay_pause.setText("Ended")
        else:
            self.btn_replay_pause.setText("Resume" if self._replay_paused else "Pause")

    def _update_replay_progress_ui(self, force=False):
        if not hasattr(self, "sld_replay_progress"):
            return
        if not self._replay_mode or not self._replay_samples:
            self.lbl_replay_progress_cur.setText("--:--")
            self.lbl_replay_progress_total.setText("/ --:--")
            self.lbl_replay_progress_rows.setText("[--/--]")
            if force or (not self._replay_slider_dragging):
                self._replay_slider_internal = True
                self.sld_replay_progress.setValue(0)
                self._replay_slider_internal = False
            return

        total = len(self._replay_samples)
        t_end = float(self._replay_time_axis[-1]) if self._replay_time_axis else float(self._replay_samples[-1][0])
        t_cur = max(0.0, min(float(self._replay_play_t), t_end if t_end > 0.0 else float(self._replay_play_t)))
        idx_show = min(total, max(0, int(self._replay_idx)))

        self.lbl_replay_progress_cur.setText(self._format_replay_time(t_cur))
        self.lbl_replay_progress_total.setText(f"/ {self._format_replay_time(t_end)}")
        self.lbl_replay_progress_rows.setText(f"[{idx_show}/{total}]")

        if (not self._replay_slider_dragging) or force:
            pos = 0
            if t_end > 1e-9:
                pos = int(round((t_cur / t_end) * REPLAY_PROGRESS_STEPS))
            pos = max(0, min(REPLAY_PROGRESS_STEPS, pos))
            self._replay_slider_internal = True
            self.sld_replay_progress.setValue(pos)
            self._replay_slider_internal = False

    def _on_replay_slider_pressed(self):
        self._replay_slider_dragging = True

    def _on_replay_slider_released(self):
        self._replay_slider_dragging = False
        self._update_replay_progress_ui(force=True)

    def _on_replay_slider_moved(self, value):
        if self._replay_slider_internal:
            return
        if not self._replay_mode or not self._replay_samples:
            return
        t_end = float(self._replay_time_axis[-1]) if self._replay_time_axis else float(self._replay_samples[-1][0])
        if t_end <= 1e-9:
            target_t = 0.0
        else:
            target_t = (max(0, min(REPLAY_PROGRESS_STEPS, int(value))) / float(REPLAY_PROGRESS_STEPS)) * t_end
        self._seek_replay_time(target_t)
        self._update_replay_progress_ui(force=True)

    def _set_replay_status(self, text, force=False):
        now = time.time()
        if force or (now - self._replay_status_last_ts) >= self._replay_status_min_interval_s:
            self.lbl_status.setText(str(text))
            self._replay_status_last_ts = now

    def _row_float(self, row, keys, default=0.0, allow_none=False):
        for key in keys:
            if key not in row:
                continue
            val = row.get(key)
            if val is None:
                continue
            txt = str(val).strip()
            if txt == "":
                continue
            try:
                return float(txt)
            except ValueError:
                continue
        if allow_none:
            return None
        return float(default)

    def _load_replay_samples(self, csv_path):
        samples = []
        with open(csv_path, 'r', newline='') as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                raise ValueError("CSV header missing")
            headers = list(reader.fieldnames)
            plot_cols = self._resolve_replay_plot_columns(headers)
            time_key = self._resolve_replay_time_key(headers)
            time_key_l = str(time_key or "").lower()
            prev_raw_t = None
            replay_t = 0.0
            for row in reader:
                raw_t_native = None
                if time_key:
                    raw_t_native = self._row_float(row, [time_key], allow_none=True)

                raw_t = None
                if raw_t_native is not None:
                    if time_key_l in ("teensy_t_cs_u16", "t_cs"):
                        raw_t = float(raw_t_native) * 0.01
                    elif time_key_l in ("teensy_t_ms_unwrapped",):
                        raw_t = float(raw_t_native) * 0.001
                    else:
                        raw_t = float(raw_t_native)

                if raw_t is None:
                    raw_t = (prev_raw_t + 0.02) if prev_raw_t is not None else 0.0
                if prev_raw_t is not None:
                    dt = raw_t - prev_raw_t
                    if dt < -100.0:
                        dt += 655.36
                    if dt <= 0.0 or dt > 1.0:
                        dt = 0.02
                    replay_t += dt
                prev_raw_t = raw_t

                L_angle = self._row_float(row, [plot_cols['L_angle_deg']], 0.0)
                R_angle = self._row_float(row, [plot_cols['R_angle_deg']], 0.0)
                L_tau_d = self._row_float(row, [plot_cols['L_cmd_Nm']], 0.0)
                R_tau_d = self._row_float(row, [plot_cols['R_cmd_Nm']], 0.0)
                L_tau = self._row_float(row, [plot_cols['L_est_Nm']], 0.0)
                R_tau = self._row_float(row, [plot_cols['R_est_Nm']], 0.0)
                L_vel = self._row_float(row, [plot_cols['L_vel_dps']], 0.0) if plot_cols.get('L_vel_dps') else 0.0
                R_vel = self._row_float(row, [plot_cols['R_vel_dps']], 0.0) if plot_cols.get('R_vel_dps') else 0.0
                L_pwr = nan
                R_pwr = nan
                if plot_cols.get('L_pwr_W'):
                    L_pwr = self._row_float(row, [plot_cols['L_pwr_W']], nan)
                if plot_cols.get('R_pwr_W'):
                    R_pwr = self._row_float(row, [plot_cols['R_pwr_W']], nan)
                gait = self._row_float(row, ['gait_freq_hz_Hz', 'gait_hz', 'gait_freq_hz'], 0.0)

                samples.append((
                    replay_t, L_angle, R_angle, L_tau, R_tau, L_tau_d, R_tau_d,
                    L_vel, R_vel, L_pwr, R_pwr, gait,
                ))
        return samples

    def _start_replay(self, samples, csv_path):
        self._replay_samples = samples
        self._replay_time_axis = [float(s[0]) for s in samples]
        self._replay_csv_path = csv_path
        self._replay_mode = True
        if hasattr(self, "lbl_replay_banner"):
            csv_name = os.path.basename(csv_path) if csv_path else ""
            self.lbl_replay_banner.setText(
                f"● REPLAY MODE — viewing  {csv_name}" if csv_name
                else "● REPLAY MODE — viewing recorded CSV")
            self.lbl_replay_banner.setVisible(True)
        self._replay_paused = False
        self._replay_finished = False
        self._replay_idx = 0
        self._replay_play_t = 0.0
        self._replay_last_wall_time = time.time()
        self._replay_status_last_ts = 0.0
        self._clear_buffers()
        self._motor_cur_L_A = 0.0
        self._motor_cur_R_A = 0.0
        self._motor_rpm_L = 0.0
        self._motor_rpm_R = 0.0
        self._motor_pos_L_deg = 0.0
        self._motor_pos_R_deg = 0.0
        self._motor_telem_valid = False
        self._motor_cur_valid = False
        self._motor_rpm_valid = False
        self._motor_pos_valid = False
        self._set_replay_controls_active(True)
        self._set_replay_finished(False)
        self.btn_replay_pause.blockSignals(True)
        self.btn_replay_pause.setChecked(False)
        self.btn_replay_pause.blockSignals(False)
        self.btn_replay_pause.setText("Pause")
        self.lbl_imu.setText("IMU: REPLAY")
        self.lbl_maxt.setText("MaxT: REPLAY")
        self._set_replay_status(
            f"Replay loaded: {os.path.basename(csv_path)} ({len(samples)} rows)",
            force=True,
        )
        self._consume_replay_samples(max_steps=1, budget_ms=1.0)
        self._update_replay_progress_ui(force=True)
        self._maybe_render_plot(force=True)

    def _stop_replay(self, finished=False):
        had_path = bool(self._replay_csv_path)
        csv_name = os.path.basename(self._replay_csv_path) if had_path else ""
        self._replay_mode = False
        if hasattr(self, "lbl_replay_banner"):
            self.lbl_replay_banner.setVisible(False)
        self._replay_paused = False
        self._replay_samples = []
        self._replay_time_axis = []
        self._replay_idx = 0
        self._replay_play_t = 0.0
        self._replay_last_wall_time = 0.0
        self._replay_finished = False
        self._replay_slider_dragging = False
        self._set_replay_controls_active(False)
        if finished and csv_name:
            self.lbl_status.setText(f"Replay finished: {csv_name}")
        elif had_path:
            self.lbl_status.setText("Replay stopped")

    def _on_load_replay_csv(self):
        start_dir = os.path.dirname(self._replay_csv_path) if self._replay_csv_path else \
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        path, _ = QFileDialog.getOpenFileName(
            self, "Load Replay CSV", start_dir, "CSV Files (*.csv)")
        if not path:
            return
        try:
            samples = self._load_replay_samples(path)
        except (OSError, ValueError) as e:
            if isinstance(e, ValueError) and "已取消" in str(e):
                self.lbl_status.setText("Replay load cancelled.")
                return
            QMessageBox.warning(self, "Replay", f"Failed to load CSV:\n{e}")
            return
        if len(samples) < 2:
            QMessageBox.warning(self, "Replay", "CSV data is too short to replay.")
            return
        self._start_replay(samples, path)

    def _on_replay_pause_toggled(self, checked):
        if not self._replay_mode:
            self.btn_replay_pause.blockSignals(True)
            self.btn_replay_pause.setChecked(False)
            self.btn_replay_pause.blockSignals(False)
            self.btn_replay_pause.setText("Pause")
            return
        if self._replay_finished and (not checked):

            self.btn_replay_pause.blockSignals(True)
            self.btn_replay_pause.setChecked(True)
            self.btn_replay_pause.blockSignals(False)
            self.btn_replay_pause.setText("Ended")
            self._set_replay_status("Replay finished. Drag timeline / rewind or press Stop.", force=True)
            return
        self._replay_paused = bool(checked)
        self.btn_replay_pause.setText("Resume" if self._replay_paused else "Pause")
        self._replay_last_wall_time = time.time()
        if self._replay_paused:
            self._set_replay_status(
                f"Replay paused: {self._replay_idx}/{len(self._replay_samples)}",
                force=True,
            )
        self._update_replay_progress_ui(force=True)

    def _on_replay_speed_changed(self, _index):
        text = self.cmb_replay_speed.currentText().strip().lower().replace('x', '')
        try:
            speed = float(text)
        except ValueError:
            speed = 1.0
        self._replay_speed = max(0.1, min(16.0, speed))
        self._replay_last_wall_time = time.time()

    def _seek_replay_time(self, target_t: float):
        if not self._replay_mode or not self._replay_samples:
            return
        total = len(self._replay_samples)
        if not self._replay_time_axis:
            self._replay_time_axis = [float(s[0]) for s in self._replay_samples]
        t_end = float(self._replay_time_axis[-1]) if self._replay_time_axis else 0.0
        self._replay_play_t = max(0.0, min(t_end, float(target_t)))
        target_idx = bisect.bisect_right(self._replay_time_axis, self._replay_play_t) - 1

        self._clear_buffers()
        if target_idx < 0:
            self._replay_idx = 0
            self._set_replay_finished(False)
            self._replay_last_wall_time = time.time()
            self._set_replay_status(
                f"Replay seek to t={self._replay_play_t:.2f}s ({self._replay_speed:.1f}x)",
                force=True,
            )
            self._update_replay_progress_ui(force=True)
            self._maybe_render_plot(force=True)
            return

        start_idx = max(0, target_idx - self.win_size + 1)
        for i in range(start_idx, target_idx + 1):
            self._apply_replay_sample(self._replay_samples[i], i, total)
        self._replay_idx = target_idx + 1
        self._set_replay_finished(self._replay_idx >= total)
        self._replay_last_wall_time = time.time()
        self._set_replay_status(
            f"Replay seek to t={self._replay_play_t:.2f}s ({self._replay_speed:.1f}x)",
            force=True,
        )
        self._update_replay_progress_ui(force=True)
        self._maybe_render_plot(force=True)

    def _on_replay_rewind(self):
        if not self._replay_mode or not self._replay_samples:
            return
        target = max(0.0, self._replay_play_t - 5.0)
        self._seek_replay_time(target)
        if self._replay_mode:
            self._set_replay_status(
                f"Replay rewind to t={self._replay_play_t:.2f}s "
                f"({self._replay_speed:.1f}x)",
                force=True,
            )
        self._update_replay_progress_ui(force=True)

    def _on_replay_fast_forward(self):
        if not self._replay_mode or not self._replay_samples:
            return
        self._replay_play_t = min(self._replay_samples[-1][0], self._replay_play_t + 5.0)
        self._consume_replay_samples(budget_ms=8.0)
        self._maybe_render_plot(force=True)
        if self._replay_mode:
            self._set_replay_status(
                f"Replay fast-forward to t={self._replay_play_t:.2f}s "
                f"({self._replay_speed:.1f}x)",
                force=True,
            )
        self._update_replay_progress_ui(force=True)

    def _on_replay_stop_clicked(self):
        if not self._replay_mode:
            return
        self._stop_replay(finished=False)

    def _consume_replay_samples(self, max_steps=None, budget_ms=None):
        if not self._replay_mode or not self._replay_samples:
            return 0, -1, 0.0, 0
        if budget_ms is None:
            budget_ms = self._replay_budget_ms
        budget_s = max(0.0005, float(budget_ms) * 1e-3)
        total = len(self._replay_samples)
        steps = 0
        last_idx = -1
        last_t = 0.0
        t_start = time.perf_counter()
        while self._replay_idx < total and self._replay_samples[self._replay_idx][0] <= self._replay_play_t:
            sample = self._replay_samples[self._replay_idx]
            self._apply_replay_sample(sample, self._replay_idx, total)
            last_idx = self._replay_idx
            last_t = float(sample[0])
            self._replay_idx += 1
            steps += 1
            if max_steps is not None and steps >= int(max_steps):
                break
            if (time.perf_counter() - t_start) >= budget_s:
                break

        if steps > 0 and last_idx >= 0:
            self._set_replay_status(
                f"Replay {last_idx + 1}/{total}  t={last_t:.2f}s  speed={self._replay_speed:.1f}x",
                force=False,
            )
        if self._replay_idx >= total:
            t_end = float(self._replay_time_axis[-1]) if self._replay_time_axis else float(self._replay_samples[-1][0])
            self._replay_play_t = t_end
            self._set_replay_finished(True)
            self._set_replay_status(
                f"Replay finished at {self._format_replay_time(t_end)}. Press Stop to exit replay mode.",
                force=True,
            )
        else:
            self._set_replay_finished(False)
        self._update_replay_progress_ui(force=False)
        return steps, last_idx, last_t, total

    def _update_replay(self, now):
        if not self._replay_mode:
            return
        if self.connected and self.ser:
            try:
                avail = self.ser.in_waiting
                if avail > 0:
                    self.ser.read(avail)
            except (serial.SerialException, OSError):
                pass
        if self._replay_paused:
            self._replay_last_wall_time = now
            self._update_replay_progress_ui(force=False)
            return
        dt = now - self._replay_last_wall_time if self._replay_last_wall_time > 0 else 0.02
        self._replay_last_wall_time = now
        if dt < 0.0:
            dt = 0.02
        t_end = float(self._replay_time_axis[-1]) if self._replay_time_axis else float(self._replay_samples[-1][0])
        self._replay_play_t = min(t_end, self._replay_play_t + dt * self._replay_speed)
        self._consume_replay_samples()
        self._update_replay_progress_ui(force=False)
        self._maybe_render_plot(now)

    def _apply_replay_sample(self, sample, _idx, _total):
        (t, L_angle, R_angle, L_tau, R_tau, L_tau_d, R_tau_d,
         L_vel, R_vel, L_pwr_csv, R_pwr_csv, gait_freq_hz) = sample
        L_pwr = float(L_pwr_csv) if isfinite(L_pwr_csv) else 0.0
        R_pwr = float(R_pwr_csv) if isfinite(R_pwr_csv) else 0.0
        self._last_gait_freq_hz = gait_freq_hz
        self._last_gait_period_ms = (1000.0 / float(gait_freq_hz)) if float(gait_freq_hz) > 0.01 else 0.0
        self._append_data_point(
            t, L_angle, R_angle, L_tau, R_tau, L_tau_d, R_tau_d, L_vel, R_vel,
            gait_freq_hz, log_csv=False, power_override=(L_pwr, R_pwr))

    # ================================================================ Plots
    def _build_plots(self):
        pen_angle = pg.mkPen('#34c759', width=2)
        pen_cmd   = pg.mkPen('#007aff', width=2)
        pen_est   = pg.mkPen('#ff3b30', width=2)
        pen_vel   = pg.mkPen('#5ac8fa', width=2)
        pen_pwr   = pg.mkPen('#af52de', width=2)

        self.plot_main_splitter = QSplitter(Qt.Vertical)
        self.plot_main_splitter.setChildrenCollapsible(False)
        self.plot_main_splitter.setHandleWidth(6)
        self.plot_main_splitter.setOpaqueResize(True)

        self.plot_left = pg.PlotWidget(background=C.plot_bg)

        # right-side accents). (v7.19.0)
        self.plot_left.setTitle(
            '<span style="background-color:#0a84ff; color:#ffffff; '
            'padding:3px 14px; border-radius:8px; '
            'font-weight:700; font-size:13pt;">Right Leg</span>')
        self.plot_left.showGrid(x=True, y=True, alpha=0.15)
        self.plot_left.getAxis('left').setLabel('Angle', units='deg', color='#34c759')
        self.plot_left.getAxis('left').setPen('#34c759')
        self.plot_left.getAxis('left').setTextPen('#34c759')
        self.L_angle_line = self.plot_left.plot(pen=pen_angle)

        # Torque axis
        self.v_left_torque = pg.ViewBox()
        self.plot_left.scene().addItem(self.v_left_torque)
        self.v_left_torque.setXLink(self.plot_left.getViewBox())
        self.plot_left.showAxis('right')
        self.plot_left.getAxis('right').setLabel('Torque', units='Nm', color='#007aff')
        self.plot_left.getAxis('right').setPen('#007aff')
        self.plot_left.getAxis('right').setTextPen('#007aff')
        self.plot_left.getAxis('right').linkToView(self.v_left_torque)
        self.L_tau_d_line = pg.PlotDataItem(pen=pen_cmd)
        self.L_tau_line   = pg.PlotDataItem(pen=pen_est)
        self.v_left_torque.addItem(self.L_tau_d_line)
        self.v_left_torque.addItem(self.L_tau_line)

        # Velocity axis (3rd)
        self.v_left_vel = pg.ViewBox()
        self.plot_left.scene().addItem(self.v_left_vel)
        self.v_left_vel.setXLink(self.plot_left.getViewBox())
        ax_vel_L = pg.AxisItem('right')
        ax_vel_L.setLabel('Vel', units='deg/s', color='#5ac8fa')
        pi_L = self.plot_left.getPlotItem()
        pi_L.layout.addItem(ax_vel_L, 2, pi_L.layout.columnCount())
        ax_vel_L.linkToView(self.v_left_vel)
        self.L_vel_line = pg.PlotDataItem(pen=pen_vel)
        self.v_left_vel.addItem(self.L_vel_line)
        self._ax_vel_L = ax_vel_L

        # Power axis (4th)
        self.v_left_pwr = pg.ViewBox()
        self.plot_left.scene().addItem(self.v_left_pwr)
        self.v_left_pwr.setXLink(self.plot_left.getViewBox())
        ax_pwr_L = pg.AxisItem('right')
        ax_pwr_L.setLabel('Power', units='W', color='#af52de')
        ax_pwr_L.setPen('#af52de')
        ax_pwr_L.setTextPen('#af52de')
        pi_L.layout.addItem(ax_pwr_L, 2, pi_L.layout.columnCount())
        ax_pwr_L.linkToView(self.v_left_pwr)
        self.L_pwr_line = pg.PlotDataItem(pen=pen_pwr)
        self.v_left_pwr.addItem(self.L_pwr_line)
        self._ax_pwr_L = ax_pwr_L

        self.v_left_mcur = pg.ViewBox()
        self.plot_left.scene().addItem(self.v_left_mcur)
        self.v_left_mcur.setXLink(self.plot_left.getViewBox())
        ax_mcur_L = pg.AxisItem('right')
        ax_mcur_L.setLabel('M Cur', units='A', color='#30d158')
        ax_mcur_L.setPen('#30d158')
        ax_mcur_L.setTextPen('#30d158')
        pi_L.layout.addItem(ax_mcur_L, 2, pi_L.layout.columnCount())
        ax_mcur_L.linkToView(self.v_left_mcur)
        self.right_leg_mcur_line = pg.PlotDataItem(pen=pg.mkPen('#30d158', width=2))
        self.v_left_mcur.addItem(self.right_leg_mcur_line)
        self._ax_mcur_L = ax_mcur_L

        self.v_left_mrpm = pg.ViewBox()
        self.plot_left.scene().addItem(self.v_left_mrpm)
        self.v_left_mrpm.setXLink(self.plot_left.getViewBox())
        ax_mrpm_L = pg.AxisItem('right')
        ax_mrpm_L.setLabel('M RPM', units='rpm', color='#ff9f0a')
        ax_mrpm_L.setPen('#ff9f0a')
        ax_mrpm_L.setTextPen('#ff9f0a')
        pi_L.layout.addItem(ax_mrpm_L, 2, pi_L.layout.columnCount())
        ax_mrpm_L.linkToView(self.v_left_mrpm)
        self.right_leg_mrpm_line = pg.PlotDataItem(pen=pg.mkPen('#ff9f0a', width=2))
        self.v_left_mrpm.addItem(self.right_leg_mrpm_line)
        self._ax_mrpm_L = ax_mrpm_L

        self.v_left_mpos = pg.ViewBox()
        self.plot_left.scene().addItem(self.v_left_mpos)
        self.v_left_mpos.setXLink(self.plot_left.getViewBox())
        ax_mpos_L = pg.AxisItem('right')
        ax_mpos_L.setLabel('M Pos', units='deg', color='#64d2ff')
        ax_mpos_L.setPen('#64d2ff')
        ax_mpos_L.setTextPen('#64d2ff')
        pi_L.layout.addItem(ax_mpos_L, 2, pi_L.layout.columnCount())
        ax_mpos_L.linkToView(self.v_left_mpos)
        self.right_leg_mpos_line = pg.PlotDataItem(pen=pg.mkPen('#64d2ff', width=2))
        self.v_left_mpos.addItem(self.right_leg_mpos_line)
        self._ax_mpos_L = ax_mpos_L

        def sync_left():
            r = self.plot_left.getViewBox().sceneBoundingRect()
            self.v_left_torque.setGeometry(r)
            self.v_left_vel.setGeometry(r)
            self.v_left_pwr.setGeometry(r)
            self.v_left_mcur.setGeometry(r)
            self.v_left_mrpm.setGeometry(r)
            self.v_left_mpos.setGeometry(r)
        self.plot_left.getViewBox().sigResized.connect(sync_left)
        self.plot_main_splitter.addWidget(self.plot_left)

        self.pwr_strip_right = pg.PlotWidget(background=C.plot_bg)
        self.pwr_strip_right.setMinimumHeight(80)
        self.pwr_strip_right.setTitle("Right Leg Power Sign", color=C.text2, size='10pt')
        self.pwr_strip_right.showGrid(x=True, y=False, alpha=0.10)
        self.pwr_strip_right.setXLink(self.plot_left)
        self.pwr_strip_right.setMouseEnabled(x=False, y=False)
        self.pwr_strip_right.getAxis('left').setWidth(24)
        self.pwr_strip_right.getAxis('left').setLabel('', units='W')
        self.pwr_strip_right.getAxis('left').setPen(C.text2)
        self.pwr_strip_right.getAxis('left').setTextPen(C.text2)
        self.pwr_strip_right.getAxis('bottom').setStyle(showValues=False)
        self.pwr_strip_right.getAxis('bottom').setPen(C.separator)
        self.pwr_strip_right.getAxis('bottom').setTextPen(C.separator)
        self.pwr_strip_right_zero = pg.PlotDataItem(pen=pg.mkPen(C.separator, width=1.2))
        self.pwr_strip_right_pos = pg.PlotDataItem(pen=pg.mkPen(C.green, width=1.2))
        self.pwr_strip_right_neg = pg.PlotDataItem(pen=pg.mkPen(C.red, width=1.2))
        green_fill_right = QColor(C.green); green_fill_right.setAlpha(96)
        red_fill_right = QColor(C.red); red_fill_right.setAlpha(96)
        self.pwr_strip_right_fill_pos = pg.FillBetweenItem(
            self.pwr_strip_right_pos, self.pwr_strip_right_zero, brush=pg.mkBrush(green_fill_right)
        )
        self.pwr_strip_right_fill_neg = pg.FillBetweenItem(
            self.pwr_strip_right_neg, self.pwr_strip_right_zero, brush=pg.mkBrush(red_fill_right)
        )
        self.pwr_strip_right.addItem(self.pwr_strip_right_fill_pos)
        self.pwr_strip_right.addItem(self.pwr_strip_right_fill_neg)
        self.pwr_strip_right.addItem(self.pwr_strip_right_zero)
        self.pwr_strip_right.addItem(self.pwr_strip_right_pos)
        self.pwr_strip_right.addItem(self.pwr_strip_right_neg)
        self.pwr_strip_right_overlay = pg.TextItem(anchor=(1, 0))
        self.pwr_strip_right_overlay.setZValue(20)
        self.pwr_strip_right.addItem(self.pwr_strip_right_overlay)
        self.pwr_strip_right.setYRange(-5.0, 5.0, padding=0.02)
        self.plot_main_splitter.addWidget(self.pwr_strip_right)

        self.plot_right = pg.PlotWidget(background=C.plot_bg)

        self.plot_right.setTitle(
            '<span style="background-color:#bf5af2; color:#ffffff; '
            'padding:3px 14px; border-radius:8px; '
            'font-weight:700; font-size:13pt;">Left Leg</span>')
        self.plot_right.showGrid(x=True, y=True, alpha=0.15)
        self.plot_right.getAxis('left').setLabel('Angle', units='deg', color='#34c759')
        self.plot_right.getAxis('left').setPen('#34c759')
        self.plot_right.getAxis('left').setTextPen('#34c759')
        self.R_angle_line = self.plot_right.plot(pen=pen_angle)

        self.v_right_torque = pg.ViewBox()
        self.plot_right.scene().addItem(self.v_right_torque)
        self.v_right_torque.setXLink(self.plot_right.getViewBox())
        self.plot_right.showAxis('right')
        self.plot_right.getAxis('right').setLabel('Torque', units='Nm', color='#007aff')
        self.plot_right.getAxis('right').setPen('#007aff')
        self.plot_right.getAxis('right').setTextPen('#007aff')
        self.plot_right.getAxis('right').linkToView(self.v_right_torque)
        self.R_tau_d_line = pg.PlotDataItem(pen=pen_cmd)
        self.R_tau_line   = pg.PlotDataItem(pen=pen_est)
        self.v_right_torque.addItem(self.R_tau_d_line)
        self.v_right_torque.addItem(self.R_tau_line)

        self.v_right_vel = pg.ViewBox()
        self.plot_right.scene().addItem(self.v_right_vel)
        self.v_right_vel.setXLink(self.plot_right.getViewBox())
        ax_vel_R = pg.AxisItem('right')
        ax_vel_R.setLabel('Vel', units='deg/s', color='#5ac8fa')
        pi_R = self.plot_right.getPlotItem()
        pi_R.layout.addItem(ax_vel_R, 2, pi_R.layout.columnCount())
        ax_vel_R.linkToView(self.v_right_vel)
        self.R_vel_line = pg.PlotDataItem(pen=pen_vel)
        self.v_right_vel.addItem(self.R_vel_line)
        self._ax_vel_R = ax_vel_R

        # Power axis (4th)
        self.v_right_pwr = pg.ViewBox()
        self.plot_right.scene().addItem(self.v_right_pwr)
        self.v_right_pwr.setXLink(self.plot_right.getViewBox())
        ax_pwr_R = pg.AxisItem('right')
        ax_pwr_R.setLabel('Power', units='W', color='#af52de')
        ax_pwr_R.setPen('#af52de')
        ax_pwr_R.setTextPen('#af52de')
        pi_R.layout.addItem(ax_pwr_R, 2, pi_R.layout.columnCount())
        ax_pwr_R.linkToView(self.v_right_pwr)
        self.R_pwr_line = pg.PlotDataItem(pen=pen_pwr)
        self.v_right_pwr.addItem(self.R_pwr_line)
        self._ax_pwr_R = ax_pwr_R

        self.v_right_mcur = pg.ViewBox()
        self.plot_right.scene().addItem(self.v_right_mcur)
        self.v_right_mcur.setXLink(self.plot_right.getViewBox())
        ax_mcur_R = pg.AxisItem('right')
        ax_mcur_R.setLabel('M Cur', units='A', color='#30d158')
        ax_mcur_R.setPen('#30d158')
        ax_mcur_R.setTextPen('#30d158')
        pi_R.layout.addItem(ax_mcur_R, 2, pi_R.layout.columnCount())
        ax_mcur_R.linkToView(self.v_right_mcur)
        self.left_leg_mcur_line = pg.PlotDataItem(pen=pg.mkPen('#30d158', width=2))
        self.v_right_mcur.addItem(self.left_leg_mcur_line)
        self._ax_mcur_R = ax_mcur_R

        self.v_right_mrpm = pg.ViewBox()
        self.plot_right.scene().addItem(self.v_right_mrpm)
        self.v_right_mrpm.setXLink(self.plot_right.getViewBox())
        ax_mrpm_R = pg.AxisItem('right')
        ax_mrpm_R.setLabel('M RPM', units='rpm', color='#ff9f0a')
        ax_mrpm_R.setPen('#ff9f0a')
        ax_mrpm_R.setTextPen('#ff9f0a')
        pi_R.layout.addItem(ax_mrpm_R, 2, pi_R.layout.columnCount())
        ax_mrpm_R.linkToView(self.v_right_mrpm)
        self.left_leg_mrpm_line = pg.PlotDataItem(pen=pg.mkPen('#ff9f0a', width=2))
        self.v_right_mrpm.addItem(self.left_leg_mrpm_line)
        self._ax_mrpm_R = ax_mrpm_R

        self.v_right_mpos = pg.ViewBox()
        self.plot_right.scene().addItem(self.v_right_mpos)
        self.v_right_mpos.setXLink(self.plot_right.getViewBox())
        ax_mpos_R = pg.AxisItem('right')
        ax_mpos_R.setLabel('M Pos', units='deg', color='#64d2ff')
        ax_mpos_R.setPen('#64d2ff')
        ax_mpos_R.setTextPen('#64d2ff')
        pi_R.layout.addItem(ax_mpos_R, 2, pi_R.layout.columnCount())
        ax_mpos_R.linkToView(self.v_right_mpos)
        self.left_leg_mpos_line = pg.PlotDataItem(pen=pg.mkPen('#64d2ff', width=2))
        self.v_right_mpos.addItem(self.left_leg_mpos_line)
        self._ax_mpos_R = ax_mpos_R

        def sync_right():
            r = self.plot_right.getViewBox().sceneBoundingRect()
            self.v_right_torque.setGeometry(r)
            self.v_right_vel.setGeometry(r)
            self.v_right_pwr.setGeometry(r)
            self.v_right_mcur.setGeometry(r)
            self.v_right_mrpm.setGeometry(r)
            self.v_right_mpos.setGeometry(r)
        self.plot_right.getViewBox().sigResized.connect(sync_right)
        self.plot_main_splitter.addWidget(self.plot_right)

        self.pwr_strip_left = pg.PlotWidget(background=C.plot_bg)
        self.pwr_strip_left.setMinimumHeight(80)
        self.pwr_strip_left.setTitle("Left Leg Power Sign", color=C.text2, size='10pt')
        self.pwr_strip_left.showGrid(x=True, y=False, alpha=0.10)
        self.pwr_strip_left.setXLink(self.plot_right)
        self.pwr_strip_left.setMouseEnabled(x=False, y=False)
        self.pwr_strip_left.getAxis('left').setWidth(24)
        self.pwr_strip_left.getAxis('left').setLabel('', units='W')
        self.pwr_strip_left.getAxis('left').setPen(C.text2)
        self.pwr_strip_left.getAxis('left').setTextPen(C.text2)

        self.pwr_strip_left.getAxis('bottom').setStyle(showValues=False)
        self.pwr_strip_left.getAxis('bottom').setPen(C.plot_fg)
        self.pwr_strip_left.getAxis('bottom').setTextPen(C.plot_fg)
        self.pwr_strip_left_zero = pg.PlotDataItem(pen=pg.mkPen(C.separator, width=1.2))
        self.pwr_strip_left_pos = pg.PlotDataItem(pen=pg.mkPen(C.green, width=1.2))
        self.pwr_strip_left_neg = pg.PlotDataItem(pen=pg.mkPen(C.red, width=1.2))
        green_fill_left = QColor(C.green); green_fill_left.setAlpha(96)
        red_fill_left = QColor(C.red); red_fill_left.setAlpha(96)
        self.pwr_strip_left_fill_pos = pg.FillBetweenItem(
            self.pwr_strip_left_pos, self.pwr_strip_left_zero, brush=pg.mkBrush(green_fill_left)
        )
        self.pwr_strip_left_fill_neg = pg.FillBetweenItem(
            self.pwr_strip_left_neg, self.pwr_strip_left_zero, brush=pg.mkBrush(red_fill_left)
        )
        self.pwr_strip_left.addItem(self.pwr_strip_left_fill_pos)
        self.pwr_strip_left.addItem(self.pwr_strip_left_fill_neg)
        self.pwr_strip_left.addItem(self.pwr_strip_left_zero)
        self.pwr_strip_left.addItem(self.pwr_strip_left_pos)
        self.pwr_strip_left.addItem(self.pwr_strip_left_neg)
        self.pwr_strip_left_overlay = pg.TextItem(anchor=(1, 0))
        self.pwr_strip_left_overlay.setZValue(20)
        self.pwr_strip_left.addItem(self.pwr_strip_left_overlay)
        self.pwr_strip_left.setYRange(-5.0, 5.0, padding=0.02)
        self.plot_main_splitter.addWidget(self.pwr_strip_left)

        self.plot_main_splitter.setStretchFactor(0, 3)
        self.plot_main_splitter.setStretchFactor(1, 1)
        self.plot_main_splitter.setStretchFactor(2, 3)
        self.plot_main_splitter.setStretchFactor(3, 1)
        self.plot_main_splitter.setSizes([320, 70, 320, 70])
        self.plot_layout.addWidget(self.plot_main_splitter, 1)

        motor_telem_tip = (
            "TMOTOR telemetry (from Teensy BLE uplink)\n"
            "\n"
            "Protocol quantization range:\n"
            " - Current: int8 * 0.5A, range ~ -64.0 .. +63.5 A\n"
            " - RPM (high-range): int16 * 1rpm, range ~ -32768 .. +32767 rpm\n"
            " - RPM (legacy fallback): int8 * 50rpm, range ~ -6400 .. +6350 rpm\n"
            " - Position: int16 * 0.1deg, range ~ -3276.8 .. +3276.7 deg\n"
            "\n"
            "Note: plot axis auto-scales; seeing around +/-500 or near 0 does not mean protocol limit.\n"
            "\n"
            "Current GUI source functions (Teensy):\n"
            " - motor_L/R->get_motor_current_A()\n"
            " - motor_L/R->get_motor_speed_rpm()\n"
            " - motor_L/R->get_pos_deg()\n"
            "\n"
            "TMOTOR physical side definition:\n"
            " - Current: motor-side / rotor-side Iq feedback\n"
            " - RPM: raw servo_spd_rpm (motor-side speed, not output-side after gear ratio)\n"
            "   output-side estimate: RPM_output = rpm / 9.87 (gear ratio ~9.87:1)\n"
            " - Position: servo_pos_deg - initial_pos_deg (relative servo angle, raw side)"
        )
        self.motor_plot_current = pg.PlotWidget(background=C.plot_bg)
        self.motor_plot_current.setTitle("Motor Current (A)", color=C.plot_fg, size='13pt')
        self.motor_plot_current.showGrid(x=True, y=True, alpha=0.15)
        self.motor_plot_current.getAxis('left').setLabel('Current', units='A', color=C.plot_fg)
        self.motor_plot_current.getAxis('left').setPen(C.plot_fg)
        self.motor_plot_current.getAxis('left').setTextPen(C.plot_fg)
        self.motor_plot_current.getAxis('bottom').setLabel('Time', units='s', color=C.text2)
        self.motor_plot_current.getAxis('bottom').setPen(C.plot_fg)
        self.motor_plot_current.getAxis('bottom').setTextPen(C.plot_fg)
        self.motor_plot_current.addLegend(offset=(8, 8))
        self.motor_cur_L_line = self.motor_plot_current.plot(
            name="L Current", pen=pg.mkPen('#34c759', width=2))
        self.motor_cur_R_line = self.motor_plot_current.plot(
            name="R Current", pen=pg.mkPen('#007aff', width=2))
        self.motor_plot_current.setToolTip("")
        self.plot_page_motor_lay.addWidget(self.motor_plot_current, 1)

        self.motor_plot_rpm = pg.PlotWidget(background=C.plot_bg)
        self.motor_plot_rpm.setTitle("Motor Speed (RPM)", color=C.plot_fg, size='13pt')
        self.motor_plot_rpm.showGrid(x=True, y=True, alpha=0.15)
        self.motor_plot_rpm.getAxis('left').setLabel('Speed', units='rpm', color=C.plot_fg)
        self.motor_plot_rpm.getAxis('left').setPen(C.plot_fg)
        self.motor_plot_rpm.getAxis('left').setTextPen(C.plot_fg)
        self.motor_plot_rpm.getAxis('bottom').setLabel('Time', units='s', color=C.text2)
        self.motor_plot_rpm.getAxis('bottom').setPen(C.plot_fg)
        self.motor_plot_rpm.getAxis('bottom').setTextPen(C.plot_fg)
        self.motor_plot_rpm.addLegend(offset=(8, 8))
        self.motor_rpm_L_line = self.motor_plot_rpm.plot(
            name="L RPM", pen=pg.mkPen('#ff9f0a', width=2))
        self.motor_rpm_R_line = self.motor_plot_rpm.plot(
            name="R RPM", pen=pg.mkPen('#bf5af2', width=2))
        self.motor_plot_rpm.setToolTip("")
        self.plot_page_motor_lay.addWidget(self.motor_plot_rpm, 1)

        self.motor_plot_pos = pg.PlotWidget(background=C.plot_bg)
        self.motor_plot_pos.setTitle("Motor Position (deg)", color=C.plot_fg, size='13pt')
        self.motor_plot_pos.showGrid(x=True, y=True, alpha=0.15)
        self.motor_plot_pos.getAxis('left').setLabel('Position', units='deg', color=C.plot_fg)
        self.motor_plot_pos.getAxis('left').setPen(C.plot_fg)
        self.motor_plot_pos.getAxis('left').setTextPen(C.plot_fg)
        self.motor_plot_pos.getAxis('bottom').setLabel('Time', units='s', color=C.text2)
        self.motor_plot_pos.getAxis('bottom').setPen(C.plot_fg)
        self.motor_plot_pos.getAxis('bottom').setTextPen(C.plot_fg)
        self.motor_plot_pos.addLegend(offset=(8, 8))
        self.motor_pos_L_line = self.motor_plot_pos.plot(
            name="L Pos", pen=pg.mkPen('#64d2ff', width=2))
        self.motor_pos_R_line = self.motor_plot_pos.plot(
            name="R Pos", pen=pg.mkPen('#ff453a', width=2))
        self.motor_plot_pos.setToolTip("")
        self.plot_page_motor_lay.addWidget(self.motor_plot_pos, 1)

        self.lbl_motor_page_state = QLabel("Motor telemetry: waiting...")
        self.lbl_motor_page_state.setStyleSheet(
            f"font-size:12px; color:{C.text2}; background:transparent; padding:2px 4px;")
        self.lbl_motor_page_state.setToolTip("")
        self.plot_page_motor_lay.addWidget(self.lbl_motor_page_state)
        self._update_power_strip_titles(force=True)
        self._configure_plot_items_performance()

    def _configure_plot_items_performance(self):
        """Low-risk pyqtgraph perf tuning for long-running sessions."""
        plot_items = [
            self.L_angle_line, self.L_tau_d_line, self.L_tau_line, self.L_vel_line, self.L_pwr_line,
            self.R_angle_line, self.R_tau_d_line, self.R_tau_line, self.R_vel_line, self.R_pwr_line,
            self.pwr_strip_right_zero, self.pwr_strip_right_pos, self.pwr_strip_right_neg,
            self.pwr_strip_left_zero, self.pwr_strip_left_pos, self.pwr_strip_left_neg,
            self.motor_cur_L_line, self.motor_cur_R_line,
            self.motor_rpm_L_line, self.motor_rpm_R_line,
            self.motor_pos_L_line, self.motor_pos_R_line,
            self.right_leg_mcur_line, self.left_leg_mcur_line,
            self.right_leg_mrpm_line, self.left_leg_mrpm_line,
            self.right_leg_mpos_line, self.left_leg_mpos_line,
        ]
        for item in plot_items:
            if item is None:
                continue
            try:
                item.setClipToView(True)
            except Exception:
                pass
            try:
                item.setDownsampling(auto=True, method='peak')
            except Exception:
                pass

    def eventFilter(self, obj, event):

        if event.type() == QEvent.Wheel and isinstance(obj, (QDoubleSpinBox, QSpinBox)):
            event.ignore()
            return True
        return super().eventFilter(obj, event)

    HAMSTER_OVERLAY_SIZE = 90  # px (square)

    def _setup_hamster_overlay(self):
        gif_dir = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "assets", "hamster_gifs",
        )

        self._hamster_gifs = sorted(
            p for p in glob.glob(os.path.join(gif_dir, "*.gif"))
            if not os.path.basename(p).startswith("._")
        )
        if not self._hamster_gifs:
            self._hamster_label = None
            return
        sz = self.HAMSTER_OVERLAY_SIZE
        self._hamster_label = QLabel(self)
        self._hamster_label.setFixedSize(sz, sz)
        self._hamster_label.setAttribute(Qt.WA_TranslucentBackground)
        self._hamster_label.setStyleSheet("background:transparent; border:none;")
        self._hamster_label.setScaledContents(True)
        self._hamster_label.setToolTip("")
        self._hamster_movie = None
        self._hamster_pick_random()
        self._hamster_label.show()
        self._hamster_label.raise_()
        self._reposition_hamster_overlay()
        self._hamster_timer = QTimer(self)
        self._hamster_timer.setInterval(5000)
        self._hamster_timer.timeout.connect(self._hamster_pick_random)
        self._hamster_timer.start()

    def _hamster_pick_random(self):
        if not getattr(self, "_hamster_gifs", None):
            return
        try:
            gif_path = random.choice(self._hamster_gifs)
            new_movie = QMovie(gif_path)
            if not new_movie.isValid():
                return

            try:
                new_movie.setCacheMode(QMovie.CacheAll)
            except Exception:
                pass
            new_movie.setScaledSize(QSize(self.HAMSTER_OVERLAY_SIZE,
                                          self.HAMSTER_OVERLAY_SIZE))
            old = getattr(self, "_hamster_movie", None)
            if old is not None:
                old.stop()
                old.deleteLater()
            self._hamster_movie = new_movie
            self._hamster_label.setMovie(new_movie)
            new_movie.start()
        except Exception:
            pass

    def _reposition_hamster_overlay(self):
        lbl = getattr(self, "_hamster_label", None)
        if lbl is None:
            return
        margin = 12
        x = margin
        y = self.height() - self.HAMSTER_OVERLAY_SIZE - margin
        lbl.move(x, y)
        lbl.raise_()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._reposition_hamster_overlay()

    def closeEvent(self, event):
        if hasattr(self, '_csv_file') and self._csv_file and not self._csv_file.closed:
            self._csv_file.flush()
            self._csv_file.close()
        super().closeEvent(event)

    def _apply_plot_visibility(self):
        show_a = self.chk_plot_angle.isChecked()
        show_c = self.chk_plot_cmd.isChecked()
        show_e = self.chk_plot_est.isChecked()
        show_v = self.chk_plot_vel.isChecked()
        for a in ['L_angle_line', 'R_angle_line']:
            if hasattr(self, a): getattr(self, a).setVisible(show_a)
        for a in ['L_tau_d_line', 'R_tau_d_line']:
            if hasattr(self, a): getattr(self, a).setVisible(show_c)
        for a in ['L_tau_line', 'R_tau_line']:
            if hasattr(self, a): getattr(self, a).setVisible(show_e)
        for a in ['L_vel_line', 'R_vel_line']:
            if hasattr(self, a): getattr(self, a).setVisible(show_v)
        show_p = self.chk_plot_pwr.isChecked()
        for a in ['L_pwr_line', 'R_pwr_line']:
            if hasattr(self, a): getattr(self, a).setVisible(show_p)

        full_mode = (getattr(self, '_plot_page', PLOT_PAGE_MAIN) == PLOT_PAGE_FULL)
        show_mcur = full_mode and hasattr(self, 'chk_plot_mcur') and self.chk_plot_mcur.isChecked()
        show_mrpm = full_mode and hasattr(self, 'chk_plot_mrpm') and self.chk_plot_mrpm.isChecked()
        show_mpos = full_mode and hasattr(self, 'chk_plot_mpos') and self.chk_plot_mpos.isChecked()

        for a in ['right_leg_mcur_line', 'left_leg_mcur_line']:
            if hasattr(self, a): getattr(self, a).setVisible(show_mcur)
        for a in ['right_leg_mrpm_line', 'left_leg_mrpm_line']:
            if hasattr(self, a): getattr(self, a).setVisible(show_mrpm)
        for a in ['right_leg_mpos_line', 'left_leg_mpos_line']:
            if hasattr(self, a): getattr(self, a).setVisible(show_mpos)

        for a in ['_ax_mcur_L', '_ax_mcur_R', 'v_left_mcur', 'v_right_mcur']:
            if hasattr(self, a): getattr(self, a).setVisible(show_mcur)
        for a in ['_ax_mrpm_L', '_ax_mrpm_R', 'v_left_mrpm', 'v_right_mrpm']:
            if hasattr(self, a): getattr(self, a).setVisible(show_mrpm)
        for a in ['_ax_mpos_L', '_ax_mpos_R', 'v_left_mpos', 'v_right_mpos']:
            if hasattr(self, a): getattr(self, a).setVisible(show_mpos)

    def _update_power_strip(self, t, y, side):
        if not t or not y:
            return
        if side == 'right':
            zero = self.pwr_strip_right_zero
            pos_curve = self.pwr_strip_right_pos
            neg_curve = self.pwr_strip_right_neg
            strip = self.pwr_strip_right
            overlay = self.pwr_strip_right_overlay
            smooth_attr = '_pwr_band_scale_right'
        else:
            zero = self.pwr_strip_left_zero
            pos_curve = self.pwr_strip_left_pos
            neg_curve = self.pwr_strip_left_neg
            strip = self.pwr_strip_left
            overlay = self.pwr_strip_left_overlay
            smooth_attr = '_pwr_band_scale_left'

        pos = [v if v > 0.0 else 0.0 for v in y]
        neg = [v if v < 0.0 else 0.0 for v in y]
        z = [0.0] * len(y)
        zero.setData(t, z)
        pos_curve.setData(t, pos)
        neg_curve.setData(t, neg)

        max_abs_now = max((abs(v) for v in y), default=0.0)
        target = max(2.0, max_abs_now * 1.15)
        prev = getattr(self, smooth_attr, 5.0)
        smoothed = prev * 0.88 + target * 0.12
        setattr(self, smooth_attr, smoothed)
        strip.setYRange(-smoothed, smoothed, padding=0.02)
        self._position_power_ratio_overlay(strip, overlay)

    def _update_power_strip_titles(self, force=False):
        """Keep strip titles static, and show both live(strip) and eval(auto) metrics."""
        if not hasattr(self, 'pwr_strip_right') or not hasattr(self, 'pwr_strip_left'):
            return
        self.pwr_strip_right.setTitle("Right Leg Power Sign", color=C.text2, size='10pt')
        self.pwr_strip_left.setTitle("Left Leg Power Sign", color=C.text2, size='10pt')

        def _format_leg_overlay(
            live_ratio, live_pos_w, live_neg_w, live_valid,
            eval_ratio, eval_valid,
            motion_valid, auto_enable
        ):
            auto_txt = "ON" if auto_enable else "OFF"
            motion_txt = "VALID" if motion_valid else "HOLD"

            if not live_valid and not eval_valid:
                line1 = f"Live --.-% | Eval --.-% | WAIT"
                line2 = f"Live +P --.-- W  -P --.-- W"
                return line1, line2

            if live_valid:
                live_ratio_txt = f"{max(0.0, min(1.0, float(live_ratio))) * 100.0:.1f}%"
                line2 = f"Live +P {float(live_pos_w):+.2f} W  -P {float(live_neg_w):+.2f} W"
            else:
                live_ratio_txt = "--.-%"
                line2 = f"Live +P --.-- W  -P --.-- W"

            if eval_valid:
                eval_ratio_txt = f"{max(0.0, min(1.0, float(eval_ratio))) * 100.0:.1f}%"
            else:
                eval_ratio_txt = "--.-%"

            line1 = f"Live {live_ratio_txt} | Eval {eval_ratio_txt} | {auto_txt}/{motion_txt}"
            return line1, line2

        live_ratio_L, live_pos_L, live_neg_L, live_mv_L, live_valid_L = \
            self._compute_local_power_overlay_metrics('left')
        live_ratio_R, live_pos_R, live_neg_R, live_mv_R, live_valid_R = \
            self._compute_local_power_overlay_metrics('right')

        if self._rpi_status_valid:
            auto_enable = bool(self._rpi_auto_delay_enable)
            eval_ratio_L = float(self._rpi_power_ratio_L)
            eval_ratio_R = float(self._rpi_power_ratio_R)
            eval_valid_L = True
            eval_valid_R = True
            mv_L = bool(self._rpi_auto_motion_valid_L)
            mv_R = bool(self._rpi_auto_motion_valid_R)
        else:
            eval_ratio_L = 0.0
            eval_ratio_R = 0.0
            eval_valid_L = False
            eval_valid_R = False
            algo = int(getattr(self, "_algo_select", ALGO_ASSIST))
            auto_enable = (
                (algo == ALGO_ASSIST and bool(self._eg_auto_delay_enable)) or
                (algo == ALGO_BASIC and bool(self._sam_auto_delay_enable))
            )
            mv_L = bool(live_mv_L)
            mv_R = bool(live_mv_R)

        l1_L, l2_L = _format_leg_overlay(
            live_ratio_L, live_pos_L, live_neg_L, live_valid_L,
            eval_ratio_L, eval_valid_L,
            mv_L, auto_enable
        )
        l1_R, l2_R = _format_leg_overlay(
            live_ratio_R, live_pos_R, live_neg_R, live_valid_R,
            eval_ratio_R, eval_valid_R,
            mv_R, auto_enable
        )

        self._set_power_overlay_html(
            side='left',
            strip=getattr(self, 'pwr_strip_left', None),
            overlay=getattr(self, 'pwr_strip_left_overlay', None),
            line1=l1_L,
            line2=l2_L,
            force=force,
        )
        self._set_power_overlay_html(
            side='right',
            strip=getattr(self, 'pwr_strip_right', None),
            overlay=getattr(self, 'pwr_strip_right_overlay', None),
            line1=l1_R,
            line2=l2_R,
            force=force,
        )

    def _compute_local_power_overlay_metrics(self, side):
        """Fallback overlay metrics from current GUI power strip window."""
        buf = self.L_pwr_buf if side == 'left' else self.R_pwr_buf
        vals = []
        for v in buf:
            fv = float(v)
            if isfinite(fv):
                vals.append(fv)
        n = len(vals)
        if n < 3:
            return 0.0, 0.0, 0.0, False, False

        pos_sum = 0.0
        neg_abs_sum = 0.0
        for v in vals:
            if v > 0.0:
                pos_sum += v
            elif v < 0.0:
                neg_abs_sum += (-v)
        denom = pos_sum + neg_abs_sum
        if denom <= 1e-6:
            return 0.0, 0.0, 0.0, False, False

        pos_per_s = pos_sum / float(n)
        neg_per_s = -neg_abs_sum / float(n)
        motion_valid = (
            (abs(pos_per_s) + abs(neg_per_s)) >= float(self._power_overlay_local_min_abs_w)
        )
        ratio = pos_sum / denom
        return ratio, pos_per_s, neg_per_s, motion_valid, True

    def _set_power_overlay_html(self, side, strip, overlay, line1, line2, force=False):
        if overlay is None or strip is None:
            return
        now = time.time()
        sig = (str(line1), str(line2), C.purple)
        if side == 'left':
            prev_sig = self._power_overlay_left_sig
            prev_ts = self._power_overlay_left_last_ts
        else:
            prev_sig = self._power_overlay_right_sig
            prev_ts = self._power_overlay_right_last_ts
        changed = (sig != prev_sig)
        if (not force) and (not changed):
            return
        if (not force) and (now - prev_ts) < self._power_overlay_min_interval_s:
            return

        overlay_html = (
            f"<div style='color:{C.purple}; font-size:11pt; font-weight:600; "
            f"background:rgba(0,0,0,0); text-align:right;'>{line2}<br/>{line1}</div>"
        )
        overlay.setHtml(overlay_html)
        self._position_power_ratio_overlay(strip, overlay)
        if side == 'left':
            self._power_overlay_left_sig = sig
            self._power_overlay_left_last_ts = now
        else:
            self._power_overlay_right_sig = sig
            self._power_overlay_right_last_ts = now

    def _position_power_ratio_overlay(self, strip, overlay_item):
        if overlay_item is None or strip is None:
            return
        vr = strip.viewRange()
        if not vr or len(vr) != 2:
            return
        x0, x1 = vr[0]
        y0, y1 = vr[1]
        if not (isfinite(x0) and isfinite(x1) and isfinite(y0) and isfinite(y1)):
            return
        dx = max(1e-6, float(x1 - x0))
        dy = max(1e-6, float(y1 - y0))
        x = x1 - 0.012 * dx

        if overlay_item is getattr(self, 'pwr_strip_left_overlay', None):
            y = y1 - 0.001 * dy
        else:
            y = y1 - 0.005 * dy
        overlay_item.setPos(x, y)

    def _update_tag_panel(self, now=None):
        if not hasattr(self, 'lbl_tag_state'):
            return
        if now is None:
            now = time.time()

        if self._current_tag:
            self.lbl_tag_state.setText(f"Tag: {self._current_tag}")
            if self._tag_started_at is not None and now >= self._tag_started_at:
                dt = now - self._tag_started_at
                mm = int(dt // 60.0)
                ss = dt - mm * 60.0
                self.lbl_tag_timer.setText(f"Timer: {mm:02d}:{ss:04.1f}")
            else:
                self.lbl_tag_timer.setText("Timer: 00:00.0")
        else:
            self.lbl_tag_state.setText("Tag: (empty)")
            self.lbl_tag_timer.setText("Timer: --:--.-")

        self.lbl_tag_rx.setText(f"RX tag: {self._last_rx_tag_char if self._last_rx_tag_char else '-'}")
        if self._last_gait_freq_hz is None:
            self.lbl_tag_gait.setText("Gait: - Hz")
        else:
            self.lbl_tag_gait.setText(f"Gait: {self._last_gait_freq_hz:.2f} Hz")

    def _build_value_displays(self):

        self.val_card = CardFrame()
        self._cards.append(self.val_card)
        row = QHBoxLayout(self.val_card)
        row.setContentsMargins(12, 6, 12, 6)
        row.setSpacing(12)

        def status_lbl(txt, color, bold=False):
            l = QLabel(txt)
            w = 600 if bold else 400
            l.setStyleSheet(f"font-size:13px; font-weight:{w}; background:transparent; color:{color};")
            return l

        def vsep():
            s = QFrame()
            s.setFrameShape(QFrame.VLine)
            s.setStyleSheet(f"background-color:{C.separator}; max-width:1px; border:none;")
            s.setFixedHeight(20)
            return s

        self.lbl_imu  = status_lbl("IMU: -", C.text2)
        self.lbl_maxt = status_lbl("MaxT: -", C.text2)
        self.lbl_tag_state = status_lbl("Tag: (empty)", C.text, True)
        self.lbl_tag_timer = status_lbl("Timer: --:--.-", C.text2)
        self.lbl_tag_rx = status_lbl("RX tag: -", C.text2)
        self.lbl_tag_gait = status_lbl("Gait: - Hz", C.text2)

        self.lbl_status_batt = status_lbl("Batt: --", C.text2)
        self.lbl_status_batt.setToolTip("")

        self.lbl_status_temp_L = status_lbl("L: --", C.text2)
        self.lbl_status_temp_L.setToolTip("")
        self.lbl_status_temp_R = status_lbl("R: --", C.text2)
        self.lbl_status_temp_R.setToolTip("")

        self.btn_status_imu_init = QPushButton("IMU Init")
        self.btn_status_imu_init.setCursor(Qt.PointingHandCursor)
        self.btn_status_imu_init.setFixedHeight(24)
        self.btn_status_imu_init.setStyleSheet(
            "font-size:11px; padding:2px 10px; font-weight:600;")
        self.btn_status_imu_init.setToolTip("")
        self.btn_status_imu_init.clicked.connect(self._on_click_imu_init)
        self.btn_status_motor_init = QPushButton("Motor Init")
        self.btn_status_motor_init.setCursor(Qt.PointingHandCursor)
        self.btn_status_motor_init.setFixedHeight(24)
        self.btn_status_motor_init.setStyleSheet(
            "font-size:11px; padding:2px 10px; font-weight:600;")
        self.btn_status_motor_init.setToolTip("")
        self.btn_status_motor_init.clicked.connect(self._on_click_motor_init)

        row.addWidget(self.lbl_imu)
        row.addWidget(self.lbl_maxt)
        row.addWidget(self.lbl_tag_state)
        row.addWidget(self.lbl_tag_timer)
        row.addWidget(self.lbl_tag_rx)
        row.addWidget(self.lbl_tag_gait)
        row.addWidget(vsep())
        row.addWidget(self.lbl_status_batt)
        row.addWidget(self.lbl_status_temp_L)
        row.addWidget(self.lbl_status_temp_R)
        row.addStretch(1)
        row.addWidget(vsep())
        row.addWidget(self.btn_status_imu_init)
        row.addWidget(self.btn_status_motor_init)
        self.plot_layout.addWidget(self.val_card)

    # ================================================================ Serial
    def _on_serial_connected(self, port, now=None):
        if now is None:
            now = time.time()
        self.connected = True
        self._rx_buf.clear()
        self._last_rx_time = now
        self._conn_healthy = True
        self._last_connected_port = port
        self._last_auto_connect_port = port
        self._last_auto_connect_err_sig = None
        self._uplink_prev_t_cs = None
        self._uplink_wrap_count = 0
        self._uplink_t_unwrapped_s = 0.0
        idx = self.cmb_port.findText(port)
        if idx >= 0:
            self.cmb_port.setCurrentIndex(idx)

        self._rpi_status_valid = False
        self._rpi_online = False
        self._rpi_last_rx_time = 0.0
        self._rpi_nn_type = -1
        self._rpi_dnn_model = ""
        self._rpi_status_version = 0
        self._algo_active_rx = None
        self._algo_apply_waiting_ack = False
        self._rpi_auto_delay_enable = False
        self._rpi_auto_method_bo = False
        self._rpi_auto_motion_valid = False
        self._rpi_auto_motion_valid_L = False
        self._rpi_auto_motion_valid_R = False
        self._rpi_power_ratio = 0.0
        self._rpi_power_ratio_L = 0.0
        self._rpi_power_ratio_R = 0.0
        self._rpi_pos_per_s = 0.0
        self._rpi_pos_per_s_L = 0.0
        self._rpi_pos_per_s_R = 0.0
        self._rpi_neg_per_s = 0.0
        self._rpi_neg_per_s_L = 0.0
        self._rpi_neg_per_s_R = 0.0
        self._rpi_best_delay_ms = 0.0
        self._rpi_best_delay_ms_L = 0.0
        self._rpi_best_delay_ms_R = 0.0
        self._rpi_delay_ms_L = 0.0
        self._rpi_delay_ms_R = 0.0
        self._motor_cur_L_A = 0.0
        self._motor_cur_R_A = 0.0
        self._motor_rpm_L = 0.0
        self._motor_rpm_R = 0.0
        self._motor_pos_L_deg = 0.0
        self._motor_pos_R_deg = 0.0
        self._motor_telem_valid = False
        self._motor_cur_valid = False
        self._motor_rpm_valid = False
        self._motor_pos_valid = False
        self._sam_auto_delay_enable = False
        self._eg_auto_delay_enable = False
        if hasattr(self, 'lbl_rpi_nn_type'):
            self.lbl_rpi_nn_type.setText("RPi: waiting...")
            self.lbl_rpi_nn_type.setStyleSheet(
                f"color:{C.orange}; font-size:13px; font-weight:600; background:transparent;")
            self.lbl_rpi_current_filter.setText("RPi Active: waiting for status...")
            if hasattr(self, 'lbl_rl_auto_state'):
                self.lbl_rl_auto_state.setText("Auto Delay: waiting for RPi status...")
        self.conn_dot.set_state('connected')
        self.btn_connect.setText("Connected")
        self._set_power_ui(self.sb_max_torque_cfg.value() > 0.0)
        self._tx_params()
        self._algo_last_applied_sig = self._get_algo_cfg_signature()
        self._rl_last_applied_sig = self._get_rl_cfg_signature()
        self._update_apply_buttons_state()
        self._queue_align_event(f"serial_connected:{port}", pi_tag="SERCON")

    def _connect_clicked(self):
        port = self.cmb_port.currentText()
        if not port:
            QMessageBox.warning(self, "Port", "No serial port found. Waiting for auto refresh.")
            return
        try:
            if self.ser:
                try:
                    self.ser.close()
                except Exception:
                    pass
            self.ser = serial.Serial(port, 115200, timeout=0)
            self._on_serial_connected(port, now=time.time())
        except (serial.SerialException, OSError):
            QMessageBox.critical(self, "Error", f"Cannot open {port}")

    def _maybe_auto_connect(self, now):
        if self.connected or (not self._auto_connect_enabled):
            return
        if (now - self._last_auto_connect_try_ts) < self._auto_connect_cooldown_s:
            return
        port = self._pick_auto_connect_port()
        if not port:
            return
        self._last_auto_connect_try_ts = now
        try:
            if self.ser:
                try:
                    self.ser.close()
                except Exception:
                    pass
            self.ser = serial.Serial(port, 115200, timeout=0)
            self._on_serial_connected(port, now=now)
            self.lbl_status.setText(f"Auto-connected: {port}")
        except (serial.SerialException, OSError) as e:
            err_sig = (port, type(e).__name__, str(e))
            if err_sig != self._last_auto_connect_err_sig:
                self._last_auto_connect_err_sig = err_sig
                self.lbl_status.setText(f"Auto-connect failed ({port}): {str(e)[:60]}")

    def _update_connect_btn(self, healthy):
        if not self.connected:
            self.conn_dot.set_state('idle')
            self.btn_connect.setText("Connect")
        elif healthy:
            self.conn_dot.set_state('connected')
            self.btn_connect.setText("Connected")
        else:
            self.conn_dot.set_state('warning')
            self.btn_connect.setText("No Data")

    # ================================================================ TX
    def _tx_params(self):
        self._update_rl_filter_state_label()
        if not (self.connected and self.ser): return

        payload = bytearray(BLE_PAYLOAD_LEN)
        def clip16(x): return max(-32768, min(32767, int(x)))
        def put_s16(ix, val, scale=100):
            v = clip16(round(val * scale))
            payload[ix]   = v & 0xFF
            payload[ix+1] = (v >> 8) & 0xFF

        payload[0] = self._algo_select & 0xFF
        payload[1] = self._brand_request & 0xFF
        flags = 0
        if self._imu_init_request:   flags |= 0x01
        if self._motor_init_request: flags |= 0x02
        flags |= (self._dir_bits & 0x03) << 2
        payload[2] = flags
        # Power-UI hard invariant:

        max_torque_to_send = float(self.sb_max_torque_cfg.value())
        if not self.btn_power.isChecked():
            max_torque_to_send = 0.0
        elif max_torque_to_send <= 0.0:
            max_torque_to_send = self._maxT_before_off if self._maxT_before_off > 0.0 else 15.0
        put_s16(3, max(0.0, min(30.0, max_torque_to_send)))
        # Teensy filter settings:

        put_s16(31, float(self.sb_filter_fc.value()))
        put_s16(34, float(self.sb_torque_filter_fc.value()))
        put_s16(99, float(self.sb_input_filter_alpha.value()), 1000)
        put_s16(101, float(self.sb_torque_filter_alpha.value()), 1000)
        fflags = 0
        if self.chk_input_filter_enable.isChecked():
            fflags |= 0x01
        if self.chk_torque_filter_enable.isChecked():
            fflags |= 0x02
        if self.cmb_filter_type.currentIndex() == 1:
            fflags |= 0x04
        if self.cmb_torque_filter_type.currentIndex() == 1:
            fflags |= 0x08
        payload[98] = fflags & 0xFF
        # [33] legacy flags:

        payload[33] = 0x0F

        algo = self._algo_select
        if algo == ALGO_ASSIST:
            put_s16(5,  float(self.output_scale_def))
            put_s16(7,  float(self.sb_flex_factor.value()))
            put_s16(9,  float(self.sb_ext_factor.value()))
            payload[11] = int(self.sb_delay_idx.value()) & 0xFF
            payload[12] = self.offL_def & 0xFF
            payload[13] = self.offR_def & 0xFF
            put_s16(14, float(self.sb_gate_k.value()))
            put_s16(16, float(self.sb_gate_p_on.value()))
            put_s16(18, float(self.lead_frac_def), 1000)
            put_s16(20, float(self.sb_ext_phase_frac_L.value()), 1000)
            put_s16(22, float(self.sb_ext_phase_frac_R.value()), 1000)
            put_s16(24, float(self.sb_e_gain.value()))
            put_s16(26, float(self.sb_scale_all.value()))

            payload[28] = 0x01 if self._eg_auto_delay_enable else 0x00
            put_s16(29, float(self.sb_eg_post_delay.value()), 1)
        elif algo == ALGO_BASIC:
            put_s16(5, float(self.sb_k_gain.value()))
            put_s16(7, float(self.sb_sam_delay.value()), 1)
            # [28] auto_delay_enable bit0
            payload[28] = 0x01 if self._sam_auto_delay_enable else 0x00
        elif algo == ALGO_POLICY:
            payload[58:98] = self._build_rl_passthrough()
        elif algo == ALGO_SIGNAL:
            put_s16(5, float(self.sb_test_amplitude.value()))
            payload[7] = self.cmb_test_waveform.currentIndex() & 0xFF
            put_s16(8, float(self.sb_test_freq.value()))
        elif algo == ALGO_OSC:
            put_s16(5, float(self.sb_sogi_A.value()))
            put_s16(7, float(self.sb_sogi_lead.value()))
            put_s16(9, float(self.sb_sogi_amp_min.value()), 10)
            put_s16(11, float(self.sb_sogi_amp_on.value()), 10)
            put_s16(13, float(self.sb_sogi_amp_off.value()), 10)
            put_s16(15, float(self.sb_sogi_move_on.value()), 1000)
            put_s16(17, float(self.sb_sogi_move_off.value()), 1000)
        elif algo == ALGO_AUTO:
            put_s16(5, float(self.sb_imufree_amp.value()))                 # amplitude_Nm * 100
            put_s16(7, float(self.sb_imufree_phase.value()), 10)           # base_phase_deg * 10
            imufree_flags = 0
            if self.chk_imufree_mirror.isChecked(): imufree_flags |= 0x01
            if self.chk_imufree_auto.isChecked():   imufree_flags |= 0x02
            payload[9] = imufree_flags & 0xFF

            payload[28] = 0x01 if self.chk_imufree_auto.isChecked() else 0x00

        header = struct.pack('<BBB', 0xA5, 0x5A, BLE_FRAME_LEN)

        if DBG_PHASE1:
            try:
                _maxT_bytes = int(payload[3]) | (int(payload[4]) << 8)
                if _maxT_bytes >= 0x8000:
                    _maxT_bytes -= 0x10000
                _rpi_blob = bytes(payload[58:98])
                _rpi_nonzero = any(_b != 0 for _b in _rpi_blob)
                _rpi_head = _rpi_blob[:4].hex() if _rpi_nonzero else "----"
                _dbg_log(
                    f"[_tx_params -> SERIAL] algo_byte={int(payload[0])} "
                    f"brand={int(payload[1])} flags=0x{int(payload[2]):02X} "
                    f"maxT_raw={_maxT_bytes} ({_maxT_bytes/100.0:.2f}Nm) "
                    f"power_on={self.btn_power.isChecked()} "
                    f"rpi_data={int(_rpi_nonzero)} rpi_head={_rpi_head} "
                    f"sb={float(self.sb_max_torque_cfg.value()):.2f}"
                )
            except Exception as _e:
                _dbg_log(f"[_tx_params] (debug print failed: {_e!r})")
        _throttled_ble_write(self.ser, header + payload)
        if algo == ALGO_POLICY:
            self._rl_cfg_tx_seq += 1
            self._rl_last_tx_ts = time.time()
        self._update_rl_filter_state_label()

    def _queue_align_event(self, label, pi_tag=None):
        txt = str(label or "").strip()
        if not txt:
            return
        self._align_events_pending.append(txt)
        if pi_tag:
            self._send_logtag_text(pi_tag, persist=False, update_current=False)

    def _log_gui_event(self, label):
        """Lightweight wrapper used by the auto-instrumentation hook. Goes
        into the same `align_event` CSV column as Align Mark events."""
        self._queue_align_event(label)

    def _instrument_gui_event_logging(self):
        """Auto-hook every interactive widget so any user action lands in the
        CSV's `align_event` column at the next 20 Hz BLE-telem-driven row.

        Called once at the end of __init__ after _build_layout() has produced
        the full widget tree. Idempotent (uses `_event_logged` marker)."""

        name_map = {}
        for attr_name, val in self.__dict__.items():
            if isinstance(val, QWidget):
                name_map[id(val)] = attr_name

        def _label_for(w, prefix):
            attr_name = name_map.get(id(w))
            if attr_name:

                for p in ('sb_', 'chk_', 'cmb_', 'rb_', 'btn_', 'lbl_'):
                    if attr_name.startswith(p):
                        return f"{prefix}{attr_name[len(p):]}"
                return f"{prefix}{attr_name}"
            try:
                txt = w.text() if hasattr(w, 'text') else ''
                if txt:
                    return f"{prefix}{str(txt).strip()}"
            except Exception:
                pass
            return f"{prefix}{type(w).__name__}"

        def _hook(widget_iter, prefix, signal_name, value_fmt):
            for w in widget_iter:
                if getattr(w, '_event_logged', False):
                    continue
                w._event_logged = True
                label = _label_for(w, prefix)
                try:
                    sig = getattr(w, signal_name)
                    sig.connect(
                        lambda v=None, lbl=label, fmt=value_fmt: self._log_gui_event(fmt(lbl, v))
                    )
                except Exception:
                    pass

        _hook(self.findChildren(QPushButton),    "btn:",    "clicked",
              lambda lbl, v: lbl)
        _hook(self.findChildren(QCheckBox),      "chk:",    "stateChanged",
              lambda lbl, v: f"{lbl}={'on' if v else 'off'}")
        _hook(self.findChildren(QRadioButton),   "rb:",     "toggled",
              lambda lbl, v: f"{lbl}={'on' if v else 'off'}")
        _hook(self.findChildren(QComboBox),      "cmb:",    "currentTextChanged",
              lambda lbl, v: f"{lbl}={v}")
        _hook(self.findChildren((QSpinBox, QDoubleSpinBox)), "sb:", "valueChanged",
              lambda lbl, v: f"{lbl}={v}")

        _hook(self.findChildren(LabeledSliderRow), "sb:", "valueChanged",
              lambda lbl, v: f"{lbl}={v}")

    def _send_logtag_text(self, tag_text, persist=False, update_current=True):
        if not (self.connected and self.ser):
            return False
        tag_raw = str(tag_text or "")
        tag = tag_raw.encode('ascii', 'ignore')[:10]
        tag_txt = tag.decode('ascii', 'ignore').strip()
        flags = 0x01 if persist else 0x00
        payload = bytearray(BLE_PAYLOAD_LEN)
        payload[0] = ord('L')
        payload[1] = ord('G')
        payload[2] = len(tag)
        payload[13] = flags
        if len(tag):
            payload[3:3+len(tag)] = tag
        header = struct.pack('<BBB', 0xA5, 0x5A, BLE_FRAME_LEN)
        _throttled_ble_write(self.ser, header + payload)
        if update_current:
            self._current_tag = tag_txt
            self._tag_started_at = time.time() if tag_txt else None
            self._update_tag_panel(self._tag_started_at if self._tag_started_at else time.time())
        return True

    def _send_logtag(self):
        tag_txt = self.edt_label.text()
        self._send_logtag_text(tag_txt, persist=self.sw_persist.isChecked(), update_current=True)

    # ================================================================ Main loop
    def _update_everything(self):
        now = time.time()
        self._drain_async_jobs()
        self._maybe_poll_pi_rl_remote(now)
        self._update_tag_panel(now)
        if self._replay_mode:
            self._update_replay(now)
            return

        if not self.connected:
            if now - self._last_port_scan > 1.0:
                self._refresh_ports()
            self._maybe_auto_connect(now)
            return
        if self._last_rx_time > 0 and (now - self._last_rx_time) > CONN_TIMEOUT_S:
            if self._conn_healthy:
                self._conn_healthy = False
                self._update_connect_btn(False)
                if self.btn_power.isChecked():
                    self._maxT_before_off = float(self.sb_max_torque_cfg.value())
                    self.sb_max_torque_cfg.setValue(0.0)
                    self._set_power_ui(False)

        if self._rpi_online and self._rpi_last_rx_time > 0 and (now - self._rpi_last_rx_time) > 2.0:
            self._rpi_online = False
            self._rpi_status_valid = False
            self._update_rpi_offline_ui()
        self._read_serial()
        self._maybe_render_plot(now)

    # ================================================================ RX
    def _read_serial(self):
        try:
            avail = self.ser.in_waiting
        except (serial.SerialException, OSError):
            self._queue_align_event("serial_lost")
            self.connected = False
            self._conn_healthy = False
            self._algo_active_rx = None
            self._algo_apply_waiting_ack = False
            self._rx_buf.clear()
            if self.ser is not None:
                try:
                    self.ser.close()
                except Exception:
                    pass
                self.ser = None
            self._update_connect_btn(False)
            return

        if avail <= 0:
            return

        chunk = self.ser.read(avail)
        if not chunk:
            return
        self._rx_buf.extend(chunk)

        while True:
            head_idx = self._rx_buf.find(BLE_HEADER)
            if head_idx < 0:

                if len(self._rx_buf) > 2:
                    del self._rx_buf[:-2]
                return

            if head_idx > 0:
                del self._rx_buf[:head_idx]

            if len(self._rx_buf) < BLE_FRAME_LEN:
                return

            payload = bytes(self._rx_buf[3:BLE_FRAME_LEN])
            del self._rx_buf[:BLE_FRAME_LEN]
            if len(payload) != BLE_PAYLOAD_LEN:
                continue

            self._handle_uplink_payload(payload)

    def _handle_uplink_payload(self, payload):
        self._last_rx_time = time.time()
        if not self._conn_healthy:
            self._conn_healthy = True
            self._update_connect_btn(True)

        # Parse uplink
        data = struct.unpack('<Hhhhhhh', payload[:14])
        t_cs, L_angle_i, R_angle_i, L_tau_i, R_tau_i, L_cmd_i, R_cmd_i = data
        L_angle = L_angle_i / 100.0
        R_angle = R_angle_i / 100.0
        L_tau   = L_tau_i   / 100.0
        R_tau   = R_tau_i   / 100.0
        L_tau_d = L_cmd_i   / 100.0
        R_tau_d = R_cmd_i   / 100.0
        t = (t_cs & 0xFFFF) / 100.0
        t_cs_u16 = int(t_cs) & 0xFFFF
        if self._uplink_prev_t_cs is not None:
            dt_cs = t_cs_u16 - int(self._uplink_prev_t_cs)
            if dt_cs < -30000:
                self._uplink_wrap_count += 1
            elif dt_cs > 30000:

                self._uplink_wrap_count = 0
        self._uplink_prev_t_cs = t_cs_u16
        self._uplink_t_unwrapped_s = ((self._uplink_wrap_count * 65536) + t_cs_u16) / 100.0

        status0 = int(payload[14]) & 0xFF
        imu_ok_flag = (status0 & 0x01)
        mt100 = struct.unpack('<h', payload[15:17])[0]
        maxT_rx = mt100 / 100.0
        sd_ok = (status0 >> 1) & 0x01
        gf100 = struct.unpack('<h', payload[20:22])[0]
        gait_freq_hz = gf100 / 100.0
        self._last_gait_freq_hz = gait_freq_hz
        self._last_gait_period_ms = (1000.0 / gait_freq_hz) if gait_freq_hz > 0.01 else 0.0
        tag_valid = (status0 >> 2) & 0x01
        tag_char  = chr(payload[23]) if payload[23] else ''
        imu_bits = payload[24]
        brand_id = (status0 >> 3) & 0x03
        temp_L   = payload[26] if payload[26] else None
        temp_R   = payload[27] if payload[27] else None
        active_algo = (status0 >> 5) & 0x07

        if DBG_PHASE1:
            _prev_rx = getattr(self, "_dbg_prev_active_algo_rx", None)
            if _prev_rx != int(active_algo):
                _prev_str = "init" if _prev_rx is None else str(_prev_rx)
                _dbg_log(
                    f"[uplink] active_algo CHANGED rx={_prev_str}->{int(active_algo)} "
                    f"select={self._algo_select} pending={self._algo_pending} "
                    f"waiting_ack={self._algo_apply_waiting_ack} maxT_rx={maxT_rx:.2f}"
                )
                self._dbg_prev_active_algo_rx = int(active_algo)
        self._algo_active_rx = int(active_algo)

        if self._algo_apply_waiting_ack and int(active_algo) == int(self._algo_pending):
            _dbg_log(
                f"[uplink ACK] active_algo={int(active_algo)} matches pending; "
                f"clearing waiting_ack"
            )
            self._algo_apply_waiting_ack = False
            self._algo_select = self._algo_pending
            self._algo_last_applied_sig = self._get_algo_cfg_signature()
        motor_cur_L_q = struct.unpack('<b', payload[18:19])[0]
        motor_cur_R_q = struct.unpack('<b', payload[19:20])[0]
        motor_pos_L_q = struct.unpack('<h', payload[41:43])[0]
        motor_pos_R_q = struct.unpack('<h', payload[43:45])[0]
        motor_rpm_L_q16 = struct.unpack('<h', payload[45:47])[0]
        motor_rpm_R_q16 = struct.unpack('<h', payload[47:49])[0]
        motor_rpm_L_q = struct.unpack('<b', payload[55:56])[0]
        motor_rpm_R_q = struct.unpack('<b', payload[56:57])[0]
        motor_flags = int(payload[57]) & 0xFF
        self._motor_telem_valid = bool(motor_flags & 0x01)
        self._motor_cur_valid = bool(motor_flags & 0x02)
        self._motor_rpm_valid = bool(motor_flags & 0x04)
        self._motor_pos_valid = bool(motor_flags & 0x08)
        motor_rpm_hires_valid = bool(motor_flags & 0x10)
        self._motor_cur_L_A = float(motor_cur_L_q) * MOTOR_CUR_SCALE_A if self._motor_cur_valid else 0.0
        self._motor_cur_R_A = float(motor_cur_R_q) * MOTOR_CUR_SCALE_A if self._motor_cur_valid else 0.0
        if self._motor_rpm_valid:
            if motor_rpm_hires_valid:
                self._motor_rpm_L = float(motor_rpm_L_q16) * MOTOR_RPM_HIRES_SCALE
                self._motor_rpm_R = float(motor_rpm_R_q16) * MOTOR_RPM_HIRES_SCALE
            else:
                self._motor_rpm_L = float(motor_rpm_L_q) * MOTOR_RPM_SCALE
                self._motor_rpm_R = float(motor_rpm_R_q) * MOTOR_RPM_SCALE
        else:
            self._motor_rpm_L = 0.0
            self._motor_rpm_R = 0.0
        self._motor_pos_L_deg = float(motor_pos_L_q) * MOTOR_POS_SCALE_DEG if self._motor_pos_valid else 0.0
        self._motor_pos_R_deg = float(motor_pos_R_q) * MOTOR_POS_SCALE_DEG if self._motor_pos_valid else 0.0
        self._last_rx_tag_char = tag_char if (tag_valid and tag_char) else ""
        self._last_rx_tag_text = self._last_rx_tag_char
        if (not self._current_tag) and tag_valid and tag_char:
            self._current_tag = tag_char
            self._tag_started_at = time.time()

        tx1 = struct.unpack('<h', payload[29:31])[0] / 100.0
        tx2 = struct.unpack('<h', payload[31:33])[0] / 100.0
        tx3 = struct.unpack('<h', payload[33:35])[0] / 100.0
        tx4 = struct.unpack('<h', payload[35:37])[0] / 100.0

        vel_blob = payload[37:41]
        has_imu_vel = any(b != 0 for b in vel_blob)
        ltavx = struct.unpack('<h', payload[37:39])[0] / 10.0
        rtavx = struct.unpack('<h', payload[39:41])[0] / 10.0
        imu_batt_raw = [
            int(payload[49]), int(payload[50]), int(payload[51]),
            int(payload[52]), int(payload[53]), int(payload[54]),
        ]

        # Velocity
        now = time.time()
        dt = now - self._prev_wall_time if self._prev_wall_time > 0 else 0.05
        if has_imu_vel:
            L_vel = ltavx
            R_vel = rtavx
        elif 0 < dt < 1.0:
            L_vel = (L_angle - self._prev_L_angle) / dt
            R_vel = (R_angle - self._prev_R_angle) / dt
        else:
            L_vel = R_vel = 0.0
        self._prev_wall_time = now
        self._prev_L_angle = L_angle
        self._prev_R_angle = R_angle

        self._raw_ang_L = float(L_angle)
        self._raw_ang_R = float(R_angle)
        self._raw_vel_L = float(L_vel)
        self._raw_vel_R = float(R_vel)
        self._raw_cmd_L = float(L_tau_d)
        self._raw_cmd_R = float(R_tau_d)

        _gui_fc = max(0.3, float(self.sb_filter_fc.value()))
        _gui_dt = max(0.005, min(0.5, dt))
        _gui_wc = 6.28318530718 * _gui_fc
        _gui_a  = _gui_wc * _gui_dt / (1.0 + _gui_wc * _gui_dt)
        self._gui_ang_filt_L += _gui_a * (L_angle - self._gui_ang_filt_L)
        self._gui_ang_filt_R += _gui_a * (R_angle - self._gui_ang_filt_R)
        self._gui_vel_filt_L += _gui_a * (L_vel   - self._gui_vel_filt_L)
        self._gui_vel_filt_R += _gui_a * (R_vel   - self._gui_vel_filt_R)

        ext_blob = payload[TELEM_EXT_OFFSET:TELEM_EXT_OFFSET + TELEM_EXT_LEN]
        self._telem_ext_valid = False
        self._telem_phys_valid = False
        self._telem_ctrl_valid = False
        self._telem_sync_valid = False
        self._sync_from_pi = False
        if (len(ext_blob) == TELEM_EXT_LEN and
                ext_blob[0] == TELEM_EXT_MAGIC0 and
                ext_blob[1] == TELEM_EXT_MAGIC1 and
                ext_blob[2] >= TELEM_EXT_VERSION):
            flags = int(ext_blob[3])
            self._sync_sample_id = int(struct.unpack_from('<H', ext_blob, 4)[0]) & 0xFFFF
            self._phys_pwr_L = struct.unpack_from('<h', ext_blob, 6)[0] / 100.0
            self._phys_pwr_R = struct.unpack_from('<h', ext_blob, 8)[0] / 100.0
            self._sync_ang_L = struct.unpack_from('<h', ext_blob, 10)[0] / 100.0
            self._sync_ang_R = struct.unpack_from('<h', ext_blob, 12)[0] / 100.0
            self._sync_vel_L = struct.unpack_from('<h', ext_blob, 14)[0] / 10.0
            self._sync_vel_R = struct.unpack_from('<h', ext_blob, 16)[0] / 10.0
            self._sync_cmd_L = struct.unpack_from('<h', ext_blob, 18)[0] / 100.0
            self._sync_cmd_R = struct.unpack_from('<h', ext_blob, 20)[0] / 100.0
            self._ctrl_pwr_L = struct.unpack_from('<h', ext_blob, 22)[0] / 100.0
            self._ctrl_pwr_R = struct.unpack_from('<h', ext_blob, 24)[0] / 100.0
            self._telem_ext_valid = bool(flags & TELEM_EXT_FLAG_VALID)
            self._telem_phys_valid = bool(flags & TELEM_EXT_FLAG_PHYS_VALID)
            self._telem_ctrl_valid = bool(flags & TELEM_EXT_FLAG_CTRL_VALID)
            self._telem_sync_valid = bool(flags & TELEM_EXT_FLAG_SYNC_VALID)
            self._sync_from_pi = bool(flags & TELEM_EXT_FLAG_SYNC_FROM_PI)
        else:
            self._sync_sample_id = 0
            self._phys_pwr_L = 0.0
            self._phys_pwr_R = 0.0
            self._ctrl_pwr_L = 0.0
            self._ctrl_pwr_R = 0.0

        if not self._telem_sync_valid:
            self._sync_ang_L = self._raw_ang_L
            self._sync_ang_R = self._raw_ang_R
            self._sync_vel_L = self._raw_vel_L
            self._sync_vel_R = self._raw_vel_R
            self._sync_cmd_L = self._raw_cmd_L
            self._sync_cmd_R = self._raw_cmd_R

        rpi_blob = payload[58:98]
        if (len(rpi_blob) >= 20 and rpi_blob[0] == RPI_PT_MAGIC0 and
                rpi_blob[1] == RPI_PT_MAGIC1 and
                rpi_blob[2] >= RPI_STATUS_VERSION_LEGACY):
            version = rpi_blob[2]
            nn_type = rpi_blob[3]
            filter_source = rpi_blob[4]
            filter_type_code = rpi_blob[5]
            filter_order = rpi_blob[6]
            enable_mask = rpi_blob[7]
            cutoff_hz = struct.unpack_from('<f', rpi_blob, 8)[0]
            scale = struct.unpack_from('<f', rpi_blob, 12)[0]

            is_teensy_native = (nn_type == 0xFE)
            if is_teensy_native:
                meta_ok = (
                    version in (RPI_STATUS_VERSION_LEGACY, RPI_STATUS_VERSION_PER_LEG) and
                    isfinite(scale)
                )
            else:
                meta_ok = (
                    version in (RPI_STATUS_VERSION_LEGACY, RPI_STATUS_VERSION_PER_LEG) and
                    (filter_source in (0, 1)) and
                    (0 <= filter_type_code <= 3) and
                    (1 <= filter_order <= 6) and
                    ((enable_mask & 0xF8) == 0) and
                    isfinite(cutoff_hz) and
                    isfinite(scale) and (0.0 <= scale <= 20.0)
                )
            if meta_ok:
                self._rpi_status_version = version
                self._rpi_nn_type = nn_type
                self._rpi_filter_source = filter_source
                self._rpi_filter_type_code = filter_type_code
                self._rpi_filter_order = filter_order
                self._rpi_enable_mask = enable_mask
                self._rpi_cutoff_hz = cutoff_hz
                self._rpi_scale = scale

                if hasattr(self, 'lbl_rl_scale_live') and \
                        getattr(self, 'chk_rl_auto_scale', None) is not None and \
                        self.chk_rl_auto_scale.isChecked():

                    self.lbl_rl_scale_live.setText(f"{scale:.3f}")

            is_imufree_status = (is_teensy_native and len(rpi_blob) >= 40 and rpi_blob[4] == 0xDF)
            if is_imufree_status:
                phiL = struct.unpack_from('<h', rpi_blob, 16)[0] / 10.0
                phiR = struct.unpack_from('<h', rpi_blob, 18)[0] / 10.0
                af   = rpi_blob[20]
                rL_d = struct.unpack_from('<h', rpi_blob, 24)[0] / 10000.0
                rR_d = struct.unpack_from('<h', rpi_blob, 26)[0] / 10000.0
                if (isfinite(phiL) and isfinite(phiR) and -360.0 <= phiL <= 360.0
                        and -360.0 <= phiR <= 360.0
                        and -0.02 <= rL_d <= 1.02 and -0.02 <= rR_d <= 1.02):
                    self._imufree_phi_L_deg = phiL
                    self._imufree_phi_R_deg = phiR
                    self._imufree_ratio_L = rL_d
                    self._imufree_ratio_R = rR_d
                    self._imufree_auto_enable = bool(af & 0x01)
                    self._imufree_motion_valid_L = bool(af & 0x02)
                    self._imufree_motion_valid_R = bool(af & 0x04)
                    self._imufree_mirror_active = bool(af & 0x08)

            if meta_ok and version >= RPI_STATUS_VERSION_PER_LEG and len(rpi_blob) >= 40 and not is_imufree_status:

                dL = struct.unpack_from('<h', rpi_blob, 16)[0] / 10.0
                dR = struct.unpack_from('<h', rpi_blob, 18)[0] / 10.0
                auto_flags = rpi_blob[20]
                rL = struct.unpack_from('<h', rpi_blob, 24)[0] / 10000.0
                rR = struct.unpack_from('<h', rpi_blob, 26)[0] / 10000.0
                pL = struct.unpack_from('<h', rpi_blob, 28)[0] / 100.0
                pR = struct.unpack_from('<h', rpi_blob, 30)[0] / 100.0
                nL = struct.unpack_from('<h', rpi_blob, 32)[0] / 100.0
                nR = struct.unpack_from('<h', rpi_blob, 34)[0] / 100.0
                bL = struct.unpack_from('<h', rpi_blob, 36)[0] / 10.0
                bR = struct.unpack_from('<h', rpi_blob, 38)[0] / 10.0

                valid_sample = (
                    isfinite(dL) and isfinite(dR) and isfinite(rL) and isfinite(rR) and
                    isfinite(pL) and isfinite(pR) and isfinite(nL) and isfinite(nR) and
                    isfinite(bL) and isfinite(bR) and
                    (0.0 <= dL <= self._rpi_delay_max_ms) and
                    (0.0 <= dR <= self._rpi_delay_max_ms) and
                    (0.0 <= bL <= self._rpi_delay_max_ms) and
                    (0.0 <= bR <= self._rpi_delay_max_ms) and
                    (-0.02 <= rL <= 1.02) and (-0.02 <= rR <= 1.02) and
                    (abs(pL) <= self._rpi_power_abs_max_w) and (abs(pR) <= self._rpi_power_abs_max_w) and
                    (abs(nL) <= self._rpi_power_abs_max_w) and (abs(nR) <= self._rpi_power_abs_max_w)
                )
                if self._rpi_status_valid:
                    valid_sample = valid_sample and (
                        abs(dL - self._rpi_delay_ms_L) <= self._rpi_delay_jump_guard_ms and
                        abs(dR - self._rpi_delay_ms_R) <= self._rpi_delay_jump_guard_ms
                    )
                if valid_sample:
                    self._rpi_delay_ms_L = dL
                    self._rpi_delay_ms_R = dR
                    self._rpi_auto_delay_enable = bool(auto_flags & RPI_AUTO_FLAG_ENABLE)
                    self._rpi_auto_method_bo = bool(auto_flags & RPI_AUTO_FLAG_METHOD_BO)
                    self._rpi_auto_motion_valid_L = bool(auto_flags & RPI_AUTO_FLAG_MOTION_VALID_L)
                    self._rpi_auto_motion_valid_R = bool(auto_flags & RPI_AUTO_FLAG_MOTION_VALID_R)
                    self._rpi_power_ratio_L = rL
                    self._rpi_power_ratio_R = rR
                    self._rpi_pos_per_s_L = pL
                    self._rpi_pos_per_s_R = pR
                    self._rpi_neg_per_s_L = nL
                    self._rpi_neg_per_s_R = nR
                    self._rpi_best_delay_ms_L = bL
                    self._rpi_best_delay_ms_R = bR
            elif meta_ok:

                delay_ms = struct.unpack_from('<f', rpi_blob, 16)[0]
                auto_flags = rpi_blob[20] if len(rpi_blob) > 20 else 0
                motion_valid = bool(auto_flags & RPI_AUTO_FLAG_MOTION_VALID_L)
                if len(rpi_blob) >= 40:
                    ratio = struct.unpack_from('<f', rpi_blob, 24)[0]
                    pos_w = struct.unpack_from('<f', rpi_blob, 28)[0]
                    neg_w = struct.unpack_from('<f', rpi_blob, 32)[0]
                    best_d = struct.unpack_from('<f', rpi_blob, 36)[0]
                else:
                    ratio = 0.0
                    pos_w = 0.0
                    neg_w = 0.0
                    best_d = delay_ms
                valid_sample = (
                    isfinite(delay_ms) and isfinite(best_d) and isfinite(ratio) and
                    isfinite(pos_w) and isfinite(neg_w) and
                    (0.0 <= delay_ms <= self._rpi_delay_max_ms) and
                    (0.0 <= best_d <= self._rpi_delay_max_ms) and
                    (-0.02 <= ratio <= 1.02) and
                    (abs(pos_w) <= 2.0 * self._rpi_power_abs_max_w) and
                    (abs(neg_w) <= 2.0 * self._rpi_power_abs_max_w)
                )
                if self._rpi_status_valid:
                    valid_sample = valid_sample and (
                        abs(delay_ms - self._rpi_delay_ms_L) <= self._rpi_delay_jump_guard_ms
                    )
                if valid_sample:
                    self._rpi_auto_delay_enable = bool(auto_flags & RPI_AUTO_FLAG_ENABLE)
                    self._rpi_auto_method_bo = bool(auto_flags & RPI_AUTO_FLAG_METHOD_BO)
                    self._rpi_auto_motion_valid_L = motion_valid
                    self._rpi_auto_motion_valid_R = motion_valid
                    self._rpi_delay_ms_L = delay_ms
                    self._rpi_delay_ms_R = delay_ms
                    self._rpi_power_ratio_L = ratio
                    self._rpi_power_ratio_R = ratio
                    self._rpi_pos_per_s_L = 0.5 * pos_w
                    self._rpi_pos_per_s_R = 0.5 * pos_w
                    self._rpi_neg_per_s_L = 0.5 * neg_w
                    self._rpi_neg_per_s_R = 0.5 * neg_w
                    self._rpi_best_delay_ms_L = best_d
                    self._rpi_best_delay_ms_R = best_d

            if meta_ok:

                self._rpi_delay_ms = 0.5 * (self._rpi_delay_ms_L + self._rpi_delay_ms_R)
                self._rpi_auto_motion_valid = (
                    self._rpi_auto_motion_valid_L or self._rpi_auto_motion_valid_R
                )
                self._rpi_power_ratio = 0.5 * (self._rpi_power_ratio_L + self._rpi_power_ratio_R)
                self._rpi_pos_per_s = self._rpi_pos_per_s_L + self._rpi_pos_per_s_R
                self._rpi_neg_per_s = self._rpi_neg_per_s_L + self._rpi_neg_per_s_R
                self._rpi_best_delay_ms = 0.5 * (self._rpi_best_delay_ms_L + self._rpi_best_delay_ms_R)

                self._rpi_last_rx_time = time.time()
                self._rpi_online = True
                prev_nn = getattr(self, '_prev_rpi_nn_type', -1)
                force_rl_status_refresh = False
                pi_was_offline = not self._rpi_status_valid
                nn_now = rpi_blob[3]
                # Pi 上线判定（任一成立即视为 Pi 刚接管）：
                #   a) GUI 第一次拿到合法 Pi 帧（_rpi_status_valid 此前为 False）
                #   b) nn_type 从 Teensy-native (0xFE) 切到真实 Pi 模型 (0..6)
                #      —— 这种情形发生在用户曾经用过非 POLICY 算法，rpi_uplink_buf
                #         里残留着 Teensy 自填的 native 状态，使 _rpi_status_valid
                #         一直是 True，仅靠 (a) 无法识别 Pi 真正上线
                pi_just_came_online = (
                    pi_was_offline
                    or (prev_nn == 0xFE and nn_now != 0xFE)
                )
                if pi_was_offline or nn_now != prev_nn:
                    self._rpi_status_valid = True
                    self._prev_rpi_nn_type = nn_now
                    self._update_rl_panel_for_nn_type()
                    force_rl_status_refresh = True
                # Pi 刚接管 —— Pi 端 runtime_scale 会回到启动默认值 1.0，若 GUI 仍处于 Power ON，
                # 电机会以满 scale 输出，存在安全风险。强制 Power OFF，由用户重新点 Power ON
                # 来触发 _tx_params 把当前 cfg 同步给 Pi。
                if pi_just_came_online and self.btn_power.isChecked():
                    self.btn_power.setChecked(False)
                self._maybe_update_rl_filter_state_label(now=now, force=force_rl_status_refresh)

        if not hasattr(self, "_status_style_cache"):
            self._status_style_cache = {}
        def _apply_styled(lbl_attr, text, style_key, style_str):
            lbl = getattr(self, lbl_attr, None)
            if lbl is None:
                return
            lbl.setText(text)
            cache_key = (lbl_attr, style_key)
            if self._status_style_cache.get(cache_key) != style_str:
                lbl.setStyleSheet(style_str)
                self._status_style_cache[cache_key] = style_str
        self._apply_styled = _apply_styled

        if imu_ok_flag:
            _apply_styled("lbl_imu", "IMU: OK", "ok",
                f"font-size:13px; font-weight:600; background:transparent; color:{C.green};")
        else:
            _apply_styled("lbl_imu", "IMU: FAIL", "fail",
                f"font-size:13px; font-weight:700; background:transparent; color:{C.red};")
        self.lbl_maxt.setText(f"MaxT: {maxT_rx:.1f} Nm")

        # SD badge
        if sd_ok:
            self.badge_sd.setText("SD: OK")
            self.badge_sd.set_color(C.green)
        else:
            self.badge_sd.setText("SD: FAIL")
            self.badge_sd.set_color(C.red)

        # IMU status
        labels = ["L", "R", "1", "2", "3", "4"]
        imu_angles = [L_angle, R_angle, tx1, tx2, tx3, tx4]
        self._imu34_counter += 1
        update_34 = (self._imu34_counter % 7 == 0)

        for i in range(6):
            ok = (imu_bits >> i) & 0x01
            ok_bool = bool(ok)
            if self._imu_ok_state_cache[i] != ok_bool:
                if ok_bool:
                    self.lbl_imus[i].setStyleSheet(
                        f"color:{C.green}; font-weight:600; font-size:11px; background:transparent;")
                else:
                    self.lbl_imus[i].setStyleSheet(
                        f"color:{C.red}; font-weight:500; font-size:11px; background:transparent;")
                self._imu_ok_state_cache[i] = ok_bool
            if ok:
                if i < 2 or update_34:
                    txt = f"{labels[i]}:{imu_angles[i]:.1f}"
                    if self.lbl_imus[i].text() != txt:
                        self.lbl_imus[i].setText(txt)
            else:
                txt = f"{labels[i]}:-"
                if self.lbl_imus[i].text() != txt:
                    self.lbl_imus[i].setText(txt)

        if hasattr(self, "lbl_imu_batts"):
            for i in range(6):
                b = imu_batt_raw[i]
                valid_batt = (0 <= b <= 100)
                if valid_batt:
                    if b >= 60:
                        color = C.green
                        weight = "600"
                    elif b >= 30:
                        color = C.orange
                        weight = "600"
                    else:
                        color = C.red
                        weight = "700"
                    txt = f"{labels[i]}:{b}%"
                else:
                    color = C.text2
                    weight = "500"
                    txt = f"{labels[i]}:--"

                style_sig = (color, weight)
                if self._imu_batt_style_cache[i] != style_sig:
                    self.lbl_imu_batts[i].setStyleSheet(
                        f"color:{color}; font-size:11px; font-weight:{weight}; background:transparent;"
                    )
                    self._imu_batt_style_cache[i] = style_sig

                if self._imu_batt_cache[i] != txt:
                    self.lbl_imu_batts[i].setText(txt)
                    self._imu_batt_cache[i] = txt

        # Brand badge
        brand_names = {0: "-", 1: "SIG", 2: "TMOTOR"}
        bname = brand_names.get(brand_id, '?')
        self._current_brand = brand_id
        self._update_brand_apply_label()
        self.badge_brand.setText(f"Current:{bname}")
        if brand_id in (1, 2):
            if self._brand_pending in (1, 2) and self._brand_pending != brand_id:
                self.badge_brand.set_color(C.orange)
            else:
                self.badge_brand.set_color(C.green)
        else:
            self.badge_brand.set_color(C.fill)
        if brand_id == 2 and temp_L:
            self.lbl_temp_L.setText(f"L:{temp_L}C")
            self.lbl_temp_R.setText(f"R:{temp_R}C" if temp_R else "")
        else:
            self.lbl_temp_L.setText("")
            self.lbl_temp_R.setText("")

        #   value == 0:

        ALIVE_TIMEOUT_S = 1.5
        now_t = time.time()
        if not hasattr(self, "_motor_alive_state"):
            self._motor_alive_state = {
                "L": {"snap": None, "last_change_t": now_t},
                "R": {"snap": None, "last_change_t": now_t},
            }

        def _side_alive(side, pos, rpm, cur):

            for v in (pos, rpm, cur):
                try:
                    if not isfinite(float(v)):
                        return False
                except Exception:
                    return False

            snap = (round(float(pos), 2), round(float(rpm), 1), round(float(cur), 2))
            st = self._motor_alive_state[side]
            if snap != st["snap"]:
                st["snap"] = snap
                st["last_change_t"] = now_t
            return (now_t - st["last_change_t"]) < ALIVE_TIMEOUT_S

        alive_L = _side_alive("L", self._motor_pos_L_deg, self._motor_rpm_L, self._motor_cur_L_A)
        alive_R = _side_alive("R", self._motor_pos_R_deg, self._motor_rpm_R, self._motor_cur_R_A)

        cache = self._status_style_cache  # populated above
        def _set_status_temp(lbl_attr, label, value, brand, alive):
            lbl = getattr(self, lbl_attr, None)
            if lbl is None:
                return
            if brand == 2 and not alive:

                text = f"{label}: offline"
                key = "off"
                style = (f"font-size:13px; font-weight:600; background:transparent; "
                         f"color:{C.red};")
            elif value and value > 70:
                text = f"{label}: {value}°C"
                key = "hot"
                style = (f"font-size:13px; font-weight:700; background:transparent; "
                         f"color:{C.red};")
            elif value and value > 0:
                text = f"{label}: {value}°C"
                key = "norm"
                style = (f"font-size:13px; font-weight:400; background:transparent; "
                         f"color:{C.text2};")
            elif brand == 2:

                text = f"{label}: offline"
                key = "off"
                style = (f"font-size:13px; font-weight:600; background:transparent; "
                         f"color:{C.red};")
            else:
                text = f"{label}: --"
                key = "na"
                style = (f"font-size:13px; font-weight:400; background:transparent; "
                         f"color:{C.text2};")
            lbl.setText(text)
            ck = (lbl_attr, key)
            if cache.get(ck) != style:
                lbl.setStyleSheet(style)
                cache[ck] = style
        _set_status_temp("lbl_status_temp_L", "L", temp_L, brand_id, alive_L)
        _set_status_temp("lbl_status_temp_R", "R", temp_R, brand_id, alive_R)

        if hasattr(self, "lbl_status_batt"):
            imu_lbls = ["L", "R", "1", "2", "3", "4"]
            valid_pairs = [
                (imu_lbls[i], int(b))
                for i, b in enumerate(imu_batt_raw)
                if isinstance(b, (int, float)) and 0 <= b <= 100
            ]
            if valid_pairs:
                now_b = time.time()
                if not hasattr(self, "_status_batt_last_rot_t"):
                    self._status_batt_last_rot_t = now_b
                    self._status_batt_rot_idx = 0
                if (now_b - self._status_batt_last_rot_t) >= 2.0:
                    self._status_batt_rot_idx = (self._status_batt_rot_idx + 1) % len(valid_pairs)
                    self._status_batt_last_rot_t = now_b

                if self._status_batt_rot_idx >= len(valid_pairs):
                    self._status_batt_rot_idx = 0
                imu_label, bval = valid_pairs[self._status_batt_rot_idx]
                self.lbl_status_batt.setText(f"Batt {imu_label}: {bval}%")
                if bval >= 60:
                    bcolor, bweight = C.green, "600"
                elif bval >= 30:
                    bcolor, bweight = C.orange, "600"
                else:
                    bcolor, bweight = C.red, "700"

                style = (f"font-size:13px; font-weight:{bweight}; "
                         f"background:transparent; color:{bcolor};")
                ck = ("lbl_status_batt", bcolor + bweight)
                if cache.get(ck) != style:
                    self.lbl_status_batt.setStyleSheet(style)
                    cache[ck] = style

                tip_sig = tuple(valid_pairs)
                if cache.get(("batt_tip_sig",)) != tip_sig:
                    tip_lines = [f"{lab}: {b}%" for lab, b in valid_pairs]
                    self.lbl_status_batt.setToolTip("")
                    cache[("batt_tip_sig",)] = tip_sig
            else:
                self.lbl_status_batt.setText("Batt: --")
                self.lbl_status_batt.setStyleSheet(
                    f"font-size:13px; font-weight:400; "
                    f"background:transparent; color:{C.text2};")
                self.lbl_status_batt.setToolTip("")

        # Algorithm badge
        algo_name = self._algo_ui_name(active_algo)
        self._update_teensy_prefilter_ui_state(active_algo)
        if active_algo == self._algo_select:
            self.badge_algo.setText(algo_name)
            self.badge_algo.set_color(C.green)
        else:
            pending = self._algo_ui_name(self._algo_pending)
            self.badge_algo.setText(f"{algo_name} -> {pending}")
            self.badge_algo.set_color(C.orange)
        self._update_apply_buttons_state()

        # Status
        (L_angle_disp, R_angle_disp, L_vel_disp, R_vel_disp,
         L_cmd_disp, R_cmd_disp, L_pwr_disp, R_pwr_disp,
         signal_active, power_active) = self._resolve_live_sources(active_algo)
        self.lbl_status.setText(
            f"t={t:.2f}s  gait={gait_freq_hz:.2f}Hz(T={((1000.0 / gait_freq_hz) if gait_freq_hz > 0.01 else 0.0):.0f}ms)  algo={algo_name}"
            + (f"  tag='{tag_char}'" if tag_valid else "")
            + f"  vel={'IMU' if has_imu_vel else 'DER'}"
            + f"  src={signal_active}/{self._power_source_label(power_active)}")

        self._append_data_point(
            float(self._uplink_t_unwrapped_s),
            L_angle_disp, R_angle_disp,
            L_tau, R_tau,
            L_cmd_disp, R_cmd_disp,
            L_vel_disp, R_vel_disp,
            gait_freq_hz,
            log_csv=True,
            power_override=(L_pwr_disp, R_pwr_disp),
        )

if __name__ == "__main__":
    app = QtWidgets.QApplication(sys.argv)
    app.setStyle('Fusion')  # Cross-platform clean base

    pg.setConfigOptions(antialias=False)

    random.seed(time.time())

    def _play_boot_sound():
        try:
            if sys.platform != "darwin":
                return
            import numpy as np
            import wave
            import tempfile
            sr = 44100
            duration = 5.0
            n = int(sr * duration)
            t = np.arange(n, dtype=np.float64) / sr

            notes = [261.63, 329.63, 392.00, 493.88, 587.33, 783.99]
            mix = np.zeros(n, dtype=np.float64)
            for i, freq in enumerate(notes):
                start = int(i * 0.22 * sr)
                tail = n - start
                if tail <= 0:
                    continue
                lt = np.arange(tail, dtype=np.float64) / sr

                env = (1.0 - np.exp(-lt * 80.0)) * np.exp(-lt * 0.85)

                voice = np.sin(2 * np.pi * freq * lt)
                voice += 0.35 * np.sin(2 * np.pi * freq * 2.003 * lt)
                voice += 0.10 * np.sin(2 * np.pi * freq * 3.002 * lt)
                mix[start:start + tail] += 0.18 * voice * env

            bass = 0.10 * np.sin(2 * np.pi * 65.41 * t) * np.exp(-t * 0.45)
            mix += bass

            attack = 1 - np.exp(-t * 30.0)
            fade_out = np.clip((duration - t) / 1.0, 0.0, 1.0)
            mix *= attack * fade_out

            peak = np.abs(mix).max()
            if peak > 1e-6:
                mix = mix / peak * 0.75
            mix_i16 = (mix * 32767.0).astype(np.int16)

            stereo = np.column_stack((mix_i16, mix_i16)).tobytes()
            tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            with wave.open(tmp.name, "wb") as wf:
                wf.setnchannels(2)
                wf.setsampwidth(2)
                wf.setframerate(sr)
                wf.writeframes(stereo)
            subprocess.Popen(
                ["afplay", tmp.name],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

    splash_version = _latest_release_version_from_changelog()
    splash = CyberpunkSplash(splash_version)
    _scene_names = ("NEON RAIN", "AMBER SUNSET", "METROPOLIS",
                    "ORANGE STORM", "PIXEL ARCADE")
    print(f"[splash] SCN-{splash._variant + 1:02d} "
          f"{_scene_names[splash._variant]}", flush=True)
    splash.show()
    app.processEvents()

    w = MainWindow()

    def _show_main():
        w.show()
        try:
            splash.close()
        except Exception:
            pass

    QTimer.singleShot(CyberpunkSplash.DURATION_MS, _show_main)
    sys.exit(app.exec_())
