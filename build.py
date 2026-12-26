#!/usr/bin/env python3
"""Build county landing pages and Vercel domain routing.

Usage: pip install jinja2 && python3 build.py
Reads service, county, district and zone profiles plus domains.json.
"""
import copy
import datetime
import html as html_lib
import json
import math
import pathlib
import random

from jinja2 import Environment, FileSystemLoader, select_autoescape

ROOT = pathlib.Path(__file__).parent
BRAND = "BER Ireland"
WHATSAPP = "353857409313"
LEAD_ENDPOINT = "https://srvcwpnqjyhnhyeflraj.supabase.co/functions/v1/ber-lead"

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
    "whatsapp": '<path d="M3 21l1.65-3.8a9 9 0 1 1 3.4 2.9L3 21"/><path d="M9 10a.5.5 0 0 0 1 0V9a.5.5 0 0 0-1 0v1a5 5 0 0 0 5 5h1a.5.5 0 0 0 0-1h-1a.5.5 0 0 0 0 1"/>',
}

BANDS = [
    ("A0", "#1565c0", "Zero fossil fuels, new top rating", False),
    ("A", "#00843d", "Highly efficient", False),
    ("B", "#2e7d32", "Very good", False),
    ("C", "#b5d334", "Good, typical 2000s home", True),
    ("D", "#fdd20a", "Average, typical older home", True),
    ("E", "#c25700", "Below average", False),
    ("F", "#c43712", "Poor", False),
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
        ("How long does a BER assessment take?", "The on-site survey takes 1-2 hours for most homes. Your BER Certificate and Advisory Report are published on the SEAI register, usually within an estimated 48 hours."),
        (f"Do I need a BER Cert to sell or rent my home in {n}?", "Yes. Under Irish law a BER is required when a property is advertised for sale or rent, and the rating must be shown in all advertisements."),
        ("How long is a BER Cert valid?", "A BER Certificate is valid for up to 10 years, provided there are no material changes to the property that would affect its energy performance."),
        ("Do I need a BER for an SEAI grant?", f"Many SEAI home energy grants require a BER assessment before and/or after works. We can carry out pre- and post-works BERs anywhere in {n}."),
        (f"Who needs a BER Certificate in {n}?", f"Anyone selling or renting a home or commercial property in {label} needs a BER, as do owners of new builds before occupation, homeowners applying for many SEAI grants, and buyers securing a green mortgage."),
        ("What is the new A0-G BER scale?", "Since 24 May 2026, new BERs use a simplified 8-band scale from A0 to G instead of the previous 15 bands (A1-G). A0 is reserved for homes that use no fossil fuels. Existing A1-G certificates remain valid for up to 10 years."),
        (f"How can I improve my BER rating in {n}?", "The biggest gains usually come from attic and wall insulation, upgrading windows and doors, and replacing oil, gas or solid-fuel boilers with a heat pump. Your Advisory Report lists the most effective upgrades for your home."),
        ("Can I book a BER assessment online?", f"Yes. Send your details through the quote form with your location in {n}, choose a date and time, and we will confirm your booking."),
    ]


def schema_for(c, canonical, faqs, brand):
    biz_id = canonical + "#business"
    graph = [
        {
            "@type": "ProfessionalService",
            "@id": biz_id,
            "name": brand,
            "description": f"SEAI-registered BER assessments for homes and businesses across {c['county_label']}, carried out by Sean & the team of SEAI-registered assessors.",
            "url": canonical,
            "telephone": c["phone_tel"],
            "priceRange": c["price_range"],
            "address": {"@type": "PostalAddress", "addressLocality": c["geo_placename"],
                        "addressRegion": c["county_label"], "addressCountry": "IE"},
            "geo": {"@type": "GeoCoordinates", "latitude": c["center"][0], "longitude": c["center"][1]},
            "areaServed": [{"@type": "AdministrativeArea", "name": c["county_label"]}]
            + [{"@type": "Place", "name": f"{t}, {c['short']}"} for t in c["all_towns"]],
            "openingHoursSpecification": [{"@type": "OpeningHoursSpecification",
                                           "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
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


def district_pages(county, districts, zones):
    """Build both numbered districts and named neighbourhoods within the county."""
    pages = {}
    nums = [d["num"] for d in districts]
    locations = {f"{county['slug']}-{d['num'].lower()}": d.copy() for d in districts}
    for slug, zone in zones.items():
        locations.setdefault(slug, {}).update(zone)
    for i, (slug, d) in enumerate(locations.items()):
        areas = d["areas"]
        if "num" in d:
            num = d["num"]
            name = f"{county['name']} {num}"
            code = f"D{num.zfill(2)}"
        else:
            name, code = d["name"], d["eircode"]
        codes = [code, *d.get("additional_eircodes", [])]
        coverage = " and ".join(codes)
        names = [a[0] for a in areas]
        listed = ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]
        lat = sum(a[1] for a in areas) / len(areas)
        lng = sum(a[2] for a in areas) / len(areas)
        others = [f"{county['name']} {n}" for n in (nums[max(0, i - 3):i] + nums[i + 1:i + 4])]
        c = dict(county)
        c.update({
            "slug": slug, "name": name, "short": name, "county_label": name,
            "province": county["county_label"], "geo_placename": name, "center": [lat, lng],
            "zoom": 13, "focus_zoom": 15, "fit_towns": True, "boundary_slug": county["slug"],
            "stats_scope": county["name"],
            "title": f"BER Cert {name} ({', '.join(names[:2])}) | SEAI BER Assessors from est. €{county['prices']['apartment']}",
            "meta_description": f"Need a BER Cert in {name}? Book your local SEAI-registered BER assessor in {listed}. Fast BER certs from est. €{county['prices']['apartment']}, open Monday to Sunday.",
            "og_description": f"Book your BER assessment anywhere in {name} ({listed}) with a local SEAI-registered assessor. Certs in an estimated 48 hours.",
            "hero_lead": f"We carry out BER assessments for homes across {name}, including {listed}, with certificates typically published within an estimated 48 hours.",
            "travel_tick": f"No travel charges in {name}",
            "areas_intro": f"We cover every street in {name}, including {listed}, with appointments usually available within 2-3 working days.",
            "eircodes": [[key, name] for key in codes],
            "pricing_note": f"No travel or parking charges anywhere in {name}.",
            "cost_answer": f"A BER Cert in {name} typically costs from est. €{county['prices']['apartment']} for an apartment and est. €{county['prices']['house']}-€{county['prices']['large']} for a house, depending on size and type. Prices are estimates - the final price is confirmed before booking. There are no travel or parking charges in {name}.",
            "towns_heading": f"{name} Areas We Cover",
            "towns_intro": f"SEAI-registered BER assessments across all of {name}: {listed}.",
            "map_towns": areas, "all_towns": names, "footer_areas": names[:6],
            "nearby": others, "nearby_heading": f"Other {county['name']} areas",
        })
        if slug in zones:
            c.update({
                "title": d.get("title", f"BER Cert {name} | Local SEAI BER Assessors in {coverage}"),
                "meta_description": d.get("meta_description", d["hero_lead"]),
                "og_description": d.get("og_description", d["hero_lead"]),
                "hero_lead": d["hero_lead"],
                "why_local": d["why_local"],
                "local_copy": d["local_copy"],
                "landmarks": d["landmarks"],
                "areas_intro": f"Select a location to explore our {coverage} coverage. Use your full Eircode when sending your details.",
                "area_plural": "local areas", "area_article": "an area",
                "a_or_an": "an" if name[0] in "AEIOU" else "a",
                "zoom": 16 if "num" not in d else 13,
                "focus_zoom": 17 if "num" not in d else 15,
                "nearby": [], "reviews": [], "boundary_slug": None,
                "copy_version": d.get("copy_version"),
            })
        pages[c["slug"]] = c
    return pages


def resolve_copy(c, copy_versions):
    """Apply the assigned copy version and expand [Area], [Eircode], and [County] placeholders."""
    ver = c.get("copy_version")
    if not ver:
        return None
    tpl_copy = copy.deepcopy(copy_versions[str(ver)])
    area = c["name"]
    codes = [e[0] for e in c["eircodes"]]
    e1 = codes[0]
    e2 = codes[1] if len(codes) > 1 else codes[0]
    elist = " and ".join(codes) if len(codes) > 1 else codes[0]
    ephrase = f"Eircodes {elist}" if len(codes) > 1 else f"Eircode {elist}"
    area_county = area if (area == "Cork City" or "Dublin" in area) else f"{area} Dublin"
    repl = {
        "[Area]": area,
        "[Eircode1]": e1,
        "[Eircode2]": e2,
        "[EircodeList]": elist,
        "[EircodePhrase]": ephrase,
        "[AreaCounty]": area_county,
    }

    def sub(val):
        if isinstance(val, str):
            for k, v in repl.items():
                val = val.replace(k, v)
            if "[" in val or "]" in val:
                raise ValueError(f"Unresolved placeholder in {c['slug']}: {val}")
            return val
        if isinstance(val, list):
            return [sub(x) for x in val]
        if isinstance(val, dict):
            return {k: sub(v) for k, v in val.items()}
        return val

    return sub(tpl_copy)


def link_keywords(slug, resolved_copy, area):
    """Randomly pick 5-7 distinct keyword anchors to https://www.theberman.eu/ per domain."""
    target = "https://www.theberman.eu/"
    esc_area = html_lib.escape(area)
    rng = random.Random(f"kw:{slug}:20261226")

    def link_first(text, phrase):
        esc_text = html_lib.escape(text)
        idx = esc_text.find(phrase)
        if idx == -1:
            raise ValueError(f"Keyword phrase {phrase!r} not found in {text!r}")
        before, after = esc_text[:idx], esc_text[idx + len(phrase):]
        return f'{before}<a class="kw-link" href="{target}">{phrase}</a>{after}'

    cert_kw = f"BER certificate in {esc_area}" if f"BER certificate in {esc_area}" in html_lib.escape(resolved_copy["hero_lead_1"]) else f"BER cert in {esc_area}"
    ber_kw = "Building Energy Rating (BER)" if "Building Energy Rating (BER)" in resolved_copy["what_intro"] else "Building Energy Rating"
    price_kw = f"BER cert cost in {esc_area}" if f"BER cert cost in {esc_area}" in html_lib.escape(resolved_copy["pricing_intro"]) else f"BER cert price in {esc_area}"
    seai_idx = 0 if "official SEAI register" in resolved_copy["why_cards"][0]["p"] else 1
    seai_kw = "official SEAI register" if "official SEAI register" in resolved_copy["why_cards"][seai_idx]["p"] else "SEAI-registered"
    grant_kw = rng.choice(["SEAI Better Energy Homes", "One Stop Shop", "green mortgage"])
    faq0_kw = f"BER cert cost in {esc_area}" if price_kw == f"BER cert price in {esc_area}" else f"BER cert price in {esc_area}"

    visible_slots = [
        ("hero_lead_1", cert_kw),
        ("hero_lead_2", f"BER assessment in {esc_area}"),
        ("step_3", "BER Certificate and Advisory Report"),
        ("what_intro", ber_kw),
        ("pricing_intro", price_kw),
        ("why_seai", seai_kw),
        ("why_grant", grant_kw),
        ("coverage_intro", f"BER certs in {esc_area}"),
    ]
    faq_slots = [
        ("faq_0", faq0_kw),
        ("faq_1", f"BER cert for selling in {esc_area}"),
        ("faq_2", f"BER cert for renting in {esc_area}"),
        ("faq_3", f"BER cert for SEAI grant in {esc_area}"),
    ]
    total = rng.choice([5, 6, 7])
    n_faq = rng.randint(1, min(3, total - 3))
    n_vis = total - n_faq
    chosen = dict(rng.sample(visible_slots, n_vis) + rng.sample(faq_slots, n_faq))

    for field in ("hero_lead_1", "hero_lead_2", "what_intro", "pricing_intro", "coverage_intro"):
        resolved_copy[f"{field}_html"] = link_first(resolved_copy[field], chosen[field]) if field in chosen else html_lib.escape(resolved_copy[field])
    for i, step in enumerate(resolved_copy["steps"]):
        step["p_html"] = link_first(step["p"], chosen["step_3"]) if (i == 3 and "step_3" in chosen) else html_lib.escape(step["p"])
    for i, card in enumerate(resolved_copy["why_cards"]):
        if i == seai_idx and "why_seai" in chosen:
            card["p_html"] = link_first(card["p"], chosen["why_seai"])
        elif i == 4 and "why_grant" in chosen:
            card["p_html"] = link_first(card["p"], chosen["why_grant"])
        else:
            card["p_html"] = html_lib.escape(card["p"])
    resolved_copy["faqs_html"] = [
        (q, link_first(a, chosen[f"faq_{i}"]) if f"faq_{i}" in chosen else html_lib.escape(a))
        for i, (q, a) in enumerate(resolved_copy["faqs"])
    ]


def build_domain_link_map(pages, domains_cfg):
    """Assign each zone 4-5 varied domain links (mix of nearby & wider areas) with balanced inbound links."""
    zone_slugs = sorted(s for s, p in pages.items() if p.get("copy_version") and (domains_cfg.get(s) or []))
    rng = random.Random(20261226)
    inbound = {s: 0 for s in zone_slugs}
    order = list(zone_slugs)
    rng.shuffle(order)
    result = {}

    for idx, slug in enumerate(order):
        k = 4 if idx % 2 == 0 else 5
        lat0, lng0 = pages[slug]["center"]
        by_dist = sorted(
            (s for s in zone_slugs if s != slug),
            key=lambda s: math.hypot(lat0 - pages[s]["center"][0], lng0 - pages[s]["center"][1]),
        )
        near_pool = by_dist[:10] if slug != "cork-city" else by_dist
        wide_pool = [s for s in by_dist if s not in near_pool]

        # Prioritize under-linked domains + randomized selection so every domain differs and none are orphaned.
        n_near = 3 if (slug != "cork-city" and k == 5) else (2 if slug != "cork-city" else k)
        near_ranked = sorted(near_pool, key=lambda s: (inbound[s], rng.random()))
        picks = near_ranked[:n_near]
        rem_pool = [s for s in (wide_pool or by_dist) if s not in picks]
        wide_ranked = sorted(rem_pool, key=lambda s: (inbound[s], rng.random()))
        picks.extend(wide_ranked[: k - len(picks)])
        rng.shuffle(picks)
        for p in picks:
            inbound[p] += 1
        result[slug] = [(pages[s]["name"], f"https://{domains_cfg[s][0]}/") for s in picks]
    return result


def main():
    domains_cfg = json.loads((ROOT / "domains.json").read_text())["counties"]
    service = json.loads((ROOT / "service.json").read_text())
    data = ROOT / "data"
    copy_versions = json.loads((data / "copy_versions.json").read_text())
    counties = {p.stem: {**service, **json.loads(p.read_text())}
                for p in sorted(data.glob("*.json")) if p.stem != "copy_versions"}
    pages = {slug: c for slug, c in counties.items() if not c.get("zones_only")}
    for slug, county in counties.items():
        districts = data / "districts" / f"{slug}.json"
        zones = data / "zones" / f"{slug}.json"
        local_pages = district_pages(
            county,
            json.loads(districts.read_text()) if districts.exists() else [],
            json.loads(zones.read_text()) if zones.exists() else {},
        )
        duplicates = pages.keys() & local_pages.keys()
        if duplicates:
            raise SystemExit(f"Duplicate page slugs: {duplicates}")
        pages.update(local_pages)

    def canonical_for(slug):
        # Without a listed domain, "/" = root of whichever domain serves the page.
        hosts = domains_cfg.get(slug) or []
        return f"https://{hosts[0]}/" if hosts else "/"

    def county_url(name):
        slug = name.lower().replace(" ", "-")
        if slug not in pages:
            return None
        hosts = domains_cfg.get(slug) or []
        return f"https://{hosts[0]}/" if hosts else f"/{slug}/"

    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=select_autoescape(["j2", "html"]))
    tpl = env.get_template("county.html.j2")
    year = datetime.date.today().year
    domain_links_map = build_domain_link_map(pages, domains_cfg)

    for slug, c in pages.items():
        c.setdefault("boundary_slug", slug)
        c.setdefault("stats_scope", c["name"])
        c.setdefault("nearby_heading", "Nearby counties")
        resolved_copy = resolve_copy(c, copy_versions)
        c["page_copy"] = resolved_copy
        if resolved_copy:
            link_keywords(slug, resolved_copy, c["name"])
            c["nearby_domains"] = domain_links_map[slug]
            has_cork = any(name == "Cork City" for name, _ in c["nearby_domains"])
            c["nearby_domains_label"] = "Other Irish BER Cert areas we cover:" if (slug == "cork-city" or has_cork) else "Explore other Dublin BER Cert areas:"
            c["local_copy"] = resolved_copy["local_copy"]
            c["landmarks"] = [
                {**lm, "caption": resolved_copy["landmarks_captions"][idx]}
                for idx, lm in enumerate(c["landmarks"])
            ]
            faqs = [(q, a) for q, a in resolved_copy["faqs"]]
        else:
            faqs = faqs_for(c)
        canonical = canonical_for(slug)
        brand = f"BER {c['name']}"
        page_js = json.dumps({
            "center": c["center"], "zoom": c["zoom"], "focusZoom": c["focus_zoom"], "fitTowns": c.get("fit_towns", False),
            "countyName": c["name"], "leadEndpoint": LEAD_ENDPOINT, "mapTowns": c["map_towns"],
        }, ensure_ascii=False)
        og_image = f"{canonical}og/{slug}.jpg" if canonical.startswith("https") else None
        absolute_canonical = canonical.startswith("https")
        inline_css = (ROOT / "assets" / "styles.css").read_text()
        html = tpl.render(c=c, canonical=canonical, brand=brand, year=year, faqs=faqs,
                          schema=schema_for(c, canonical, faqs, brand), page_js=page_js, whatsapp=WHATSAPP,
                          og_image=og_image, inline_css=inline_css, absolute_canonical=absolute_canonical,
                          ICONS=ICONS, BANDS=BANDS, PROVINCES=PROVINCES, county_url=county_url)
        if c.get("landmarks"):
            html = "\n".join(line.rstrip() for line in html.splitlines())
        out = ROOT / slug / "index.html"
        out.parent.mkdir(exist_ok=True)
        out.write_text(html)
        print("built", out.relative_to(ROOT), "->", canonical)

        seo = ROOT / "seo" / slug
        seo.mkdir(parents=True, exist_ok=True)
        sitemap_line = "\nSitemap: " + canonical + "sitemap.xml\n" if canonical.startswith("https") else "\n"
        (seo / "robots.txt").write_text("User-agent: *\nAllow: /\n" + sitemap_line)
        if canonical.startswith("https"):
            lastmod = datetime.date.today().isoformat()
            (seo / "sitemap.xml").write_text(
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                f"  <url><loc>{canonical}</loc><lastmod>{lastmod}</lastmod>"
                "<changefreq>daily</changefreq><priority>1.0</priority></url>\n</urlset>\n")
            areas = ", ".join(c["all_towns"][:8])
            eircodes = " and ".join(e[0] for e in c["eircodes"])
            (seo / "llms.txt").write_text(f"""# BER Cert {c['name']}

> SEAI-registered BER (Building Energy Rating) assessments in {c['name']}, Ireland, carried out by Sean & the team of SEAI-registered assessors. Certificates published on the SEAI national register, usually within an estimated 48 hours. Open Monday to Sunday.

## Contact
- Phone: {c['phone_display']} ({c['phone_tel']})
- Email: {c['email']}
- Book online: {canonical}

## Coverage
- Eircode areas: {eircodes}
- Areas served include: {areas}

## Prices (incl. VAT)
- Apartment BER Cert: from est. €{c['prices']['apartment']}
- House BER Cert (up to 3 bed): from est. €{c['prices']['house']}
- Large house BER Cert (4+ bed): from est. €{c['prices']['large']}

## Key facts
- A BER is legally required when selling or renting a property in Ireland.
- BER certificates are valid for up to 10 years.
- Since 24 May 2026, new BERs use the simplified A0-G 8-band scale.
- Assessments are carried out by Sean & the team of fully qualified, SEAI-registered BER assessors.

## Links
- [BER Cert {c['name']}]({canonical}): book a local BER assessment online
""")

    # Fallback robots/sitemap/llms for unmapped hosts and preview URLs.
    (ROOT / "seo" / "home").mkdir(parents=True, exist_ok=True)
    (ROOT / "seo" / "home" / "robots.txt").write_text("User-agent: *\nDisallow: /\n")
    (ROOT / "seo" / "home" / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n</urlset>\n')
    (ROOT / "seo" / "home" / "llms.txt").write_text("# BER Cert Ireland\n\n> Local BER landing pages by area. Each domain serves one zone.\n")

    # Vercel: redirect www. aliases to root domain, and serve each domain's page folder at "/".
    redirects = []
    rewrites = []
    host_map = {}

    def host_routes(slug, host):
        rewrites.append({"source": "/", "has": [{"type": "host", "value": host}], "destination": f"/{slug}/"})
        if (ROOT / "seo" / slug).exists():
            for f in ("robots.txt", "sitemap.xml", "llms.txt"):
                rewrites.append({"source": f"/{f}", "has": [{"type": "host", "value": host}], "destination": f"/seo/{slug}/{f}"})

    for slug, hosts in domains_cfg.items():
        if slug not in pages:
            raise SystemExit(f"domains.json maps to '{slug}' but no such page exists")
        if len(hosts) > 1:
            primary = hosts[0]
            for alias in hosts[1:]:
                redirects.append({
                    "source": "/:path*",
                    "has": [{"type": "host", "value": alias}],
                    "destination": f"https://{primary}/:path*",
                    "permanent": True,
                })
        for host in hosts:
            if host in host_map:
                raise SystemExit(f"{host} already maps to {host_map[host]}")
            host_map[host] = slug
        if hosts:
            host_routes(slug, hosts[0])
    # Any other domain containing the page name opens it, e.g. bercertdublin10.ie -> /dublin-10/.
    # Longest keys first so "dublin10" wins over "dublin1" and "dublin".
    keys = sorted(((slug.replace("-", ""), slug) for slug in pages), key=lambda k: -len(k[0]))
    for _key, slug in keys:
        pattern = ".*" + slug.replace("-", "-?") + ".*"
        host_routes(slug, pattern)
    rewrites.append({"source": "/", "destination": "/home/"})
    for f in ("robots.txt", "sitemap.xml", "llms.txt"):
        rewrites.append({"source": f"/{f}", "destination": f"/seo/home/{f}"})
    vercel = {"cleanUrls": True, "trailingSlash": True, "redirects": redirects, "rewrites": rewrites}
    (ROOT / "vercel.json").write_text(json.dumps(vercel, indent=2) + "\n")
    print("wrote vercel.json with", len(redirects), "redirects and", len(rewrites) - 1, "host rewrites")

    # Fallback home page (preview URLs / unmapped domains).
    links = "\n".join(f'      <li><a href="/{s}/">BER Cert {c["name"]}</a></li>' for s, c in pages.items())
    # Must not live at /index.html: Vercel serves files before rewrites, which would block the host rewrites for "/".
    (ROOT / "home").mkdir(exist_ok=True)
    (ROOT / "home" / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en-IE"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>BER Cert Ireland | {BRAND}</title><meta name="robots" content="noindex">
<script>(function(){{var m={json.dumps(host_map)};var k={json.dumps(keys)};var h=location.hostname.toLowerCase().replace(/-/g,"");var s=m[location.hostname.toLowerCase()];for(var i=0;!s&&i<k.length;i++)if(h.indexOf(k[i][0])>-1)s=k[i][1];if(s)location.replace("/"+s+"/");}})();</script>
<link rel="icon" type="image/png" sizes="32x32" href="/assets/favicon-32.png">
<link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
<link rel="stylesheet" href="/assets/styles.css"></head>
<body><main class="section"><div class="container"><div class="section-head"><h1>BER Cert by Area</h1></div>
<ul class="counties">
{links}
</ul></div></main></body></html>
""")
    print("wrote home/index.html")


if __name__ == "__main__":
    main()
