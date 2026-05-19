"""Pi-side actions over SSH — IMU-Free state push + Pi RL launch/stop.

Mirrors the equivalent helpers in ``GUI.py`` (search for
``_build_pi_imu_free_apply_body``, ``_build_pi_rl_start_body``,
``_build_pi_rl_stop_body``) but stripped to the minimum the alt GUIs need.

Profiles live in ~/.hipexo_pi_profile.json with the same schema:
    {"profile_name": "...", "host": "...", "user": "pi",
     "port": 22, "password": "...", "identity_file": "...",
     "remote_dir": "~/RPi_Unified"}

If the profile file is absent the helpers return errors but don't crash.
"""
from __future__ import annotations

import json
import os
import shlex
import subprocess
from typing import Optional

DEFAULT_PROFILE_PATH = os.path.expanduser("~/.hipexo_pi_profile.json")
DEFAULT_TMUX_SESSION = "hipexo_rl"

def load_profile(path: Optional[str] = None) -> Optional[dict]:
    p = path or DEFAULT_PROFILE_PATH
    try:
        with open(p) as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None

def _build_ssh_cmd(profile: dict, body: str) -> tuple[list[str], Optional[str]]:
    host = profile.get('host'); user = profile.get('user', 'pi')
    port = int(profile.get('port', 22))
    ident = profile.get('identity_file')
    if not host:
        return [], "no host in profile"
    base = ["ssh", "-p", str(port),
            "-o", "ConnectTimeout=8", "-o", "StrictHostKeyChecking=accept-new",
            "-o", "BatchMode=yes" if ident else "BatchMode=no",
            f"{user}@{host}", body]
    if ident:
        base.insert(1, ident); base.insert(1, "-i")
        return base, None
    pw = profile.get('password')
    if pw:
        return ["sshpass", "-p", str(pw)] + base, None
    return base, None

def push_imu_free_state(enabled: bool, sign_L: int, sign_R: int,
                         profile: Optional[dict] = None,
                         timeout_s: float = 8.0) -> tuple[bool, str]:
    """Write ~/.hipexo_imu_free.json on the Pi via SSH.

    Returns (ok, message). On no profile / no SSH binary / failure, returns
    a falsy ok plus a human-readable message the UI can show.
    """
    profile = profile or load_profile()
    if profile is None:
        return False, f"no Pi profile at {DEFAULT_PROFILE_PATH}"
    payload = json.dumps({
        "enabled": 1 if enabled else 0,
        "sign_L": 1 if int(sign_L) >= 0 else -1,
        "sign_R": 1 if int(sign_R) >= 0 else -1,
    })
    body = (f"printf '%s\\n' {shlex.quote(payload)} > ~/.hipexo_imu_free.json "
            f"&& echo '__OK__:imu_free_applied' "
            f"|| echo '__ERR__:write_failed'")
    cmd, err = _build_ssh_cmd(profile, body)
    if err:
        return False, err
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, timeout=timeout_s, check=False)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return False, f"ssh: {e}"
    if proc.returncode == 0 and '__OK__:imu_free_applied' in proc.stdout:
        return True, "applied"
    return False, (proc.stderr or proc.stdout or f"rc={proc.returncode}").strip().splitlines()[-1][:140]

def start_pi_rl(nn_type: str, profile: Optional[dict] = None,
                tmux_session: str = DEFAULT_TMUX_SESSION,
                timeout_s: float = 12.0) -> tuple[bool, str]:
    """Launch RL_controller_torch.py on the Pi inside tmux. The protocol /
    flag set matches ``GUI.py:_build_pi_rl_start_body`` for the simple
    1-arg form. Use ``GUI.py`` for nn-types that need extra args."""
    profile = profile or load_profile()
    if profile is None:
        return False, "no Pi profile"
    remote_dir = profile.get('remote_dir', '~/RPi_Unified')
    nn_q = shlex.quote(nn_type)
    rl_script_q = shlex.quote(f"{remote_dir}/RL_controller_torch.py")
    tmux_q = shlex.quote(tmux_session)
    body = (
        f"if [ ! -f {rl_script_q} ]; then echo '__ERR__:RL_controller_torch.py missing'; exit 103; fi; "
        f"if tmux has-session -t {tmux_q} 2>/dev/null; then "
        f"  echo '__ERR__:already_running'; exit 100; "
        f"fi; "
        f"cd {shlex.quote(remote_dir)} && "
        f"tmux new-session -d -s {tmux_q} "
        f"\"source ~/venvs/pytorch-env/bin/activate && python RL_controller_torch.py --nn {nn_q}\" "
        f"&& echo '__OK__:started'"
    )
    cmd, err = _build_ssh_cmd(profile, body)
    if err: return False, err
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, timeout=timeout_s, check=False)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return False, f"ssh: {e}"
    if proc.returncode == 0 and '__OK__:started' in proc.stdout:
        return True, f"Pi RL started ({nn_type})"
    return False, (proc.stderr or proc.stdout or f"rc={proc.returncode}").strip().splitlines()[-1][:140]

def stop_pi_rl(profile: Optional[dict] = None,
                tmux_session: str = DEFAULT_TMUX_SESSION,
                timeout_s: float = 6.0) -> tuple[bool, str]:
    profile = profile or load_profile()
    if profile is None:
        return False, "no Pi profile"
    tmux_q = shlex.quote(tmux_session)
    body = f"tmux kill-session -t {tmux_q} 2>/dev/null || true; echo '__OK__:stopped'"
    cmd, err = _build_ssh_cmd(profile, body)
    if err: return False, err
    try:
        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True, timeout=timeout_s, check=False)
    except (FileNotFoundError, subprocess.TimeoutExpired) as e:
        return False, f"ssh: {e}"
    if proc.returncode == 0:
        return True, "Pi RL stopped"
    return False, (proc.stderr or proc.stdout or f"rc={proc.returncode}").strip().splitlines()[-1][:140]
