(function () {
    "use strict";
    var F = window.Foto, key = F.key("admin"), timer, generation = 0, currentEvent = "", dirty = false, inAction = false, loaded = false;
    var form = F.el("settings");
    function loginScreen(message) {
        clearTimeout(timer); generation++; key = ""; F.saveKey("admin", "");
        hideWifi();
        F.show("admin", false); F.show("login", true); F.text("login-error", message || "");
    }
    function hideWifi() {
        F.show("wifi-details", false);
        F.el("wifi-qr").removeAttribute("src");
        F.text("wifi-ssid", ""); F.text("wifi-password", "");
        F.el("wifi-toggle").setAttribute("aria-expanded", "false");
        F.text("wifi-toggle", "WLAN-QR-Code anzeigen");
    }
    function setForm(values) {
        Object.keys(values).forEach(function (name) {
            var input = form.elements[name];
            if (!input) { return; }
            if (input.type === "checkbox") { input.checked = values[name]; }
            else { input.value = values[name]; }
        });
        dirty = false;
    }
    form.onchange = form.oninput = function () { dirty = true; };
    function link(name, url, qr) {
        F.show(name + "-box", !!url);
        if (!url) { return; }
        F.el(name + "-link").href = url; F.text(name + "-link", url);
        if (F.el(name + "-qr").getAttribute("src") !== qr) { F.el(name + "-qr").src = qr; }
    }
    function render(data, force) {
        F.show("login", false); F.show("admin", true); F.show("demo", data.status.simulated);
        F.text("event", data.status.event_name);
        F.text("status", F.stateLabel(data.status.state) + (data.status.auto ? " · Automatik aktiv" : ""));
        F.text("status-message", data.status.message);
        F.el("auto-on").disabled = !data.status.can_trigger || data.status.auto || inAction;
        F.el("auto-off").disabled = !data.status.auto || inAction;
        F.el("save-settings").disabled = inAction || data.status.auto ||
            ["countdown", "capturing", "between", "review"].indexOf(data.status.state) >= 0;
        var select = F.el("events"), old = select.value, ids = data.events.map(function (e) { return e.id; }).join("|");
        if (select.getAttribute("data-ids") !== ids || currentEvent !== data.status.event_id) {
            F.clear(select);
            data.events.forEach(function (e) {
                var option = document.createElement("option"); option.value = e.id; option.textContent = e.name;
                select.appendChild(option);
            });
            select.value = currentEvent === data.status.event_id && old ? old : data.status.event_id;
            select.setAttribute("data-ids", ids);
        }
        if (force || !loaded || currentEvent !== data.status.event_id || !dirty) { setForm(data.settings); }
        loaded = true; currentEvent = data.status.event_id;
        F.el("kiosk-open").href = data.kiosk; F.el("kiosk-link").value = data.kiosk;
        F.show("wifi-box", data.wifi_available);
        link("remote", data.remote, data.remote_qr); link("gallery", data.gallery, data.gallery_qr);
    }
    function poll(g, force) {
        if (g !== generation || !key) { return; }
        if (inAction) { timer = setTimeout(function () { poll(g, force); }, 500); return; }
        F.request("GET", "/api/admin/state", key, null, function (code, data) {
            if (g !== generation) { return; }
            if (code === 401) { loginScreen(F.error(data)); return; }
            if (code === 200 && !inAction) { render(data, force); }
            else if (code !== 200) { F.text("notice", F.error(data)); }
            timer = setTimeout(function () { poll(g, false); }, 1500);
        });
    }
    function action(path, body, notice, done) {
        if (inAction) { return; }
        inAction = true; F.text(notice || "notice", "");
        // Invalidate any outstanding status request before applying changes.
        generation++; clearTimeout(timer);
        F.request("POST", path, key, body, function (code, result) {
            inAction = false;
            if (code === 401) { loginScreen(F.error(result)); return; }
            F.text(notice || "notice", code === 200 ? "Gespeichert." : F.error(result));
            if (code === 200 && done) { done(); }
            poll(generation, code === 200 && path === "/api/admin/settings");
        });
    }
    F.el("login-form").onsubmit = function (e) {
        e.preventDefault();
        F.request("POST", "/api/admin/login", "", {password:F.el("password").value}, function (code, data) {
            F.el("password").value = "";
            if (code !== 200) { F.text("login-error", F.error(data)); return; }
            key = data.key; F.saveKey("admin", key); generation++; loaded = false; poll(generation, true);
        });
    };
    F.el("logout").onclick = function () { F.request("POST", "/api/admin/logout", key, {}, function () { loginScreen(); }); };
    F.el("wifi-toggle").onclick = function () {
        if (!F.el("wifi-details").hidden) { hideWifi(); return; }
        var session = key, button = this;
        button.disabled = true;
        F.request("GET", "/api/admin/wifi", session, null, function (code, data) {
            button.disabled = false;
            if (session !== key) { return; }
            if (code === 401) { loginScreen(F.error(data)); return; }
            if (code !== 200) { F.text("notice", F.error(data)); return; }
            F.el("wifi-qr").src = data.qr;
            F.text("wifi-ssid", data.ssid); F.text("wifi-password", data.password);
            F.show("wifi-details", true);
            button.setAttribute("aria-expanded", "true");
            F.text("wifi-toggle", "WLAN-QR-Code ausblenden");
        });
    };
    F.el("auto-on").onclick = function () {
        if (window.confirm("Automatische Aufnahme aktivieren? Gäste informieren.")) { action("/api/admin/auto", {enabled:true}); }
    };
    F.el("auto-off").onclick = function () { action("/api/admin/auto", {enabled:false}); };
    F.el("new-event").onsubmit = function (e) {
        e.preventDefault(); action("/api/admin/events", {name:F.el("new-name").value}, "notice",
            function () { F.el("new-name").value = ""; });
    };
    F.el("switch-event").onclick = function () { action("/api/admin/events/" + F.el("events").value + "/select", {}); };
    F.el("copy-kiosk").onclick = function () {
        F.el("kiosk-link").select();
        try { document.execCommand("copy"); } catch (e) {}
        F.text("notice", "Terminal-Link ausgewählt. Bei Bedarf manuell kopieren.");
    };
    Array.prototype.forEach.call(document.querySelectorAll("[data-rotate]"), function (button) {
        button.onclick = function () {
            if (window.confirm("Alte Links dieses Typs werden ungültig. Fortfahren?")) {
                action("/api/admin/rotate/" + button.getAttribute("data-rotate"), {});
            }
        };
    });
    form.onsubmit = function (e) {
        e.preventDefault();
        var body = {};
        Array.prototype.forEach.call(form.elements, function (input) {
            if (!input.name) { return; }
            body[input.name] = input.type === "checkbox" ? input.checked : Number(input.value);
        });
        action("/api/admin/settings", body, "settings-error");
    };
    if (key) { poll(generation, true); } else { loginScreen(); }
}());
