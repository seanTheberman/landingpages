(function(){
  var P = window.PAGE || {};
  var area = "";
  function pickTown(name){ area = name; }

  var map, mapReady = false, leafletLoading = false;
  function initMap(){
    if (mapReady) return;
    if (!window.L){
      if (!leafletLoading){
        leafletLoading = true;
        var sc = document.createElement("script");
        sc.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";
        sc.integrity = "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=";
        sc.crossOrigin = "";
        sc.onload = initMap;
        document.head.appendChild(sc);
      }
      return;
    }
    mapReady = true;
    map = L.map("map", {scrollWheelZoom:false}).setView(P.center, P.zoom || 9);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors', maxZoom:18
  }).addTo(map);
    buildMap();
  }
  if ("IntersectionObserver" in window){
    new IntersectionObserver(function(entries, obs){
      if (entries[0].isIntersecting){ obs.disconnect(); initMap(); }
    }, {rootMargin: "300px"}).observe(document.getElementById("map"));
  } else { initMap(); }
  function buildMap(){
  if (window.COUNTY_BOUNDARY){
    var b = L.geoJSON(window.COUNTY_BOUNDARY, {style:{color:"#0b8a4a",weight:2.5,fillColor:"#0b8a4a",fillOpacity:.12}}).addTo(map);
    if (!P.fitTowns) map.fitBounds(b.getBounds(), {padding:[20,20]});
  }
  var icon = L.divIcon({className:"",html:'<div style="width:24px;height:24px;display:grid;place-items:center"><div style="width:16px;height:16px;border-radius:50%;background:#0a7a41;border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.35)"></div></div>',iconSize:[24,24],iconAnchor:[12,12]});
  var list = document.getElementById("townList");
  (P.mapTowns || []).forEach(function(t){
    var name=t[0], lat=t[1], lng=t[2];
    var m = L.marker([lat,lng], {icon:icon, title:"BER Cert " + name}).addTo(map)
      .bindPopup("<b>BER Cert " + name + "</b><br>SEAI-registered assessors available<br><a href=\"#quote\">Get a quote →</a>");
    var btn = document.createElement("button");
    btn.type = "button"; btn.textContent = name;
    btn.onclick = function(){
      document.querySelectorAll(".town-list button").forEach(function(x){ x.classList.remove("active"); });
      btn.classList.add("active"); initMap(); map.flyTo([lat,lng], P.focusZoom || 12, {duration:.8}); m.openPopup(); pickTown(name);
    };
    list.appendChild(btn);
  });
  if (P.fitTowns && (P.mapTowns || []).length > 1){
    map.fitBounds(P.mapTowns.map(function(t){ return [t[1], t[2]]; }), {padding:[6,6], maxZoom:P.zoom});
  }

  document.querySelectorAll("[data-town]").forEach(function(a){
    a.addEventListener("click", function(){ pickTown(a.getAttribute("data-town")); });
  });
  }

  document.getElementById("quoteForm").addEventListener("submit", function(e){
    e.preventDefault();
    var f = e.target;
    var eircode = f.eircode.value.toUpperCase().replace(/\s+/g, "");
    var eircodeOk = /^[A-Z][0-9]{2}[0-9A-Z]{4}$|^D6W[0-9A-Z]{4}$/.test(eircode);
    f.eircode.style.borderColor = eircodeOk ? "" : "#ec1c24";
    [f.name, f.phone].forEach(function(el){ el.style.borderColor = el.value.trim() ? "" : "#ec1c24"; });
    if(!eircodeOk || !f.name.value.trim() || !f.phone.value.trim()) return;
    eircode = eircode.slice(0, 3) + " " + eircode.slice(3);
    var btn = f.querySelector("button[type=submit]"), err = document.getElementById("formError");
    var label = btn.innerHTML;
    btn.disabled = true; btn.textContent = "Sending..."; err.style.display = "none";
    var lead = {
      page: P.countyName, eircode: eircode, area: area, propertyType: f.ptype.value, bedrooms: f.beds.value,
      reason: f.reason.value, name: f.name.value.trim(), phone: f.phone.value.trim(),
      website: f.website.value, url: location.href
    };
    fetch(P.leadEndpoint, {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(lead)})
      .then(function(r){ if(!r.ok) throw new Error(r.status); })
      .then(function(){ f.style.display = "none"; document.getElementById("formSuccess").style.display = "block"; })
      .catch(function(){ err.style.display = "block"; btn.disabled = false; btn.innerHTML = label; });
  });
})();
