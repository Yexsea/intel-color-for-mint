#!/usr/bin/env bash
# dist/apt/ altinda apt deposu uretir (GitHub Pages ile yayinlanabilir).
#
# Imzalama: GPG_KEY_ID tanimliysa Release imzalanir ve acik anahtar
# dist/apt/intel-color.gpg olarak yazilir. Tanimli degilse depo imzasizdir
# ve istemci tarafinda [trusted=yes] gerekir.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SUITE="${SUITE:-stable}"
OUT="$ROOT/dist/apt"

for tool in dpkg-scanpackages apt-ftparchive; do
    command -v "$tool" >/dev/null || { echo "eksik arac: $tool (apt install dpkg-dev apt-utils)" >&2; exit 1; }
done

shopt -s nullglob
debs=("$ROOT"/dist/*.deb)
if [ ${#debs[@]} -eq 0 ]; then
    "$ROOT/tools/build-deb.sh" >/dev/null
    debs=("$ROOT"/dist/*.deb)
fi

rm -rf "$OUT"
mkdir -p "$OUT/pool/main/i/intel-color-for-mint" \
         "$OUT/dists/$SUITE/main/binary-all" \
         "$OUT/dists/$SUITE/main/binary-amd64"
cp "${debs[@]}" "$OUT/pool/main/i/intel-color-for-mint/"

cd "$OUT"
dpkg-scanpackages --multiversion pool/main > "dists/$SUITE/main/binary-all/Packages" 2>/dev/null
gzip -9kf "dists/$SUITE/main/binary-all/Packages"
cp "dists/$SUITE/main/binary-all/Packages" "dists/$SUITE/main/binary-amd64/Packages"
gzip -9kf "dists/$SUITE/main/binary-amd64/Packages"

apt-ftparchive \
    -o "APT::FTPArchive::Release::Origin=intel-color-for-mint" \
    -o "APT::FTPArchive::Release::Label=Intel Color for Mint" \
    -o "APT::FTPArchive::Release::Suite=$SUITE" \
    -o "APT::FTPArchive::Release::Codename=$SUITE" \
    -o "APT::FTPArchive::Release::Architectures=amd64 all" \
    -o "APT::FTPArchive::Release::Components=main" \
    -o "APT::FTPArchive::Release::Description=Intel Color for Mint apt deposu" \
    release "dists/$SUITE" > "dists/$SUITE/Release.tmp"
mv "dists/$SUITE/Release.tmp" "dists/$SUITE/Release"   # kendini listelemesin diye

if [ -n "${GPG_KEY_ID:-}" ]; then
    GPG_ARGS=(--batch --yes --default-key "$GPG_KEY_ID")
    if [ -n "${APT_GPG_PASSPHRASE:-}" ]; then
        GPG_ARGS+=(--pinentry-mode loopback --passphrase-fd 0)
        printf '%s' "$APT_GPG_PASSPHRASE" | gpg "${GPG_ARGS[@]}" --armor --detach-sign \
            -o "dists/$SUITE/Release.gpg" "dists/$SUITE/Release"
        printf '%s' "$APT_GPG_PASSPHRASE" | gpg "${GPG_ARGS[@]}" --clearsign \
            -o "dists/$SUITE/InRelease" "dists/$SUITE/Release"
    else
        gpg "${GPG_ARGS[@]}" --armor --detach-sign \
            -o "dists/$SUITE/Release.gpg" "dists/$SUITE/Release"
        gpg "${GPG_ARGS[@]}" --clearsign \
            -o "dists/$SUITE/InRelease" "dists/$SUITE/Release"
    fi
    gpg --batch --yes --export "$GPG_KEY_ID" > intel-color.gpg
    echo "depo imzalandi (anahtar: $GPG_KEY_ID)"
else
    echo "UYARI: GPG_KEY_ID yok -> depo imzasiz, istemcide [trusted=yes] gerekir"
fi

# Pages icin basit bir karsilama sayfasi
cat > index.html <<'HTML'
<!doctype html>
<meta charset="utf-8">
<title>Intel Color for Mint — apt deposu</title>
<style>body{font:16px/1.6 system-ui,sans-serif;max-width:46rem;margin:3rem auto;padding:0 1rem}
pre{background:#f4f4f5;padding:1rem;border-radius:.5rem;overflow:auto}</style>
<h1>Intel Color for Mint — apt deposu</h1>
<p>Linux Mint / Cinnamon için masaüstü geneli renk doygunluğu.</p>
<pre><code>curl -fsSL https://REPO_URL/intel-color.gpg | sudo tee /usr/share/keyrings/intel-color.gpg > /dev/null
echo "deb [arch=all signed-by=/usr/share/keyrings/intel-color.gpg] https://REPO_URL stable main" \
  | sudo tee /etc/apt/sources.list.d/intel-color.list
sudo apt update &amp;&amp; sudo apt install intel-color-for-mint</code></pre>
HTML

echo "apt deposu: $OUT"
find "$OUT" -type f | sed "s|$OUT|dist/apt|" | sort
