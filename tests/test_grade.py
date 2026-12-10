#!/usr/bin/env python3
"""Shader matematiginin offline dogrulamasi.

vibrance.glsl GPU'da calisiyor; buradaki grade() ayni formulun Python ikizidir.
Calistirma:  python3 tests/test_grade.py
"""
from __future__ import annotations

import colorsys
import pathlib
import sys

SHADER = pathlib.Path(__file__).resolve().parents[1] / "intel-color@yexsea" / "shaders" / "vibrance.glsl"

LUMA = (0.2126, 0.7152, 0.0722)


def grade(c, sat, guard=1.0):
    """vibrance.glsl ile ayni adimlar: rolloff -> itme -> ton koruyan sikistirma."""
    lum = sum(w * x for w, x in zip(LUMA, c))
    mx, mn = max(c), min(c)
    chroma = mx - mn
    lin = 1.0 - chroma
    roll = lin * (1.0 - guard) + lin * lin * guard
    amt = 1.0 + (sat - 1.0) * roll

    o = [lum + (x - lum) * amt for x in c]

    omx, omn = max(o), min(o)
    k_hi = (1.0 - lum) / max(omx - lum, 1e-4) if omx > lum else 1.0
    k_lo = lum / max(lum - omn, 1e-4) if omn < lum else 1.0
    k = min(1.0, k_hi, k_lo)
    o = [lum + (x - lum) * k for x in o]
    return [min(max(x, 0.0), 1.0) for x in o]


def hue(c):
    h, _, _ = colorsys.rgb_to_hls(*[min(max(x, 0.0), 1.0) for x in c])
    return h * 360.0


def hsv_sat(c):
    mx = max(c)
    return (mx - min(c)) / mx if mx > 1e-6 else 0.0


SAMPLES = {
    "noter gri":      (0.50, 0.50, 0.50),
    "beyaz":          (1.00, 1.00, 1.00),
    "siyah":          (0.00, 0.00, 0.00),
    "panel koyu":     (0.18, 0.20, 0.24),
    "soluk mavi":     (0.45, 0.55, 0.70),
    "pastel mor":     (0.65, 0.55, 0.80),
    "ten tonu":       (0.96, 0.76, 0.65),
    "parlak kirmizi": (0.95, 0.15, 0.12),
    "turuncu ates":   (0.98, 0.55, 0.15),
    "gokyuzu":        (0.35, 0.60, 0.92),
    "koyu yesil":     (0.10, 0.35, 0.12),
}

failures: list[str] = []


def check(cond, msg):
    if cond:
        print(f"  PASS  {msg}")
    else:
        print(f"  FAIL  {msg}")
        failures.append(msg)


def main() -> int:
    print("1) shader dosyasi")
    src = SHADER.read_text(encoding="utf-8")
    for token in ("uniform sampler2D tex", "uniform float sat", "uniform float guard",
                  "cogl_color_out"):
        check(token in src, f"shader '{token}' iceriyor")

    print("2) notr renkler bozulmuyor")
    for name in ("noter gri", "beyaz", "siyah"):
        c = SAMPLES[name]
        o = grade(c, 3.0)
        check(max(abs(a - b) for a, b in zip(c, o)) < 1e-6, f"{name} degismiyor")

    print("3) cikti gamut icinde")
    ok = all(0.0 <= x <= 1.0 for c in SAMPLES.values() for s in (1.5, 2.8, 5.0)
             for x in grade(c, s))
    check(ok, "tum ornekler 0..1 araliginda kaliyor")

    print("4) ton korunuyor (kanal bazli clamp olmadigi icin)")
    worst = 0.0
    for name, c in SAMPLES.items():
        if hsv_sat(c) < 1e-6:
            continue
        for s in (1.5, 2.8, 5.0):
            worst = max(worst, abs(hue(grade(c, s)) - hue(c)))
    check(worst < 1.5, f"en kotu ton kaymasi {worst:.2f} derece (< 1.5 bekleniyor)")

    print("5) doygunluk artisi monoton")
    c = SAMPLES["soluk mavi"]
    series = [hsv_sat(grade(c, s)) for s in (1.0, 1.5, 2.0, 2.8, 4.0)]
    check(all(b >= a - 1e-9 for a, b in zip(series, series[1:])),
          "doygunluk artarken cikti doygunlugu azalmiyor")

    print("6) koruma doygun icerigi koruyor")
    pale, vivid = SAMPLES["soluk mavi"], SAMPLES["parlak kirmizi"]
    gain = lambda c, g: hsv_sat(grade(c, 2.8, g)) / hsv_sat(c) - 1
    check(gain(vivid, 1.0) < gain(vivid, 0.0),
          "koruma=1 doygun rengi koruma=0'dan daha az itiyor")
    check(gain(pale, 1.0) > gain(vivid, 1.0) * 2,
          "koruma=1'de soluk renk, doygun renkten en az 2 kat fazla itiliyor")

    print()
    if failures:
        print(f"{len(failures)} test basarisiz")
        return 1
    print("tum testler gecti")
    return 0


if __name__ == "__main__":
    sys.exit(main())
