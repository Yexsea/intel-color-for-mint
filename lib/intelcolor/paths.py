"""Dosya yollari — depodan calistirildiginda da, apt ile kurulmus halde de ayni API.

Arama sirasi: kullanici kurulumu -> sistem (paket) kurulumu -> depo dizini.
"""
from __future__ import annotations

import os
import pathlib

UUID = "intel-color@yexsea"

CHECKOUT_ROOT = pathlib.Path(__file__).resolve().parents[2]
SYSTEM_EXTENSION = pathlib.Path("/usr/share/cinnamon/extensions") / UUID

_PKG_DIR = pathlib.Path(__file__).resolve().parent.parent   # .../lib/intel-color-for-mint


def prefix_extension() -> pathlib.Path | None:
    """Paket kurulumunda kutuphanenin yanindaki veri dizini.

    <prefix>/lib/intel-color-for-mint/intelcolor -> <prefix>/share/cinnamon/extensions/UUID
    Boylece paket /usr'a da, bir test dizinine de acilsa calisir.
    """
    if _PKG_DIR.name == "intel-color-for-mint" and _PKG_DIR.parent.name == "lib":
        return _PKG_DIR.parent.parent / "share" / "cinnamon" / "extensions" / UUID
    return None


def _xdg(var: str, default: str) -> pathlib.Path:
    base = os.environ.get(var)
    return pathlib.Path(base) if base else (pathlib.Path.home() / default)


def user_extension() -> pathlib.Path:
    return _xdg("XDG_DATA_HOME", ".local/share") / "cinnamon" / "extensions" / UUID


def checkout_extension() -> pathlib.Path:
    return CHECKOUT_ROOT / UUID


def running_from_checkout() -> bool:
    """Depo agacindan mi calisiyoruz (install.sh ve eklenti kaynagi yaninda mi)."""
    return (CHECKOUT_ROOT / "install.sh").is_file() and checkout_extension().is_dir()


def installed_extension() -> pathlib.Path | None:
    """Cinnamon'un yukleyebilecegi kurulu eklenti dizini; yoksa None."""
    for path in (user_extension(), prefix_extension(), SYSTEM_EXTENSION):
        if path is not None and path.exists():
            return path
    return None


def install_source() -> str:
    """'kullanici' (install.sh), 'paket' (apt) ya da 'yok'."""
    if user_extension().exists():
        return "kullanici"
    prefix = prefix_extension()
    if (prefix is not None and prefix.exists()) or SYSTEM_EXTENSION.exists():
        return "paket"
    return "yok"


def shader() -> pathlib.Path:
    """vibrance.glsl — once kurulu eklentiden, yoksa depodan."""
    for base in (installed_extension(), checkout_extension()):
        if base is None:
            continue
        candidate = base / "shaders" / "vibrance.glsl"
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("vibrance.glsl bulunamadi")
