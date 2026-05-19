"""
Gait Analyzer page for the Hip Exo GUI.

Maintains a ~60s ring buffer fed by GUI._update_plots, segments it into gait
cycles via angle/torque peak detection, normalizes each cycle to 100 points,
and renders mean ± std (with thin gray per-cycle traces) for angle, velocity,
torque, power.

Two display modes:
  Mode 1: 1x4 horizontal subplots (Angle / Vel / Torque / Power), each with
          mean line + std fill + per-cycle gray traces.
  Mode 2: 2 stacked subplots — top overlays angle+vel+torque on shared x with
          three y-axes (matching the live "Right Leg" style); bottom is power.

Refresh: 1 Hz QTimer, gated by set_active(True/False) so it only computes when
the page is visible. Computation is numpy/scipy and takes a few ms for 30
cycles x 100 points; no QThread needed.
"""

import numpy as np
from PyQt5 import QtCore
from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QComboBox,
    QSpinBox, QRadioButton, QButtonGroup, QStackedWidget, QFrame,
)
from PyQt5.QtCore import Qt
import pyqtgraph as pg
from scipy.signal import find_peaks

RING_LEN = 3000

CYCLE_NPTS = 100

CYCLE_DURATION_TOL = 0.5

COLOR_ANGLE = '#34c759'  # green
COLOR_VEL   = '#5ac8fa'  # light blue
COLOR_TAU   = '#007aff'  # blue (Cmd)
COLOR_PWR   = '#af52de'  # purple
COLOR_GRID  = (255, 255, 255, 30)
COLOR_CYCLE = (180, 180, 180, 80)  # thin gray per-cycle
COLOR_BG    = '#1c1c1e'
COLOR_FG    = '#f2f2f7'

def _ring_to_linear(arr, idx, count):
    """Return the chronological view of a ring buffer (oldest-first)."""
    if count < RING_LEN:
        return arr[:count].copy()

    return np.concatenate([arr[idx:], arr[:idx]])

def _resample_to_npts(seg, npts=CYCLE_NPTS):
    """Linear-resample 1D segment to npts samples, evenly across [0,1]."""
    n = len(seg)
    if n < 2:
        return None
    src_x = np.linspace(0.0, 1.0, n)
    dst_x = np.linspace(0.0, 1.0, npts)
    return np.interp(dst_x, src_x, seg)

class GaitAnalyzerPage(QWidget):
    """A page widget showing per-leg gait-cycle averages."""

    def __init__(self, host_gui, parent=None):
        super().__init__(parent)
        self._host = host_gui

        self._idx = 0
        self._count = 0
        z = lambda: np.zeros(RING_LEN, dtype=np.float32)
        self._buf = {
            't':       z(),
            'L_angle': z(), 'R_angle': z(),
            'L_vel':   z(), 'R_vel':   z(),
            'L_tau':   z(), 'R_tau':   z(),
            'L_pwr':   z(), 'R_pwr':   z(),
        }

        # UI state
        self._leg = 'L'
        self._n_cycles = 20
        self._segment_method = 'angle'  # 'angle' or 'torque'
        self._mode = 1                   # 1 or 2
        self._phase_offset_pct = 0
        self._span_cycles = 1

        self._active = False

        self._build_ui()

        self._timer = QtCore.QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._recompute_and_draw)

    # =====================================================================

    # =====================================================================

    def feed_sample(self, t, L_ang, R_ang, L_tau, R_tau, L_vel, R_vel,
                    L_pwr, R_pwr):
        """Append one sample to the ring buffers. Cheap; safe to call at 50 Hz."""
        i = self._idx
        b = self._buf
        b['t'][i]       = t
        b['L_angle'][i] = L_ang
        b['R_angle'][i] = R_ang
        b['L_vel'][i]   = L_vel
        b['R_vel'][i]   = R_vel
        b['L_tau'][i]   = L_tau
        b['R_tau'][i]   = R_tau
        b['L_pwr'][i]   = L_pwr
        b['R_pwr'][i]   = R_pwr
        self._idx = (i + 1) % RING_LEN
        if self._count < RING_LEN:
            self._count += 1

    def set_active(self, active):
        """Start/stop the recompute timer. Call when the page is shown/hidden."""
        self._active = bool(active)
        if self._active:
            self._timer.start()

            self._recompute_and_draw()
        else:
            self._timer.stop()

    # =====================================================================
    # UI construction
    # =====================================================================

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        # --- Toolbar -----------------------------------------------------
        bar = QHBoxLayout()
        bar.setSpacing(10)

        self.btn_leg = QPushButton("Leg: L")
        self.btn_leg.setCheckable(True)
        self.btn_leg.setCursor(Qt.PointingHandCursor)
        self.btn_leg.setFixedHeight(24)
        self.btn_leg.setToolTip("")
        self.btn_leg.toggled.connect(self._on_leg_toggle)
        bar.addWidget(self.btn_leg)

        bar.addWidget(QLabel("Cycles:"))
        self.cmb_cycles = QComboBox()
        self.cmb_cycles.addItems(["10", "20", "30"])
        self.cmb_cycles.setCurrentText("20")
        self.cmb_cycles.setToolTip("")
        self.cmb_cycles.currentTextChanged.connect(self._on_cycles_changed)
        bar.addWidget(self.cmb_cycles)

        bar.addWidget(QLabel("Segment:"))
        self.cmb_segment = QComboBox()
        self.cmb_segment.addItems(["Angle peak", "Torque peak"])
        self.cmb_segment.setToolTip("")
        self.cmb_segment.currentTextChanged.connect(self._on_segment_changed)
        bar.addWidget(self.cmb_segment)

        bar.addWidget(QLabel("Mode:"))
        self.rb_mode1 = QRadioButton("1")
        self.rb_mode1.setToolTip("")
        self.rb_mode2 = QRadioButton("2")
        self.rb_mode2.setToolTip("")
        self.rb_mode1.setChecked(True)
        self._mode_grp = QButtonGroup(self)
        self._mode_grp.addButton(self.rb_mode1, 1)
        self._mode_grp.addButton(self.rb_mode2, 2)
        self._mode_grp.buttonClicked.connect(self._on_mode_changed)
        bar.addWidget(self.rb_mode1)
        bar.addWidget(self.rb_mode2)

        bar.addWidget(QLabel("Span:"))
        self.cmb_span = QComboBox()
        self.cmb_span.addItems(["100%", "200%"])
        self.cmb_span.setToolTip("")
        self.cmb_span.currentTextChanged.connect(self._on_span_changed)
        bar.addWidget(self.cmb_span)

        bar.addWidget(QLabel("Phase shift %:"))
        self.sb_phase = QSpinBox()
        self.sb_phase.setRange(-50, 50)
        self.sb_phase.setSingleStep(1)
        self.sb_phase.setValue(0)
        self.sb_phase.setToolTip("")
        self.sb_phase.valueChanged.connect(self._on_phase_changed)
        bar.addWidget(self.sb_phase)

        self.lbl_status = QLabel("waiting for data…")
        self.lbl_status.setStyleSheet(f"color:{COLOR_FG}; padding-left:12px;")
        bar.addWidget(self.lbl_status, 1)

        root.addLayout(bar)

        self.plot_stack = QStackedWidget()
        self.plot_stack.addWidget(self._build_mode1_page())  # idx 0
        self.plot_stack.addWidget(self._build_mode2_page())  # idx 1
        root.addWidget(self.plot_stack, 1)

        self.lbl_stats = QLabel("")
        self.lbl_stats.setTextFormat(Qt.RichText)
        self.lbl_stats.setWordWrap(True)
        self.lbl_stats.setStyleSheet(
            "padding:6px 10px; background:#1a1a1c; "
            "border-top:1px solid #3a3a3c; font-size:11px;")
        self.lbl_stats.setToolTip("")
        root.addWidget(self.lbl_stats, 0)

    def _new_plot(self, ylabel, ycolor):
        pw = pg.PlotWidget(background=COLOR_BG)
        pw.showGrid(x=True, y=True, alpha=0.15)
        pw.getAxis('left').setLabel(ylabel, color=ycolor)
        pw.getAxis('left').setPen(ycolor)
        pw.getAxis('left').setTextPen(ycolor)
        pw.getAxis('bottom').setLabel("Gait cycle (%)", color=COLOR_FG)
        pw.getAxis('bottom').setPen(COLOR_FG)
        pw.getAxis('bottom').setTextPen(COLOR_FG)
        pw.setXRange(0, 100, padding=0)
        return pw

    def _build_mode1_page(self):

        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)
        self.m1_plot_angle = self._new_plot("Angle (deg)", COLOR_ANGLE)
        self.m1_plot_vel   = self._new_plot("Vel (deg/s)",  COLOR_VEL)
        self.m1_plot_tau   = self._new_plot("Torque (Nm)",  COLOR_TAU)
        self.m1_plot_pwr   = self._new_plot("Power (W)",    COLOR_PWR)
        plots = (self.m1_plot_angle, self.m1_plot_vel,
                 self.m1_plot_tau, self.m1_plot_pwr)

        for pw in plots[:-1]:
            pw.getAxis('bottom').setLabel("")
            pw.getAxis('bottom').setStyle(showValues=False)
        for pw in plots:
            lay.addWidget(pw, 1)

        self.m1_items = {
            'angle': self._make_plot_items(self.m1_plot_angle, COLOR_ANGLE),
            'vel':   self._make_plot_items(self.m1_plot_vel,   COLOR_VEL),
            'tau':   self._make_plot_items(self.m1_plot_tau,   COLOR_TAU),
            'pwr':   self._make_plot_items(self.m1_plot_pwr,   COLOR_PWR),
        }
        return page

    def _make_plot_items(self, pw, color):
        """Return a dict with the persistent items: cycle traces + mean + std band."""

        cycle_lines = []
        for _ in range(30):
            ln = pg.PlotDataItem(pen=pg.mkPen(COLOR_CYCLE, width=1))
            pw.addItem(ln)
            cycle_lines.append(ln)
        mean_curve = pg.PlotDataItem(pen=pg.mkPen(color, width=3))
        upper      = pg.PlotDataItem()
        lower      = pg.PlotDataItem()
        band = pg.FillBetweenItem(upper, lower, brush=pg.mkBrush(
            self._rgba(color, 60)))
        pw.addItem(band)
        pw.addItem(upper)
        pw.addItem(lower)
        pw.addItem(mean_curve)
        return {'cycles': cycle_lines, 'mean': mean_curve,
                'upper': upper, 'lower': lower, 'band': band}

    @staticmethod
    def _rgba(hex_color, alpha):
        h = hex_color.lstrip('#')
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        return (r, g, b, alpha)

    def _build_mode2_page(self):
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        top = pg.PlotWidget(background=COLOR_BG)
        top.showGrid(x=True, y=True, alpha=0.15)
        top.getAxis('left').setLabel('Angle (deg)', color=COLOR_ANGLE)
        top.getAxis('left').setPen(COLOR_ANGLE)
        top.getAxis('left').setTextPen(COLOR_ANGLE)
        top.getAxis('bottom').setLabel('Gait cycle (%)', color=COLOR_FG)
        top.getAxis('bottom').setPen(COLOR_FG)
        top.getAxis('bottom').setTextPen(COLOR_FG)
        top.setXRange(0, 100, padding=0)
        self.m2_top = top
        self.m2_top_angle = pg.PlotDataItem(pen=pg.mkPen(COLOR_ANGLE, width=3))
        top.addItem(self.m2_top_angle)

        # Torque axis (right)
        self.m2_vb_tau = pg.ViewBox()
        top.scene().addItem(self.m2_vb_tau)
        self.m2_vb_tau.setXLink(top.getViewBox())
        top.showAxis('right')
        ax_tau = top.getAxis('right')
        ax_tau.setLabel('Torque (Nm)', color=COLOR_TAU)
        ax_tau.setPen(COLOR_TAU)
        ax_tau.setTextPen(COLOR_TAU)
        ax_tau.linkToView(self.m2_vb_tau)
        self.m2_top_tau = pg.PlotDataItem(pen=pg.mkPen(COLOR_TAU, width=3))
        self.m2_vb_tau.addItem(self.m2_top_tau)

        self.m2_vb_vel = pg.ViewBox()
        top.scene().addItem(self.m2_vb_vel)
        self.m2_vb_vel.setXLink(top.getViewBox())
        ax_vel = pg.AxisItem('right')
        ax_vel.setLabel('Vel (deg/s)', color=COLOR_VEL)
        ax_vel.setPen(COLOR_VEL)
        ax_vel.setTextPen(COLOR_VEL)
        pi = top.getPlotItem()
        pi.layout.addItem(ax_vel, 2, pi.layout.columnCount())
        ax_vel.linkToView(self.m2_vb_vel)
        self.m2_top_vel = pg.PlotDataItem(pen=pg.mkPen(COLOR_VEL, width=3))
        self.m2_vb_vel.addItem(self.m2_top_vel)

        def _sync_vb():
            geom = top.getViewBox().sceneBoundingRect()
            self.m2_vb_tau.setGeometry(geom)
            self.m2_vb_vel.setGeometry(geom)
        top.getViewBox().sigResized.connect(_sync_vb)

        lay.addWidget(top, 1)

        self.m2_bot = self._new_plot("Power (W)", COLOR_PWR)
        self.m2_bot_items = self._make_plot_items(self.m2_bot, COLOR_PWR)
        lay.addWidget(self.m2_bot, 1)

        return page

    # =====================================================================
    # UI callbacks
    # =====================================================================

    def _on_leg_toggle(self, checked):
        self._leg = 'R' if checked else 'L'
        self.btn_leg.setText(f"Leg: {self._leg}")
        self._recompute_and_draw()

    def _on_cycles_changed(self, txt):
        try:
            self._n_cycles = int(txt)
        except ValueError:
            return
        self._recompute_and_draw()

    def _on_segment_changed(self, txt):
        self._segment_method = 'torque' if txt.startswith('Torque') else 'angle'
        self._recompute_and_draw()

    def _on_mode_changed(self, *_):
        self._mode = self._mode_grp.checkedId()
        self.plot_stack.setCurrentIndex(0 if self._mode == 1 else 1)
        self._recompute_and_draw()

    def _on_phase_changed(self, val):
        self._phase_offset_pct = int(val)
        self._recompute_and_draw()

    def _on_span_changed(self, txt):
        self._span_cycles = 2 if str(txt).startswith('2') else 1

        x_max = 100.0 * self._span_cycles
        for pw in (getattr(self, 'm1_plot_angle', None),
                   getattr(self, 'm1_plot_vel', None),
                   getattr(self, 'm1_plot_tau', None),
                   getattr(self, 'm1_plot_pwr', None),
                   getattr(self, 'm2_top', None),
                   getattr(self, 'm2_bot', None)):
            if pw is not None:
                pw.setXRange(0, x_max, padding=0)
        self._recompute_and_draw()

    # =====================================================================

    # =====================================================================

    def _recompute_and_draw(self):
        if self._count < CYCLE_NPTS * 2:
            self._set_status("waiting for data…")
            self._clear_traces()
            return

        leg = self._leg

        sig_angle = _ring_to_linear(self._buf[f'{leg}_angle'], self._idx, self._count)
        sig_vel   = _ring_to_linear(self._buf[f'{leg}_vel'],   self._idx, self._count)
        sig_tau   = _ring_to_linear(self._buf[f'{leg}_tau'],   self._idx, self._count)
        sig_pwr   = _ring_to_linear(self._buf[f'{leg}_pwr'],   self._idx, self._count)

        if self._segment_method == 'torque':
            seg_signal = sig_tau
        else:
            seg_signal = sig_angle

        t_arr = _ring_to_linear(self._buf['t'], self._idx, self._count)
        if t_arr.size > 20:
            dts = np.diff(t_arr[-200:])
            dts = dts[dts > 0.001]
            fs_hz = float(1.0 / np.mean(dts)) if dts.size > 0 else 20.0
        else:
            fs_hz = 20.0
        fs_hz = max(5.0, min(200.0, fs_hz))
        gait_freq_hz = float(getattr(self._host, '_last_gait_freq_hz', 0.0) or 0.0)
        if gait_freq_hz <= 0.05:

            gait_freq_hz = 1.0

        min_dist = max(5, int(0.6 * fs_hz / gait_freq_hz))

        peaks, _ = find_peaks(seg_signal, distance=min_dist)
        if peaks.size < 3:
            self._set_status(f"only {peaks.size} peaks found — keep walking")
            self._clear_traces()
            return

        cycle_bounds = list(zip(peaks[:-1], peaks[1:]))

        durations = np.array([b - a for a, b in cycle_bounds], dtype=np.float32)
        med = float(np.median(durations))
        keep = (durations > med * (1 - CYCLE_DURATION_TOL)) & \
               (durations < med * (1 + CYCLE_DURATION_TOL))
        valid_bounds = [cb for cb, k in zip(cycle_bounds, keep) if k]

        if len(valid_bounds) < 2:
            self._set_status(
                f"only {len(valid_bounds)} valid cycles after filtering"
            )
            self._clear_traces()
            return

        valid_bounds = valid_bounds[-self._n_cycles:]
        n_used = len(valid_bounds)

        def _stack(sig):
            arrs = []
            for a, b in valid_bounds:
                seg = sig[a:b + 1]
                rs = _resample_to_npts(seg)
                if rs is not None:
                    arrs.append(rs)
            return np.vstack(arrs) if arrs else np.zeros((0, CYCLE_NPTS))

        cyc_angle = _stack(sig_angle)
        cyc_vel   = _stack(sig_vel)
        cyc_tau   = _stack(sig_tau)
        cyc_pwr   = _stack(sig_pwr)

        shift = int(self._phase_offset_pct)
        if shift != 0:
            cyc_angle = np.roll(cyc_angle, -shift, axis=1)
            cyc_vel   = np.roll(cyc_vel,   -shift, axis=1)
            cyc_tau   = np.roll(cyc_tau,   -shift, axis=1)
            cyc_pwr   = np.roll(cyc_pwr,   -shift, axis=1)

        span = max(1, int(self._span_cycles))

        def _tile(arr):
            if span <= 1:
                return arr
            return np.tile(arr, span) if arr.ndim == 1 else np.tile(arr, (1, span))

        stats = {
            'angle': (_tile(cyc_angle.mean(0)), _tile(cyc_angle.std(0)), _tile(cyc_angle)),
            'vel':   (_tile(cyc_vel.mean(0)),   _tile(cyc_vel.std(0)),   _tile(cyc_vel)),
            'tau':   (_tile(cyc_tau.mean(0)),   _tile(cyc_tau.std(0)),   _tile(cyc_tau)),
            'pwr':   (_tile(cyc_pwr.mean(0)),   _tile(cyc_pwr.std(0)),   _tile(cyc_pwr)),
        }

        x_pct = np.linspace(0.0, 100.0 * span, CYCLE_NPTS * span)

        if self._mode == 1:
            self._draw_mode1(x_pct, stats)
        else:
            self._draw_mode2(x_pct, stats)

        self._set_status(
            f"Leg {leg} · {n_used}/{self._n_cycles} cycles · "
            f"gait freq ≈ {gait_freq_hz:.2f} Hz"
        )

        self._update_metric_label(
            cyc_angle.mean(0), cyc_vel.mean(0),
            cyc_tau.mean(0), cyc_pwr.mean(0),
            gait_freq_hz)

    def _update_metric_label(self, ang, vel, tau, pwr, gait_freq_hz):
        """Compute the per-cycle scalar metrics and write them into
        `self.lbl_stats` as a colored single-line summary.
        Inputs are 1-D mean curves of length CYCLE_NPTS (one cycle)."""

        rom = float(ang.max() - ang.min()) if ang.size else 0.0
        vel_pk = float(np.max(np.abs(vel))) if vel.size else 0.0

        # Torque shape stats.
        tau_rms = float(np.sqrt(np.mean(tau * tau))) if tau.size else 0.0
        tau_pos = float(tau.max()) if tau.size else 0.0
        tau_neg = float(tau.min()) if tau.size else 0.0
        tau_range = tau_pos - tau_neg

        pwr_pk = float(np.max(np.abs(pwr))) if pwr.size else 0.0
        if pwr.size:
            pos_mask = pwr > 0
            neg_mask = pwr < 0
            pos_avg = float(pwr[pos_mask].mean()) if pos_mask.any() else 0.0
            neg_avg = float(pwr[neg_mask].mean()) if neg_mask.any() else 0.0
            sum_pos = float(pwr[pos_mask].sum())
            sum_neg_abs = float(np.abs(pwr[neg_mask]).sum())
            ppr = (sum_pos / (sum_pos + sum_neg_abs)) if (sum_pos + sum_neg_abs) > 1e-9 else 0.0

            T_cycle = 1.0 / gait_freq_hz if gait_freq_hz > 0.05 else 1.0
            dt = T_cycle / float(pwr.size)
            work_cyc = float(pwr.sum() * dt)
        else:
            pos_avg = neg_avg = ppr = work_cyc = 0.0

        def _seg(color, body):
            return f'<span style="color:{color}">{body}</span>'

        ang_html = _seg(COLOR_ANGLE, f"ROM&nbsp;{rom:.1f}°")
        vel_html = _seg(COLOR_VEL,   f"Vel&nbsp;Pk&nbsp;{vel_pk:.0f}°/s")
        tau_html = _seg(COLOR_TAU, (
            f"Tau&nbsp;RMS&nbsp;{tau_rms:.2f}&nbsp;·&nbsp;"
            f"+Pk&nbsp;{tau_pos:.2f}&nbsp;·&nbsp;"
            f"−Pk&nbsp;{tau_neg:.2f}&nbsp;·&nbsp;"
            f"Range&nbsp;{tau_range:.2f}&nbsp;Nm"))
        pwr_html = _seg(COLOR_PWR, (
            f"Pwr&nbsp;Pk&nbsp;{pwr_pk:.1f}&nbsp;·&nbsp;"
            f"+Avg&nbsp;{pos_avg:.1f}&nbsp;·&nbsp;"
            f"−Avg&nbsp;{neg_avg:.1f}&nbsp;W&nbsp;·&nbsp;"
            f"PPR&nbsp;{ppr * 100:.0f}%&nbsp;·&nbsp;"
            f"Work/cyc&nbsp;{work_cyc:.2f}&nbsp;J"))
        sep = '<span style="color:#5a5a5e">&nbsp;&nbsp;|&nbsp;&nbsp;</span>'
        self.lbl_stats.setText(ang_html + sep + vel_html + sep + tau_html + sep + pwr_html)

    def _draw_mode1(self, x_pct, stats):
        for key, items in self.m1_items.items():
            mean, std, cycles = stats[key]
            self._update_traces(items, x_pct, mean, std, cycles)

    def _draw_mode2(self, x_pct, stats):

        self.m2_top_angle.setData(x_pct, stats['angle'][0])
        self.m2_top_tau.setData(  x_pct, stats['tau'][0])
        self.m2_top_vel.setData(  x_pct, stats['vel'][0])

        mean, std, cycles = stats['pwr']
        self._update_traces(self.m2_bot_items, x_pct, mean, std, cycles)

    def _update_traces(self, items, x_pct, mean, std, cycles):
        # Per-cycle gray lines.
        n_have = cycles.shape[0]
        for i, ln in enumerate(items['cycles']):
            if i < n_have:
                ln.setData(x_pct, cycles[i])
                ln.setVisible(True)
            else:
                ln.setVisible(False)
        # Mean ± std.
        items['mean'].setData(x_pct, mean)
        items['upper'].setData(x_pct, mean + std)
        items['lower'].setData(x_pct, mean - std)

    def _clear_traces(self):
        empty = np.zeros(0)
        for items in self.m1_items.values():
            items['mean'].setData(empty, empty)
            items['upper'].setData(empty, empty)
            items['lower'].setData(empty, empty)
            for ln in items['cycles']:
                ln.setVisible(False)
        self.m2_top_angle.setData(empty, empty)
        self.m2_top_vel.setData(empty, empty)
        self.m2_top_tau.setData(empty, empty)
        items = self.m2_bot_items
        items['mean'].setData(empty, empty)
        items['upper'].setData(empty, empty)
        items['lower'].setData(empty, empty)
        for ln in items['cycles']:
            ln.setVisible(False)
        if hasattr(self, 'lbl_stats'):
            self.lbl_stats.setText("")

    def _set_status(self, txt):
        self.lbl_status.setText(txt)
