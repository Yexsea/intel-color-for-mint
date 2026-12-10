#!/usr/bin/env bash
# Intel Color for Mint — kaldirma.  --purge ayar dosyasini da siler.
set -euo pipefail

UUID="intel-color@yexsea"
EXT_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/cinnamon/extensions"
BIN_DIR="$HOME/.local/bin"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
CFG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/intel-color"

# 1) efekti hemen sok (ekran eski haline doner)
python3 - <<'PY' || true
from gi.repository import Gio, GLib
js = """(function(){
  var M = imports.ui.main, NAME='intel-color';
  var list = [M.uiGroup, global.top_window_group];
  if (global._intelColor && global._intelColor.targets) list = list.concat(global._intelColor.targets);
  list.forEach(function(a){ try { a.remove_effect_by_name(NAME); } catch(e){} });
  global._intelColor = null;
  return 'sokuldu';
})()"""
try:
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    bus.call_sync("org.Cinnamon", "/org/Cinnamon", "org.Cinnamon", "Eval",
                  GLib.Variant("(s)", (js,)), GLib.VariantType("(bs)"),
                  Gio.DBusCallFlags.NONE, 5000, None)
    print("efekt sokuldu")
except GLib.Error as e:
    print("Cinnamon'a ulasilamadi (zararsiz):", e.message)
PY

# 2) eklentiyi devre disi birak
python3 - "$UUID" <<'PY'
import sys
from gi.repository import Gio
uuid = sys.argv[1]
s = Gio.Settings.new("org.cinnamon")
cur = [x for x in s.get_strv("enabled-extensions") if x != uuid]
s.set_strv("enabled-extensions", cur)
Gio.Settings.sync()
print("eklenti devre disi")
PY

rm -f "$EXT_DIR/$UUID" "$BIN_DIR/intel-color" "$BIN_DIR/intel-color-gui" \
      "$APP_DIR/intel-color.desktop" "$ICON_DIR/intel-color.svg"
echo "baglantilar kaldirildi"

if [ "${1:-}" = "--purge" ]; then
    rm -rf "$CFG_DIR"
    echo "ayar dosyasi silindi: $CFG_DIR"
else
    echo "ayar dosyasi korundu: $CFG_DIR  (silmek icin: ./uninstall.sh --purge)"
fi
echo "Kaldirma tamam. Depo dizini oldugu gibi duruyor."
