"""Shared real-runtime layer for the v1 / v2 / v3 GUI variants.

All three variants are different *views* on the same runtime object — they
read telemetry from the same parser and send commands through the same BLE
encoder. This keeps the protocol bytes in ONE place; the existing GUI.py
remains untouched (the contract is identical at the wire level so both
GUIs can coexist; just don't run them connected to the same Teensy at the
same time).

Module layout
-------------
- ``protocol.py`` -- BLE constants, frame headers, algorithm codes.
- ``runtime.py``  -- ``HipExoRuntime``: serial read loop + Qt signals +
                     downlink command helpers + optional CSV logger.
- ``pi_actions.py`` -- SSH helpers for the IMU-Free state file etc.

Quick start
-----------
>>> from _runtime.runtime import HipExoRuntime
>>> rt = HipExoRuntime()
>>> rt.telemetry.connect(on_sample)         # PyQt signal
>>> rt.connect_serial("/dev/cu.usbmodem...")
>>> rt.set_algorithm("Policy")
>>> rt.set_max_torque(15.0)
>>> rt.start_logtag("trial_1")
"""
