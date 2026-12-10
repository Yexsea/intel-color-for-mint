/*
 * Intel Color for Mint — Cinnamon eklentisi
 *
 * Tek isi: ~/.config/intel-color/config.json dosyasini okuyup doygunluk shader'ini
 * derleyiciye takmak ve dosya degisince uniform'u guncellemek. Ayar arayuzu ayri bir
 * uygulamadir (intel-color / intel-color-gui) ve ayni dosyayi yazar.
 *
 * Efekt aktorde 'intel-color' adiyla durur; var olani Clutter'in get_effect() cagrisi
 * ile bulur. Efekti kim takmis olursa olsun (eklenti ya da komut satiri) tek bir efekt
 * kalir, ikinci kez takilmaz.
 */

const Clutter = imports.gi.Clutter;
const Gio = imports.gi.Gio;
const GLib = imports.gi.GLib;
const Main = imports.ui.main;

const EFFECT_NAME = 'intel-color';
const HOTKEY = 'intel-color-toggle';
const DEFAULTS = { enabled: true, saturation: 2.8, guard: 1.0, hotkey: '<Super>g' };

let metaPath = null;
let monitor = null;
let shaderSource = null;
let boundHotkey = null;

function init(metadata) {
    metaPath = metadata.path;
}

function configPath() {
    return GLib.build_filenamev([GLib.get_user_config_dir(), 'intel-color', 'config.json']);
}

function clamp(value, lo, hi) {
    if (typeof value !== 'number' || !isFinite(value)) return lo;
    return Math.max(lo, Math.min(hi, value));
}

function nonint(value) {
    // Tam sayilar GJS/Clutter'da int olarak aktarilip GLSL float uniform'unu reddedebilir
    return Math.abs(value - Math.round(value)) < 1e-6 ? value + 1e-4 : value;
}

function bytesToString(bytes) {
    return bytes instanceof Uint8Array ? imports.byteArray.toString(bytes) : String(bytes);
}

function readConfig() {
    let cfg = { enabled: DEFAULTS.enabled, saturation: DEFAULTS.saturation,
                guard: DEFAULTS.guard, hotkey: DEFAULTS.hotkey };
    try {
        let [ok, bytes] = GLib.file_get_contents(configPath());
        if (ok) {
            let data = JSON.parse(bytesToString(bytes));
            if (data && typeof data === 'object') {
                if ('enabled' in data) cfg.enabled = !!data.enabled;
                if ('saturation' in data) cfg.saturation = clamp(data.saturation, 1.0, 5.0);
                if ('guard' in data) cfg.guard = clamp(data.guard, 0.0, 1.0);
                if (typeof data.hotkey === 'string') cfg.hotkey = data.hotkey.trim();
            }
        }
    } catch (e) { /* dosya yok ya da bozuk: varsayilanlarla devam */ }
    return cfg;
}

function writeConfig(cfg) {
    try {
        GLib.mkdir_with_parents(GLib.build_filenamev([GLib.get_user_config_dir(), 'intel-color']), 0o755);
        GLib.file_set_contents(configPath(), JSON.stringify(cfg, null, 2) + '\n');
    } catch (e) {
        global.logError('[intel-color] ayar yazilamadi: ' + e);
    }
}

function loadShader() {
    if (shaderSource) return shaderSource;
    let [ok, bytes] = GLib.file_get_contents(
        GLib.build_filenamev([metaPath, 'shaders', 'vibrance.glsl']));
    if (!ok) throw new Error('shader okunamadi');
    shaderSource = bytesToString(bytes);
    return shaderSource;
}

function targets() {
    return [Main.uiGroup, global.top_window_group];
}

function detach() {
    targets().forEach(function (actor) {
        try { actor.remove_effect_by_name(EFFECT_NAME); } catch (e) {}
    });
}

function bindHotkey(accel) {
    if (boundHotkey === accel) return;
    if (boundHotkey !== null) {
        try { Main.keybindingManager.removeHotKey(HOTKEY); } catch (e) {}
        boundHotkey = null;
    }
    if (!accel) return;
    try {
        Main.keybindingManager.addHotKey(HOTKEY, accel, toggle);
        boundHotkey = accel;
    } catch (e) {
        global.logError('[intel-color] kisayol baglanamadi (' + accel + '): ' + e);
    }
}

function applyConfig() {
    let cfg = readConfig();
    bindHotkey(cfg.hotkey);

    if (!cfg.enabled || cfg.saturation <= 1.0005) {
        detach();
        return;
    }

    let actors = targets();
    let existing = actors.map(function (a) { return a.get_effect(EFFECT_NAME); });

    let sat = nonint(cfg.saturation);
    let guard = nonint(cfg.guard);

    // Efekt zaten takiliysa yeniden kurmak yerine uniform'u guncelle (ucuz yol).
    if (existing.every(function (e) { return !!e; })) {
        try {
            existing.forEach(function (e) {
                e.set_uniform_value('sat', sat);
                e.set_uniform_value('guard', guard);
                try { e.queue_repaint(); } catch (err) {}
            });
            return;
        } catch (err) {
            detach();
        }
    }

    detach();
    try {
        let src = loadShader();
        actors.forEach(function (actor) {
            let effect = new Clutter.ShaderEffect({ shader_type: Clutter.ShaderType.FRAGMENT_SHADER });
            effect.set_shader_source(src);
            effect.set_uniform_value('tex', 0);
            effect.set_uniform_value('sat', sat);
            effect.set_uniform_value('guard', guard);
            actor.add_effect_with_name(EFFECT_NAME, effect);
        });
    } catch (err) {
        global.logError('[intel-color] efekt takilamadi: ' + err);
        detach();
    }
}

function toggle() {
    let cfg = readConfig();
    cfg.enabled = !cfg.enabled;
    writeConfig(cfg);
    applyConfig();
}

function enable() {
    try {
        GLib.mkdir_with_parents(
            GLib.build_filenamev([GLib.get_user_config_dir(), 'intel-color']), 0o755);
        monitor = Gio.File.new_for_path(configPath()).monitor_file(Gio.FileMonitorFlags.NONE, null);
        monitor.connect('changed', function () { applyConfig(); });
    } catch (e) {
        global.logError('[intel-color] ayar dosyasi izlenemedi: ' + e);
    }

    applyConfig();   // kisayolu da config'ten baglar
}

function disable() {
    if (monitor) {
        try { monitor.cancel(); } catch (e) {}
        monitor = null;
    }
    if (boundHotkey !== null) {
        try { Main.keybindingManager.removeHotKey(HOTKEY); } catch (e) {}
        boundHotkey = null;
    }
    shaderSource = null;
    detach();
}
