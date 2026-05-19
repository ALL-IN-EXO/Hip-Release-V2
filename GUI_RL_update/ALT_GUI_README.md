# Alternative GUIs — design exploration

Three runnable PyQt5 variants + an iOS design concept, side by side.
Same Teensy. Same BLE protocol. Same downlink commands. Different
opinions about who the GUI is for.

> The original `GUI.py` is **untouched** — this is a parallel
> exploration. If anything in here is better than what's in `GUI.py`,
> we'll talk about porting it. None of these files modifies, replaces,
> or imports from `GUI.py`.

## What lives where

```
GUI_RL_update/
├── GUI.py                  # the original (unchanged)
├── gait_analyzer.py        # the original (unchanged)
├── _runtime/               # **shared real-runtime layer**
│   ├── protocol.py         # BLE 128-byte frame encode/decode
│   ├── runtime.py          # HipExoRuntime (serial loop + Qt signals + CSV)
│   └── pi_actions.py       # SSH helpers (IMU-Free, Pi RL launch)
│
├── v1_console/             # **Console** — operator console
│   ├── gui_console.py
│   └── README.md
│
├── v2_coach/               # **Coach** — Apple Fitness friendly
│   ├── gui_coach.py
│   └── README.md
│
├── v3_studio/              # **Studio** — power-user dark + ⌘K palette
│   ├── gui_studio.py
│   └── README.md
│
└── ios_companion/          # iOS design study (Swift Playground + docs)
    ├── README.md
    ├── screens.md
    ├── architecture.md
    └── HipExoCompanion.swift
```

## Comparison at a glance

| | **v1 Console** | **v2 Coach** | **v3 Studio** | iOS Companion |
|---|---|---|---|---|
| Audience | operator running trials | clinician, wearer, non-engineer | research engineer who memorises shortcuts | someone walking around with an iPhone |
| Visual tone | warm dark, single hero | soft cards, friendly copy | dark studio, channel strips, neon | iOS native |
| Hero action | one big START/STOP | one big Start session pill + status pill verdicts | central transport ▶ + ⌘K | full-width START |
| Plot real estate | ~70 % | ~55 % (cards take more) | 60 % (channel strips on the left) | 30 % (compact) |
| Theme | dark only | light / dark toggle | dark only (chosen for the aesthetic) | follows system |
| Connect flow | drawer combobox | combobox in the hero card | command palette + inspector | scan + tap |
| Settings surface | slide-out drawer (right) | bottom strip of three task cards | right-hand inspector + ⌘K palette | sheet from "More" |
| Code size | ~520 lines | ~470 lines | ~580 lines | ~330 lines Swift |

## What's real in v1 / v2 / v3

All three use the shared `_runtime` package, which talks to the same
Teensy 4.1 USB-CDC serial as `GUI.py`. The wire protocol is **byte
identical** to `GUI.py`'s downlink format, so you can connect either
GUI to a running Teensy without firmware changes (just don't run both
GUIs against the same device at the same time — only one can hold the
serial port open).

| capability | v1 | v2 | v3 |
|---|:-:|:-:|:-:|
| serial port enumeration + connect | ✅ | ✅ | ✅ |
| 128-byte uplink parse (angle / torque / motor telem) | ✅ | ✅ | ✅ |
| Algorithm switch (EG / Samsung / RL / SOGI / IMU-Free / Test) | ✅ | ✅ | ✅ |
| Max torque slider (0–25 Nm) | ✅ | ✅ | ✅ |
| Power ON / OFF (gates max torque to 0) | ✅ | ✅ | ✅ |
| Log tag downlink (≤10 char ASCII) | ✅ | ✅ | ✅ |
| IMU-Free toggle + L/R sign + SSH push to Pi | ✅ | ✅ | ✅ |
| Local CSV mirror | ✅ | ✅ | ✅ |
| Demo mode (synthetic 1 Hz walking) | ✅ | ✅ | ✅ |
| Pi RL launch (start / stop tmux session) | — | — | ✅ (via ⌘K) |
| Command palette (⌘K / Ctrl+K) | — | — | ✅ |
| Light / dark theme | — | ✅ | — |
| Filter cutoffs, RL passthrough, gait analyzer | — | — | — |

The last row is the deliberate boundary: any of these advanced
features still live in `python ../GUI.py`. None of the alt variants
is a drop-in replacement; they're **specialist views** on the same
underlying device.

## Run any of them

```bash
# install once
pip install pyqt5 pyqtgraph pyserial

# pick a view
cd GUI_RL_update/v1_console && python gui_console.py
cd GUI_RL_update/v2_coach   && python gui_coach.py
cd GUI_RL_update/v3_studio  && python gui_studio.py

# original (unchanged)
cd GUI_RL_update && python GUI.py
```

If no Teensy is attached, each variant offers a **Demo** option that
plays back a synthetic walking trace so the UI animates. Real device
takes over automatically when you connect.

## Pi profile (for IMU-Free push & Pi RL launch)

Same profile file as the original GUI:
`~/.hipexo_pi_profile.json` —

```json
{
  "profile_name": "lab-pi",
  "host":        "192.168.1.50",
  "user":        "pi",
  "port":        22,
  "password":    "...",          // or "identity_file": "/path/to/key"
  "remote_dir":  "/home/pi/RPi_Unified"
}
```

If absent, the IMU-Free push button and the Pi-RL command palette
entries respond with a polite error instead of crashing.

## What I'd recommend doing next

If you want to actually ship one of these as the primary GUI:

1. **Pick v2 Coach for non-engineer users; pick v3 Studio for engineering.**
   v1 is a useful baseline but v2/v3 each push a clearer philosophy.

2. **Decide what stays in `GUI.py` vs what moves to the new view.**
   Right now `GUI.py` is the source of truth for every advanced knob;
   the alt views skip those entirely. If you commit to one of these as
   the primary GUI, decide which of the advanced knobs you want
   surfaced (most users touch 5 % of them; the rest are dead weight).

3. **Optional: move the existing GUI.py settings panels behind a
   tabbed "Advanced" view in the new GUI**, so you have one entry
   point with a progressive disclosure (basic / advanced) instead of
   two separate apps.

For iOS: read `ios_companion/architecture.md`. It's ~22 hours of
focused Swift work to ship a real device-paired companion. Not
trivial, not enormous. Worth it if a hospital walks around with an
iPhone.

## Provenance

- BLE frame layout: pulled from `GUI.py` (search `BLE_FRAME_LEN` and
  `_handle_uplink_payload`). Re-encoded in `_runtime/protocol.py`.
- Downlink params layout: pulled from `GUI.py:_tx_params`. Re-encoded
  in `_runtime/protocol.py:build_params_payload`. The minimal subset
  (algo, max torque, filter cutoffs) is wired; per-algorithm tuning
  bytes are left at zeros, which matches the original GUI's behaviour
  when the user opens it and clicks Apply without touching anything.
- IMU-Free SSH push: same JSON schema and same payload format as
  `GUI.py:_build_pi_imu_free_apply_body`.
- Algorithm codes (EG=0, Samsung=1, RL=2, Test=3, SOGI=4, IMUFREE=5):
  match `GUI.py` constants.

If a number in any of these alt files contradicts `GUI.py`, **trust
`GUI.py`** and tell me — I'd want to fix the alt.
