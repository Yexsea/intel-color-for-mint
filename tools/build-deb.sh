#!/usr/bin/env bash
# .deb uretir. Harici paketleme araci gerektirmez: yalnizca dpkg-deb kullanir.
# Kullanim: ./tools/build-deb.sh [surum]     Cikti: dist/intel-color-for-mint_<surum>_all.deb
set -euo pipefail
umask 0022

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UUID="intel-color@yexsea"
PKG="intel-color-for-mint"

VERSION="${1:-$(python3 - "$ROOT" <<'PY'
import pathlib, re, sys
text = (pathlib.Path(sys.argv[1]) / "lib" / "intelcolor" / "__init__.py").read_text()
print(re.search(r'__version__ = "([^"]+)"', text).group(1))
PY
)}"

BUILD="$ROOT/dist/build-$VERSION"
OUT="$ROOT/dist/${PKG}_${VERSION}_all.deb"
rm -rf "$BUILD"
mkdir -p "$BUILD/DEBIAN" "$ROOT/dist"

# ---- dosyalar ----
install -D -m 0755 "$ROOT/bin/intel-color"     "$BUILD/usr/bin/intel-color"
install -D -m 0755 "$ROOT/bin/intel-color-gui" "$BUILD/usr/bin/intel-color-gui"

install -d -m 0755 "$BUILD/usr/lib/$PKG/intelcolor"
install -m 0644 "$ROOT"/lib/intelcolor/*.py "$BUILD/usr/lib/$PKG/intelcolor/"

install -d -m 0755 "$BUILD/usr/share/cinnamon/extensions/$UUID/shaders"
install -m 0644 "$ROOT/$UUID/metadata.json" "$ROOT/$UUID/extension.js" \
                "$BUILD/usr/share/cinnamon/extensions/$UUID/"
install -m 0644 "$ROOT/$UUID/shaders/vibrance.glsl" \
                "$BUILD/usr/share/cinnamon/extensions/$UUID/shaders/"

install -d -m 0755 "$BUILD/usr/share/applications"
sed 's|@EXEC@|/usr/bin/intel-color-gui|g' "$ROOT/share/intel-color.desktop.in" \
    > "$BUILD/usr/share/applications/intel-color.desktop"
chmod 0644 "$BUILD/usr/share/applications/intel-color.desktop"

install -D -m 0644 "$ROOT/share/intel-color.svg" \
    "$BUILD/usr/share/icons/hicolor/scalable/apps/intel-color.svg"

install -D -m 0644 "$ROOT/packaging/deb/copyright" "$BUILD/usr/share/doc/$PKG/copyright"
install -D -m 0644 "$ROOT/README.md"               "$BUILD/usr/share/doc/$PKG/README.md"

# changelog.Debian.gz (Debian politikasi ister)
python3 - "$ROOT" "$BUILD" "$PKG" "$VERSION" <<'PY'
import gzip, pathlib, subprocess, sys
root, build, pkg, version = (pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]),
                             sys.argv[3], sys.argv[4])
src = root / "CHANGELOG.md"
notes = src.read_text(encoding="utf-8").strip() if src.exists() else "* Ilk surum."
lines = [ln.strip("# ").strip() for ln in notes.splitlines() if ln.strip().startswith(("-", "*"))]
body = "\n".join("  " + (ln if ln.startswith("*") else "* " + ln.lstrip("- ")) for ln in lines) \
       or "  * Ilk surum."
date = subprocess.run(["date", "-R"], capture_output=True, text=True).stdout.strip()
entry = (f"{pkg} ({version}) stable; urgency=medium\n\n{body}\n\n"
         f" -- Yexsea <yemrem9@gmail.com>  {date}\n")
out = build / "usr/share/doc" / pkg / "changelog.Debian.gz"
out.parent.mkdir(parents=True, exist_ok=True)
with gzip.GzipFile(out, "wb", mtime=0) as fh:
    fh.write(entry.encode("utf-8"))
out.chmod(0o644)
PY

# ---- kontrol dosyalari ----
sed "s|@VERSION@|$VERSION|g" "$ROOT/packaging/deb/control.in" > "$BUILD/DEBIAN/control"
install -m 0755 "$ROOT/packaging/deb/postinst" "$BUILD/DEBIAN/postinst"
install -m 0755 "$ROOT/packaging/deb/postrm"   "$BUILD/DEBIAN/postrm"

( cd "$BUILD" && find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums )
chmod 0644 "$BUILD/DEBIAN/md5sums"

# ---- paketle ----
fakeroot dpkg-deb --build --root-owner-group "$BUILD" "$OUT" >/dev/null
rm -rf "$BUILD"

echo "paket: $OUT"
dpkg-deb --info "$OUT" | sed -n '2,8p'
echo "icerik:"
dpkg-deb --contents "$OUT" | awk '{print "  " $6, $7, $8}' | grep -v '/$'
