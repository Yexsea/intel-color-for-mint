#!/usr/bin/env bash
# Intel Color for Mint — kalici kurulum (sudo gerektirmez, tamami kullanici dizininde)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
UUID="intel-color@yexsea"
EXT_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/cinnamon/extensions"
BIN_DIR="$HOME/.local/bin"
APP_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/scalable/apps"
CFG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/intel-color"

mkdir -p "$EXT_DIR" "$BIN_DIR" "$APP_DIR" "$ICON_DIR" "$CFG_DIR"

# 1) eklenti
ln -sfn "$ROOT/$UUID" "$EXT_DIR/$UUID"
echo "eklenti baglandi: $EXT_DIR/$UUID"

# 2) komutlar
ln -sfn "$ROOT/bin/intel-color"     "$BIN_DIR/intel-color"
ln -sfn "$ROOT/bin/intel-color-gui" "$BIN_DIR/intel-color-gui"
echo "komutlar baglandi: $BIN_DIR/intel-color, intel-color-gui"

# 3) menu girdisi ve ikon
sed "s|@EXEC@|$ROOT/bin/intel-color-gui|g" "$ROOT/share/intel-color.desktop.in" \
    > "$APP_DIR/intel-color.desktop"
cp -f "$ROOT/share/intel-color.svg" "$ICON_DIR/intel-color.svg"
update-desktop-database "$APP_DIR" 2>/dev/null || true
echo "menu girdisi yazildi: $APP_DIR/intel-color.desktop"

# 4) varsayilan ayar (varsa dokunulmaz)
if [ ! -f "$CFG_DIR/config.json" ]; then
    printf '{\n  "enabled": true,\n  "saturation": 2.8,\n  "guard": 1.0\n}\n' > "$CFG_DIR/config.json"
    echo "varsayilan ayar yazildi: $CFG_DIR/config.json"
fi

# 5) eklentiyi etkinlestir
python3 - "$UUID" <<'PY'
import sys
from gi.repository import Gio
uuid = sys.argv[1]
s = Gio.Settings.new("org.cinnamon")
cur = list(s.get_strv("enabled-extensions"))
if uuid in cur:
    print("eklenti zaten etkin")
else:
    s.set_strv("enabled-extensions", cur + [uuid])
    Gio.Settings.sync()
    print("eklenti etkinlestirildi")
PY

echo
echo "Kurulum tamam. Ayar arayuzu:  intel-color-gui   (ya da menude 'Intel Color')"
echo "Komut satiri:                 intel-color set 2.8 1"
echo "Kisayol:                      Super+G  ac/kapat"
echo "~/.local/bin PATH'te degilse yeni bir terminal acin."
