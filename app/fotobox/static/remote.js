(function () {
    "use strict";
    var F = window.Foto, key = F.key("remote"), timer, generation = 0, pending = false;
    function pair(message) { F.show("remote", false); F.show("pair", true); F.text("pair-error", message || ""); }
    function poll(g) {
        if (g !== generation) { return; }
        F.request("GET", "/api/remote/status", key, null, function (code, data) {
            if (g !== generation) { return; }
            if (code === 401 || code === 403) { pair(F.error(data)); return; }
            if (code === 200) {
                F.show("pair", false); F.show("remote", true); F.show("demo", data.simulated);
                F.text("event", data.event_name);
                F.text("state", data.state === "countdown" || data.state === "between" ?
                    Math.ceil(data.remaining) : (data.auto ? "Automatik" : F.stateLabel(data.state)));
                F.text("message", data.message);
                F.el("single").disabled = pending || !data.can_trigger;
                F.el("series").disabled = pending || !data.can_trigger || !data.can_series;
                F.show("series", data.can_series); F.text("series", data.series_count + " Fotos auslösen");
            } else {
                F.text("state", "Offline");
                F.text("message", F.error(data));
                F.el("single").disabled = F.el("series").disabled = true;
            }
            timer = setTimeout(function () { poll(g); }, 500);
        });
    }
    function start(value) {
        key = value; generation++; clearTimeout(timer);
        F.show("pair", false); F.show("remote", true); poll(generation);
    }
    function trigger(mode) {
        if (pending) { return; }
        pending = true; F.el("single").disabled = F.el("series").disabled = true;
        F.text("notice", "");
        F.request("POST", "/api/remote/trigger", key, {mode:mode}, function (code, data) {
            pending = false; if (code !== 202) { F.text("notice", F.error(data)); }
        });
    }
    F.el("single").onclick = function () { trigger("single"); };
    F.el("series").onclick = function () { trigger("series"); };
    F.bindPair("remote", start);
    if (key) { start(key); } else { pair(); }
}());
