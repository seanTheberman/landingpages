(function(){
  var P = window.PAGE || {};
  var sel = document.getElementById("town");
  (P.allTowns || []).forEach(function(n){ sel.add(new Option(n, n)); });
  sel.add(new Option("Other (" + P.countyShort + ")", "Other"));

  function pickTown(name){
    var has = Array.prototype.some.call(sel.options, function(o){ return o.value === name; });
    sel.value = has ? name : "Other";
  }

  var map = L.map("map", {scrollWheelZoom:false}).setView(P.center, P.zoom || 9);
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    attribution:'&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors', maxZoom:18
  }).addTo(map);
  if (window.COUNTY_BOUNDARY){
    var b = L.geoJSON(window.COUNTY_BOUNDARY, {style:{color:"#0b8a4a",weight:2.5,fillColor:"#0b8a4a",fillOpacity:.12}}).addTo(map);
    map.fitBounds(b.getBounds(), {padding:[20,20]});
  }
  var icon = L.divIcon({className:"",html:'<div style="width:16px;height:16px;border-radius:50%;background:#0b8a4a;border:3px solid #fff;box-shadow:0 2px 6px rgba(0,0,0,.35)"></div>',iconSize:[16,16],iconAnchor:[8,8]});
  var list = document.getElementById("townList");
  (P.mapTowns || []).forEach(function(t){
    var name=t[0], lat=t[1], lng=t[2];
    var m = L.marker([lat,lng], {icon:icon, title:"BER Cert " + name}).addTo(map)
      .bindPopup("<b>BER Cert " + name + "</b><br>SEAI-registered assessors available<br><a href=\"#quote\">Get a quote →</a>");
    var btn = document.createElement("button");
    btn.type = "button"; btn.textContent = name;
    btn.onclick = function(){
      document.querySelectorAll(".town-list button").forEach(function(x){ x.classList.remove("active"); });
      btn.classList.add("active"); map.flyTo([lat,lng], P.focusZoom || 12, {duration:.8}); m.openPopup(); pickTown(name);
    };
    list.appendChild(btn);
  });

  document.querySelectorAll("[data-town]").forEach(function(a){
    a.addEventListener("click", function(){ pickTown(a.getAttribute("data-town")); });
  });

  document.getElementById("quoteForm").addEventListener("submit", function(e){
    e.preventDefault();
    var f = e.target;
    if(!f.town.value || !f.name.value.trim() || !f.phone.value.trim()){
      [f.town, f.name, f.phone].forEach(function(el){ el.style.borderColor = el.value.trim() ? "" : "#ec1c24"; });
      return;
    }
    f.style.display = "none"; document.getElementById("formSuccess").style.display = "block";
  });
})();
