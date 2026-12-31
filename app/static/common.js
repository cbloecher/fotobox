/* ES5 / XMLHttpRequest for the old Android tablet. No SDK, external CDN or build. */
(function () {
    "use strict";
    var F = {};
    F.el = function (id) { return document.getElementById(id); };
    F.text = function (id, value) { F.el(id).textContent = value == null ? "" : String(value); };
    F.show = function (id, yes) { F.el(id).hidden = !yes; };
    F.key = function (role) {
        var hash = window.location.hash.slice(1), value = "";
        try {
            if (hash && /^[A-Za-z0-9_-]+$/.test(hash)) {
                window.sessionStorage.setItem("fotobox-" + role, hash);
                return hash;
            }
            value = window.sessionStorage.getItem("fotobox-" + role) || "";
        } catch (e) { value = hash; }
        return value;
    };
    F.saveKey = function (role, key) {
        try {
            if (key) { window.sessionStorage.setItem("fotobox-" + role, key); }
            else { window.sessionStorage.removeItem("fotobox-" + role); }
        } catch (e) {}
    };
    F.request = function (method, path, key, body, callback) {
        var xhr = new XMLHttpRequest();
        xhr.open(method, path, true);
        xhr.timeout = 8000;
        if (key) { xhr.setRequestHeader("Authorization", "Bearer " + key); }
        if (method === "POST") { xhr.setRequestHeader("Content-Type", "application/json"); }
        var done = false;
        function finish(code, data) {
            if (done) { return; }
            done = true;
            callback(code, data);
        }
        xhr.onreadystatechange = function () {
            if (xhr.readyState === 4) {
                var data;
                try { data = JSON.parse(xhr.responseText); }
                catch (e) { data = {detail: "Verbindung zur Fotobox unterbrochen."}; }
                finish(xhr.status, data);
            }
        };
        xhr.onerror = xhr.ontimeout = function () { finish(0, {detail: "Verbindung zur Fotobox unterbrochen."}); };
        xhr.send(method === "POST" ? JSON.stringify(body || {}) : null);
    };
    F.error = function (data) {
        return typeof data.detail === "string" ? data.detail : "Eingaben prüfen oder erneut versuchen.";
    };
    F.stateLabel = function (state) {
        return {connecting:"Verbinden", offline:"Kamera nicht bereit", ready:"Bereit",
            countdown:"Countdown", capturing:"Aufnahme läuft", between:"Serienaufnahme",
            review:"Foto gespeichert"}[state] || "Verbindung fehlt";
    };
    F.bindPair = function (role, start) {
        F.el("pair-form").onsubmit = function (event) {
            event.preventDefault();
            var value = F.el("pair-key").value.trim();
            if (value.indexOf("#") >= 0) { value = value.split("#").pop(); }
            if (!/^[A-Za-z0-9_-]+$/.test(value)) { F.text("pair-error", "Ungültiger Schlüssel."); return; }
            window.location.hash = value;
            F.saveKey(role, value);
            start(value);
        };
    };
    F.clear = function (node) { while (node.firstChild) { node.removeChild(node.firstChild); } };
    window.Foto = F;
}());
