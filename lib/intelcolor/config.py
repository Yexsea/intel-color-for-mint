"""Ayar dosyasi: ~/.config/intel-color/config.json"""
from __future__ import annotations

import json
import math
import os
import pathlib

DEFAULTS = {"enabled": True, "saturation": 2.8, "guard": 1.0, "hotkey": "<Super>g"}

LIMITS = {"saturation": (1.0, 5.0), "guard": (0.0, 1.0)}


def config_dir() -> pathlib.Path:
    base = os.environ.get("XDG_CONFIG_HOME") or (pathlib.Path.home() / ".config")
    return pathlib.Path(base) / "intel-color"


def config_path() -> pathlib.Path:
    return config_dir() / "config.json"


def extension_installed() -> bool:
    """Kalici kurulum yapilmis mi (kullanici ya da paket kurulumu)."""
    from . import paths
    return paths.installed_extension() is not None


def clamp(key: str, value: float) -> float:
    lo, hi = LIMITS[key]
    try:
        num = float(value)
    except (TypeError, ValueError):
        num = float(DEFAULTS[key])
    if not math.isfinite(num):
        num = float(DEFAULTS[key])
    return max(lo, min(hi, num))


def _normalize_hotkey(value) -> str:
    """Bos string kisayolun kaldirildigi anlamina gelir; gecersiz tipte varsayilana doner."""
    if isinstance(value, str):
        return value.strip()
    return DEFAULTS["hotkey"]


def load() -> dict:
    cfg = dict(DEFAULTS)
    try:
        with config_path().open(encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            for key in cfg:
                if key in data:
                    cfg[key] = data[key]
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    cfg["enabled"] = bool(cfg["enabled"])
    for key in LIMITS:
        cfg[key] = clamp(key, cfg[key])
    cfg["hotkey"] = _normalize_hotkey(cfg["hotkey"])
    return cfg


def save(cfg: dict) -> dict:
    merged = load()
    merged.update({k: v for k, v in cfg.items() if k in DEFAULTS})
    merged["enabled"] = bool(merged["enabled"])
    for key in LIMITS:
        merged[key] = round(clamp(key, merged[key]), 3)
    merged["hotkey"] = _normalize_hotkey(merged["hotkey"])
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as fh:
        json.dump(merged, fh, indent=2)
        fh.write("\n")
    tmp.replace(path)          # atomik: eklenti yarim dosya okumaz
    return merged
