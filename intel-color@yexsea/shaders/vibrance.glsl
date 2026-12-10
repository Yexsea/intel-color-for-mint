uniform sampler2D tex;
uniform float sat;     // doygunluk carpani (1.0 = kapali)
uniform float guard;   // 0 = dogrusal rolloff, 1 = kareli (doygun icerik korumasi)

void main() {
    vec4  t  = texture2D(tex, cogl_tex_coord_in[0].st);
    float ia = 1.0 / max(t.a, 1e-4);
    vec3  c  = t.rgb * ia;

    float luma   = dot(c, vec3(0.2126, 0.7152, 0.0722));
    float mx     = max(c.r, max(c.g, c.b));
    float mn     = min(c.r, min(c.g, c.b));
    float chroma = mx - mn;

    // 1) zaten doygun pikselde artis hizla sifira gider: video/foto icerigi korunur,
    //    soluk arayuz renkleri tam gucu alir
    float lin  = 1.0 - chroma;
    float roll = mix(lin, lin * lin, guard);
    float amt  = 1.0 + (sat - 1.0) * roll;

    vec3 o = vec3(luma) + (c - vec3(luma)) * amt;

    // 2) ton koruyan gamut sikistirma: bir kanal tasarsa renk luma'ya dogru geri cekilir.
    //    Kanal bazli clamp ton kaydirir ve parlak alanlari duzlestirir; bu onu onler.
    float omx = max(o.r, max(o.g, o.b));
    float omn = min(o.r, min(o.g, o.b));
    float kHi = omx > luma ? (1.0 - luma) / max(omx - luma, 1e-4) : 1.0;
    float kLo = omn < luma ? luma / max(luma - omn, 1e-4) : 1.0;
    float k   = min(1.0, min(kHi, kLo));
    o = vec3(luma) + (o - vec3(luma)) * k;

    cogl_color_out = vec4(clamp(o, 0.0, 1.0) * t.a, t.a);
}
