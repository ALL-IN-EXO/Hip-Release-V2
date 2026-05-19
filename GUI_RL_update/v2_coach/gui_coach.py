#!/usr/bin/env python3
"""Hip-Exo Coach — v2 design exploration. **Real BLE I/O.**

Apple-Fitness-style "warm" UI that talks to the same Teensy as the original
GUI.py via the shared ``_runtime`` package. Different *view*, same wire
protocol.

Run:
    cd GUI_RL_update/v2_coach
    pip install pyqt5 pyqtgraph pyserial
    python gui_coach.py
"""
from __future__ import annotations

import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from PyQt5.QtCore import Qt, QTimer, QPointF
    from PyQt5.QtGui import (QColor, QPainter, QPen, QBrush, QFont,
                             QLinearGradient, QRadialGradient)
    from PyQt5.QtWidgets import (
        QApplication, QWidget, QPushButton, QLabel, QHBoxLayout, QVBoxLayout,
        QFrame, QSizePolicy, QStackedWidget, QLineEdit, QSlider, QGridLayout,
        QButtonGroup, QComboBox,
    )
except ImportError as e:
    sys.stderr.write(f"PyQt5 required: pip install pyqt5\n{e}\n"); sys.exit(1)

try:
    import pyqtgraph as pg
    HAVE_PG = True
except ImportError:
    HAVE_PG = False

from _runtime.runtime import HipExoRuntime
from _runtime import protocol as P
from _runtime import pi_actions

class Pal:
    def __init__(self, dark=False):
        if not dark:
            self.bg="#F5F5F7"; self.bg_alt="#EBEBF0"; self.card="#FFFFFF"
            self.line="#E5E5EA"; self.text="#1D1D1F"; self.text2="#3A3A3C"
            self.text3="#8E8E93"; self.accent="#FF8E53"; self.go="#34C759"
            self.warn="#FF9500"; self.stop="#FF3B30"; self.L="#0A84FF"
            self.R="#FF375F"; self.purple="#AF52DE"
        else:
            self.bg="#0B0B0F"; self.bg_alt="#16161C"; self.card="#1C1C22"
            self.line="#2F2F38"; self.text="#F5F5F7"; self.text2="#C7C7CC"
            self.text3="#8E8E93"; self.accent="#FFA15C"; self.go="#30D158"
            self.warn="#FFD60A"; self.stop="#FF453A"; self.L="#5AC8FA"
            self.R="#FF9F0A"; self.purple="#BF5AF2"

class SoftCard(QFrame):
    def __init__(self, pal, parent=None):
        super().__init__(parent); self.pal = pal; self._apply()
    def _apply(self):
        self.setStyleSheet(f"""
            QFrame {{ background: {self.pal.card}; border: 1px solid {self.pal.line};
                       border-radius: 18px; }}
        """)

class BigNumber(QFrame):
    def __init__(self, pal, label, unit, color, ok="Looking smooth",
                  warn="Watch this", warn_threshold=999.0, parent=None):
        super().__init__(parent); self.pal = pal; self._color = color
        self.warn_threshold = warn_threshold
        self.ok_msg, self.warn_msg = ok, warn
        self._apply()
        lay = QVBoxLayout(self); lay.setContentsMargins(20, 16, 20, 16); lay.setSpacing(2)
        self.lbl_label = QLabel(label.upper())
        self.lbl_value = QLabel("—")
        self.lbl_unit = QLabel(unit)
        self.lbl_status = QLabel(ok)
        self.lbl_status.setAlignment(Qt.AlignCenter); self.lbl_status.setFixedHeight(22)
        lay.addWidget(self.lbl_label); lay.addWidget(self.lbl_value)
        lay.addWidget(self.lbl_unit); lay.addSpacing(6)
        lay.addWidget(self.lbl_status, 0, Qt.AlignLeft); lay.addStretch(1)
        self.skin(pal)

    def skin(self, pal):
        self.pal = pal
        self.setStyleSheet(f"""
            QFrame {{ background: {pal.card}; border: 1px solid {pal.line}; border-radius: 18px; }}
        """)
        self.lbl_label.setStyleSheet(
            f"color:{pal.text3}; font-size:10px; letter-spacing:1.5px; font-weight:700; background:transparent; border:0;")
        self.lbl_value.setStyleSheet(
            f"color:{self._color}; font-size:44px; font-weight:300; letter-spacing:-1px; background:transparent; border:0;")
        self.lbl_unit.setStyleSheet(f"color:{pal.text3}; font-size:12px; background:transparent; border:0;")
        self._pill(pal.go)

    def _pill(self, color):
        self.lbl_status.setStyleSheet(
            f"background: {color}; color: white; border-radius: 11px; padding: 0 10px; font-size: 11px; font-weight: 600;")

    def _apply(self):
        pass

    def set_value(self, v, fmt="{:+.1f}"):
        try: self.lbl_value.setText(fmt.format(v))
        except Exception: self.lbl_value.setText(str(v))
        if abs(v) >= self.warn_threshold:
            self.lbl_status.setText(self.warn_msg); self._pill(self.pal.warn)
        else:
            self.lbl_status.setText(self.ok_msg); self._pill(self.pal.go)

class GoButton(QPushButton):
    def __init__(self, pal, parent=None):
        super().__init__("Start session", parent)
        self.pal = pal
        self.setMinimumSize(220, 60); self.setCursor(Qt.PointingHandCursor)
        self.setFont(QFont("Helvetica Neue", 18, QFont.DemiBold))
        self._running = False; self._t = 0.0
        self._timer = QTimer(self); self._timer.timeout.connect(self._tick); self._timer.start(33)
        self.setStyleSheet("background:transparent; border:none; color:white;")

    def set_running(self, r):
        self._running = r; self.setText("End session" if r else "Start session"); self.update()
    def skin(self, pal): self.pal = pal; self.update()
    def _tick(self):
        self._t = (self._t + 0.04) % (2 * math.pi); self.update()
    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(4, 4, -4, -4)
        if not self._running:
            glow_alpha = int(35 + 15 * math.sin(self._t))
            p.setPen(QPen(QColor(255, 142, 83, glow_alpha), 4)); p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(r.adjusted(-4, -4, 4, 4), 36, 36)
        grad = QLinearGradient(0, r.top(), 0, r.bottom())
        if self._running:
            grad.setColorAt(0, QColor("#FF6961")); grad.setColorAt(1, QColor(self.pal.stop))
        else:
            grad.setColorAt(0, QColor("#FFAE7A")); grad.setColorAt(1, QColor(self.pal.accent))
        p.setBrush(QBrush(grad)); p.setPen(Qt.NoPen); p.drawRoundedRect(r, 32, 32)
        p.setPen(QPen(QColor(255, 255, 255, 40), 1)); p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(r.adjusted(1, 1, -1, -1), 31, 31)
        p.setPen(QColor("white")); p.setFont(self.font())
        p.drawText(r, Qt.AlignCenter, self.text())

class AlgoChip(QPushButton):
    def __init__(self, label, pal, parent=None):
        super().__init__(label, parent)
        self.setCheckable(True); self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(32); self.setMinimumWidth(80)
        self.setFont(QFont("Helvetica Neue", 12, QFont.DemiBold))
        self.skin(pal)
    def skin(self, pal):
        self.setStyleSheet(f"""
            QPushButton {{ background: {pal.bg_alt}; color: {pal.text2};
                           border: 1px solid {pal.line}; border-radius: 16px; padding: 0 14px; }}
            QPushButton:hover {{ color: {pal.text}; }}
            QPushButton:checked {{ background: {pal.accent}; color: white; border-color: {pal.accent}; }}
        """)

class CoachToggleBig(QPushButton):
    def __init__(self, label, pal):
        super().__init__(label); self.setCheckable(True); self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(36); self.setFont(QFont("Helvetica Neue", 12, QFont.DemiBold))
        self.skin(pal)
    def skin(self, pal):
        self.setStyleSheet(f"""
            QPushButton {{ background: {pal.bg_alt}; color: {pal.text2};
                           border: 1px solid {pal.line}; border-radius: 18px; padding: 0 14px; }}
            QPushButton:hover {{ color: {pal.text}; }}
            QPushButton:checked {{ background: {pal.go}; color: white; border-color: {pal.go}; }}
        """)

# =============================================================================
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self._dark = False
        self.pal = Pal(dark=False)
        self.setWindowTitle("Hip-Exo Coach — v2 (real I/O)")
        self.resize(1320, 820)
        self.rt = HipExoRuntime()

        self.peak_torque = 0.0; self.cycle_count = 0
        self._last_zc_sign = 0
        self.t0 = None
        self.buf_n = 600
        self.t_buf = [0.0]*self.buf_n
        self.aL_buf = [0.0]*self.buf_n; self.aR_buf = [0.0]*self.buf_n
        self._build_ui()
        self._apply_palette()
        self.rt.telemetry.connect(self._on_telem)
        self.rt.connection_changed.connect(self._on_conn)
        self.rt.log_event.connect(lambda m: None)

    def _apply_palette(self):
        self.setStyleSheet(f"QWidget {{ background: {self.pal.bg}; color: {self.pal.text}; }}")

        for c in self.findChildren(SoftCard): c.pal = self.pal; c._apply()
        for c in self.findChildren(BigNumber): c.skin(self.pal)
        for c in self.findChildren(AlgoChip): c.skin(self.pal)
        for c in self.findChildren(CoachToggleBig): c.skin(self.pal)
        if hasattr(self, 'btn_go'): self.btn_go.skin(self.pal)
        self.lbl_h1.setStyleSheet(f"font-size:34px; font-weight:700; color:{self.pal.text}; background:transparent;")
        self.lbl_h2.setStyleSheet(f"color:{self.pal.text2}; font-size:14px; background:transparent;")
        self.lbl_session_state.setStyleSheet(
            f"font-size:30px; font-weight:700; color:{self.pal.text}; background:transparent;")
        self.lbl_session_sub.setStyleSheet(f"color:{self.pal.text2}; font-size:14px; background:transparent;")
        self.lbl_session_clock.setStyleSheet(
            f"font-family:Menlo; font-size:18px; color:{self.pal.text3}; background:transparent;")
        self.lbl_plot_title.setStyleSheet(
            f"color:{self.pal.text}; font-size:15px; font-weight:600; background:transparent;")
        self.legend.setStyleSheet(
            f"color:{self.pal.text2}; font-size:12px; background:transparent;")
        self.btn_theme.setStyleSheet(f"""
            QPushButton {{ background: {self.pal.card}; color: {self.pal.text};
                           border: 1px solid {self.pal.line}; border-radius: 19px; font-size: 18px; }}
            QPushButton:hover {{ color: {self.pal.accent}; }}
        """)
        if HAVE_PG and hasattr(self, 'pw'):
            self.pw.setBackground(self.pal.card)
            self.pw.getAxis('left').setPen(self.pal.text3); self.pw.getAxis('left').setTextPen(self.pal.text3)
            self.pw.getAxis('bottom').setPen(self.pal.text3); self.pw.getAxis('bottom').setTextPen(self.pal.text3)
        for w in self.findChildren(QComboBox) + self.findChildren(QLineEdit):
            w.setStyleSheet(self._line_qss())
        # Port row buttons
        if hasattr(self, 'btn_connect'):
            for b in (self.btn_connect, self.btn_rescan, self.btn_csv_start, self.btn_csv_stop,
                       self.btn_imu_push, self.btn_logtag_send):
                b.setStyleSheet(self._btn_qss())

    def _line_qss(self):
        return f"""
        QLineEdit, QComboBox {{
            background: {self.pal.bg_alt}; color: {self.pal.text};
            border: 1px solid {self.pal.line}; border-radius: 8px;
            padding: 6px 10px; font-size: 12px;
        }}
        QLineEdit:focus, QComboBox:focus {{ border-color: {self.pal.accent}; }}
        """

    def _btn_qss(self):
        return f"""
        QPushButton {{ background: {self.pal.bg_alt}; color: {self.pal.text};
                       border: 1px solid {self.pal.line}; border-radius: 9px;
                       padding: 6px 14px; font-size: 12px; font-weight: 600; }}
        QPushButton:hover {{ color: {self.pal.accent}; border-color: {self.pal.accent}; }}
        QPushButton:disabled {{ color: {self.pal.text3}; }}
        """

    # ---- UI ---------------------------------------------------------
    def _build_ui(self):
        outer = QVBoxLayout(self); outer.setContentsMargins(28, 22, 28, 0); outer.setSpacing(16)

        # Greeting header --------------------------------------------------
        head = QHBoxLayout(); head.setSpacing(8)
        col = QVBoxLayout(); col.setSpacing(0); col.setContentsMargins(0,0,0,0)
        self.lbl_h1 = QLabel("Today")
        self.lbl_h2 = QLabel("Let's get connected, then start a session.")
        col.addWidget(self.lbl_h1); col.addWidget(self.lbl_h2)
        head.addLayout(col); head.addStretch(1)
        self.btn_theme = QPushButton("◐"); self.btn_theme.setFixedSize(38, 38); self.btn_theme.setCursor(Qt.PointingHandCursor)
        self.btn_theme.clicked.connect(self._toggle_theme); head.addWidget(self.btn_theme)
        outer.addLayout(head)

        # Hero card --------------------------------------------------------
        hero = SoftCard(self.pal); hero.setMinimumHeight(180)
        hl = QHBoxLayout(hero); hl.setContentsMargins(28, 22, 28, 22); hl.setSpacing(20)
        hero_left = QVBoxLayout(); hero_left.setSpacing(2)
        self.lbl_session_state = QLabel("Not connected")
        self.lbl_session_sub = QLabel("Pick a USB port below, or use demo mode.")
        self.lbl_session_clock = QLabel("00:00")
        hero_left.addWidget(self.lbl_session_state); hero_left.addWidget(self.lbl_session_sub)
        hero_left.addSpacing(6); hero_left.addWidget(self.lbl_session_clock)
        # connect row
        conn_row = QHBoxLayout(); conn_row.setSpacing(6); conn_row.setContentsMargins(0, 6, 0, 0)
        self.cmb_port = QComboBox(); self.cmb_port.setMinimumWidth(220)
        self._refresh_ports()
        self.btn_rescan = QPushButton("↻"); self.btn_rescan.setFixedSize(34, 30)
        self.btn_rescan.setCursor(Qt.PointingHandCursor); self.btn_rescan.clicked.connect(self._refresh_ports)
        self.btn_connect = QPushButton("Connect"); self.btn_connect.setFixedHeight(30)
        self.btn_connect.setCursor(Qt.PointingHandCursor); self.btn_connect.clicked.connect(self._on_connect)
        conn_row.addWidget(self.cmb_port); conn_row.addWidget(self.btn_rescan); conn_row.addWidget(self.btn_connect); conn_row.addStretch(1)
        hero_left.addLayout(conn_row)
        hl.addLayout(hero_left, 1)
        self.btn_go = GoButton(self.pal); self.btn_go.clicked.connect(self._toggle_run)
        hl.addWidget(self.btn_go, 0, Qt.AlignVCenter)
        outer.addWidget(hero)

        # Metric grid -----------------------------------------------------
        grid = QGridLayout(); grid.setSpacing(14)
        self.card_aL = BigNumber(self.pal, "Left hip", "degrees", self.pal.L, warn_threshold=40)
        self.card_aR = BigNumber(self.pal, "Right hip", "degrees", self.pal.R, warn_threshold=40)
        self.card_tL = BigNumber(self.pal, "Left assist", "Newton-meters", self.pal.accent,
                                  ok="Comfortable assist", warn="Assist is high", warn_threshold=12)
        self.card_tR = BigNumber(self.pal, "Right assist", "Newton-meters", self.pal.accent,
                                  ok="Comfortable assist", warn="Assist is high", warn_threshold=12)
        for i, c in enumerate((self.card_aL, self.card_aR, self.card_tL, self.card_tR)):
            grid.addWidget(c, 0, i)
        outer.addLayout(grid)

        # Plot card --------------------------------------------------------
        plot_card = SoftCard(self.pal); plot_card.setMinimumHeight(280)
        pl = QVBoxLayout(plot_card); pl.setContentsMargins(20, 14, 20, 18); pl.setSpacing(8)
        title_row = QHBoxLayout()
        self.lbl_plot_title = QLabel("Hip angle over time")
        self.legend = QLabel(
            f'<span style="color:{self.pal.L}">●</span> Left   '
            f'<span style="color:{self.pal.R}">●</span> Right')
        self.legend.setTextFormat(Qt.RichText)
        title_row.addWidget(self.lbl_plot_title); title_row.addStretch(1); title_row.addWidget(self.legend)
        pl.addLayout(title_row)
        if HAVE_PG:
            pg.setConfigOption('background', self.pal.card); pg.setConfigOption('foreground', self.pal.text3)
            self.pw = pg.PlotWidget(); self.pw.setMouseEnabled(x=False, y=False); self.pw.setMenuEnabled(False)
            self.pw.hideButtons(); self.pw.showGrid(x=False, y=True, alpha=0.18)
            self.pw.setLabel('left', 'degrees'); self.pw.setLabel('bottom', 'seconds')
            self.pw.setYRange(-50, 50); self.pw.getPlotItem().setContentsMargins(0, 4, 0, 0)
            self.cv_aL = self.pw.plot(pen=pg.mkPen(self.pal.L, width=2))
            self.cv_aR = self.pw.plot(pen=pg.mkPen(self.pal.R, width=2))
            pl.addWidget(self.pw, 1)
        else:
            warn = QLabel("Install pyqtgraph for live plots.")
            warn.setAlignment(Qt.AlignCenter); warn.setStyleSheet(f"color:{self.pal.text2}")
            pl.addWidget(warn, 1)
        outer.addWidget(plot_card, 1)

        strip = SoftCard(self.pal); strip.setMaximumHeight(110)
        sr = QHBoxLayout(strip); sr.setContentsMargins(22, 16, 22, 16); sr.setSpacing(12)
        algos_col = QVBoxLayout(); algos_col.setSpacing(4)
        lbl_algo = QLabel("ALGORITHM"); lbl_algo.setStyleSheet(
            f"color:{self.pal.text3}; font-size:10px; letter-spacing:1.5px; font-weight:700; background:transparent;")
        algos_col.addWidget(lbl_algo)
        algos_row = QHBoxLayout(); algos_row.setSpacing(6)
        self.algo_grp = QButtonGroup(self)
        for nm in ["Assist", "Basic", "Policy", "Osc", "IMU-Free", "Signal"]:
            b = AlgoChip(nm, self.pal)
            if nm == "Assist": b.setChecked(True)
            b.clicked.connect(lambda _, n=nm: self.rt.set_algorithm(n))
            self.algo_grp.addButton(b); algos_row.addWidget(b)
        algos_col.addLayout(algos_row)
        sr.addLayout(algos_col, 1)

        # vertical separator
        sep = QFrame(); sep.setFrameShape(QFrame.VLine); sep.setStyleSheet(f"color:{self.pal.line};")
        sr.addWidget(sep)

        # Max torque slider
        tau_col = QVBoxLayout(); tau_col.setSpacing(4)
        lbl_tau_t = QLabel("MAX TORQUE")
        lbl_tau_t.setStyleSheet(f"color:{self.pal.text3}; font-size:10px; letter-spacing:1.5px; font-weight:700; background:transparent;")
        tau_col.addWidget(lbl_tau_t)
        tau_row = QHBoxLayout(); tau_row.setSpacing(8)
        self.sb_tau = QSlider(Qt.Horizontal); self.sb_tau.setRange(0, 250); self.sb_tau.setValue(150)
        self.sb_tau.setStyleSheet(f"""
            QSlider::groove:horizontal {{ background: {self.pal.bg_alt}; height: 6px; border-radius: 3px; }}
            QSlider::handle:horizontal {{ background: {self.pal.accent}; width: 18px; height: 18px;
                                           border-radius: 9px; margin: -6px 0; }}
            QSlider::sub-page:horizontal {{ background: {self.pal.accent}; border-radius: 3px; }}
        """)
        self.lbl_tau = QLabel("15.0 Nm")
        self.lbl_tau.setStyleSheet(f"color:{self.pal.accent}; font-size:14px; font-weight:600; background:transparent;")
        tau_row.addWidget(self.sb_tau, 1); tau_row.addWidget(self.lbl_tau, 0)
        self.sb_tau.valueChanged.connect(self._on_tau)
        tau_col.addLayout(tau_row)
        sr.addLayout(tau_col, 1)

        outer.addWidget(strip)

        foot = QHBoxLayout(); foot.setSpacing(14); foot.setContentsMargins(0, 4, 0, 14)
        # log tag mini-card
        log_card = SoftCard(self.pal)
        log_l = QHBoxLayout(log_card); log_l.setContentsMargins(18, 10, 18, 10); log_l.setSpacing(8)
        self.le_log = QLineEdit(); self.le_log.setPlaceholderText("log tag (≤10 chars)")
        self.btn_logtag_send = QPushButton("Tag"); self.btn_logtag_send.setFixedHeight(28); self.btn_logtag_send.setCursor(Qt.PointingHandCursor)
        self.btn_logtag_send.clicked.connect(lambda: self.rt.send_logtag(self.le_log.text()))
        log_l.addWidget(self.le_log, 1); log_l.addWidget(self.btn_logtag_send)
        foot.addWidget(log_card, 1)

        # IMU-Free
        imu_card = SoftCard(self.pal)
        il = QHBoxLayout(imu_card); il.setContentsMargins(18, 10, 18, 10); il.setSpacing(8)
        self.btn_imu_master = CoachToggleBig("IMU-Free", self.pal)
        self.btn_imu_signL = QPushButton("L:+1"); self.btn_imu_signR = QPushButton("R:+1")
        for b in (self.btn_imu_signL, self.btn_imu_signR):
            b.setFixedHeight(28); b.setFixedWidth(54); b.setCursor(Qt.PointingHandCursor)
        self._sL, self._sR = 1, 1
        self.btn_imu_signL.clicked.connect(lambda: self._flip_sign('L'))
        self.btn_imu_signR.clicked.connect(lambda: self._flip_sign('R'))
        self.btn_imu_push = QPushButton("Push"); self.btn_imu_push.setFixedHeight(28); self.btn_imu_push.setCursor(Qt.PointingHandCursor)
        self.btn_imu_push.clicked.connect(self._on_imu_push)
        il.addWidget(self.btn_imu_master); il.addWidget(self.btn_imu_signL); il.addWidget(self.btn_imu_signR); il.addStretch(1); il.addWidget(self.btn_imu_push)
        foot.addWidget(imu_card, 1)

        # CSV
        csv_card = SoftCard(self.pal)
        cl = QHBoxLayout(csv_card); cl.setContentsMargins(18, 10, 18, 10); cl.setSpacing(8)
        lbl_csv = QLabel("LOCAL CSV"); lbl_csv.setStyleSheet(
            f"color:{self.pal.text3}; font-size:10px; letter-spacing:1.5px; font-weight:700; background:transparent;")
        self.btn_csv_start = QPushButton("Start"); self.btn_csv_stop = QPushButton("Stop")
        for b in (self.btn_csv_start, self.btn_csv_stop):
            b.setFixedHeight(28); b.setCursor(Qt.PointingHandCursor)
        self.btn_csv_start.clicked.connect(lambda: self.rt.start_logging(os.path.expanduser("~/hipexo_logs")))
        self.btn_csv_stop.clicked.connect(self.rt.stop_logging)
        cl.addWidget(lbl_csv); cl.addStretch(1); cl.addWidget(self.btn_csv_start); cl.addWidget(self.btn_csv_stop)
        foot.addWidget(csv_card, 0)

        outer.addLayout(foot)

        # render loop
        self._render_timer = QTimer(self); self._render_timer.timeout.connect(self._render); self._render_timer.start(50)

    # ---- behaviour --------------------------------------------------
    def _refresh_ports(self):
        self.cmb_port.clear()
        for p in self.rt.list_ports():
            self.cmb_port.addItem(f"{p['device']}  ·  {p['description']}", p['device'])
        if self.cmb_port.count() == 0:
            self.cmb_port.addItem("(no ports — use demo)", "")

    def _on_connect(self):
        if self.rt.ser:
            self.rt.disconnect_serial(); return
        if self.rt._demo_timer.isActive():
            self.rt.stop_demo(); self.btn_connect.setText("Connect"); return
        dev = self.cmb_port.currentData()
        if not dev:
            self.rt.start_demo(); self.btn_connect.setText("Stop demo"); return
        if self.rt.connect_serial(dev):
            self.btn_connect.setText("Disconnect")

    def _on_tau(self, v):
        nm = v / 10.0
        self.lbl_tau.setText(f"{nm:.1f} Nm")
        self.rt.set_max_torque(nm)

    def _on_telem(self, d):
        t = d['t_cs'] / 100.0
        self.t_buf  = self.t_buf[1:]  + [t]
        self.aL_buf = self.aL_buf[1:] + [d['angle_L_deg']]
        self.aR_buf = self.aR_buf[1:] + [d['angle_R_deg']]
        self.card_aL.set_value(d['angle_L_deg']); self.card_aR.set_value(d['angle_R_deg'])
        self.card_tL.set_value(d['tau_L_Nm']);    self.card_tR.set_value(d['tau_R_Nm'])
        cur_sign = 1 if d['angle_L_deg'] >= 0 else -1
        if self._last_zc_sign and cur_sign != self._last_zc_sign and cur_sign > 0:
            self.cycle_count += 1
        self._last_zc_sign = cur_sign
        if abs(d['tau_L_Nm']) > self.peak_torque: self.peak_torque = abs(d['tau_L_Nm'])
        if abs(d['tau_R_Nm']) > self.peak_torque: self.peak_torque = abs(d['tau_R_Nm'])

    def _render(self):
        if HAVE_PG and self.rt.is_connected():
            self.cv_aL.setData(self.t_buf, self.aL_buf)
            self.cv_aR.setData(self.t_buf, self.aR_buf)
        if self.rt.power_on and self.t0 is not None:
            elapsed = time.time() - self.t0
            self.lbl_session_clock.setText(
                f"{int(elapsed)//60:02d}:{int(elapsed)%60:02d}  ·  {self.cycle_count} cycles  ·  peak {self.peak_torque:.1f} Nm")

    def _on_conn(self, ok):
        if not ok:
            self.lbl_session_state.setText("Not connected")
            self.lbl_session_sub.setText("Pick a USB port below, or use demo mode.")
            return
        if self.rt.ser is None:
            self.lbl_session_state.setText("Demo mode")
            self.lbl_session_sub.setText("Synthetic walking. Real Teensy will replace this seamlessly.")
        else:
            self.lbl_session_state.setText("Connected")
            self.lbl_session_sub.setText("Ready when you are.")

    def _toggle_run(self):
        new = not self.rt.power_on
        self.rt.set_power(new)
        self.btn_go.set_running(new)
        if new:
            self.t0 = time.time(); self.peak_torque = 0.0; self.cycle_count = 0; self._last_zc_sign = 0
            self.lbl_session_state.setText("Recording")
            self.lbl_session_sub.setText("Have a comfortable walk. We're catching every step.")
            self.lbl_h1.setText("In session"); self.lbl_h2.setText("Take your time.")
        else:
            self.lbl_session_state.setText("Idle")
            self.lbl_session_sub.setText(f"Last: {self.cycle_count} cycles · peak {self.peak_torque:.1f} Nm")
            self.lbl_h1.setText("Today"); self.lbl_h2.setText("Tap Start for another go.")

    def _flip_sign(self, side):
        if side == 'L':
            self._sL = -self._sL
            self.btn_imu_signL.setText(f"L:{'+1' if self._sL>0 else '-1'}")
        else:
            self._sR = -self._sR
            self.btn_imu_signR.setText(f"R:{'+1' if self._sR>0 else '-1'}")

    def _on_imu_push(self):
        ok, msg = pi_actions.push_imu_free_state(
            enabled=self.btn_imu_master.isChecked(),
            sign_L=self._sL, sign_R=self._sR)
        self.btn_imu_push.setText("OK" if ok else "Err")
        QTimer.singleShot(1200, lambda: self.btn_imu_push.setText("Push"))

    def _toggle_theme(self):
        self._dark = not self._dark
        self.pal = Pal(dark=self._dark); self._apply_palette()

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Hip-Exo Coach")
    w = MainWindow(); w.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
