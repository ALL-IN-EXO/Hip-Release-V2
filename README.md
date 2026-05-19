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
