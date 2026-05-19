#!/usr/bin/env python3
"""Hip-Exo Studio — v3 design exploration. **Real BLE I/O.**

Logic-Pro-style dark studio UI with a command palette (⌘K). Same underlying
runtime as v1/v2; this view leans into density + power-user shortcuts.

Run:
    cd GUI_RL_update/v3_studio
    pip install pyqt5 pyqtgraph pyserial
    python gui_studio.py
"""
from __future__ import annotations

import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from PyQt5.QtCore import (
        Qt, QTimer, QStringListModel, QSortFilterProxyModel, QRegExp,
        QPointF, QPropertyAnimation, QEasingCurve, QRect,
    )
    from PyQt5.QtGui import (
        QColor, QPainter, QPen, QBrush, QFont, QLinearGradient, QKeySequence,
        QRadialGradient,
    )
    from PyQt5.QtWidgets import (
        QApplication, QWidget, QPushButton, QLabel, QHBoxLayout, QVBoxLayout,
        QFrame, QSizePolicy, QStackedWidget, QLineEdit, QSlider, QComboBox,
        QGridLayout, QButtonGroup, QShortcut, QListView, QDialog,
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

# =============================================================================
class Pal:
    bg      = "#0A0B10"
    panel   = "#13141B"
    panel_2 = "#191A22"
    line    = "#262834"
    line_2  = "#1E1F28"
    text    = "#E9EAEE"
    text2   = "#9CA0AE"
    text3   = "#5D6171"
    accent  = "#7BE3FF"   # cyan
    accent2 = "#FF3FAE"
    go      = "#54FFB0"
    warn    = "#FFD541"
    stop    = "#FF5470"
    L       = "#7BE3FF"
    R       = "#FF8FAB"
    grid    = "#22232C"

# =============================================================================
class TransportButton(QPushButton):
    """Hexagonal-feel transport key. The big one in the centre."""
    def __init__(self, glyph="▶", parent=None):
        super().__init__(glyph, parent)
        self.setMinimumSize(78, 78); self.setMaximumSize(78, 78)
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(QFont("Helvetica Neue", 28, QFont.Bold))
        self._active = False
        self.setStyleSheet("background:transparent; border:none; color:white;")
        self._t = 0.0
        self._timer = QTimer(self); self._timer.timeout.connect(self._tick); self._timer.start(33)

    def set_active(self, on):
        self._active = on
        self.setText("■" if on else "▶"); self.update()

    def _tick(self):
        self._t = (self._t + 0.04) % (2 * math.pi); self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(4, 4, -4, -4)
        # ring
        ring_alpha = int(60 + 25 * math.sin(self._t)) if not self._active else 200
        col = QColor(Pal.accent2 if self._active else Pal.accent)
        p.setPen(QPen(QColor(col.red(), col.green(), col.blue(), ring_alpha), 3))
        p.setBrush(QColor(Pal.panel_2)); p.drawEllipse(r)

        glow = QRadialGradient(r.center(), r.width() / 2)
        glow.setColorAt(0.0, QColor(col.red(), col.green(), col.blue(), 60))
        glow.setColorAt(1.0, QColor(col.red(), col.green(), col.blue(), 0))
        p.setBrush(glow); p.setPen(Qt.NoPen); p.drawEllipse(r)
        p.setPen(col); p.setFont(self.font())
        p.drawText(r, Qt.AlignCenter, self.text())

class ChannelStrip(QFrame):
    """A per-leg vertical strip showing live angle + torque, like a mixer ch."""
    def __init__(self, label, color, parent=None):
        super().__init__(parent)
        self.color = color
        self.setStyleSheet(f"""
            QFrame {{ background: {Pal.panel_2}; border: 1px solid {Pal.line};
                       border-radius: 10px; }}
        """)
        self.setFixedWidth(120)
        lay = QVBoxLayout(self); lay.setContentsMargins(10, 10, 10, 10); lay.setSpacing(4)
        lbl = QLabel(label)
        lbl.setStyleSheet(f"color:{color}; font-size:11px; letter-spacing:1.2px; font-weight:700; background:transparent;")
        lbl.setAlignment(Qt.AlignCenter); lay.addWidget(lbl)
        self.lbl_angle = QLabel("—°"); self.lbl_angle.setAlignment(Qt.AlignCenter)
        self.lbl_angle.setStyleSheet(f"color:{Pal.text}; font-size:24px; font-weight:300; background:transparent;")
        lay.addWidget(self.lbl_angle)
        small = QLabel("angle"); small.setAlignment(Qt.AlignCenter)
        small.setStyleSheet(f"color:{Pal.text3}; font-size:9px; background:transparent;")
        lay.addWidget(small)
        # vu-style torque bar
        self.bar = _TorqueBar(color, parent=self); lay.addWidget(self.bar, 1)
        self.lbl_torque = QLabel("0.0 Nm"); self.lbl_torque.setAlignment(Qt.AlignCenter)
        self.lbl_torque.setStyleSheet(f"color:{Pal.text2}; font-size:11px; background:transparent;")
        lay.addWidget(self.lbl_torque)

    def set_telem(self, angle, torque):
        self.lbl_angle.setText(f"{angle:+.1f}°")
        self.lbl_torque.setText(f"{torque:+.2f} Nm")
        self.bar.set_value(torque)

class _TorqueBar(QWidget):
    """Vertical VU meter for torque."""
    def __init__(self, color, max_val=20.0, parent=None):
        super().__init__(parent)
        self.color = color; self.max_val = max_val; self._val = 0.0
        self._peak = 0.0; self._peak_decay = 0.0
        self.setMinimumHeight(140)
        self._timer = QTimer(self); self._timer.timeout.connect(self._tick); self._timer.start(60)

    def set_value(self, v):
        self._val = max(-self.max_val, min(self.max_val, v))
        if abs(self._val) > self._peak:
            self._peak = abs(self._val); self._peak_decay = 0.0

    def _tick(self):
        self._peak_decay += 0.04
        self._peak = max(0.0, self._peak - self._peak_decay)
        self.update()

    def paintEvent(self, _):
        p = QPainter(self); p.setRenderHint(QPainter.Antialiasing)
        w = self.width(); h = self.height()
        # background trough
        p.setBrush(QColor(Pal.panel)); p.setPen(QPen(QColor(Pal.line), 1))
        p.drawRoundedRect(2, 2, w - 4, h - 4, 4, 4)

        mid_y = h // 2
        p.setPen(QPen(QColor(Pal.text3), 1)); p.drawLine(2, mid_y, w - 2, mid_y)
        # filled portion
        fill_h = abs(self._val) / self.max_val * (h / 2 - 6)
        col = QColor(self.color)
        if self._val >= 0:
            p.setBrush(col); p.setPen(Qt.NoPen)
            p.drawRoundedRect(6, int(mid_y - fill_h), w - 12, int(fill_h), 3, 3)
        else:
            p.setBrush(QColor(Pal.stop)); p.setPen(Qt.NoPen)
            p.drawRoundedRect(6, mid_y, w - 12, int(fill_h), 3, 3)
        # peak tick
        if self._peak > 0.1:
            peak_y = mid_y - (self._peak / self.max_val) * (h / 2 - 6)
            p.setPen(QPen(QColor(self.color).lighter(150), 2))
            p.drawLine(6, int(peak_y), w - 6, int(peak_y))

class AlgoChip(QPushButton):
    def __init__(self, label, parent=None):
        super().__init__(label, parent)
        self.setCheckable(True); self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(28); self.setMinimumWidth(64)
        self.setFont(QFont("Helvetica Neue", 11, QFont.DemiBold))
        self.setStyleSheet(f"""
            QPushButton {{ background: {Pal.panel}; color: {Pal.text2};
                           border: 1px solid {Pal.line}; border-radius: 14px; padding: 0 12px; }}
            QPushButton:hover {{ color: {Pal.text}; border-color: {Pal.accent}; }}
            QPushButton:checked {{ background: {Pal.accent}; color: {Pal.bg};
                                   border-color: {Pal.accent}; }}
        """)

# =============================================================================

# =============================================================================
class CommandPalette(QDialog):
    def __init__(self, commands: list[tuple[str, callable]], parent=None):
        super().__init__(parent)
        self.setWindowFlags(Qt.Popup | Qt.FramelessWindowHint)
        self.setStyleSheet(f"QDialog {{ background: {Pal.panel}; border: 1px solid {Pal.accent}; }}")
        self.commands = commands
        self.setFixedSize(560, 360)
        lay = QVBoxLayout(self); lay.setContentsMargins(0, 0, 0, 0); lay.setSpacing(0)
        self.edit = QLineEdit(); self.edit.setPlaceholderText("Type a command (Enter to execute, Esc to dismiss)")
        self.edit.setStyleSheet(f"""
            QLineEdit {{ background: {Pal.panel}; color: {Pal.text}; border: none;
                          border-bottom: 1px solid {Pal.line}; padding: 14px 16px; font-size: 14px; }}
        """)
        lay.addWidget(self.edit)
        self.list = QListView(); self.list.setStyleSheet(f"""
            QListView {{ background: {Pal.panel}; color: {Pal.text}; border: none;
                          padding: 6px 0; }}
            QListView::item {{ padding: 8px 16px; }}
            QListView::item:selected {{ background: {Pal.accent}; color: {Pal.bg}; }}
        """)
        self.list.setEditTriggers(QListView.NoEditTriggers); self.list.setFocusPolicy(Qt.NoFocus)
        self.model = QStringListModel([c[0] for c in commands])
        self.proxy = QSortFilterProxyModel(self); self.proxy.setSourceModel(self.model)
        self.proxy.setFilterCaseSensitivity(Qt.CaseInsensitive)
        self.list.setModel(self.proxy)
        if self.proxy.rowCount() > 0:
            self.list.setCurrentIndex(self.proxy.index(0, 0))
        lay.addWidget(self.list, 1)
        self.edit.textChanged.connect(self._filter)
        self.edit.returnPressed.connect(self._run)
        QShortcut(QKeySequence("Down"), self, activated=self._down)
        QShortcut(QKeySequence("Up"),   self, activated=self._up)
        QShortcut(QKeySequence("Escape"), self, activated=self.close)

    def _filter(self, txt):
        self.proxy.setFilterRegExp(QRegExp(txt, Qt.CaseInsensitive, QRegExp.FixedString))
        if self.proxy.rowCount() > 0:
            self.list.setCurrentIndex(self.proxy.index(0, 0))

    def _down(self):
        cur = self.list.currentIndex()
        nxt = self.proxy.index(min(cur.row() + 1, self.proxy.rowCount() - 1), 0)
        self.list.setCurrentIndex(nxt)

    def _up(self):
        cur = self.list.currentIndex()
        nxt = self.proxy.index(max(cur.row() - 1, 0), 0)
        self.list.setCurrentIndex(nxt)

    def _run(self):
        cur = self.list.currentIndex()
        if not cur.isValid():
            return
        label = self.proxy.data(cur, Qt.DisplayRole)
        for name, fn in self.commands:
            if name == label:
                fn(); break
        self.close()

# =============================================================================
class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Hip-Exo Studio — v3 (real I/O)")
        self.resize(1340, 800)
        self.setStyleSheet(f"QWidget {{ background: {Pal.bg}; color: {Pal.text}; }}")
        self.rt = HipExoRuntime()
        self.t0 = None; self.cycle_count = 0; self._last_zc_sign = 0; self.peak_torque = 0.0
        self.buf_n = 800
        self.t_buf = [0.0] * self.buf_n
        self.aL_buf = [0.0] * self.buf_n; self.aR_buf = [0.0] * self.buf_n
        self.tL_buf = [0.0] * self.buf_n; self.tR_buf = [0.0] * self.buf_n
        self._build_ui()
        self.rt.telemetry.connect(self._on_telem)
        self.rt.connection_changed.connect(self._on_conn)
        self.rt.log_event.connect(self._on_log_event)
        self.rt.error.connect(lambda m: self._set_status(f"err: {m}", True))
        QShortcut(QKeySequence("Ctrl+K"), self, activated=self._open_palette)
        QShortcut(QKeySequence("Meta+K"), self, activated=self._open_palette)
        QShortcut(QKeySequence(Qt.Key_Space), self, activated=self._toggle_run)
        QShortcut(QKeySequence("Ctrl+C"), self, activated=self._cycle_conn)

    # ---- UI ---------------------------------------------------------
    def _build_ui(self):
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0); outer.setSpacing(0)

        topbar = QFrame(); topbar.setFixedHeight(78)
        topbar.setStyleSheet(f"background: {Pal.panel}; border-bottom: 1px solid {Pal.line};")
        tb = QHBoxLayout(topbar); tb.setContentsMargins(18, 0, 18, 0); tb.setSpacing(12)

        title_col = QVBoxLayout(); title_col.setSpacing(0)
        title = QLabel("STUDIO"); title.setStyleSheet(
            f"color:{Pal.text}; font-size:16px; font-weight:800; letter-spacing:2px; background:transparent;")
        sub = QLabel("⌘K commands · Space run · ⌃C connect")
        sub.setStyleSheet(f"color:{Pal.text3}; font-size:10px; background:transparent;")
        title_col.addWidget(title); title_col.addWidget(sub)
        tb.addLayout(title_col, 0)
        tb.addSpacing(20)

        self.btn_xport = TransportButton()
        self.btn_xport.clicked.connect(self._toggle_run)
        tb.addWidget(self.btn_xport, 0, Qt.AlignVCenter)
        tb.addSpacing(16)

        # algorithm chips row
        algos = QHBoxLayout(); algos.setSpacing(6)
        self.algo_grp = QButtonGroup(self)
        for nm in ["Assist", "Basic", "Policy", "Osc", "IMU-Free", "Signal"]:
            b = AlgoChip(nm)
            if nm == "Assist": b.setChecked(True)
            b.clicked.connect(lambda _, n=nm: self.rt.set_algorithm(n))
            self.algo_grp.addButton(b); algos.addWidget(b)
        tb.addLayout(algos, 0)
        tb.addStretch(1)

        right_col = QVBoxLayout(); right_col.setSpacing(2); right_col.setAlignment(Qt.AlignVCenter)
        self.lbl_clock = QLabel("00:00.0")
        self.lbl_clock.setStyleSheet(
            f"color:{Pal.text}; font-family:Menlo; font-size:24px; font-weight:600; background:transparent;")
        self.lbl_status = QLabel("disconnected · pick a port (⌘K)")
        self.lbl_status.setStyleSheet(f"color:{Pal.text3}; font-size:10px; background:transparent;")
        right_col.addWidget(self.lbl_clock, 0, Qt.AlignRight); right_col.addWidget(self.lbl_status, 0, Qt.AlignRight)
        tb.addLayout(right_col, 0)
        outer.addWidget(topbar)

        # Body --------------------------------------------------------
        body = QHBoxLayout(); body.setContentsMargins(18, 14, 18, 14); body.setSpacing(14)
        outer.addLayout(body, 1)

        # left channel strips
        strips_col = QVBoxLayout(); strips_col.setSpacing(10)
        self.ch_L = ChannelStrip("LEFT  L", Pal.L)
        self.ch_R = ChannelStrip("RIGHT R", Pal.R)
        strips_col.addWidget(self.ch_L); strips_col.addWidget(self.ch_R); strips_col.addStretch(1)
        body.addLayout(strips_col, 0)

        # plot panel
        plot_panel = QFrame(); plot_panel.setStyleSheet(
            f"QFrame {{ background: {Pal.panel}; border-radius: 12px; border: 1px solid {Pal.line}; }}")
        pp = QVBoxLayout(plot_panel); pp.setContentsMargins(14, 12, 14, 14); pp.setSpacing(10)
        if HAVE_PG:
            pg.setConfigOption('background', Pal.panel); pg.setConfigOption('foreground', Pal.text2)
            self.pw_a = pg.PlotWidget(); self._cfg_pw(self.pw_a, "HIP ANGLE  deg", (-50, 50))
            self.cv_aL = self.pw_a.plot(pen=pg.mkPen(Pal.L, width=2))
            self.cv_aR = self.pw_a.plot(pen=pg.mkPen(Pal.R, width=2))
            self.pw_t = pg.PlotWidget(); self._cfg_pw(self.pw_t, "TORQUE  Nm", (-20, 20))
            self.pw_t.setLabel('bottom', "time  s")
            self.cv_tL = self.pw_t.plot(pen=pg.mkPen(Pal.L, width=2))
            self.cv_tR = self.pw_t.plot(pen=pg.mkPen(Pal.R, width=2))
            pp.addWidget(self.pw_a, 1); pp.addWidget(self.pw_t, 1)
        else:
            warn = QLabel("install pyqtgraph"); warn.setAlignment(Qt.AlignCenter)
            warn.setStyleSheet(f"color:{Pal.text2}"); pp.addWidget(warn, 1)
        body.addWidget(plot_panel, 1)

        # right inspector --------------------------------------------------
        insp = QFrame(); insp.setStyleSheet(
            f"QFrame {{ background: {Pal.panel}; border-radius: 12px; border: 1px solid {Pal.line}; }}")
        insp.setMinimumWidth(280); insp.setMaximumWidth(320)
        il = QVBoxLayout(insp); il.setContentsMargins(16, 16, 16, 16); il.setSpacing(14)
        il.addWidget(self._h("CONNECTION"))
        conn_row = QHBoxLayout(); conn_row.setSpacing(6)
        self.cmb_port = QComboBox()
        self.cmb_port.setStyleSheet(self._line_qss()); self._refresh_ports()
        self.btn_rescan = QPushButton("↻"); self.btn_rescan.setFixedSize(28, 28); self.btn_rescan.setCursor(Qt.PointingHandCursor)
        self.btn_rescan.setStyleSheet(self._bn_qss()); self.btn_rescan.clicked.connect(self._refresh_ports)
        conn_row.addWidget(self.cmb_port, 1); conn_row.addWidget(self.btn_rescan)
        il.addLayout(conn_row)
        self.btn_connect = QPushButton("Connect"); self.btn_connect.setFixedHeight(30); self.btn_connect.setCursor(Qt.PointingHandCursor)
        self.btn_connect.setStyleSheet(self._bn_qss(accent=True))
        self.btn_connect.clicked.connect(self._cycle_conn); il.addWidget(self.btn_connect)

        il.addWidget(self._h("MAX TORQUE"))
        tau_row = QHBoxLayout(); tau_row.setSpacing(6)
        self.sb_tau = QSlider(Qt.Horizontal); self.sb_tau.setRange(0, 250); self.sb_tau.setValue(150)
        self.sb_tau.setStyleSheet(self._sld_qss()); self.sb_tau.valueChanged.connect(self._on_tau)
        self.lbl_tau = QLabel("15.0 Nm")
        self.lbl_tau.setStyleSheet(f"color:{Pal.accent}; font-size:12px; font-weight:700; background:transparent;")
        tau_row.addWidget(self.sb_tau, 1); tau_row.addWidget(self.lbl_tau)
        il.addLayout(tau_row)

        il.addWidget(self._h("LOG TAG"))
        log_row = QHBoxLayout(); log_row.setSpacing(6)
        self.le_log = QLineEdit(); self.le_log.setStyleSheet(self._line_qss()); self.le_log.setPlaceholderText("≤10 chars")
        self.btn_log = QPushButton("Tag"); self.btn_log.setFixedSize(56, 28); self.btn_log.setCursor(Qt.PointingHandCursor)
        self.btn_log.setStyleSheet(self._bn_qss()); self.btn_log.clicked.connect(lambda: self.rt.send_logtag(self.le_log.text()))
        log_row.addWidget(self.le_log, 1); log_row.addWidget(self.btn_log)
        il.addLayout(log_row)

        il.addWidget(self._h("IMU-FREE (PI)"))
        imu_row = QHBoxLayout(); imu_row.setSpacing(6)
        self.btn_imu_master = QPushButton("Off"); self.btn_imu_master.setCheckable(True)
        self.btn_imu_master.setStyleSheet(self._toggle_qss()); self.btn_imu_master.setFixedHeight(28); self.btn_imu_master.setCursor(Qt.PointingHandCursor)
        self.btn_imu_master.clicked.connect(lambda: self.btn_imu_master.setText("On" if self.btn_imu_master.isChecked() else "Off"))
        self.btn_signL = QPushButton("L:+1"); self.btn_signR = QPushButton("R:+1")
        for b in (self.btn_signL, self.btn_signR):
            b.setFixedSize(48, 28); b.setStyleSheet(self._toggle_qss()); b.setCursor(Qt.PointingHandCursor)
        self._sL, self._sR = 1, 1
        self.btn_signL.clicked.connect(lambda: self._flip('L')); self.btn_signR.clicked.connect(lambda: self._flip('R'))
        self.btn_imu_push = QPushButton("Push"); self.btn_imu_push.setFixedHeight(28); self.btn_imu_push.setCursor(Qt.PointingHandCursor)
        self.btn_imu_push.setStyleSheet(self._bn_qss())
        self.btn_imu_push.clicked.connect(self._on_imu_push)
        imu_row.addWidget(self.btn_imu_master, 1); imu_row.addWidget(self.btn_signL); imu_row.addWidget(self.btn_signR); imu_row.addWidget(self.btn_imu_push)
        il.addLayout(imu_row)

        il.addWidget(self._h("LOCAL CSV"))
        csv_row = QHBoxLayout(); csv_row.setSpacing(6)
        self.btn_csv_start = QPushButton("Start"); self.btn_csv_stop = QPushButton("Stop")
        for b in (self.btn_csv_start, self.btn_csv_stop):
            b.setFixedHeight(28); b.setStyleSheet(self._bn_qss()); b.setCursor(Qt.PointingHandCursor)
        self.btn_csv_start.clicked.connect(lambda: self.rt.start_logging(os.path.expanduser("~/hipexo_logs")))
        self.btn_csv_stop.clicked.connect(self.rt.stop_logging)
        csv_row.addWidget(self.btn_csv_start, 1); csv_row.addWidget(self.btn_csv_stop, 1)
        il.addLayout(csv_row)

        il.addStretch(1)
        foot = QLabel('Pro features →<br><span style="color:#7BE3FF; font-family:Menlo;">python ../GUI.py</span>')
        foot.setTextFormat(Qt.RichText); foot.setWordWrap(True)
        foot.setStyleSheet(f"color:{Pal.text3}; font-size:10px; background:transparent;")
        il.addWidget(foot)

        body.addWidget(insp, 0)

        # render loop
        self._render_timer = QTimer(self); self._render_timer.timeout.connect(self._render); self._render_timer.start(50)

    def _cfg_pw(self, pw, label, yrange):
        pw.setMouseEnabled(x=False, y=False); pw.setMenuEnabled(False)
        pw.hideButtons(); pw.showGrid(x=False, y=True, alpha=0.16)
        pw.setLabel('left', label); pw.setYRange(*yrange)
        pw.getPlotItem().setContentsMargins(0, 4, 0, 0)

    def _h(self, text):
        lbl = QLabel(text); lbl.setStyleSheet(
            f"color:{Pal.text3}; font-size:9px; letter-spacing:2px; font-weight:700; background:transparent;")
        return lbl

    def _line_qss(self):
        return f"""
        QLineEdit, QComboBox {{ background: {Pal.panel_2}; color: {Pal.text};
                                 border: 1px solid {Pal.line}; border-radius: 6px;
                                 padding: 4px 8px; font-size: 12px; }}
        QLineEdit:focus, QComboBox:focus {{ border-color: {Pal.accent}; }}
        """

    def _bn_qss(self, accent=False):
        bg = Pal.accent if accent else Pal.panel_2
        fg = Pal.bg if accent else Pal.text
        return f"""
        QPushButton {{ background: {bg}; color: {fg}; border: 1px solid {Pal.line};
                       border-radius: 6px; padding: 4px 10px; font-size: 11px; font-weight: 600; }}
        QPushButton:hover {{ border-color: {Pal.accent}; }}
        QPushButton:disabled {{ color: {Pal.text3}; }}
        """

    def _sld_qss(self):
        return f"""
        QSlider::groove:horizontal {{ background: {Pal.panel_2}; height: 5px; border-radius: 2px; }}
        QSlider::handle:horizontal {{ background: {Pal.accent}; width: 14px; height: 14px;
                                       border-radius: 7px; margin: -5px 0; }}
        QSlider::sub-page:horizontal {{ background: {Pal.accent}; border-radius: 2px; }}
        """

    def _toggle_qss(self):
        return f"""
        QPushButton {{ background: {Pal.panel_2}; color: {Pal.text2};
                       border: 1px solid {Pal.line}; border-radius: 6px; padding: 0 8px;
                       font-size: 11px; font-weight: 600; }}
        QPushButton:checked {{ background: {Pal.accent2}; color: {Pal.bg}; border-color: {Pal.accent2}; }}
        """

    # ---- behaviour ------------------------------------------------------
    def _refresh_ports(self):
        self.cmb_port.clear()
        for p in self.rt.list_ports():
            self.cmb_port.addItem(f"{p['device']}", p['device'])
        if self.cmb_port.count() == 0:
            self.cmb_port.addItem("(no ports — demo)", "")

    def _cycle_conn(self):
        if self.rt.ser:
            self.rt.disconnect_serial(); self.btn_connect.setText("Connect"); return
        if self.rt._demo_timer.isActive():
            self.rt.stop_demo(); self.btn_connect.setText("Connect"); return
        dev = self.cmb_port.currentData()
        if not dev:
            self.rt.start_demo(); self.btn_connect.setText("Demo · stop"); return
        if self.rt.connect_serial(dev):
            self.btn_connect.setText("Disconnect")

    def _on_tau(self, v):
        nm = v / 10.0; self.lbl_tau.setText(f"{nm:.1f} Nm"); self.rt.set_max_torque(nm)

    def _flip(self, side):
        if side == 'L':
            self._sL = -self._sL; self.btn_signL.setText(f"L:{'+1' if self._sL>0 else '-1'}")
            self.btn_signL.setChecked(self._sL < 0)
        else:
            self._sR = -self._sR; self.btn_signR.setText(f"R:{'+1' if self._sR>0 else '-1'}")
            self.btn_signR.setChecked(self._sR < 0)

    def _on_imu_push(self):
        ok, msg = pi_actions.push_imu_free_state(
            enabled=self.btn_imu_master.isChecked(),
            sign_L=self._sL, sign_R=self._sR)
        self.btn_imu_push.setText("OK" if ok else "Err")
        QTimer.singleShot(1200, lambda: self.btn_imu_push.setText("Push"))

    def _on_telem(self, d):
        t = d['t_cs'] / 100.0
        self.t_buf  = self.t_buf[1:]  + [t]
        self.aL_buf = self.aL_buf[1:] + [d['angle_L_deg']]
        self.aR_buf = self.aR_buf[1:] + [d['angle_R_deg']]
        self.tL_buf = self.tL_buf[1:] + [d['tau_L_Nm']]
        self.tR_buf = self.tR_buf[1:] + [d['tau_R_Nm']]
        self.ch_L.set_telem(d['angle_L_deg'], d['tau_L_Nm'])
        self.ch_R.set_telem(d['angle_R_deg'], d['tau_R_Nm'])
        cur_sign = 1 if d['angle_L_deg'] >= 0 else -1
        if self._last_zc_sign and cur_sign != self._last_zc_sign and cur_sign > 0:
            self.cycle_count += 1
        self._last_zc_sign = cur_sign
        if abs(d['tau_L_Nm']) > self.peak_torque: self.peak_torque = abs(d['tau_L_Nm'])
        if abs(d['tau_R_Nm']) > self.peak_torque: self.peak_torque = abs(d['tau_R_Nm'])

    def _render(self):
        if HAVE_PG and self.rt.is_connected():
            self.cv_aL.setData(self.t_buf, self.aL_buf); self.cv_aR.setData(self.t_buf, self.aR_buf)
            self.cv_tL.setData(self.t_buf, self.tL_buf); self.cv_tR.setData(self.t_buf, self.tR_buf)
        if self.t0 is not None and self.rt.power_on:
            elapsed = time.time() - self.t0
            self.lbl_clock.setText(f"{int(elapsed)//60:02d}:{int(elapsed)%60:02d}.{int((elapsed*10)%10)}")

    def _on_conn(self, ok):
        mode = "demo" if (self.rt._demo_timer.isActive() and not self.rt.ser) else "live"
        if ok:
            self.lbl_status.setText(f"{mode} · algo: {P.ALGO_NAMES[self.rt.algo_id]} · {self.cycle_count} cycles · peak {self.peak_torque:.1f} Nm")
            self.lbl_status.setStyleSheet(f"color:{Pal.go}; font-size:10px; background:transparent;")
        else:
            self.lbl_status.setText("disconnected · pick a port (⌘K)")
            self.lbl_status.setStyleSheet(f"color:{Pal.text3}; font-size:10px; background:transparent;")

    def _on_log_event(self, msg):
        self._set_status(msg, err=False)

    def _set_status(self, msg, err=False):
        self.lbl_status.setText(msg)
        col = Pal.stop if err else Pal.text2
        self.lbl_status.setStyleSheet(f"color:{col}; font-size:10px; background:transparent;")

    def _toggle_run(self):
        new = not self.rt.power_on
        self.rt.set_power(new); self.btn_xport.set_active(new)
        if new:
            self.t0 = time.time(); self.cycle_count = 0; self.peak_torque = 0.0; self._last_zc_sign = 0
        else:
            self.t0 = None; self.lbl_clock.setText("00:00.0")

    def _open_palette(self):
        commands = [
            ("Connect / disconnect serial", self._cycle_conn),
            ("Start demo", lambda: self.rt.start_demo()),
            ("Stop demo", lambda: self.rt.stop_demo()),
            ("Power ON",  lambda: self._set_power(True)),
            ("Power OFF", lambda: self._set_power(False)),
            *[(f"Algorithm · {n}", lambda nn=n: self._set_algo(nn))
              for n in ("Assist", "Basic", "Policy", "Osc", "IMU-Free", "Signal")],
            ("Tag log · 'start'",   lambda: self.rt.send_logtag("start")),
            ("Tag log · 'walk'",    lambda: self.rt.send_logtag("walk")),
            ("Tag log · 'stop'",    lambda: self.rt.send_logtag("stop")),
            ("Local CSV · start",   lambda: self.rt.start_logging(os.path.expanduser("~/hipexo_logs"))),
            ("Local CSV · stop",    lambda: self.rt.stop_logging()),
            ("IMU-Free · push to Pi", self._on_imu_push),
            ("Pi RL · start dnn", lambda: self._pi_rl("dnn")),
            ("Pi RL · stop",      self._pi_rl_stop),
        ]
        dlg = CommandPalette(commands, parent=self)

        g = self.geometry()
        dlg.move(g.x() + (g.width() - dlg.width()) // 2, g.y() + 120)
        dlg.show(); dlg.edit.setFocus()

    def _set_power(self, on):
        if self.rt.power_on != on:
            self._toggle_run()

    def _set_algo(self, name):
        self.rt.set_algorithm(name)
        for b in self.algo_grp.buttons():
            b.setChecked(b.text() == name)

    def _pi_rl(self, nn):
        ok, msg = pi_actions.start_pi_rl(nn)
        self._set_status(msg, err=not ok)

    def _pi_rl_stop(self):
        ok, msg = pi_actions.stop_pi_rl()
        self._set_status(msg, err=not ok)

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Hip-Exo Studio")
    w = MainWindow(); w.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
