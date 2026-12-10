"""Cinnamon eklenti listesini (org.cinnamon enabled-extensions) yonetir."""
from __future__ import annotations

from gi.repository import Gio

from . import paths


def _settings() -> Gio.Settings:
    return Gio.Settings.new("org.cinnamon")


def is_enabled() -> bool:
    return paths.UUID in _settings().get_strv("enabled-extensions")


def set_enabled(flag: bool) -> bool:
    """Eklentiyi listeye ekler/cikarir. Degisiklik olduysa True doner."""
    settings = _settings()
    current = list(settings.get_strv("enabled-extensions"))
    if flag and paths.UUID not in current:
        settings.set_strv("enabled-extensions", current + [paths.UUID])
    elif not flag and paths.UUID in current:
        settings.set_strv("enabled-extensions", [x for x in current if x != paths.UUID])
    else:
        return False
    Gio.Settings.sync()
    return True


def status() -> dict:
    """{'source': 'kullanici'|'paket'|'yok', 'enabled': bool, 'path': str|None}"""
    found = paths.installed_extension()
    return {"source": paths.install_source(),
            "enabled": is_enabled(),
            "path": str(found) if found else None}
