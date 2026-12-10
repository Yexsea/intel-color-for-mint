"""Calisan Cinnamon oturumuna efekti uygular (org.Cinnamon.Eval uzerinden).

Efekt, aktorun uzerinde 'intel-color' adiyla durur; var olani bulmak icin
Clutter'in get_effect() cagrisi kullanilir. Boylece efekti kim takmis olursa
olsun (eklenti ya da bu arac) ayni uniform guncellenir, yeniden kurulmaz.
"""
from __future__ import annotations

import json

from gi.repository import Gio, GLib

from . import paths

EFFECT_NAME = "intel-color"

_APPLY_JS = r"""(function () {
  var M = imports.ui.main, Clutter = imports.gi.Clutter;
  var NAME = '__NAME__';
  var sat = __SAT__, guard = __GUARD__, enabled = __ENABLED__;
  var targets = [M.uiGroup, global.top_window_group];

  function detach() {
    targets.forEach(function (a) { try { a.remove_effect_by_name(NAME); } catch (e) {} });
  }

  if (!enabled || sat <= 1.0005) { detach(); return 'kapali'; }

  var existing = targets.map(function (a) { return a.get_effect(NAME); });
  if (existing.every(function (e) { return !!e; })) {
    try {
      existing.forEach(function (e) {
        e.set_uniform_value('sat', sat);
        e.set_uniform_value('guard', guard);
        try { e.queue_repaint(); } catch (err) {}
      });
      return 'guncellendi';
    } catch (err) { detach(); }
  }

  detach();
  var src = __SRC__;
  try {
    targets.forEach(function (a) {
      var e = new Clutter.ShaderEffect({ shader_type: Clutter.ShaderType.FRAGMENT_SHADER });
      e.set_shader_source(src);
      e.set_uniform_value('tex', 0);
      e.set_uniform_value('sat', sat);
      e.set_uniform_value('guard', guard);
      a.add_effect_with_name(NAME, e);
    });
  } catch (err) {
    detach();
    return 'HATA: ' + err;
  }
  return 'takildi';
})()"""

_STATE_JS = r"""(function () {
  var M = imports.ui.main;
  return { live: !!M.uiGroup.get_effect('__NAME__'),
           top:  !!global.top_window_group.get_effect('__NAME__') };
})()"""


class SessionError(RuntimeError):
    pass


def _eval(js: str):
    """Eval sonucu her zaman JSON'dur (Cinnamon JSON.stringify uygular)."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        res = bus.call_sync("org.Cinnamon", "/org/Cinnamon", "org.Cinnamon", "Eval",
                            GLib.Variant("(s)", (js,)), GLib.VariantType("(bs)"),
                            Gio.DBusCallFlags.NONE, 10000, None)
    except GLib.Error as exc:
        raise SessionError(f"Cinnamon'a ulasilamadi: {exc.message}") from exc

    ok, out = res.unpack()
    if not ok:
        raise SessionError(f"Cinnamon icinde hata: {out}")
    if not out:
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError as exc:
        raise SessionError(f"beklenmeyen yanit: {out[:120]}") from exc


def _nonint(x: float) -> float:
    # tam sayilar DBus'ta int olarak marshal edilir, GLSL float uniform'u reddeder
    return x + 1e-4 if abs(x - round(x)) < 1e-6 else float(x)


def apply(cfg: dict) -> str:
    js = (_APPLY_JS.replace("__NAME__", EFFECT_NAME)
                   .replace("__SAT__", repr(_nonint(cfg["saturation"])))
                   .replace("__GUARD__", repr(_nonint(cfg["guard"])))
                   .replace("__ENABLED__", "true" if cfg["enabled"] else "false")
                   .replace("__SRC__", json.dumps(paths.shader().read_text(encoding="utf-8"))))
    result = _eval(js)
    if isinstance(result, str) and result.startswith("HATA"):
        raise SessionError(result)
    return str(result)


def state() -> dict:
    out = _eval(_STATE_JS.replace("__NAME__", EFFECT_NAME))
    return out if isinstance(out, dict) else {"live": False, "top": False}


def restart_cinnamon() -> None:
    """Cinnamon'u yeniden baslatir (pencereler kapanmaz, sadece kabuk yenilenir)."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.call_sync("org.Cinnamon", "/org/Cinnamon", "org.Cinnamon", "RestartCinnamon",
                      GLib.Variant("(b)", (True,)), None,
                      Gio.DBusCallFlags.NONE, 10000, None)
    except GLib.Error as exc:
        raise SessionError(f"yeniden baslatilamadi: {exc.message}") from exc
