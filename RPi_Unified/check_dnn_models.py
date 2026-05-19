#!/usr/bin/env python3
"""Summarize and compare DNN .pt files in models/dnn.

The RPi DNN runtime loads only the policy tensors named p_fc*. This tool also
hashes all tensor parameters so saved checkpoints can be compared exactly.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

LINEAR_NAME_RE = re.compile(
    r"^(?P<group>.*?)(?:[_\.]?fc|[_\.]?linear)(?P<index>\d+)$",
    re.IGNORECASE,
)

@dataclass
class LinearLayerSummary:
    name: str
    group: str
    index: int
    input_dim: int
    output_dim: int
    weight_shape: Tuple[int, ...]
    bias_shape: Optional[Tuple[int, ...]]
    weight_key: str
    bias_key: Optional[str]

@dataclass
class ArchitectureSummary:
    group: str
    dims: List[int]
    layers: List[LinearLayerSummary]

@dataclass
class ModelSummary:
    file: str
    path: str
    file_sha256: str
    tensor_count: int
    total_parameters: int
    state_keys: List[str]
    architectures: List[ArchitectureSummary]
    all_tensor_sha256: str
    policy_tensor_sha256: Optional[str]
    policy_tensor_count: int
    error: Optional[str] = None

def parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    default_model_dir = Path(__file__).resolve().parent / "models" / "dnn"
    parser = argparse.ArgumentParser(
        description=(
            "Compare every .pt file in RPi_Unified/models/dnn and summarize "
            "linear layer dimensions."
        )
    )
    parser.add_argument(
        "--model-dir",
        type=Path,
        default=default_model_dir,
        help="Directory containing DNN .pt files. Default: %(default)s",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Search for .pt files recursively under --model-dir.",
    )
    parser.add_argument(
        "--json",
        type=Path,
        default=None,
        help="Optional path to write the full report as JSON.",
    )
    parser.add_argument(
        "--allow-unsafe-pickle",
        action="store_true",
        help=(
            "Allow torch.load(..., weights_only=False) if weights_only loading "
            "fails. Only use this for trusted model files."
        ),
    )
    return parser.parse_args(argv)

def import_torch() -> Any:
    try:
        import torch
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "PyTorch is required to inspect .pt model parameters. "
            "Activate the RPi PyTorch environment, then run this script again."
        ) from exc
    return torch

def load_torch_object(torch: Any, path: Path, allow_unsafe_pickle: bool) -> Any:
    try:
        return torch.load(path, map_location="cpu", weights_only=True)
    except TypeError:

        return torch.load(path, map_location="cpu")
    except Exception as exc:
        if allow_unsafe_pickle:
            return torch.load(path, map_location="cpu", weights_only=False)
        raise RuntimeError(
            "weights_only loading failed. If this is a trusted full-object "
            "checkpoint, rerun with --allow-unsafe-pickle."
        ) from exc

def is_tensor_like(value: Any) -> bool:
    return hasattr(value, "shape") and hasattr(value, "detach") and hasattr(value, "numel")

def extract_state_dict(obj: Any) -> Mapping[str, Any]:
    if hasattr(obj, "state_dict") and callable(obj.state_dict):
        return obj.state_dict()

    if not isinstance(obj, Mapping):
        raise TypeError(f"loaded object is {type(obj).__name__}, not a state_dict")

    if any(is_tensor_like(value) for value in obj.values()):
        return obj

    for key in ("state_dict", "model_state_dict", "policy", "network", "model"):
        value = obj.get(key)
        if isinstance(value, Mapping) and any(is_tensor_like(v) for v in value.values()):
            return value
        if hasattr(value, "state_dict") and callable(value.state_dict):
            return value.state_dict()

    raise TypeError("could not find tensor parameters in loaded object")

def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

def tensor_bytes(tensor: Any) -> bytes:
    cpu_tensor = tensor.detach().cpu().contiguous()
    try:
        return cpu_tensor.numpy().tobytes(order="C")
    except (TypeError, RuntimeError):

        return bytes(cpu_tensor.untyped_storage())

def hash_tensors(state_dict: Mapping[str, Any], keys: Optional[Iterable[str]] = None) -> str:
    selected_keys = list(keys) if keys is not None else list(state_dict.keys())
    selected_keys = sorted(key for key in selected_keys if is_tensor_like(state_dict[key]))

    digest = hashlib.sha256()
    for key in selected_keys:
        tensor = state_dict[key]
        digest.update(key.encode("utf-8"))
        digest.update(b"\0")
        digest.update(str(tuple(tensor.shape)).encode("ascii"))
        digest.update(b"\0")
        digest.update(str(tensor.dtype).encode("ascii"))
        digest.update(b"\0")
        digest.update(tensor_bytes(tensor))
        digest.update(b"\0")
    return digest.hexdigest()

def natural_key(value: str) -> List[Any]:
    parts = re.split(r"(\d+)", value)
    return [int(part) if part.isdigit() else part.lower() for part in parts]

def split_layer_name(layer_name: str) -> Tuple[str, int]:
    match = LINEAR_NAME_RE.match(layer_name)
    if not match:
        return "model", 0
    group = match.group("group").rstrip("_.") or "model"
    return group, int(match.group("index"))

def summarize_architectures(state_dict: Mapping[str, Any]) -> List[ArchitectureSummary]:
    layers_by_group: Dict[str, List[LinearLayerSummary]] = collections.defaultdict(list)

    for key, tensor in state_dict.items():
        if not key.endswith(".weight") or not is_tensor_like(tensor) or len(tuple(tensor.shape)) != 2:
            continue

        layer_name = key[: -len(".weight")]
        group, index = split_layer_name(layer_name)
        weight_shape = tuple(int(dim) for dim in tensor.shape)
        output_dim, input_dim = weight_shape
        bias_key = f"{layer_name}.bias"
        bias = state_dict.get(bias_key)
        bias_shape = tuple(int(dim) for dim in bias.shape) if is_tensor_like(bias) else None

        layers_by_group[group].append(
            LinearLayerSummary(
                name=layer_name,
                group=group,
                index=index,
                input_dim=input_dim,
                output_dim=output_dim,
                weight_shape=weight_shape,
                bias_shape=bias_shape,
                weight_key=key,
                bias_key=bias_key if bias_shape is not None else None,
            )
        )

    summaries: List[ArchitectureSummary] = []
    for group, layers in layers_by_group.items():
        layers.sort(key=lambda layer: (layer.index, natural_key(layer.name)))
        dims = [layers[0].input_dim] + [layer.output_dim for layer in layers]
        summaries.append(ArchitectureSummary(group=group, dims=dims, layers=layers))

    summaries.sort(key=lambda item: natural_key(item.group))
    return summaries

def summarize_model(torch: Any, path: Path, allow_unsafe_pickle: bool) -> ModelSummary:
    obj = load_torch_object(torch, path, allow_unsafe_pickle)
    state_dict = extract_state_dict(obj)
    tensor_keys = sorted(key for key, value in state_dict.items() if is_tensor_like(value))
    policy_keys = [key for key in tensor_keys if key.startswith("p_")]
    total_parameters = sum(int(state_dict[key].numel()) for key in tensor_keys)

    return ModelSummary(
        file=path.name,
        path=str(path),
        file_sha256=file_sha256(path),
        tensor_count=len(tensor_keys),
        total_parameters=total_parameters,
        state_keys=tensor_keys,
        architectures=summarize_architectures(state_dict),
        all_tensor_sha256=hash_tensors(state_dict, tensor_keys),
        policy_tensor_sha256=hash_tensors(state_dict, policy_keys) if policy_keys else None,
        policy_tensor_count=len(policy_keys),
    )

def format_dims(dims: Sequence[int]) -> str:
    return " -> ".join(str(dim) for dim in dims)

def arch_text(model: ModelSummary, groups: Optional[Iterable[str]] = None) -> str:
    wanted = set(groups) if groups is not None else None
    parts = []
    for arch in model.architectures:
        if wanted is not None and arch.group not in wanted:
            continue
        parts.append(f"{arch.group}: {format_dims(arch.dims)}")
    return "; ".join(parts) if parts else "-"

def print_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> None:
    widths = [len(header) for header in headers]
    for row in rows:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], len(value))

    def fmt(row: Sequence[str]) -> str:
        return "  ".join(value.ljust(widths[index]) for index, value in enumerate(row))

    print(fmt(headers))
    print(fmt(["-" * width for width in widths]))
    for row in rows:
        print(fmt(row))

def group_duplicates(models: Sequence[ModelSummary], attr_name: str) -> List[List[str]]:
    by_hash: Dict[str, List[str]] = collections.defaultdict(list)
    for model in models:
        digest = getattr(model, attr_name)
        if digest:
            by_hash[digest].append(model.file)
    return [sorted(files, key=natural_key) for files in by_hash.values() if len(files) > 1]

def print_duplicate_groups(title: str, groups: Sequence[Sequence[str]]) -> None:
    print()
    print(title)
    if not groups:
        print("  none")
        return
    for index, files in enumerate(groups, start=1):
        print(f"  {index}. " + " == ".join(files))

def print_layer_details(models: Sequence[ModelSummary]) -> None:
    print()
    print("Layer dimensions")
    for model in models:
        print(f"  {model.file}")
        for arch in model.architectures:
            hidden = arch.dims[1:-1]
            hidden_text = ", ".join(str(dim) for dim in hidden) if hidden else "-"
            print(
                f"    {arch.group}: input={arch.dims[0]}, "
                f"hidden=[{hidden_text}], output={arch.dims[-1]}"
            )
            for layer in arch.layers:
                bias_text = f", bias={layer.bias_shape}" if layer.bias_shape else ""
                print(
                    f"      {layer.name}: {layer.input_dim} -> {layer.output_dim} "
                    f"(weight={layer.weight_shape}{bias_text})"
                )

def write_json(path: Path, models: Sequence[ModelSummary], errors: Sequence[Dict[str, str]]) -> None:
    report = {
        "models": [asdict(model) for model in models],
        "errors": list(errors),
        "duplicate_groups": {
            "all_tensors": group_duplicates(models, "all_tensor_sha256"),
            "policy_p_tensors": group_duplicates(models, "policy_tensor_sha256"),
            "file_bytes": group_duplicates(models, "file_sha256"),
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2), encoding="utf-8")

def find_model_files(model_dir: Path, recursive: bool) -> List[Path]:
    pattern = "**/*.pt" if recursive else "*.pt"
    return sorted((path for path in model_dir.glob(pattern) if path.is_file()), key=lambda p: natural_key(p.name))

def main(argv: Optional[Sequence[str]] = None) -> int:
    args = parse_args(argv)
    model_dir = args.model_dir.resolve()
    if not model_dir.exists():
        print(f"ERROR: model directory does not exist: {model_dir}", file=sys.stderr)
        return 1

    try:
        torch = import_torch()
    except RuntimeError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    model_files = find_model_files(model_dir, args.recursive)
    if not model_files:
        print(f"No .pt files found in {model_dir}")
        return 0

    models: List[ModelSummary] = []
    errors: List[Dict[str, str]] = []
    for path in model_files:
        try:
            models.append(summarize_model(torch, path, args.allow_unsafe_pickle))
        except Exception as exc:
            errors.append({"file": path.name, "error": str(exc)})

    print(f"DNN model directory: {model_dir}")
    print(f"Loaded models: {len(models)} / {len(model_files)}")

    if models:
        rows = []
        for model in models:
            rows.append(
                [
                    model.file,
                    arch_text(model, groups=("p",)),
                    arch_text(model, groups=(group.group for group in model.architectures if group.group != "p")),
                    str(model.tensor_count),
                    str(model.total_parameters),
                    model.all_tensor_sha256[:12],
                    (model.policy_tensor_sha256 or "-")[:12],
                ]
            )
        print()
        print_table(
            headers=(
                "file",
                "policy p_* dims",
                "other dims",
                "tensors",
                "params",
                "all_hash",
                "p_hash",
            ),
            rows=rows,
        )

        print_layer_details(models)
        print_duplicate_groups(
            "Exact duplicate groups: all tensor parameters",
            group_duplicates(models, "all_tensor_sha256"),
        )
        print_duplicate_groups(
            "Exact duplicate groups: runtime policy tensors only (p_*)",
            group_duplicates(models, "policy_tensor_sha256"),
        )
        print_duplicate_groups(
            "Exact duplicate groups: raw .pt file bytes",
            group_duplicates(models, "file_sha256"),
        )

    if errors:
        print()
        print("Load errors")
        for item in errors:
            print(f"  {item['file']}: {item['error']}")

    if args.json:
        write_json(args.json.resolve(), models, errors)
        print()
        print(f"JSON report written: {args.json.resolve()}")

    return 1 if errors and not models else 0

if __name__ == "__main__":
    raise SystemExit(main())
