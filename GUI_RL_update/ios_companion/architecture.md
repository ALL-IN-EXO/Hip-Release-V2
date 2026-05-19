# iOS companion — architecture & implementation notes

## Where the iOS app fits

```
┌──────────┐  USB  ┌──────────┐  CAN  ┌─────────┐
│  Teensy  │ ───── │  Motors  │ ◀───  │ (CAN bus)│
└──────────┘                          └─────────┘
     │                                  
     │  Bluetooth LE (already shipping)
     │
     ├─────────────► Laptop GUI.py (full surface)
     │
     ├─────────────► v1/v2/v3 alt GUIs (this repo)
     │
     └─────────────► **iOS companion** (this folder)
```

The iOS app does **not** go through the laptop, the Pi, or anything
else — it pairs directly to the Teensy's BLE peripheral. That's the
big architectural simplification on the mobile side. The Teensy is
already a BLE peripheral; the protocol is documented in
`Docs/SYSTEM_ARCHITECTURE.md §6` and re-implemented in
`_runtime/protocol.py` (Python). Translating that Python to Swift is
~150 lines.

## What to build, in order

1. **`HipExoBLE.swift`** — wraps CoreBluetooth.
   - Scan for peripherals whose advertised service UUID matches the
     Teensy's BLE service.
   - Subscribe to the notifying characteristic that carries 128-byte
     uplink frames.
   - Write to the same characteristic to send 128-byte downlink frames.
   - Re-use the **exact byte layout** from
     `_runtime/protocol.py:parse_uplink()` and `build_params_payload()`.

2. **`HipExoModel.swift`** — `ObservableObject` (Combine).
   - Properties: `isConnected: Bool`, `latestSample: Sample`,
     `algoSelected: Algo`, `maxTorque: Double`.
   - Calls `HipExoBLE` on write actions.
   - Exposes a Combine `Publisher` of `Sample` so views animate.

3. **`ConnectView` / `RunView` / `ReviewView`** — SwiftUI.
   - State driven by `HipExoModel`.
   - Same colour palette as v2_coach for visual continuity.

4. **`Recorder.swift`** — append every incoming `Sample` to a CSV in
   the app's documents container; surface in `ReviewView`.

5. **`ShareSheet.swift`** — `UIActivityViewController` wrapper for
   AirDropping the CSV.

## Anti-pattern to avoid

**Do not** mirror every laptop knob in the iOS app. Filter cutoffs,
RL passthrough, gait analyzer, Pi RL remote — all stay on the laptop.
The iOS app is a viewer + 3-button controller (algorithm, torque,
start/stop). Mobile UX dies the moment you treat it as desktop.

## Permissions

In `Info.plist` you'll need:

- `NSBluetoothAlwaysUsageDescription` (string explaining why)
- `NSBluetoothPeripheralUsageDescription` (legacy, but include)
- No internet permission needed if you don't add telemetry.

## Distribution

For internal use:
- Sign with your own Apple Developer profile ($99/yr).
- Install via Xcode "Run on My Device" or Apple Configurator 2.
- Skip App Store entirely.

For wider deployment (multiple clinics, etc.):
- TestFlight (still requires App Store Connect onboarding but no
  public review).
- App Store review only if you ever ship publicly. The medical-device
  category is gnarly; talk to a regulatory person first if you go
  there.

## What the Playground does and doesn't

The `HipExoCompanion.swift` file in this folder is a **design preview
only**. It uses a synthetic data source so you can see the screens
animate without any hardware or BLE setup. Plug in the real BLE
layer (step 1 above) and the same views show real data.
