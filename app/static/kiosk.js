(function () {
    "use strict";
    var F = window.Foto, key = F.key("kiosk"), current = null, timer, generation = 0;
    var activeFrame = -1, loading = false, reviewSignature = "", selected = 0, pending = false;
    var audio, lastBeep = "", shareKind = "";
    function unlock() {
        try {
            var AC = window.AudioContext || window.webkitAudioContext;
            if (AC && !audio) { audio = new AC(); }
            if (audio && audio.resume) { audio.resume(); }
        } catch (e) {}
    }
    function beep(marker) {
        if (!audio || marker === lastBeep || audio.state === "suspended") { return; }
        lastBeep = marker;
        try {
            var o = audio.createOscillator(), gain = audio.createGain();
            o.frequency.value = 650; gain.gain.value = 0.06;
            o.connect(gain); gain.connect(audio.destination); o.start(0); o.stop(audio.currentTime + 0.10);
        } catch (e) {}
    }
    function pair(message) {
        F.show("pair", true); F.show("kiosk", false); F.text("pair-error", message || "");
        F.text("header-status", "Nicht verbunden");
    }
    function showPhoto(index) {
        if (!current || !current.photos || !current.photos[index]) { return; }
        selected = index;
        var p = current.photos[index], buttons = F.el("strip").children, i;
        F.el("review-image").src = p.thumb;
        for (i = 0; i < buttons.length; i++) { buttons[i].className = i === index ? "active" : ""; }
        F.show("photo-share", !!p.qr);
        if (p.qr) {
            F.el("photo-qr").src = p.qr;
            F.el("photo-download").href = p.download;
        }
    }
    function buildStrip(photos) {
        var strip = F.el("strip");
        F.clear(strip);
        photos.forEach(function (photo, index) {
            var b = document.createElement("button"), img = document.createElement("img");
            img.src = photo.thumb; img.alt = "Foto " + (index + 1);
            b.type = "button"; b.appendChild(img); b.onclick = function () { showPhoto(index); };
            strip.appendChild(b);
        });
        F.show("strip", photos.length > 1);
        showPhoto(Math.min(selected, photos.length - 1));
    }
    function share(kind) {
        if (!current) { return; }
        var url = current[kind + "_qr"];
        if (!url) { return; }
        shareKind = kind;
        F.text("share-title", kind === "remote" ? "Handy als Auslöser" : "Galerie auf dem Handy");
        F.el("share-qr").src = url;
        F.show("share-panel", true);
    }
    F.el("remote-button").onclick = function () { share("remote"); };
    F.el("gallery-button").onclick = function () { share("gallery"); };
    F.el("share-close").onclick = function () { shareKind = ""; F.show("share-panel", false); };
    function render(data) {
        current = data;
        F.show("pair", false); F.show("kiosk", true);
        F.show("demo", data.simulated); F.text("event", data.event_name);
        F.text("header-status", F.stateLabel(data.state));
        F.text("state", data.auto ? "Automatik aktiv" : F.stateLabel(data.state));
        F.text("headline", data.auto ? "Automatikbetrieb" : (data.state === "review" ? "Gut getroffen!" : "Dein Foto."));
        F.text("message", data.message);
        F.el("single").disabled = pending || !data.can_trigger;
        F.el("series").disabled = pending || !data.can_trigger || !data.can_series;
        F.text("series", data.series_count + " Fotos");
        F.show("share-actions", data.remote_enabled || data.gallery_enabled);
        F.show("remote-button", data.remote_enabled); F.show("gallery-button", data.gallery_enabled);
        F.show("gallery-link", data.gallery_enabled);
        if (data.gallery_url) { F.el("gallery-link").href = data.gallery_url; }
        if (shareKind) {
            var nextQR = data[shareKind + "_qr"];
            if (!nextQR) { shareKind = ""; F.show("share-panel", false); }
            else if (F.el("share-qr").getAttribute("src") !== nextQR) { F.el("share-qr").src = nextQR; }
        }
        var reviewing = data.state === "review" && data.photos.length > 0;
        F.show("live", !reviewing && data.has_frame);
        F.show("empty", !reviewing && !data.has_frame);
        F.show("review-image", reviewing);
        if (reviewing) {
            var signature = data.photos.map(function (p) { return p.id + (p.qr || ""); }).join("|");
            if (signature !== reviewSignature) {
                reviewSignature = signature; selected = data.photos.length - 1; buildStrip(data.photos);
            }
        } else {
            reviewSignature = ""; F.show("strip", false); F.show("photo-share", false);
            if (data.has_frame && data.frame_seq !== activeFrame && !loading) {
                loading = true; activeFrame = data.frame_seq;
                F.el("live").src = "/api/preview?key=" + encodeURIComponent(key) + "&v=" + data.frame_seq;
            }
        }
        var counting = data.state === "countdown" || data.state === "between";
        F.show("shutter", counting || data.state === "capturing");
        var number = Math.max(0, Math.ceil(data.remaining));
        F.text("count", counting ? number : "●");
        F.text("shutter-message", data.total > 1 ? "Foto " + data.index + " von " + data.total : data.message);
        if (counting && data.beep) { beep(data.job_id + ":" + data.index + ":" + number); }
    }
    F.el("live").onload = F.el("live").onerror = function () { loading = false; };
    function poll(localGeneration) {
        if (localGeneration !== generation || !key) { return; }
        F.request("GET", "/api/kiosk/status", key, null, function (code, data) {
            if (localGeneration !== generation) { return; }
            if (code === 401 || code === 403) { pair(F.error(data)); return; }
            if (code === 200) { render(data); F.text("notice", ""); }
            else { F.text("header-status", "Verbindung fehlt"); F.text("notice", F.error(data));
                F.el("single").disabled = F.el("series").disabled = true; }
            timer = setTimeout(function () { poll(localGeneration); },
                code === 200 ? Math.max(120, Math.floor(1000 / data.preview_fps)) : 1300);
        });
    }
    function trigger(mode) {
        if (pending) { return; }
        pending = true; unlock();
        F.el("single").disabled = F.el("series").disabled = true;
        F.request("POST", "/api/kiosk/trigger", key, {mode:mode}, function (code, data) {
            pending = false;
            if (code !== 202) { F.text("notice", F.error(data)); }
        });
    }
    F.el("single").onclick = function () { trigger("single"); };
    F.el("series").onclick = function () { trigger("series"); };
    function start(value) {
        key = value; generation++; clearTimeout(timer);
        loading = false; activeFrame = -1; current = null;
        F.show("pair", false); F.show("kiosk", true); poll(generation);
    }
    var root = document.documentElement;
    var requestFull = root.requestFullscreen || root.webkitRequestFullscreen || root.mozRequestFullScreen;
    if (requestFull) {
        F.show("fullscreen", true);
        F.el("fullscreen").onclick = function () {
            unlock();
            try { requestFull.call(root); } catch (e) { F.text("notice", "Vollbild im Browser nicht verfügbar."); }
        };
    }
    F.bindPair("kiosk", start);
    if (key) { start(key); } else { pair(); }
}());
