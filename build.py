#!/usr/bin/env python3
"""Build county landing pages and Vercel domain routing.

Usage: pip install jinja2 && python3 build.py
Reads data/<county>.json + domains.json, writes <county>/index.html, home/index.html and vercel.json.
"""
import datetime
import json
import pathlib

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = pathlib.Path(__file__).parent
BRAND = "BER Ireland"

ICONS = {
    "phone": '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "pin": '<path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/>',
    "check": '<path d="M22 11.1V12a10 10 0 1 1-5.9-9.1"/><path d="M22 4 12 14l-3-3"/>',
    "bolt": '<path d="M13 2 3 14h9l-1 8 10-12h-9l1-8z"/>',
    "euro": '<path d="M18 7a6 6 0 1 0 0 10"/><path d="M4 10h9M4 14h9"/>',
    "home": '<path d="m3 9 9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/><path d="M9 22V12h6v10"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
}

BANDS = [
    ("A0", "#1e88e5", "Zero fossil fuels – new top rating", False),
    ("A", "#00843d", "Highly efficient", False),
    ("B", "#4caf48", "Very good", False),
    ("C", "#b5d334", "Good – typical 2000s home", True),
    ("D", "#fdd20a", "Average – typical older home", True),
    ("E", "#f7941d", "Below average", False),
    ("F", "#ef4a23", "Poor", False),
    ("G", "#b3191f", "Least efficient", False),
]

PROVINCES = {
    "Leinster": "Carlow Dublin Kildare Kilkenny Laois Longford Louth Meath Offaly Westmeath Wexford Wicklow".split(),
    "Munster": "Clare Cork Kerry Limerick Tipperary Waterford".split(),
    "Connacht": "Galway Leitrim Mayo Roscommon Sligo".split(),
    "Ulster": "Cavan Donegal Monaghan".split(),
}


def faqs_for(c):
    n, label = c["name"], c["county_label"]
    return [
        (f"How much does a BER Cert cost in {n}?", c["cost_answer"]),
        ("How long does a BER assessment take?", "The on-site survey takes 1–2 hours for most homes. Your BER Certificate and Advisory Report are published on the SEAI register, usually within 48 hours."),
        (f"Do I need a BER Cert to sell or rent my home in {n}?", "Yes. Under Irish law a BER is required when a property is advertised for sale or rent, and the rating must be shown in all advertisements."),
        ("How long is a BER Cert valid?", "A BER Certificate is valid for up to 10 years, provided there are no material changes to the property that would affect its energy performance."),
        ("Do I need a BER for an SEAI grant?", f"Many SEAI home energy grants require a BER assessment before and/or after works. Our {n} assessors can carry out pre- and post-works BERs."),
        (f"Who needs a BER Certificate in {n}?", f"Anyone selling or renting a home or commercial property in {label} needs a BER, as do owners of new builds before occupation and homeowners applying for many SEAI grants."),
        ("What is the new A0–G BER scale?", "Since 24 May 2026, new BERs use a simplified 8-band scale from A0 to G instead of the previous 15 bands (A1–G). A0 is reserved for homes that use no fossil fuels. Existing A1–G certificates remain valid for up to 10 years."),
        (f"How can I improve my BER rating in {n}?", "The biggest gains usually come from attic and wall insulation, upgrading windows and doors, and replacing oil, gas or solid-fuel boilers with a heat pump. Your Advisory Report lists the most effective upgrades for your home."),
        ("Can I book a BER assessment online?", f"Yes. Fill in the quote form with your property details and location in {n}, choose a date and time, and your assessor will confirm the booking."),
    ]


def schema_for(c, canonical, faqs):
    biz_id = canonical + "#business"
    graph = [
        {
            "@type": "ProfessionalService",
            "@id": biz_id,
            "name": f"{BRAND} – {c['name']}",
            "description": f"SEAI-registered BER assessments for homes and businesses across {c['county_label']}.",
            "url": canonical,
            "telephone": c["phone_tel"],
            "priceRange": c["price_range"],
            "address": {"@type": "PostalAddress", "addressLocality": c["geo_placename"],
                        "addressRegion": c["county_label"], "addressCountry": "IE"},
            "geo": {"@type": "GeoCoordinates", "latitude": c["center"][0], "longitude": c["center"][1]},
            "areaServed": [{"@type": "AdministrativeArea", "name": c["county_label"]}]
            + [{"@type": "Place", "name": f"{t}, {c['short']}"} for t in c["all_towns"]],
            "openingHoursSpecification": [{"@type": "OpeningHoursSpecification",
                                           "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
                                           "opens": "08:00", "closes": "19:00"}],
        },
        {
            "@type": "Service",
            "serviceType": "Building Energy Rating (BER) Assessment",
            "provider": {"@id": biz_id},
            "areaServed": {"@type": "AdministrativeArea", "name": f"{c['county_label']}, Ireland"},
            "offers": [
                {"@type": "Offer", "name": "Apartment BER Cert", "price": str(c["prices"]["apartment"]), "priceCurrency": "EUR"},
                {"@type": "Offer", "name": "House BER Cert (up to 3 bed)", "price": str(c["prices"]["house"]), "priceCurrency": "EUR"},
                {"@type": "Offer", "name": "Large House BER Cert (4+ bed)", "price": str(c["prices"]["large"]), "priceCurrency": "EUR"},
            ],
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [{"@type": "ListItem", "position": 1, "name": f"BER Cert {c['name']}", "item": canonical}],
        },
        {
            "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs],
        },
    ]
    return json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=2)


def main():
    domains_cfg = json.loads((ROOT / "domains.json").read_text())["counties"]
    counties = {p.stem: json.loads(p.read_text()) for p in sorted((ROOT / "data").glob("*.json"))}

    def canonical_for(slug):
        # Without a listed domain, "/" = root of whichever domain serves the page.
        hosts = domains_cfg.get(slug) or []
        return f"https://{hosts[0]}/" if hosts else "/"

    def county_url(slug):
        if slug not in counties:
            return None
        hosts = domains_cfg.get(slug) or []
        return f"https://{hosts[0]}/" if hosts else f"/{slug}/"

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["j2", "html"]))
    tpl = env.get_template("county.html.j2")
    year = datetime.date.today().year

    for slug, c in counties.items():
        canonical = canonical_for(slug)
        faqs = faqs_for(c)
        page_js = json.dumps({
            "center": c["center"], "zoom": c["zoom"], "focusZoom": c["focus_zoom"],
            "countyShort": c["short"], "mapTowns": c["map_towns"], "allTowns": c["all_towns"],
        }, ensure_ascii=False)
        html = tpl.render(c=c, canonical=canonical, brand=BRAND, year=year, faqs=faqs,
                          schema=schema_for(c, canonical, faqs), page_js=page_js,
                          ICONS=ICONS, BANDS=BANDS, PROVINCES=PROVINCES, county_url=county_url)
        out = ROOT / slug / "index.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(html)
        print("built", out.relative_to(ROOT), "->", canonical)

    # Vercel: each domain serves its county folder at "/".
    rewrites = []
    for slug, hosts in domains_cfg.items():
        if slug not in counties:
            raise SystemExit(f"domains.json maps to '{slug}' but data/{slug}.json does not exist")
        for host in hosts:
            rewrites.append({"source": "/", "has": [{"type": "host", "value": host}], "destination": f"/{slug}/"})
    # Any other domain containing the county name (e.g. bercertdublin10.ie) opens that county.
    for slug in counties:
        rewrites.append({"source": "/", "has": [{"type": "host", "value": f".*{slug}.*"}], "destination": f"/{slug}/"})
    rewrites.append({"source": "/", "destination": "/home/"})
    vercel = {"cleanUrls": True, "trailingSlash": True, "rewrites": rewrites}
    (ROOT / "vercel.json").write_text(json.dumps(vercel, indent=2) + "\n")
    print("wrote vercel.json with", len(rewrites) - 1, "host rewrites")

    # Fallback home page (preview URLs / unmapped domains).
    host_map = {h: s for s, hs in domains_cfg.items() for h in hs}
    links = "\n".join(f'      <li><a href="/{s}/">BER Cert {c["name"]}</a></li>' for s, c in counties.items())
    # Must not live at /index.html: Vercel serves files before rewrites, which would block the host rewrites for "/".
    (ROOT / "home").mkdir(exist_ok=True)
    (ROOT / "home" / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en-IE"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>BER Cert Ireland | {BRAND}</title><meta name="robots" content="noindex">
<script>(function(){{var m={json.dumps(host_map)};var c={json.dumps(list(counties))};var h=location.hostname.toLowerCase();var s=m[h]||c.filter(function(x){{return h.indexOf(x)>-1;}})[0];if(s)location.replace("/"+s+"/");}})();</script>
<link rel="stylesheet" href="/assets/styles.css"></head>
<body><main class="section"><div class="container"><div class="section-head"><h1>BER Cert by County</h1></div>
<ul class="counties">
{links}
</ul></div></main></body></html>
""")
    print("wrote home/index.html")


if __name__ == "__main__":
    main()
