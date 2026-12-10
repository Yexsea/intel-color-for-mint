#!/usr/bin/env python3
"""Ayar dosyasi (config.py) ve CLI girdi dogrulama testleri."""
from __future__ import annotations

import json
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))

from intelcolor import config  # noqa: E402


def run() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        old_xdg = os.environ.get("XDG_CONFIG_HOME")
        os.environ["XDG_CONFIG_HOME"] = tmp
        try:
            # 1) Dosya yokken varsayilanlar
            cfg = config.load()
            assert cfg == config.DEFAULTS, f"varsayilan hatali: {cfg}"

            # 2) Kisayol kaldirma (bos string korunmali)
            saved = config.save({"hotkey": ""})
            assert saved["hotkey"] == "", f"save bos kisayolu bozdu: {saved}"
            reloaded = config.load()
            assert reloaded["hotkey"] == "", f"load bos kisayolu bozdu: {reloaded}"

            # 3) Bozuk JSON alanlarinda cokmemeli, varsayilana donmeli
            path = config.config_path()
            path.write_text(json.dumps({
                "enabled": True,
                "saturation": "bozuk",
                "guard": None,
                "hotkey": 123,
            }), encoding="utf-8")
            recovered = config.load()
            assert recovered["saturation"] == config.DEFAULTS["saturation"]
            assert recovered["guard"] == config.DEFAULTS["guard"]
            assert recovered["hotkey"] == config.DEFAULTS["hotkey"]

            # 4) CLI gecersiz sayi girisinde temiz cikis (traceback yok)
            env = {**os.environ, "XDG_CONFIG_HOME": tmp}
            proc = subprocess.run(
                [sys.executable, str(ROOT / "bin" / "intel-color"), "set", "abc"],
                capture_output=True, text=True, env=env,
            )
            assert proc.returncode == 2, f"beklenen kod 2, gelen {proc.returncode}"
            assert "Traceback" not in proc.stderr, proc.stderr

            # 5) CLI kisayol kaldirma
            proc = subprocess.run(
                [sys.executable, str(ROOT / "bin" / "intel-color"), "hotkey", "yok"],
                capture_output=True, text=True, env=env,
            )
            assert proc.returncode == 0, proc.stderr
            assert config.load()["hotkey"] == ""
        finally:
            if old_xdg is None:
                os.environ.pop("XDG_CONFIG_HOME", None)
            else:
                os.environ["XDG_CONFIG_HOME"] = old_xdg

    print("tum config/cli testleri gecti")
    return 0


if __name__ == "__main__":
    sys.exit(run())
