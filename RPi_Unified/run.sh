#!/bin/bash
# RPi RL controller launcher
# Usage:
#   ./run.sh                              # interactive: pick nn (DNN -> 2nd menu to pick model file)
#   ./run.sh dnn                          # DNN: pick model + angle/torque zero-mean switches (interactive)
#   ./run.sh dnn "Trained_model.pt"       # DNN with a specific model file from models/dnn/
#   ./run.sh dnn "/abs/path/model.pt"     # DNN with a model file by relative/absolute path
#   ./run.sh dnn "<model>" 1 0            # DNN + torque-zm=1 + angle-zm=0
#   ./run.sh lstm_leg_dcp
#   ./run.sh lstm_pd
#   ./run.sh pf_imu
#   ./run.sh myoassist_1966080
#   ./run.sh myoassist_2293760
#
# Note: all ./models/dnn/*.pt share the same network architecture (18->128->64->2),
#       so any DNN .pt can be selected interchangeably.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DNN_MODEL_DIR="$SCRIPT_DIR/models/dnn"
DNN_DEFAULT_MODEL="Trained_model3.pt"     # keep in sync with RL_controller_torch.py: DNN_MODEL_DEFAULT

NN_CHOICES=("dnn" "lstm" "lstm_leg_dcp" "lstm_pd" "pf_imu" "myoassist_1966080" "myoassist_2293760")

NN=""
DNN_MODEL=""    # empty => RL_controller_torch.py uses its built-in default (Trained_model3.pt)
DNN_ANGLE_ZM=""  # "" => prompt (interactive) / leave default (non-interactive)
DNN_TORQUE_ZM="" # "" => prompt (interactive) / leave default (non-interactive)

pick_nn() {
    echo "请选择神经网络类型 (Select neural network type):"
    local i=1
    for nn in "${NN_CHOICES[@]}"; do
        if [ "$nn" = "dnn" ]; then
            echo "  $i) $nn   [可在下一步选择具体模型 / pick model next]"
        else
            echo "  $i) $nn"
        fi
        i=$((i + 1))
    done
    read -rp "输入编号 [1-${#NN_CHOICES[@]}] (默认 1): " choice
    choice=${choice:-1}
    if ! [[ "$choice" =~ ^[0-9]+$ ]] || (( choice < 1 || choice > ${#NN_CHOICES[@]} )); then
        echo "无效选择，使用默认 dnn"
        NN="dnn"
    else
        NN="${NN_CHOICES[$((choice - 1))]}"
    fi
}

pick_dnn_model() {
    # Build the list of .pt files: default model first, then the rest (sorted).
    local files=() f base
    if [ -d "$DNN_MODEL_DIR" ]; then
        if [ -f "$DNN_MODEL_DIR/$DNN_DEFAULT_MODEL" ]; then
            files+=("$DNN_DEFAULT_MODEL")
        fi
        while IFS= read -r f; do
            base="$(basename "$f")"
            [ "$base" = "$DNN_DEFAULT_MODEL" ] && continue
            files+=("$base")
        done < <(find "$DNN_MODEL_DIR" -maxdepth 1 -name '*.pt' -type f | sort)
    fi

    if [ ${#files[@]} -eq 0 ]; then
        echo "警告: 在 $DNN_MODEL_DIR 没找到任何 .pt 文件，使用 RL_controller_torch.py 内置默认。"
        DNN_MODEL=""
        return
    fi

    echo ""
    echo "请选择 DNN 模型文件 (Select DNN model file):"
    local i=1
    for f in "${files[@]}"; do
        if [ "$f" = "$DNN_DEFAULT_MODEL" ]; then
            echo "  $i) $f   [默认 default — 当前在用 / current]"
        else
            echo "  $i) $f"
        fi
        i=$((i + 1))
    done
    read -rp "输入编号 [1-${#files[@]}] (默认 1 = $DNN_DEFAULT_MODEL): " mchoice
    mchoice=${mchoice:-1}
    if ! [[ "$mchoice" =~ ^[0-9]+$ ]] || (( mchoice < 1 || mchoice > ${#files[@]} )); then
        echo "无效选择，使用默认 $DNN_DEFAULT_MODEL"
        DNN_MODEL="$DNN_DEFAULT_MODEL"
    else
        DNN_MODEL="${files[$((mchoice - 1))]}"
    fi
}

_normalize_bin01() {
    local v="$1"
    if [ "$v" = "0" ] || [ "$v" = "1" ]; then
        echo "$v"
    else
        echo ""
    fi
}

pick_dnn_zm_switches() {
    local azm tzm
    echo ""
    read -rp "DNN torque zero-mean? [0/1] (默认 0): " tzm
    tzm=${tzm:-0}
    tzm=$(_normalize_bin01 "$tzm")
    if [ -z "$tzm" ]; then
        echo "无效输入，使用默认 0"
        tzm=0
    fi

    read -rp "DNN angle zero-mean? [0/1] (默认 0): " azm
    azm=${azm:-0}
    azm=$(_normalize_bin01 "$azm")
    if [ -z "$azm" ]; then
        echo "无效输入，使用默认 0"
        azm=0
    fi

    DNN_ANGLE_ZM="$azm"
    DNN_TORQUE_ZM="$tzm"
}

if [ -n "$1" ]; then
    NN="$1"
    # validate nn type
    valid=0
    for nn in "${NN_CHOICES[@]}"; do
        if [ "$nn" = "$NN" ]; then valid=1; break; fi
    done
    if [ "$valid" -ne 1 ]; then
        echo "未知 nn 类型: $NN"
        echo "可选: ${NN_CHOICES[*]}"
        exit 1
    fi
    # optional positional args when NN=dnn:
    #   $2 model, $3 torque_zm(0/1), $4 angle_zm(0/1)
    if [ "$NN" = "dnn" ] && [ -n "$2" ]; then
        DNN_MODEL="$2"
    fi
    if [ "$NN" = "dnn" ] && [ -n "$3" ]; then
        DNN_TORQUE_ZM="$(_normalize_bin01 "$3")"
    fi
    if [ "$NN" = "dnn" ] && [ -n "$4" ]; then
        DNN_ANGLE_ZM="$(_normalize_bin01 "$4")"
    fi
else
    pick_nn
fi

if [ "$NN" = "dnn" ]; then
    if [ -z "$DNN_MODEL" ]; then
        pick_dnn_model
    fi
    if [ -z "$DNN_ANGLE_ZM" ] || [ -z "$DNN_TORQUE_ZM" ]; then
        pick_dnn_zm_switches
    fi
fi

echo ""
if [ "$NN" = "dnn" ]; then
    if [ -n "$DNN_MODEL" ]; then
        echo "启动 RL controller，nn = $NN, dnn_model = $DNN_MODEL"
    else
        echo "启动 RL controller，nn = $NN, dnn_model = (默认 $DNN_DEFAULT_MODEL)"
    fi
    echo "DNN torque_zm=$DNN_TORQUE_ZM, angle_zm=$DNN_ANGLE_ZM"
else
    echo "启动 RL controller，nn = $NN"
fi

source ~/venvs/pytorch-env/bin/activate
cd "$SCRIPT_DIR"
cmd=(python RL_controller_torch.py --nn "$NN")
if [ "$NN" = "dnn" ]; then
    if [ -n "$DNN_MODEL" ]; then
        cmd+=(--dnn-model "$DNN_MODEL")
    fi
    if [ -n "$DNN_ANGLE_ZM" ]; then
        cmd+=(--dnn-angle-zm "$DNN_ANGLE_ZM")
    fi
    if [ -n "$DNN_TORQUE_ZM" ]; then
        cmd+=(--dnn-torque-zm "$DNN_TORQUE_ZM")
    fi
fi
"${cmd[@]}"
