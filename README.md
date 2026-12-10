# Intel Color for Mint

Linux Mint / Cinnamon için masaüstü geneli **renk doygunluğu (vibrance)** ayarı — Windows'taki
Intel Arc Control / Graphics Command Center doygunluk kaydırıcısının Linux karşılığı.
Arayüzü, komut satırı ve `Super+G` kısayolu var.

![Intel Color for Mint arayüzü](docs/arayuz.png)

## Neden gerekli

Windows'ta Intel'in sürücüsü doygunluğu ekran hattındaki renk dönüşüm matrisine (CTM) yazar.
Linux'ta bu yol X11 üzerinde **kapalıdır**. Bir Raptor Lake dizüstünde ölçülen durum:

| Kontrol | Durum |
|---|---|
| `xrandr --prop` → dahili panel (`eDP-1`, i915) | **CTM özelliği yok** — X11'in `modesetting` sürücüsü i915 pipe'ının CTM'ini RandR'a açmıyor |
| `xrandr --prop` → NVIDIA'ya bağlı çıkışlar | CTM var (harici monitörde `vibrant-cli` çalışır) |
| `nvidia-settings` Digital Vibrance | Dahili panel Intel'e bağlı olduğu için etkisiz |
| ICC / `xgamma` / `xcalib` / colord | Yalnızca kanal eğrisi (gamma) — doygunluk değiştirmez |
| `ddcutil` altı eksen doygunluk | Dahili panelde DDC/CI yok |

Geriye tek gerçek yol kalıyor: doygunluğu **ekran derleyicisinde (muffin) bir GLSL shader ile**
uygulamak. Bu proje onu yapıyor.

## Nasıl çalışıyor

Cinnamon eklentisi, `Main.uiGroup` ve `global.top_window_group` aktörlerine birer fragment
shader takar. `Main.uiGroup` masaüstü duvar kağıdını, pencereleri, paneli ve menüleri zaten
kapsıyor; `top_window_group` sahnenin ayrı bir çocuğu olduğu için ikinci efekt ona gider —
yani kare başına **iki** tam ekran geçişi, gereksiz üçüncüsü yok.

Shader düz bir doygunluk matrisi değil, iki önemli ayrıntısı var:

1. **Kroma rolloff.** Artış `1 + (sat-1)·(1-kroma)²` ile ölçeklenir: soluk arayüz renkleri tam
   gücü alır, zaten doygun içerik (video, fotoğraf) neredeyse hiç dokunulmaz. `guard = 0`
   verilirse rolloff doğrusallaşır ve davranış Windows'taki düz matrise yaklaşır.
2. **Ton koruyan gamut sıkıştırma.** Bir kanal taşarsa renk kanal bazlı kesilmez; tüm renk
   luma'ya doğru geri çekilir. Kanal bazlı `clamp` tonu kaydırır ve parlak alanları düzleştirir
   — videoda çirkin görünen şey tam olarak budur.

Ölçülen fark (aynı ekran karesi, ImageMagick + numpy ile):

| | doygunluk artışı | kırpılan piksel artışı |
|---|---|---|
| düz doygunluk, kanal clamp, 1.25 | +9.9% | +2.01 puan |
| bu shader, 1.50 | +16.8% | +0.21 puan |

Ayar (`enabled`, `saturation`, `guard`, `hotkey`) `~/.config/intel-color/config.json`
dosyasında tutulur. Eklenti dosyayı `Gio.FileMonitor`
ile izler, arayüz veya komut satırı dosyayı yazdığı anda efekt güncellenir — Cinnamon yeniden
başlatılmaz, efekt yeniden kurulmaz, yalnızca shader uniform'u değişir.

## Kurulum

### 1. apt deposu (önerilen — `apt upgrade` ile güncel kalır)

```sh
curl -fsSL https://yexsea.github.io/intel-color-for-mint/intel-color.gpg \
  | sudo tee /usr/share/keyrings/intel-color.gpg > /dev/null
echo "deb [arch=all signed-by=/usr/share/keyrings/intel-color.gpg] https://yexsea.github.io/intel-color-for-mint stable main" \
  | sudo tee /etc/apt/sources.list.d/intel-color.list
sudo apt update && sudo apt install intel-color-for-mint
```

Güncelleme `sudo apt upgrade` ile, kaldırma `sudo apt remove intel-color-for-mint` ile.
Paket kurulduktan sonra eklenti varsayılan olarak kapalıdır; arayüzdeki **"Oturum açılışında uygula"**
anahtarını açın (ya da `intel-color install` çalıştırın).

### 2. Tek seferlik .deb

[Releases](https://github.com/Yexsea/intel-color-for-mint/releases) sayfasından indirip:

```sh
sudo apt install ./intel-color-for-mint_*_all.deb
```

### 3. Depodan (sudo'suz, kullanıcı kurulumu)

```sh
git clone https://github.com/Yexsea/intel-color-for-mint.git
cd intel-color-for-mint
./install.sh
```

`install.sh` eklentiyi `~/.local/share/cinnamon/extensions/` altına bağlar ve etkinleştirir,
`intel-color` ile `intel-color-gui` komutlarını `~/.local/bin`'e bağlar, menü girdisi ve
ikonu yerleştirir, ayar dosyası yoksa varsayılanı yazar. Kaldırma:

```sh
./uninstall.sh            # ayarı korur
./uninstall.sh --purge    # ayarı da siler
```

## Kullanım

**Arayüz:** menüden "Intel Color" ya da `intel-color-gui`. Her şey tek pencerede:

- açma/kapama anahtarı (başlık çubuğunda)
- doygunluk ve video koruması kaydırıcıları, anlık uygulanır
- hazır ayarlar: Hafif, Canlı, Patlak, Tavan, Düz
- **Kalıcılık bölümü:** kurulum durumunu gösterir, **"Oturum açılışında uygula"** anahtarı,
  kaynak koddan çalışıyorsa "Kalıcı kur" / "Kalıcı kurulumu kaldır" düğmesi, "Cinnamon'u yenile"
  düğmesi, aç/kapat kısayolunu değiştirme (düğmeye bas, yeni tuş bileşimine bas; Backspace
  kaldırır) ve "Varsayılanlara dön"

Kaynak koddan kullanıcı kurulumu ve kaldırma için terminale inmeye gerek yok; arayüzdeki düğme
`install.sh` / `uninstall.sh` betiklerini çalıştırır ve sonucu pencerede gösterir.

**Komut satırı:**

```sh
intel-color                  # durum
intel-color gui              # arayuzu ac
intel-color set 2.8 1        # doygunluk 2.8, koruma 1
intel-color up / down        # ±0.1
intel-color on / off / toggle
intel-color preset canli     # kapali, hafif, canli, patlak, tavan, duz
intel-color hotkey "<Super>g"
intel-color install          # kalici kurulum
intel-color remove           # kaldirma
```

**Kısayol:** varsayılan `Super+G` açar/kapatır; arayüzden değiştirilebilir. Kısayol da
`config.json` içinde tutulur, eklenti dosya değişince yeniden bağlar.

Değerler: doygunluk `1.0`–`5.0` (1.0 = kapalı), koruma `0`–`1`.
Panel ~sRGB ise 1.5–3.0 bandı tatlı nokta; üstünde parlak doygun renkler gamut kenarına
dayanıp düzleşmeye başlar.

## Bilinen sınırlar

- **X11.** Cinnamon'un deneysel Wayland oturumunda test edilmedi.
- **Ekran görüntülerine işler.** Efekt derleyicinin içinde olduğu için `import`, Flameshot vb.
  araçların yakaladığı karede de görünür. Windows'taki sürücü ayarı framebuffer sonrası
  çalıştığı için görünmezdi. Screenshot öncesi `Super+G` ile kapatın.
- **Panelin gamutu tavandır.** Doygunluk artışı renkleri gererek çalışır; panelin
  üretemediği rengi üretmez.
- **Pil.** Kare başına iki tam ekran fragment geçişi. iGPU'da küçük ama ölçülebilir maliyet.
- **Tam ekran bypass.** `org.cinnamon.muffin unredirect-fullscreen-windows` `true` ise tam
  ekran pencereler derleyiciyi atlar ve efekt onlara işlemez. Mint'te varsayılan `false`;
  bu proje bu ayara dokunmaz.

## Geliştirme

```sh
python3 tests/test_grade.py      # shader matematiginin offline dogrulamasi
./tools/build-deb.sh             # dist/intel-color-for-mint_<surum>_all.deb
./tools/build-apt-repo.sh        # dist/apt/ (GitHub Pages ile yayinlanabilir depo)
```

`tests/test_grade.py` içindeki `grade()`, `intel-color@yexsea/shaders/vibrance.glsl`
dosyasının birebir Python ikizidir: nötr renklerin bozulmadığını, çıktının gamut içinde
kaldığını, ton kaymasının 1.5 derecenin altında olduğunu ve korumanın doygun içeriği
gerçekten koruduğunu doğrular. Shader'ı değiştirirken ikisini birlikte güncelleyin.

`build-deb.sh` yalnızca `dpkg-deb` ve `fakeroot` kullanır; debhelper gerektirmez.
`build-apt-repo.sh` için ek olarak `dpkg-dev` ve `apt-utils` gerekir. `GPG_KEY_ID`
tanımlıysa depo imzalanır ve açık anahtar `dist/apt/intel-color.gpg` olarak yazılır.

Dizin düzeni:

```
bin/intel-color          komut satiri
bin/intel-color-gui      GTK3 arayuz
lib/intelcolor/          config.py (ayar), paths.py (yol cozumleme),
                         extension.py (gsettings), session.py (canli uygulama)
intel-color@yexsea/      Cinnamon eklentisi + shaders/vibrance.glsl (tek kaynak)
share/                   .desktop sablonu, ikon
packaging/deb/           control.in, copyright, postinst, postrm
tools/                   build-deb.sh, build-apt-repo.sh
tests/                   shader matematigi testleri
.github/workflows/       ci.yml (test), release.yml (.deb + apt deposu + surum)
```

Kod hem depo ağacından hem de kurulu halde (`/usr/lib/intel-color-for-mint`,
`/usr/share/cinnamon/extensions/...`) çalışır; yolları `lib/intelcolor/paths.py` çözer.

### Yayınlama

1. `lib/intelcolor/__init__.py` içindeki `__version__` ve `CHANGELOG.md` güncellenir.
2. `git tag v1.0.1 && git push --tags` → `release.yml` testleri çalıştırır, `.deb` paketini
   üretir, GitHub sürümüne ekler ve imzalı apt deposunu GitHub Pages'e yayınlar.
3. GitHub tarafında **Settings → Pages → Source: GitHub Actions** açık ve depo gizli anahtarı
   olarak `APT_GPG_PRIVATE_KEY` tanımlı olmalıdır.

Canlı uygulama `org.Cinnamon.Eval` üzerinden gider. `gdbus call` ile çağırmayın: argümanı
GVariant metni olarak ayrıştırır ve içinde tırnak olan betikleri bozar. `lib/intelcolor/session.py`
bu yüzden doğrudan `Gio.DBusConnection.call_sync` kullanır.

## Lisans

GPL-3.0. Shader, eklenti ve araçlar Yexsea tarafından yazıldı.

---

## English summary

Desktop-wide color saturation (vibrance) for Linux Mint / Cinnamon on X11 — the equivalent of
the Intel Arc Control saturation slider, which has no Linux counterpart: the X11 `modesetting`
driver does not expose the i915 pipe's CTM property, so tools like `vibrant-cli` cannot touch an
Intel-driven internal panel. This project applies a GLSL fragment shader inside the Cinnamon
compositor instead.

The shader scales the boost by `(1 - chroma)²`, so already-saturated content (video, photos) is
left nearly untouched while pale UI colors get the full push, and it compresses out-of-gamut
results toward luma instead of clamping per channel, which preserves hue. Settings live in
`~/.config/intel-color/config.json`; the extension watches the file, so the GUI and CLI update
the shader uniform instantly. Install via the apt repository, the `.deb` package on
[Releases](https://github.com/Yexsea/intel-color-for-mint/releases), or `./install.sh` from source (no sudo). GUI:
`intel-color-gui`. CLI: `intel-color set 2.8 1`. Hotkey: `Super+G`.
