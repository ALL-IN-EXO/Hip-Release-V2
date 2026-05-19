# iOS companion — screens (wireframes)

Three screens. Period. Everything else stays on the laptop GUI.

## 1. Connect

```
┌─────────────────────────────────┐
│  Hip-Exo  Connect               │
├─────────────────────────────────┤
│                                 │
│        ◯  Scanning…             │
│                                 │
│  Found devices                  │
│  ┌───────────────────────────┐  │
│  │ ▣  HipExo-001    -56 dBm  │  │
│  │ ▢  HipExo-002    -71 dBm  │  │
│  └───────────────────────────┘  │
│                                 │
│  [   Pair with HipExo-001   ]   │
│                                 │
└─────────────────────────────────┘
```

Notes:
- Auto-pairs the last-known device on launch.
- "Forget device" is in iOS Settings → Bluetooth, not in-app.

## 2. Run

```
┌─────────────────────────────────┐
│ HipExo-001       ●  00:42       │
├─────────────────────────────────┤
│                                 │
│  ┌─────────┐    ┌─────────┐    │
│  │  +24°  L│    │  −24°  R│    │
│  │  Left   │    │  Right  │    │
│  └─────────┘    └─────────┘    │
│                                 │
│  ┌─────────────────────────┐    │
│  │   ___    ___    ___     │    │
│  │  /   \  /   \  /        │    │
│  └─────────────────────────┘    │
│                                 │
│  Algorithm  [ RL ▾ ]            │
│  Max torque [ ───●─── 15 Nm]   │
│                                 │
│  ┌─────────────────────────┐   │
│  │   ●   STOP              │   │
│  └─────────────────────────┘   │
│                                 │
└─────────────────────────────────┘
```

Notes:
- Big number-readouts only; no scope plot.  A 20-cycle rolling angle
  trace is enough; the laptop's plot is for engineering review.
- Single button. Algorithm + torque are a tap-down sheet, not always
  visible.
- Tap-and-hold STOP to power-off (prevents brushing it accidentally
  in a pocket).

## 3. Review

```
┌─────────────────────────────────┐
│ Past trials                     │
├─────────────────────────────────┤
│                                 │
│  Today                          │
│   ─ 14:32   2 min   42 cyc      │
│             peak 11.2 Nm    →   │
│   ─ 13:08  10 min  198 cyc      │
│             peak 10.4 Nm    →   │
│                                 │
│  Yesterday                      │
│   ─ 16:21   5 min  108 cyc  →   │
│                                 │
│  [  Share latest CSV…  ]        │
│  [  Open in Files       ]       │
│                                 │
└─────────────────────────────────┘
```

Notes:
- Recordings live in the app's documents container.
- "Share" uses the system share sheet — AirDrop to the laptop is the
  fastest path for offline-only operators.
- Long-press a trial → delete (slide-to-delete also works).
