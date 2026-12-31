(function () {
    "use strict";
    var F = window.Foto, key = F.key("gallery"), offset = 0, limit = 24, generation = 0;
    function pair(message) { F.show("pair", true); F.show("gallery", false); F.text("pair-error", message || ""); }
    function load() {
        var g = ++generation;
        F.el("prev").disabled = F.el("next").disabled = true;
        F.request("GET", "/api/gallery/photos?offset=" + offset + "&limit=" + limit, key, null,
            function (code, data) {
                if (g !== generation) { return; }
                if (code === 401 || code === 403) { pair(F.error(data)); return; }
                if (code !== 200) { F.text("message", F.error(data)); return; }
                F.show("pair", false); F.show("gallery", true); F.text("message", "");
                F.text("event", data.event_name); F.text("count", data.total + " gespeicherte Fotos");
                F.el("prev").disabled = offset === 0;
                F.el("next").disabled = offset + limit >= data.total;
                var grid = F.el("photos");
                F.clear(grid);
                if (!data.photos.length) { F.text("message", "Noch keine Fotos vorhanden."); }
                data.photos.forEach(function (photo, index) {
                    var card = document.createElement("article"), img = document.createElement("img");
                    card.className = "photo-card";
                    img.alt = "Aufgenommenes Foto " + (offset + index + 1);
                    img.src = photo.thumb; card.appendChild(img);
                    if (photo.download) {
                        var a = document.createElement("a");
                        a.className = "action secondary"; a.href = photo.download; a.textContent = "Original speichern";
                        card.appendChild(a);
                    }
                    grid.appendChild(card);
                });
            });
    }
    function start(value) { key = value; offset = 0; F.show("pair", false); F.show("gallery", true); load(); }
    F.el("refresh").onclick = function () { offset = 0; load(); };
    F.el("prev").onclick = function () { offset = Math.max(0, offset - limit); load(); };
    F.el("next").onclick = function () { offset += limit; load(); };
    F.el("back").onclick = function () { window.history.back(); };
    F.bindPair("gallery", start);
    if (key) { start(key); } else { pair(); }
}());
