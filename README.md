# Hip Exoskeleton Controller

Runtime package. See `使用说明.txt` for Chinese instructions.

## Layout

| Path | What |
|---|---|
| `All_in_one_hip_controller_RL_update/` | Teensy 4.1 firmware sources (Arduino IDE) |
| `GUI_RL_update/GUI.py`                  | GUI source |
| `RPi_Unified/`                          | Raspberry Pi runtime (Python) |
| `RPi_Unified/models/`                   | Network checkpoints (mix of .pt and .pt.jit) |
| `build_gui.ps1`                         | Windows build script (produces `dist/HipExoGUI/`) |

## Running

- GUI (source): `python GUI_RL_update/GUI.py`
- GUI (built .exe): see **Build** section below.
- Pi:  `cd RPi_Unified && ./run.sh` (interactive picker) or `./run.sh dnn` for direct DNN.
- Teensy: open the `.ino` in Arduino IDE (Teensy 4.1, TeensyDuino 1.58+) and upload.

## Build — Windows GUI (.exe)

使用 `build_gui.ps1` 将 GUI 打包为独立 Windows 可执行文件。

### 在 CMD 中运行

PowerShell 脚本不能直接被 `cmd.exe` 执行，需通过 `powershell` 命令调用：

```cmd
powershell -ExecutionPolicy Bypass -File build_gui.ps1
```

### 常用选项

| 命令 | 说明 |
|---|---|
| `powershell -ExecutionPolicy Bypass -File build_gui.ps1` | 默认：自动创建 venv，安装依赖后打包 |
| `powershell -ExecutionPolicy Bypass -File build_gui.ps1 -CondaEnv pyqt` | 使用已有 conda 环境（更快） |
| `powershell -ExecutionPolicy Bypass -File build_gui.ps1 -CondaEnv pyqt -SkipDepInstall` | conda 环境已装好依赖，跳过 pip install |
| `powershell -ExecutionPolicy Bypass -File build_gui.ps1 -FullBuild` | 完整打包（体积更大，排查缺 DLL 时用） |

### 输出文件

所有产物统一放在根目录的 `GUI_Installer\` 下：

```
GUI_Installer\
├── dist\HipExoGUI\HipExoGUI.exe      ← 可直接运行
├── build\                             ← 中间产物（可删）
├── HipExoGUI.spec                     ← PyInstaller 配置（可删）
└── release\<时间戳_git>\
        HipExoGUI\                     ← dist 的副本
        HipExoGUI_win_<时间戳_git>.zip ← 可分发的压缩包
```

## GUI 行为说明

### Motor Direction（电机方向预设，一键切换）

GUI 工具栏的 `Motor` 旁边只有一个按钮，在两组预设之间切换：

| 按钮文字 | `_dir_bits` | L 电机 | R 电机 | 适用模型 |
|---|---|---|---|---|
| **DNN**  (默认) | `0x02` | − | + | DNN |
| **Other** | `0x01` | + | − | LSTM / PF-IMU / MyoAssist 等 |

- 切换**只影响下发给 Teensy 的实际电机转向**，立即通过 BLE 生效。
- **不影响 GUI 任何图表**（angle / vel / τ / τ_d / power / gait cycle 都保持物理坐标系）。
- 想纯视觉翻转扭矩曲线？用旁边的 `VL` / `VR` 按钮，那两个是 plot-only。

### Pi 上线 → 自动 Power OFF（安全保护）

当 GUI 检测到 Raspberry Pi 刚刚接管（首次连上、心跳超时后重连、或 `nn_type` 从 Teensy-native `0xFE` 跳到真实 Pi 模型），GUI 会：

1. **自动把 Power 按钮置为 OFF**（按钮变红，maxT → 0）；
2. 用户**手动**点 Power ON 后，`_tx_params` 才会把当前 RL 配置（含 scale / delay / filter）下发给 Pi。

原因：Pi 进程启动时 `runtime_scale = 1.0` 默认；如果 GUI 此前是 Power ON 状态，电机会以满 scale 输出。此机制确保用户必须显式确认配置后才会上电。

操作影响：**每次启动或重启 Pi 脚本后，需要在 GUI 上手动点一次 Power ON。**
