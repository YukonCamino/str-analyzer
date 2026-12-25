import json, subprocess, datetime, os, urllib.parse, urllib.request

CDN = "https://photos.zillowstatic.com/fp/"
PHOTOS_BASE = "photos/"

# Map from old b64 key to local image filename
B64_FILES = {
    "4":  "1335-fortuna-ave.jpg",
    "5":  "56367-scandia-ln.jpg",
    "6":  "8500-samel-rd.jpg",
    "7":  "1224-shangri-la-rd.jpg",
    "8":  "4650-sizer-canyon-rd.jpg",
    "9":  "7276-encina-rd.jpg",
    "10": "877-e-phillips-rd.jpg",
    "11": "63300-tilford-way.jpg",
    "12": "2351-n-cambria-ave.jpg",
}

def b64(k): return f"{PHOTOS_BASE}{B64_FILES[k]}"
def zillow_img(h): return f"{CDN}{h}-cc_ft_1536.jpg"

def zillow_url(addr):
    a = addr.replace(',','').replace(' ','-').replace('--','-')
    return f"https://www.zillow.com/homes/{a}_rb/"

# FIND THIS HOUSE ON AIRROI.
#
# The same thing the button in Zero does, ported here on 12 November 2026
# at Alex's request. AirROI's Atlas takes a polygon of points in its query
# string, so a small box drawn around the house opens the map on this
# street rather than on the whole town, which is the slow part of looking
# a property up.
#
# 0.0035 degrees is about 390 metres, so the box is roughly a quarter mile
# across. Same figure as Zero uses, deliberately: the two should agree.
AIRROI_BOX = 0.0035

# SEARCH AIRBNB WHERE THIS HOUSE IS.
#
# Added on 12 November 2026, for the cards that have no airbnb_link yet.
# A linked card points at the actual listing; this points at whatever is
# let within the same box the AirROI button draws, which is how you find
# out whether the house is already a rental and what its neighbours ask.
#
# `search_by_map=true` with the four bounds is what makes Airbnb search
# the RECTANGLE rather than guess a town from a text query. Checked
# against a real box on 12 November 2026: it answered "Homes in map
# area", two homes, with prices.
def airbnb_search_url(lat, lon):
    d = AIRROI_BOX
    q = {
        "search_by_map": "true",
        "ne_lat": round(lat + d, 6), "ne_lng": round(lon + d, 6),
        "sw_lat": round(lat - d, 6), "sw_lng": round(lon - d, 6),
        "zoom": 15,
    }
    return "https://www.airbnb.com/s/homes?" + urllib.parse.urlencode(q)

# No coordinates, so there is no box to draw: fall back to Airbnb's own
# text search on the address. Less precise, but never nothing.
def airbnb_text_url(addr):
    return "https://www.airbnb.com/s/" + urllib.parse.quote(addr, safe="") + "/homes"

def airroi_url(lat, lon):
    d = AIRROI_BOX
    pts = [[lat + d, lon - d], [lat + d, lon + d],
           [lat - d, lon + d], [lat - d, lon - d]]
    pts = [[round(a, 6), round(b, 6)] for a, b in pts]
    # Compact JSON, then URL-encoded, which is the shape the Atlas expects.
    # &amp; rather than a bare &, because this goes straight into an href.
    # A bare & in HTML is the start of an entity; "&points" happens to be
    # harmless today only because no entity is named that.
    return ("https://www.airroi.com/atlas/str-properties?geo=polygon&amp;points="
            + urllib.parse.quote(json.dumps(pts, separators=(",", ":"))))

LATLNG = {
    "940 Hemming Way, Frazier Park, CA 93225": (34.826216, -118.940309),
    "1716 Zion Way, Pine Mountain Club, CA 93222": (34.83975, -119.163864),
    "4137 Grant Trl, Frazier Park, CA 93225": (34.820995, -118.95505),
    "219 Pine Canyon Dr, Frazier Park, CA 93225": (34.818707, -118.95014),
    "2073 Deer Trl, Yucca Valley, CA 92284": (34.215427, -116.44509),
    "1335 Fortuna Ave, Landers, CA 92285": (34.274045, -116.426363),
    "56367 Scandia Ln, Yucca Valley, CA 92284": (34.195217, -116.432860),
    "8500 S Samel Rd, Morongo Valley, CA 92256": (34.097905, -116.511178),
    "1224 Shangri La Rd, Joshua Tree, CA 92252": (34.231430, -116.323253),
    "4650 Sizer Canyon Rd, Johnson Valley, CA 92285": (34.334711, -116.553058),
    "7276 Encina Rd, Joshua Tree, CA 92252": (34.120662, -116.324009),
    "877 E Phillips Rd, Landers, CA 92285": (34.265415, -116.325323),
    "63300 Tilford Way, Joshua Tree, CA 92252": (34.213345, -116.281674),
    "2351 N Cambria Ave, Landers, CA 92285": (34.291757, -116.430646),
    "50740 Santa Rosa Plz APT 2, La Quinta, CA 92253": (33.679208, -116.302189),
    "1111 E Palm Canyon Dr #104, Palm Springs, CA 92264": (33.801331, -116.535952),
    "909 E Big Bear Blvd, Big Bear City, CA 92314": (34.26143, -116.8289),
    "7025 Park Blvd, Joshua Tree, CA 92252": (34.12542, -116.314835),
    "845 Moreno Ln, Sugarloaf, CA 92386": (34.2405, -116.8290),
    "4537 Anita Ave, Yucca Valley, CA 92284": (34.170580, -116.367336),
    "69450 Amboy Rd, Twentynine Palms, CA 92277": (34.164160, -116.148522),
    "376 Riverside Ave, Sugarloaf, CA 92386": (34.245452, -116.834467),
    "396 Kern Ave, Sugarloaf, CA 92386": (34.244957, -116.835238),
    "697 Villa Grove Ave, Big Bear City, CA 92314": (34.238971, -116.855846),
    "346 San Bernardino Ave, Sugarloaf, CA 92386": (34.246000, -116.833860),
    "446 Riverside Ave, Sugarloaf, CA 92386": (34.244053, -116.834633),
    "872 Hill Ln, Big Bear Lake, CA 92315": (34.237048, -116.932207),
    "69538 Jim Pine Rd #29, Twentynine Palms, CA 92277": (34.205124, -116.145570),
    "1388 Jemez Trl, Landers, CA 92285": (34.273390, -116.454986),
    "57920 Buena Vista Dr, Yucca Valley, CA 92284": (34.164106, -116.399646),
    "2088 Acoma Trl, Landers, CA 92285": (34.287326, -116.439652),
    "60654 Mitch Ln, Landers, CA 92285": (34.280575, -116.338752),
    "6242 Mandarin Rd, Yucca Valley, CA 92284": (34.140062, -116.405757),
    "6429 Palo Alto Ave, Yucca Valley, CA 92284": (34.138284, -116.406534),
    "58860 Ocotillo Dr, Yucca Valley, CA 92284": (34.156848, -116.379172),
    "8729 Rockhaven Rd, Joshua Tree, CA 92252": (34.095479, -116.268885),
    "72767 Mesquite Dunes Rd, Twentynine Palms, CA 92277": (34.210884, -116.073092),
    "55921 Ornelas Ln, Landers, CA 92285": (34.292666, -116.443584),
    "290 Bluegrass Rd, Twentynine Palms, CA 92277": (34.248055, -116.128342),
    "1564 Luna Mesa Rd, Yucca Valley, CA 92284": (34.224156, -116.391249),
    "6888 Sunnyhill Rd, Joshua Tree, CA 92252": (34.127972, -116.328287),
    "4883 Avenida La Candela, Joshua Tree, CA 92252": (34.164303, -116.314651),
    "56674 Cone Blvd, Landers, CA 92285": (34.287687, -116.426631),
    "5188 Godwin Rd, Twentynine Palms, CA 92277": (34.157590, -115.933533),
    "5188 Godwin Rd (house hack), Twentynine Palms, CA 92277": (34.158390, -115.933533),
}

# COORDINATES FOR THE ADDRESSES THE TABLE ABOVE DOES NOT NAME.
#
# LATLNG is hand-written and covers 45 of the properties. The rest had no
# AirROI button at all, so they are looked up once, at build time, and
# kept in latlng.json beside this file. After the first run it is a file
# read and nothing else.
#
# The US Census geocoder: free, no key, no account, and it answers with
# the address it actually matched, so a wrong match is visible rather
# than silent. The same source Zero uses, so the two agree.
#
# IT NEVER STOPS A BUILD. No network, a timeout, a bad answer: the house
# simply has no button, exactly as before this existed.
LATLNG_CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "latlng.json")

def _load_cache():
    try:
        with open(LATLNG_CACHE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}

# SOME "ADDRESSES" ARE ALREADY COORDINATES. Two of the unlisted desert
# parcels are written as "GPS: 34.30113, -116.42657 (unlisted)", because
# they have no street address to give. Sending that to a geocoder is
# pointless; the numbers are right there in the string.
_GPS_RE = __import__("re").compile(
    r"GPS:\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)", __import__("re").I)

def _gps_in(addr):
    m = _GPS_RE.search(addr or "")
    if not m:
        return None
    return {"lat": float(m.group(1)), "lon": float(m.group(2)), "matched": "GPS in the address"}

def _geocode(addr):
    url = ("https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
           "?benchmark=Public_AR_Current&format=json&address="
           + urllib.parse.quote(addr))
    try:
        with urllib.request.urlopen(url, timeout=15) as r:
            j = json.loads(r.read().decode("utf-8"))
        m = (j.get("result", {}).get("addressMatches") or [None])[0]
        if not m:
            return None
        c = m["coordinates"]
        return {"lat": c["y"], "lon": c["x"], "matched": m.get("matchedAddress", "")}
    except Exception as e:
        print(f"  geocode failed for {addr}: {e}")
        return None

def fill_latlng(addresses):
    """Make sure every address has coordinates, looking up only the new ones."""
    cache = _load_cache()
    fresh = 0
    for a in addresses:
        if a in LATLNG or a in cache:
            continue
        hit = _gps_in(a) or _geocode(a)
        # A miss is remembered too, as null, or every build asks again
        # about the same unfindable address.
        cache[a] = hit
        fresh += 1
        if hit:
            print(f"  placed {a} -> {hit['matched']}")
        else:
            print(f"  could not place {a}")
    if fresh:
        try:
            with open(LATLNG_CACHE, "w", encoding="utf-8") as f:
                json.dump(cache, f, indent=1, sort_keys=True)
        except Exception as e:
            print(f"  could not write {LATLNG_CACHE}: {e}")
    for a, hit in cache.items():
        if hit and a not in LATLNG:
            LATLNG[a] = (hit["lat"], hit["lon"])
    return fresh

def fmt_money(v):
    if v is None: return "N/A"
    neg = v < 0
    s = f"${abs(v):,.0f}"
    return f"-{s}" if neg else f"+{s}"

def fmt_plain(v):
    if v is None: return "N/A"
    return f"${abs(v):,.0f}"

UTILITIES = 391  # fixed monthly utilities per property

def compute(price, annual_rev, piti_30, down_30, sqft, has_pool=False, hoa=0, util=None, furnished=False, clean_pct=0.23):
    furnishing = 0 if furnished else sqft * 16
    buyer_agent = price * 0.025
    closing = price * 0.02
    supp_tax = price * 0.0125
    startup = down_30 + furnishing + buyer_agent + closing + supp_tax
    util = UTILITIES if util is None else util
    if not annual_rev or annual_rev <= 0:
        return {"mo_rev":0,"piti":piti_30,"cleaning":0,"clean_pct":clean_pct,"pool":250 if has_pool else 0,"utilities":util,"hoa":hoa,
                "cf":None,"coc":None,"down":down_30,"furnishing":furnishing,
                "buyer_agent":buyer_agent,"closing":closing,"supp_tax":supp_tax,"startup":startup,
                "annual_rev":annual_rev or 0,"no_rev":True}
    mo = annual_rev / 12
    cl = mo * clean_pct
    po = 250 if has_pool else 0
    cf = mo - piti_30 - util - hoa - cl - po
    coc = (cf * 12) / startup * 100 if startup > 0 else 0
    return {"mo_rev":mo,"piti":piti_30,"cleaning":cl,"clean_pct":clean_pct,"pool":po,"utilities":util,"hoa":hoa,
            "cf":cf,"coc":coc,"down":down_30,"furnishing":furnishing,
            "buyer_agent":buyer_agent,"closing":closing,"supp_tax":supp_tax,"startup":startup,
            "annual_rev":annual_rev,"no_rev":False}

def card(p, show_source=None):
    f = p.get("fin")
    addr_parts = p["address"].split(",", 1)
    street = addr_parts[0]
    city_state = addr_parts[1].strip() if len(addr_parts) > 1 else ""
    zillow_link = p.get("zillow_link") or zillow_url(p["address"])
    airbnb_link = p.get("airbnb_link", "")
    img_src = p.get("img_src", "")
    img_tag = f'<img src="{img_src}" alt="{street}" onerror="this.style.display=\'none\';this.parentNode.classList.add(\'img-fallback\')">' if img_src else ''
    price_val = p.get("price")
    orig_ref = p["original_price"] if (p.get("original_price") and price_val and p["original_price"] > price_val) else price_val
    if orig_ref and price_val and orig_ref > price_val:
        price_fmt = f'<del>${orig_ref:,}</del> <span class="price-cur">${price_val:,}</span>'
    else:
        price_fmt = f'<span class="price-cur">${price_val:,}</span>' if price_val else ""
    price_da = f' data-price="{price_val}" data-orig-price="{orig_ref}"' if price_val else ''

    chips_html = ""
    if p.get("beds"): chips_html += f'<span class="chip chip-bed">{p["beds"]} bd</span>'
    if p.get("baths"): chips_html += f'<span class="chip chip-bath">{p["baths"]} ba</span>'
    if p.get("sqft"): chips_html += f'<span class="chip chip-sqft">{p["sqft"]:,} sqft</span>'
    if p.get("region"): chips_html += f'<span class="chip chip-region">{p["region"]}</span>'
    if show_source: chips_html += f'<span class="chip chip-source">{show_source}</span>'
    dom = p.get("dom")
    if dom is not None:
        if dom <= 30: dom_cls = "chip-dom-green"
        elif dom <= 60: dom_cls = "chip-dom-yellow"
        else: dom_cls = "chip-dom-red"
        chips_html += f'<span class="chip {dom_cls}" title="Days on Market">📅 {dom}d</span>'

    da = ""
    if f:
        da = f' data-annual-rev="{f["annual_rev"]}" data-piti="{f["piti"]:.4f}" data-pool="{f["pool"]}" data-base-startup="{f["startup"]:.4f}" data-util="{f["utilities"]}" data-hoa="{f["hoa"]}" data-clean="{f.get("clean_pct",0.23)}"'

    _cp = f.get("clean_pct", 0.23) if f else 0.23
    be_mo = ((f["piti"] + f["pool"] + f["utilities"] + f["hoa"]) / (1 - _cp)) if f else None
    if f and not f.get("no_rev"):
        mo_rev = f["mo_rev"]
        cf = f["cf"]
        cf_class = "positive" if cf >= 0 else "negative"
        _util_row = f'\n          <div class="cost-row"><span class="label">Utilities</span><span class="amount negative">-{fmt_plain(f["utilities"])}/mo</span></div>' if f["utilities"] else ''
        _hoa_row = f'\n          <div class="cost-row"><span class="label">HOA</span><span class="amount negative">-{fmt_plain(f["hoa"])}/mo</span></div>' if f["hoa"] else ''
        cash_rows = f'''
          <div class="cost-row"><span class="label">Mo. Revenue<span class="be-inline">(breakeven {fmt_plain(be_mo)})</span></span><span class="amount neutral mo-rev-val">+{fmt_plain(mo_rev)}/mo</span></div>
          <div class="cost-row"><span class="label">PITI (mtg+tax+ins)</span><span class="amount negative piti-val">-{fmt_plain(f["piti"])}/mo</span></div>{_util_row}{_hoa_row}
          <div class="cost-row"><span class="label">Cleaning ({_cp*100:.0f}%)</span><span class="amount negative cleaning-val">-{fmt_plain(f["cleaning"])}/mo</span></div>'''
        _pool_on = f["pool"] > 0
        _pool_chk = "checked" if _pool_on else ""
        cash_rows += f'\n          <div class="cost-row"><label class="label pool-label"><input type="checkbox" class="pool-check" onchange="recalcCard(this)" {_pool_chk}>Pool service</label><span class="amount {"negative" if _pool_on else "neutral"} pool-val">{"-$250" if _pool_on else "$0"}/mo</span></div>'
        cash_rows += f'\n          <div class="cost-row total-row"><span class="label">Net Cash Flow</span><span class="amount {cf_class} net-cf-val">{fmt_money(cf)}/mo</span></div>'
        cost_html = f'<div class="cost-breakdown">{cash_rows}\n        </div>'

        coc = f["coc"]
        bar_width = max(0, min(100, (min(max(coc,-20),50)+20)/70*100))
        bar_color = "#22c55e" if coc >= 0 else "#ef4444"
        coc_html = f'''<div class="coc-section">
          <div class="coc-label">Cash-on-Cash Return</div>
          <div class="coc-bar-wrap"><div class="coc-bar" style="width:{bar_width:.1f}%;background:{bar_color}"></div></div>
          <div class="coc-value {'coc-positive' if coc>=0 else 'coc-negative'}">{coc:+.1f}%</div>
        </div>'''

        rev_src = p.get("rev_source", "AirROI est.")
        rev_html = f'''<div class="rev-adjust">
          <div class="rev-adjust-header">
            <span class="rev-adjust-title">📊 Revenue Assumption</span>
            <span class="rev-tag">{rev_src}</span>
          </div>
          <div class="rev-adjust-row">
            <span>Annual Revenue</span>
            <input type="text" class="rev-input" value="{int(f['annual_rev']):,}" oninput="recalcCard(this)" onclick="this.select()">
          </div>
          <div class="rev-adjust-row"><span>Breakeven Revenue</span><span class="be-val">{fmt_plain(be_mo*12)}/yr</span></div>
          {f'<div class="rev-adjust-row comp-avg-row"><span>Comp avg</span><span>{p["comp_avg"]["occ"]:.0f}% occ · ${p["comp_avg"]["adr"]:,.0f} ADR</span></div>' if p.get("comp_avg") else ""}
        </div>'''
    else:
        _be_note = f'<div class="cost-row"><span class="label">Breakeven Revenue</span><span class="amount neutral be-note">{fmt_plain(be_mo)}/mo · {fmt_plain(be_mo*12)}/yr</span></div>' if f else ""
        _nr_rows = ''
        if f:
            _nr_rows += f'<div class="cost-row"><span class="label">PITI (mtg+tax+ins)</span><span class="amount negative piti-val">-{fmt_plain(f["piti"])}/mo</span></div>'
            if f["utilities"]: _nr_rows += f'<div class="cost-row"><span class="label">Utilities</span><span class="amount negative">-{fmt_plain(f["utilities"])}/mo</span></div>'
            if f["hoa"]: _nr_rows += f'<div class="cost-row"><span class="label">HOA</span><span class="amount negative">-{fmt_plain(f["hoa"])}/mo</span></div>'
        cost_html = f'<div class="cost-breakdown"><p class="no-data-msg">Revenue data not yet available</p>{_nr_rows}{_be_note}</div>'
        coc_html = '<div class="coc-section"><span class="coc-label">Cash-on-Cash Return</span><span class="coc-value coc-na" style="margin-left:auto">N/A</span></div>'
        rev_html = ''

    if f:
        startup_html = f'''<div class="startup-section">
          <div class="startup-title">Startup Costs</div>
          <div class="startup-row"><span>Down Payment (30%)</span><span class="down-val">{fmt_plain(f["down"])}</span></div>
          <div class="startup-row"><span>Furnishing ($16/sqft)</span><span>{'Included (fully furnished)' if f["furnishing"] == 0 else fmt_plain(f["furnishing"])}</span></div>
          <div class="startup-row"><span>Buyer\'s Agent (2.5%)</span><span class="agent-val">{fmt_plain(f["buyer_agent"])}</span></div>
          <div class="startup-row"><span>Closing Costs (est. 2%)</span><span class="closing-val">{fmt_plain(f["closing"])}</span></div>
          <div class="startup-row"><span>Supplemental Tax (1.25%)</span><span class="supp-val">{fmt_plain(f["supp_tax"])}</span></div>
          <div class="startup-row remodel-row">
            <span>Remodel Budget</span>
            <input type="text" class="remodel-input" placeholder="$0" oninput="recalcCard(this)">
          </div>
          <div class="startup-row startup-total"><span>Total Cash In</span><span class="startup-total-val">{fmt_plain(f["startup"])}</span></div>
        </div>'''
    else:
        startup_html = ""

    coc_val = f["coc"] if f else None
    if p.get("sold") or p.get("retired_label"): card_class = "property-card card-sold"
    elif coc_val is not None and coc_val > 0: card_class = "property-card card-green"
    elif coc_val is not None and coc_val < 0: card_class = "property-card card-red"
    else: card_class = "property-card"

    _ov = p.get("retired_label") or ("SOLD" if p.get("sold") else "")
    sold_html = f'<div class="sold-overlay">{_ov}</div>' if _ov else ""

    links_html = f'<a href="{zillow_link}" target="_blank" class="listing-btn zillow-btn">🏠 Zillow</a>'
    if airbnb_link and airbnb_link.startswith("http"):
        links_html += f'<a href="{airbnb_link}" target="_blank" class="listing-btn airbnb-btn">📍 AirBnB</a>'
    # FIND THIS HOUSE ON AIRROI, the same button Zero carries. It opens the
    # Atlas on a quarter-mile box around the house rather than on the town.
    # No button at all when the address could not be placed: a link to the
    # wrong part of the map is worse than no link.
    _ll_btn = LATLNG.get(p["address"])
    # NO LISTING LINKED YET, so offer to go and look. Only ever one of the
    # two: a card that already points at its Airbnb listing does not also
    # need a search for it.
    if not (airbnb_link and airbnb_link.startswith("http")):
        _search = airbnb_search_url(_ll_btn[0], _ll_btn[1]) if _ll_btn \
                  else airbnb_text_url(p["address"])
        _why = "Search Airbnb around this house" if _ll_btn \
               else "Search Airbnb for this address"
        links_html += (f'<a href="{_search.replace("&", "&amp;")}" target="_blank" '
                       f'class="listing-btn airbnb-search-btn" title="{_why}">'
                       f'🔍 Airbnb</a>')
    if _ll_btn:
        links_html += (f'<a href="{airroi_url(_ll_btn[0], _ll_btn[1])}" target="_blank" '
                       f'class="listing-btn airroi-btn" '
                       f'title="Open AirROI Atlas on this street">🔭 AirROI</a>')

    comps_html = ""
    if p.get("comps"):
        def _strip(c):
            stats = f'<span>{c["occ"]:.0f}% occ</span><span>${c["adr"]:,.0f} ADR</span><span>${c["annual_rev"]/1000:.1f}K/yr</span>'
            if c.get("url"):
                return f'<a href="{c["url"]}" target="_blank" class="comp-strip" title="{c["name"]}">{stats}<span class="cs-arrow">↗</span></a>'
            return f'<div class="comp-strip comp-strip-nolink" title="{c["name"]}">{stats}</div>'
        strips = "".join(_strip(c) for c in p["comps"])
        comps_html = f'<div class="comp-strips"><div class="comp-strips-title">Comps ({len(p["comps"])})</div>{strips}</div>'

    _ll = LATLNG.get(p["address"])
    ll_attr = f' data-lat="{_ll[0]}" data-lng="{_ll[1]}"' if _ll else ''
    return f'''<div class="{card_class}" data-addr="{p["address"]}"{ll_attr}{price_da}{da}>
      <div class="card-image{'' if img_src else ' img-fallback'}">
        {img_tag}
        <div class="price-badge" onclick="editPrice(this)" title="Click to enter a price cut">{price_fmt}</div>
        <button class="fav-btn" onclick="toggleFav(this)" title="Favorite">♥</button>
        {sold_html}
      </div>
      <div class="card-body">
        <div class="card-address">{street}</div>
        <div class="card-city">{city_state}</div>
        <div class="card-chips">{chips_html}</div>
        {cost_html}
        {coc_html}
        {rev_html}
        {startup_html}
        {comps_html}
        <div class="card-links">{links_html}</div>
      </div>
    </div>'''

def comp_card(p):
    addr_parts = p["address"].split(",", 1)
    street = addr_parts[0]; city_state = addr_parts[1].strip() if len(addr_parts)>1 else ""
    occ_pct = p.get("occ",0)*100; rev=p.get("annual_rev",0); adr=p.get("adr",0)
    listing_name=p.get("listing_name",""); notes=p.get("notes","")
    return f'''<div class="comp-card">
      <div class="comp-header">
        <div class="comp-address">{street}</div>
        <div class="comp-city">{city_state}</div>
        {f'<div class="comp-listing-name">{listing_name}</div>' if listing_name else ""}
      </div>
      <div class="comp-metrics">
        <div class="comp-metric"><span class="cm-label">Annual Revenue</span><span class="cm-value green">${rev:,}</span></div>
        <div class="comp-metric"><span class="cm-label">ADR</span><span class="cm-value">${adr}</span></div>
        <div class="comp-metric"><span class="cm-label">Occupancy</span><span class="cm-value">{occ_pct:.0f}%</span></div>
        <div class="comp-metric"><span class="cm-label">Rating</span><span class="cm-value">⭐ {p.get("rating","")}</span></div>
        <div class="comp-metric"><span class="cm-label">Reviews</span><span class="cm-value">{p.get("reviews","")}</span></div>
        <div class="comp-metric"><span class="cm-label">Mo. Revenue</span><span class="cm-value green">${rev//12:,}</span></div>
      </div>
      <div class="occ-bar-wrap"><div class="occ-bar" style="width:{min(100,occ_pct):.1f}%;background:#f97316"></div></div>
      {f'<div class="comp-notes">{notes}</div>' if notes else ""}
      <div class="card-links"><a href="{p.get("airbnb_link","#")}" target="_blank" class="listing-btn airbnb-btn">📍 View Listing</a></div>
    </div>'''

def tab_section(tab_id, title, properties_list, is_comp=False, show_sources=False):
    if is_comp:
        cards_html = "\n    ".join(comp_card(p) for p in properties_list)
        grid_class = "comp-grid"
    else:
        if show_sources:
            cards_html = "\n    ".join(card(p, show_source=p.get('_source')) for p in properties_list)
        else:
            cards_html = "\n    ".join(card(p) for p in properties_list)
        grid_class = "cards-grid"
    return f'''  <div id="tab-{tab_id}" class="tab-content" style="display:none">
    <div class="tab-header">
      <h2>{title}</h2>
      <span class="prop-count">{len(properties_list)} properties</span>
    </div>
    <div class="{grid_class}">
    {cards_html}
    </div>
  </div>'''

PH = ""

only_tab = [
    {"address":"1335 Fortuna Ave, Landers, CA 92285","region":"Landers","price":345000,"original_price":375000,"beds":2,"baths":1,"sqft":952,"dom":110,"img_src":b64("4"),"fin":compute(345000,4863.63,2166.38,103500.0,952)},
    {"address":"56367 Scandia Ln, Yucca Valley, CA 92284","region":"Yucca Valley","price":510000,"beds":1,"baths":2,"sqft":994,"dom":763,"img_src":b64("5"),"fin":compute(510000,0,3106.13,153000,994)},
    {"address":"8500 S Samel Rd, Morongo Valley, CA 92256","region":"Morongo Valley","price":320000,"original_price":439000,"beds":1,"baths":1,"sqft":936,"img_src":b64("6"),"airbnb_link":"https://www.airbnb.com/rooms/1096561622451349502","fin":compute(320000,81500,2023.91,96000.0,936)},
    {"address":"1224 Shangri La Rd, Joshua Tree, CA 92252","region":"Joshua Tree","price":215000,"original_price":325000,"beds":1,"baths":1,"sqft":1937,"img_src":b64("7"),"fin":compute(215000,0,1425.54,64500.0,1937)},
    {"address":"4650 Sizer Canyon Rd, Johnson Valley, CA 92285","region":"Johnson Valley","price":440000,"beds":2,"baths":1,"sqft":947,"dom":254,"img_src":b64("8"),"fin":compute(440000,36800,2707.13,132000,947)},
    {"address":"7276 Encina Rd, Joshua Tree, CA 92252","region":"Joshua Tree","price":374900,"original_price":399000,"beds":1,"baths":1,"sqft":662,"dom":118,"img_src":b64("9"),"zillow_link":"https://www.zillow.com/homedetails/7276-Encina-Rd-Joshua-Tree-CA-92252/337970717_zpid/","airbnb_link":"https://www.airbnb.com/rooms/971911711973779101","fin":compute(374900,62600,2336.95,112470,662)},
    {"address":"877 E Phillips Rd, Landers, CA 92285","region":"Landers","price":299000,"original_price":369000,"beds":1,"baths":1,"sqft":690,"dom":465,"img_src":b64("10"),"zillow_link":"https://www.zillow.com/homedetails/877-E-Phillips-Rd-Landers-CA-92285/17508176_zpid/","fin":compute(299000,26200,1903.48,89700,690)},
    {"address":"63300 Tilford Way, Joshua Tree, CA 92252","region":"Joshua Tree","price":399000,"beds":1,"baths":1,"sqft":900,"dom":1,"img_src":b64("11"),"zillow_link":"https://www.zillow.com/homedetails/63300-Tilford-Way-Joshua-Tree-CA-92252/17508509_zpid/","fin":compute(399000,90789.37,2474.19,119700,900,has_pool=True)},
    {"address":"2351 N Cambria Ave, Landers, CA 92285","region":"Landers","price":499000,"beds":3,"baths":2,"sqft":1467,"dom":6,"img_src":b64("12"),"zillow_link":"https://www.zillow.com/homedetails/2351-N-Cambria-Ave-Landers-CA-92285/463469847_zpid/","fin":compute(499000,94280.23,3043.90,149700,1467,has_pool=True)},
]
only_tab.sort(key=lambda p: p["fin"]["coc"] if p["fin"].get("coc") is not None else -999, reverse=True)

laquinta_tab = [
    {"address":"50740 Santa Rosa Plz APT 2, La Quinta, CA 92253","region":"La Quinta","price":315000,"beds":1,"baths":1,"sqft":682,"img_src":zillow_img("dbac82a7b26bc71760fc21cac9d4c4e2"),"airbnb_link":"https://www.airbnb.com/rooms/748771224286105523","fin":compute(315000,28400,1994.99,94500,682)},
    {"address":"1111 E Palm Canyon Dr #104, Palm Springs, CA 92264","region":"Palm Springs","price":300000,"original_price":315000,"beds":1,"baths":1,"sqft":525,"img_src":zillow_img("9bbdffe576f0deccf9d13cc5b425c219"),"zillow_link":"https://www.zillow.com/homedetails/1111-E-Palm-Canyon-Dr-104-Palm-Springs-CA-92264/89235759_zpid/","fin":compute(300000,0,1909.94,90000.0,525,hoa=799,util=0)},
]

idyllwild_tab = []

frazier_tab = [
    {"address":"940 Hemming Way, Frazier Park, CA 93225","region":"Frazier Park","price":265000,"beds":3,"baths":2,"sqft":1066,"dom":129,"img_src":"https://images-listings.coldwellbanker.com/SANDICOR/SR/26/13/92/72/_P/SR26139272_P00.webp","zillow_link":"https://www.coldwellbanker.com/ca/frazier-park/940-hemming-way/lid-P00800000HD7f7PuWcighW76VrVJrE9C31QtUKgY","fin":compute(265000,0,1710.48,79500.0,1066)},
    {"address":"1716 Zion Way, Pine Mountain Club, CA 93222","region":"Pine Mountain Club","price":246000,"original_price":258000,"beds":3,"baths":2,"sqft":1100,"dom":124,"img_src":zillow_img("78a370ecdbcb8649ebf375e420754993"),"zillow_link":"https://www.zillow.com/homedetails/1716-Zion-Way-Pine-Mountain-Club-CA-93222/18979032_zpid/","fin":compute(246000,0,1602.2,73800.0,1100,hoa=150)},
    {"address":"4137 Grant Trl, Frazier Park, CA 93225","region":"Frazier Park","price":249000,"beds":2,"baths":1,"sqft":676,"dom":26,"img_src":zillow_img("722c40a0d789a1a61eb65f5dba72c4e9"),"zillow_link":"https://www.zillow.com/homedetails/4137-Grant-Trl-Frazier-Park-CA-93225/54774974_zpid/","fin":compute(249000,13600,1619.3,74700.0,676)},
    {"address":"219 Pine Canyon Dr, Frazier Park, CA 93225","region":"Frazier Park","price":228888,"beds":2,"baths":1,"sqft":672,"dom":65,"img_src":zillow_img("bf427350a920a2c9841f3b19d615755e"),"zillow_link":"https://www.zillow.com/homedetails/219-Pine-Canyon-Dr-Frazier-Park-CA-93225/18972908_zpid/","fin":compute(228888,13600,1504.68,68666.4,672)},
]

duplex_tab = [
    {"address":"4537 Anita Ave, Yucca Valley, CA 92284","region":"Morongo","price":510000,"original_price":585000,"beds":6,"baths":3,"sqft":2965,"img_src":zillow_img("abbeb38ee830ad6682c5095ca7fdeb68"),"fin":compute(510000,53500,3106.68,153000.0,2965)},
    {"address":"56367 Scandia Ln, Yucca Valley, CA 92284","region":"Morongo","price":510000,"beds":1,"baths":2,"sqft":994,"dom":763,"img_src":b64("5"),"fin":compute(510000,0,3106.13,153000,994)},
    {"address":"69450 Amboy Rd, Twentynine Palms, CA 92277","region":"29 Palms","price":599000,"beds":4,"baths":2,"sqft":1303,"img_src":zillow_img("61b95dfdcdc15b9a01b143800fa70b97"),"airbnb_link":"https://www.airbnb.com/rooms/769512618474065409","fin":compute(599000,103600,3613.61,179700,1303)},
]

bigbear_tab = [
    {"address":"376 Riverside Ave, Sugarloaf, CA 92386","region":"Big Bear","price":245000,"original_price":259900,"beds":1,"baths":1,"sqft":504,"img_src":"photos/376-riverside-ave.png","fin":compute(245000,19700,1596.5,73500.0,504)},
    {"address":"396 Kern Ave, Sugarloaf, CA 92386","region":"Big Bear","price":299999,"beds":2,"baths":1,"sqft":720,"img_src":zillow_img("eb6114d0b6b72e6af5b7cd6f20aec2a8"),"zillow_link":"https://www.zillow.com/homedetails/396-Kern-Ave-Sugarloaf-CA-92386/17621919_zpid/","airbnb_link":"https://www.airbnb.com/rooms/769657678133226978","fin":compute(299999,19000,1909.13,89999,720)},
    {"address":"697 Villa Grove Ave, Big Bear City, CA 92314","region":"Big Bear","price":270000,"original_price":299900,"beds":2,"baths":1,"sqft":750,"dom":53,"img_src":zillow_img("58a1652c34b769e0b9521cd7ab9c77fd"),"zillow_link":"https://www.zillow.com/homedetails/697-Villa-Grove-Ave-Big-Bear-City-CA-92314/17621284_zpid/","fin":compute(270000,44500,1738.97,81000.0,750)},
    {"address":"346 San Bernardino Ave, Sugarloaf, CA 92386","region":"Big Bear","price":285000,"original_price":295000,"beds":2,"baths":1,"sqft":608,"dom":161,"img_src":zillow_img("06724d0ccfa7d6dce1c83230eb026a58"),"zillow_link":"https://www.zillow.com/homedetails/346-San-Bernardino-Ave-Sugarloaf-CA-92386/2070283678_zpid/","fin":compute(285000,44200,1824.44,85500,608)},
    {"address":"909 E Big Bear Blvd, Big Bear City, CA 92314","region":"Big Bear","price":180000,"original_price":199888,"beds":2,"baths":1,"sqft":480,"dom":4,"img_src":zillow_img("fb246303bcf643a106c738de416a7791"),"zillow_link":"https://www.zillow.com/homedetails/909-E-Big-Bear-Blvd-Big-Bear-City-CA-92314/17390266_zpid/","fin":compute(180000,0,1226.08,54000.0,480)},
    {"address":"845 Moreno Ln, Sugarloaf, CA 92386","region":"Big Bear","price":280000,"original_price":320000,"beds":2,"baths":1,"sqft":1248,"dom":44,"img_src":zillow_img("be01b928550952f27e1a74ab059d8b4e"),"zillow_link":"https://www.zillow.com/homedetails/845-Moreno-Ln-Sugarloaf-CA-92386/17624371_zpid/","fin":compute(280000,0,1795.96,84000,1248)},
    {"address":"872 Hill Ln, Big Bear Lake, CA 92315","region":"Big Bear","price":219000,"original_price":325000,"beds":2,"baths":1,"sqft":504,"dom":56,"img_src":"https://listing-images.homejunction.com/crmls/1174771932/photo_1.jpg","fin":compute(219000,0,1448.33,65700,504)},
]

sold_tab = [
    {"address":"446 Riverside Ave, Sugarloaf, CA 92386","region":"Big Bear","price":309000,"beds":1,"baths":1,"sqft":573,"sold":True,"img_src":PH,"fin":compute(309000,19700,1961.05,92700,573)},
    {"address":"8729 Rockhaven Rd, Joshua Tree, CA 92252","region":"Joshua Tree","price":710000,"beds":1,"baths":1,"sqft":968,"sold":True,"img_src":zillow_img("458814cc0ce69e2a1400231a7d78aac1"),"airbnb_link":"https://www.airbnb.com/rooms/603759782385162711","fin":compute(710000,107332,4246.55,213000,968)},
    {"address":"1388 Jemez Trl, Landers, CA 92285","region":"Landers","price":499999,"beds":3,"baths":3,"sqft":3120,"dom":238,"sold":True,"img_src":zillow_img("90fd67edf07a47ca04f3171349739389"),"fin":compute(499999,0,3049.55,149999,3120)},
]

adu_tab = [
    {"address":"57920 Buena Vista Dr, Yucca Valley, CA 92284","region":"Yucca Valley","price":470000,"original_price":475000,"beds":3,"baths":2,"sqft":1600,"img_src":zillow_img("f0422669224f64ea639fda4d2c808777"),"airbnb_link":"https://www.airbnb.com/rooms/930306660730554905","fin":compute(470000,35900,2878.73,141000.0,1600)},
    {"address":"6888 Sunnyhill Rd, Joshua Tree, CA 92252","region":"Joshua Tree","price":569000,"beds":4,"baths":3,"sqft":2795,"dom":52,"img_src":zillow_img("05c913cf734a51803acd71c5045e1b12"),"zillow_link":"https://www.zillow.com/homedetails/6888-Sunnyhill-Rd-Joshua-Tree-CA-92252/17499703_zpid/","airbnb_link":"https://www.airbnb.com/rooms/53215914","rev_source":"Airbnb verified","fin":compute(569000,61500,3443.12,170700,2795,has_pool=True,furnished=True)},
    {"address":"69538 Jim Pine Rd #29, Twentynine Palms, CA 92277","region":"29 Palms","price":255000,"original_price":259000,"beds":6,"baths":4,"sqft":1170,"dom":153,"img_src":zillow_img("dca92abbbc376cd4f3b868272ecc623e"),"zillow_link":"https://www.zillow.com/homedetails/69538-Jim-Pine-Rd-29-Twentynine-Palms-CA-92277/463192614_zpid/","rev_source":"Long-term rent est.","fin":compute(255000,21600,1653.49,76500.0,1170,has_pool=True,clean_pct=0)},
]

competition_tab = [
    {"address":"2088 Acoma Trl, Landers, CA 92285","region":"Landers","price":316500,"beds":2,"baths":1,"sqft":858,"img_src":zillow_img("0e09564c766053b1b8ddff1d9e18ff4c"),"airbnb_link":"https://www.airbnb.com/rooms/49210867","rev_source":"Airbnb verified","fin":compute(316500,57500,2003.98,94950,858,has_pool=True)},
]

money_tab = [
    {"address":"2073 Deer Trl, Yucca Valley, CA 92284","region":"Yucca Valley","price":289900,"beds":1,"baths":1,"sqft":1092,"dom":2,"img_src":zillow_img("9c682a6e4f59f4733bd8179358f7abd8"),"zillow_link":"https://www.zillow.com/homedetails/2073-Deer-Trl-Yucca-Valley-CA-92284/17506833_zpid/","fin":compute(289900,0,1852.38,86970.0,1092)},
    {"address":"58860 Ocotillo Dr, Yucca Valley, CA 92284","region":"Yucca Valley","price":885000,"beds":3,"baths":2,"sqft":1478,"dom":25,"img_src":zillow_img("fdf02db8430adb0dea65ceb0d6fd656c"),"zillow_link":"https://www.zillow.com/homedetails/58860-Ocotillo-Dr-Yucca-Valley-CA-92284/304026878_zpid/","airbnb_link":"https://www.airbnb.com/rooms/42228923","rev_source":"Airbnb verified","fin":compute(885000,107400,5243.72,265500,1478,has_pool=True,furnished=True)},
    {"address":"6242 Mandarin Rd, Yucca Valley, CA 92284","region":"Yucca Valley","price":649000,"beds":3,"baths":2,"sqft":1926,"dom":1,"img_src":zillow_img("208b107883315f6146316d802f894d27"),"zillow_link":"https://www.zillow.com/homedetails/6242-Mandarin-Rd-Yucca-Valley-CA-92284/17496921_zpid/","airbnb_link":"https://www.airbnb.com/rooms/729783192864388881","rev_source":"Airbnb verified","fin":compute(649000,75700,3898.81,194700,1926,has_pool=True,furnished=True)},
    {"address":"6429 Palo Alto Ave, Yucca Valley, CA 92284","region":"Yucca Valley","price":839000,"beds":3,"baths":4,"sqft":2172,"img_src":"photos/6429-palo-alto-ave.jpg","zillow_link":"https://www.zillow.com/homedetails/6429-Palo-Alto-Ave-Yucca-Valley-CA-92284/333258126_zpid/","airbnb_link":"https://www.airbnb.com/rooms/1506270566201007040","rev_source":"Airbnb verified","fin":compute(839000,100000,4981.58,251700,2172,has_pool=True,furnished=True)},
    {"address":"7025 Park Blvd, Joshua Tree, CA 92252","region":"Joshua Tree","price":315000,"original_price":340000,"beds":2,"baths":1,"sqft":1000,"dom":1,"img_src":zillow_img("2dda97dcce92f488967e9207f892b2f0"),"zillow_link":"https://www.zillow.com/homedetails/7025-Park-Blvd-Joshua-Tree-CA-92252/17500223_zpid/","fin":compute(315000,0,1995.42,94500.0,1000)},
    {"address":"60654 Mitch Ln, Landers, CA 92285","region":"Landers","price":355000,"original_price":385000,"beds":1,"baths":1,"sqft":448,"dom":72,"img_src":zillow_img("085bad920e162f8a6d0146a5585f2efa"),"zillow_link":"https://www.zillow.com/homedetails/60654-Mitch-Ln-Landers-CA-92285/299170864_zpid/","airbnb_link":"https://www.airbnb.com/rooms/647212501055315908","rev_source":"Airbnb verified","fin":compute(355000,71300,2223.37,106500.0,448)},
    {"address":"69450 Amboy Rd, Twentynine Palms, CA 92277","region":"29 Palms","price":599000,"beds":4,"baths":2,"sqft":1303,"img_src":zillow_img("61b95dfdcdc15b9a01b143800fa70b97"),"airbnb_link":"https://www.airbnb.com/rooms/769512618474065409","fin":compute(599000,80232,3613.61,179700,1303)},
    {"address":"7276 Encina Rd, Joshua Tree, CA 92252","region":"Joshua Tree","price":374900,"original_price":399000,"beds":1,"baths":1,"sqft":662,"dom":118,"img_src":b64("9"),"zillow_link":"https://www.zillow.com/homedetails/7276-Encina-Rd-Joshua-Tree-CA-92252/337970717_zpid/","airbnb_link":"https://www.airbnb.com/rooms/971911711973779101","fin":compute(374900,52364,2336.95,112470,662)},
    {"address":"72767 Mesquite Dunes Rd, Twentynine Palms, CA 92277","region":"29 Palms","price":584000,"original_price":599000,"beds":2,"baths":1,"sqft":1094,"img_src":zillow_img("814e00f87608b29e697cd736fa6f9baa"),"airbnb_link":"https://www.airbnb.com/rooms/49347365","fin":compute(584000,75000,3528.39,175200.0,1094)},
    {"address":"55921 Ornelas Ln, Landers, CA 92285","region":"Landers","price":349000,"beds":2,"baths":2,"sqft":976,"dom":126,"img_src":zillow_img("ecc9f6617ce31a3f847e31005f94a436"),"zillow_link":"https://www.zillow.com/homedetails/55921-Ornelas-Ln-Landers-CA-92285/17507410_zpid/","airbnb_link":"https://www.airbnb.com/rooms/48836260","fin":compute(349000,42219,2189.33,104700,976)},
    {"address":"290 Bluegrass Rd, Twentynine Palms, CA 92277","region":"29 Palms","price":319000,"original_price":359000,"beds":3,"baths":1,"sqft":1451,"img_src":zillow_img("8d3178634371ed1fcfc9df50fbac384f"),"airbnb_link":"https://www.airbnb.com/rooms/38159960","fin":compute(319000,51387,2018.21,95700.0,1451)},
    {"address":"1564 Luna Mesa Rd, Yucca Valley, CA 92284","region":"Yucca Valley","price":498000,"beds":2,"baths":2,"sqft":792,"dom":47,"img_src":zillow_img("b80decd558b9a98a713ea98e760ef422"),"zillow_link":"https://www.zillow.com/homedetails/1564-Luna-Mesa-Rd-Yucca-Valley-CA-92284/17508241_zpid/","airbnb_link":"https://www.airbnb.com/rooms/45222274","fin":compute(498000,77000,3038.24,149400,792)},
    {"address":"2351 N Cambria Ave, Landers, CA 92285","region":"Landers","price":499000,"beds":3,"baths":2,"sqft":1467,"dom":6,"img_src":b64("12"),"zillow_link":"https://www.zillow.com/homedetails/2351-N-Cambria-Ave-Landers-CA-92285/463469847_zpid/","fin":compute(499000,109600,3043.90,149700,1467,has_pool=True)},
    {"address":"4883 Avenida La Candela, Joshua Tree, CA 92252","region":"Joshua Tree","price":430000,"original_price":425000,"beds":3,"baths":2,"sqft":1392,"dom":377,"img_src":"photos/4883-avenida-la-candela.jpg","rev_source":"Adj. 6-mo actuals","fin":compute(430000,42000,2650.78,129000.0,1392,furnished=True)},
    {"address":"56674 Cone Blvd, Landers, CA 92285","region":"Landers","price":265000,"original_price":285000,"beds":2,"baths":1,"sqft":909,"dom":91,"img_src":"https://listing-images.homejunction.com/crmls/1169348988/photo_1.jpg","zillow_link":"https://www.zillow.com/homedetails/56674-Cone-Blvd-Landers-CA-92285/17507455_zpid/","fin":compute(265000,0,1710.48,79500.0,909)},
    {"address":"5188 Godwin Rd, Twentynine Palms, CA 92277","region":"29 Palms","price":352850,"original_price":375000,"beds":2,"baths":2,"sqft":1524,"dom":5,"img_src":"photos/5188-godwin-rd.jpg","zillow_link":"https://www.zillow.com/homedetails/5188-Godwin-Rd-Twentynine-Palms-CA-92277/17506255_zpid/","fin":compute(352850,0,2211.12,105855.0,1524)},
    {"address":"5188 Godwin Rd (house hack), Twentynine Palms, CA 92277","region":"29 Palms","price":375000,"beds":2,"baths":2,"sqft":1524,"dom":5,"img_src":"photos/5188-godwin-rd.jpg","zillow_link":"https://www.zillow.com/homedetails/5188-Godwin-Rd-Twentynine-Palms-CA-92277/17506255_zpid/","rev_source":"LTR 2nd house $1,800","fin":compute(375000,21600,3107.05,44100,680,util=0,clean_pct=0)},
]

# ---- Comps: per-property Airbnb comps. Averages drive the property's revenue assumption. ----
COMPS = {
    "4137 Grant Trl, Frazier Park, CA 93225": [
        {"name":"Black Magic A-Frame","url":"https://www.airbnb.com/rooms/1225308994456946435","annual_rev":13600,"adr":144,"occ":23.3},
    ],
    "219 Pine Canyon Dr, Frazier Park, CA 93225": [
        {"name":"Black Magic A-Frame","url":"https://www.airbnb.com/rooms/1225308994456946435","annual_rev":13600,"adr":144,"occ":23.3},
    ],
    "63300 Tilford Way, Joshua Tree, CA 92252": [
        {"name":"Romantic Cabin, Sweeping Views, Spa · Stone Hill","url":"https://www.airbnb.com/rooms/1050251825957778903","annual_rev":117900,"adr":360,"occ":83.8},
        {"name":"Casa Lenta · Romantic Retreat w/ Pool, Spa, Views","url":"https://www.airbnb.com/rooms/583294576342371719","annual_rev":99100,"adr":338,"occ":69.9},
        {"name":"CouplesPool, Spa&Tub | Bikes | Telescope | Theater","url":"https://www.airbnb.com/rooms/1313828204666358101","annual_rev":84300,"adr":291,"occ":69.0},
        {"name":"DTJT House 2 - SWIM, SOAK & STARGAZE","url":"https://www.airbnb.com/rooms/45829660","annual_rev":62000,"adr":245,"occ":58.1},
    ],
    "5188 Godwin Rd, Twentynine Palms, CA 92277": [
        {"name":"Still nights under vast, dark heavens","url":"https://www.airbnb.com/rooms/593459348639844586","annual_rev":67100,"adr":211,"occ":71.5},
        {"name":"Maison 29 Peaceful Views, EV Charger, Starlink!","url":"https://www.airbnb.com/rooms/31042148","annual_rev":51500,"adr":200,"occ":62.2},
        {"name":"Wonder Years Cabin","url":"https://www.airbnb.com/rooms/31931556","annual_rev":38300,"adr":122,"occ":77.5},
        {"name":"Valley Mountain Homestead Solitude & Star Gazing","url":"https://www.airbnb.com/rooms/28837545","annual_rev":20200,"adr":120,"occ":39.7},
    ],
    "56674 Cone Blvd, Landers, CA 92285": [
        {"name":"Landers Cove","url":"https://www.airbnb.com/rooms/33657790","annual_rev":22300,"adr":148,"occ":39.7},
        {"name":"Landers Hideaway Near Joshua Tree National Park","url":"https://www.airbnb.com/rooms/28644985","annual_rev":39100,"adr":172,"occ":59.7},
        {"name":"The Yucca Escape","url":"https://www.airbnb.com/rooms/49210867","annual_rev":58400,"adr":170,"occ":75.9},
    ],
    "2351 N Cambria Ave, Landers, CA 92285": [
        {"name":"Casa Verde · Poolside Stargazing Paradise","url":"https://www.airbnb.com/rooms/1421212089738528659","annual_rev":88300,"adr":322,"occ":72.1},
        {"name":"Escondite By Homestead Modern","url":"https://www.airbnb.com/rooms/1010358724851399161","annual_rev":103000,"adr":417,"occ":58.1},
        {"name":"The G.O.A.T. | Pool & Spa | 5-Acres | No Neighbors","url":"https://www.airbnb.com/rooms/1052620076857830533","annual_rev":107000,"adr":363,"occ":67.7},
        {"name":"Newfoundland | Hot Tub | Fire Pit | Desert Views","url":"https://www.airbnb.com/rooms/51925323","annual_rev":142400,"adr":395,"occ":85.5},
    ],
    "1111 E Palm Canyon Dr #104, Palm Springs, CA 92264": [
        {"name":"Renovated, luxe mid-century Ocotillo gem w/patio","url":"https://www.airbnb.com/rooms/1272484355610884097","annual_rev":53600,"adr":316,"occ":43.6},
        {"name":"Modern Bungalow in Historic Ocotillo Lodge!","url":"https://www.airbnb.com/rooms/686840445812510441","annual_rev":48500,"adr":231,"occ":49.9},
        {"name":"Ocotillo Lodge Mid-Century Modern Condo","url":"https://www.airbnb.com/rooms/29682828","annual_rev":39000,"adr":160,"occ":53.7},
        {"name":"Mid-Century 1BR Bungalow At Famed Ocotillo Lodge","url":"https://www.airbnb.com/rooms/1075421284820316121","annual_rev":34300,"adr":337,"occ":34.2},
    ],
    "845 Moreno Ln, Sugarloaf, CA 92386": [
        {"name":"Chic, Cozy, & Modern Cabin Retreat in Big Bear","annual_rev":52300,"adr":219,"occ":50.1},
        {"name":"Stairway to Heaven Cabin W/ Spa","annual_rev":33400,"adr":266,"occ":32.9},
        {"name":"Couples Retreat: Starlit Hot Tub Near Big Bear","annual_rev":32500,"adr":261,"occ":24.7},
        {"name":"Modern Cabin - Wifi - Large Deck - Near Skiing","annual_rev":26400,"adr":182,"occ":37.3},
        {"name":"Guest Favorite - Hot Tub - Fenced Yard - Sleeps 6","annual_rev":23600,"adr":212,"occ":24.1},
    ],
    "7025 Park Blvd, Joshua Tree, CA 92252": [
        {"name":"Modern Desert Casita w/ Hot Tub Near Natl Park","url":"https://www.airbnb.com/rooms/52013739","annual_rev":34800,"adr":195,"occ":41.4},
        {"name":"Opal House: Designer's home in central Joshua Tree","url":"https://www.airbnb.com/rooms/2853261","annual_rev":24800,"adr":220,"occ":26.6},
        {"name":"Stargazing Fenced Home | Minutes to JTNP+Downtown","url":"https://www.airbnb.com/rooms/1295781788676514285","annual_rev":38400,"adr":173,"occ":59.2},
        {"name":"Stay at the Sunburst","url":"https://www.airbnb.com/rooms/1533613876844212624","annual_rev":26300,"adr":231,"occ":28.2},
    ],
    "909 E Big Bear Blvd, Big Bear City, CA 92314": [
        {"name":"Mid-Century A-Frame in the Pines","url":"https://www.airbnb.com/rooms/21503287","annual_rev":28900,"adr":314,"occ":20.0},
        {"name":"Moto Cabin: PetsStayFree, FencedYard, Fireplace","url":"https://www.airbnb.com/rooms/894949705871445120","annual_rev":18000,"adr":209,"occ":18.6},
        {"name":"2BR Beartime Story Cabin, BBQ & Fireplace","url":"https://www.airbnb.com/rooms/1369554510720905694","annual_rev":24400,"adr":179,"occ":29.6},
        {"name":"Cozy Cabin, Perfect for Families, Dog friendly","url":"https://www.airbnb.com/rooms/502441421412592496","annual_rev":15900,"adr":159,"occ":20.5},
    ],
    "872 Hill Ln, Big Bear Lake, CA 92315": [
        {"name":"Jaybird Cabin","annual_rev":10700,"adr":385,"occ":7.4},
        {"name":"Cozy Hideaway","annual_rev":3897,"adr":138,"occ":6.6},
    ],
    "697 Villa Grove Ave, Big Bear City, CA 92314": [
        {"name":"PANSIZE: Cozy Moonridge Chalet in the Wood","url":"https://www.airbnb.com/rooms/54398781","annual_rev":58700,"adr":230,"occ":55.1},
        {"name":"The Cosmic Cabin: Pet Friendly! Modern Mid-Century!","url":"https://www.airbnb.com/rooms/1016592731524962770","annual_rev":38800,"adr":206,"occ":41.4},
        {"name":"Angel's Nest: Cozy Private Moonridge Cabin! WiFi","url":"https://www.airbnb.com/rooms/27990510","annual_rev":14800,"adr":236,"occ":14.2},
        {"name":"Moonridge Cabin w/ HOT TUB blks to ski/golf/zoo","url":"https://www.airbnb.com/rooms/11649204","annual_rev":11300,"adr":278,"occ":9.0},
    ],
}

def apply_comps(tabs):
    seen = set()
    for tab in tabs:
        for p in tab:
            comps = COMPS.get(p["address"])
            if not comps or id(p) in seen:
                continue
            seen.add(id(p))
            comps = sorted(comps, key=lambda c: c["annual_rev"], reverse=True)
            n = len(comps)
            avg_rev = sum(c["annual_rev"] for c in comps) / n
            p["comps"] = comps
            p["comp_avg"] = {"adr": sum(c["adr"] for c in comps)/n, "occ": sum(c["occ"] for c in comps)/n}
            p["rev_source"] = f"Avg of {n} comps"
            f0 = p["fin"]
            p["fin"] = compute(p["price"], avg_rev, f0["piti"], f0["down"], p["sqft"], has_pool=f0["pool"] > 0, hoa=f0.get("hoa",0), util=f0.get("utilities"), clean_pct=f0.get("clean_pct",0.23))

# ---- houses sent over from Zero ---------------------------------------
#
# Zero, the mail app at ~/Developer/Mail, writes added.json when Alex
# presses "Add to STR tracker" on a listing inside an email.
#
# IT IS A SEPARATE FILE ON PURPOSE. This script is hand-written and a
# thousand lines long, and nothing should be rewriting it automatically.
# A machine appending to a list of Python dicts is one bad regex away
# from eating the lot.
#
# IT SITS HERE, not beside only_tab, for two reasons: every tab has to
# exist before a house can be checked against all of them, and this runs
# BEFORE apply_comps so a house from Zero gets the same comp treatment as
# every other. only_tab is re-sorted afterwards with the same key its own
# sort uses, or the new house would simply land at the bottom.
#
# The figures come from Zero, which works them out exactly as compute()
# does here: 30% down, the same furnishing, agent and closing costs. The
# revenue is an ESTIMATE from market data rather than a figure Alex has
# looked up, so anything arriving this way is worth a second glance.
import os as _os, json as _json
_added_file = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "added.json")
if _os.path.exists(_added_file):
    try:
        _rows = _json.load(open(_added_file))
    except Exception as _e:
        print("added.json could not be read, ignoring it:", _e)
        _rows = []
    # A house already on any tab is not added again, whichever tab it is
    # on, so pressing the button twice is harmless.
    _known = {p["address"].strip().lower()
              for _t in (only_tab, laquinta_tab, frazier_tab, idyllwild_tab, duplex_tab, bigbear_tab,
                         sold_tab, adu_tab, competition_tab, money_tab)
              for p in _t}
    _new = 0
    for _a in _rows:
        _addr = (_a.get("address") or "").strip()
        if not _addr or _addr.lower() in _known:
            continue
        _known.add(_addr.lower())
        _price = _a.get("price") or 0
        _region = _a.get("region") or ""
        if not _region and "," in _addr:
            _region = _addr.split(",")[1].strip()
        only_tab.append({
            "address": _addr,
            "region": _region,
            "price": _price,
            "beds": _a.get("beds"),
            "baths": _a.get("baths"),
            "sqft": _a.get("sqft"),
            "zillow_link": _a.get("zillow_link") or "",
            "img_src": _a.get("img_src") or "",
            "fin": compute(_price, _a.get("annual_rev") or 0,
                           _a.get("piti") or 0, _price * 0.30,
                           _a.get("sqft") or 0),
        })
        _new += 1
    only_tab.sort(key=lambda p: p["fin"]["coc"] if p["fin"].get("coc") is not None else -999, reverse=True)
    print(f"added.json: {len(_rows)} listed, {_new} new, only_tab now {len(only_tab)}")

apply_comps([only_tab, laquinta_tab, frazier_tab, idyllwild_tab, duplex_tab, bigbear_tab, sold_tab, adu_tab, money_tab])

money_tab.sort(key=lambda p: p["fin"]["coc"] if p["fin"].get("coc") is not None else -999, reverse=True)
adu_tab.extend(duplex_tab)

# Favorites seeds live on their natural region tab; hearts move them at runtime
for _p in only_tab:
    _target = frazier_tab if "Frazier Park" in _p["address"] else bigbear_tab if ("Sugarloaf" in _p["address"] or "Big Bear" in _p["address"] or _p.get("region")=="Big Bear") else money_tab
    if not any(q["address"] == _p["address"] for q in _target):
        _target.append(_p)

# ---- Sold: once a home sells it leaves every active tab and is excluded from Top 5. ----
# Add an address here and it is pulled from wherever it lives and reposted under Sold.
SOLD_ADDRS = {
    "8500 S Samel Rd, Morongo Valley, CA 92256",
    "697 Villa Grove Ave, Big Bear City, CA 92314",
    "909 E Big Bear Blvd, Big Bear City, CA 92314",
    "4537 Anita Ave, Yucca Valley, CA 92284",
    "1111 E Palm Canyon Dr #104, Palm Springs, CA 92264",
    "845 Moreno Ln, Sugarloaf, CA 92386",
    "5188 Godwin Rd, Twentynine Palms, CA 92277",
    "5188 Godwin Rd (house hack), Twentynine Palms, CA 92277",
    "4883 Avenida La Candela, Joshua Tree, CA 92252",
    "63300 Tilford Way, Joshua Tree, CA 92252",
    "2351 N Cambria Ave, Landers, CA 92285",
    "69450 Amboy Rd, Twentynine Palms, CA 92277",
    "376 Riverside Ave, Sugarloaf, CA 92386",
    "57920 Buena Vista Dr, Yucca Valley, CA 92284",
}

# Delisted / off market: retired the same way as sold, but badged honestly.
OFFMARKET_ADDRS = {
    "4650 Sizer Canyon Rd, Johnson Valley, CA 92285",
    "1335 Fortuna Ave, Landers, CA 92285",
    "72767 Mesquite Dunes Rd, Twentynine Palms, CA 92277",
    "7276 Encina Rd, Joshua Tree, CA 92252",
    "50740 Santa Rosa Plz APT 2, La Quinta, CA 92253",
}

# Under contract / pending: retired like sold, badged PENDING.
PENDING_ADDRS = {
    "396 Kern Ave, Sugarloaf, CA 92386",
    "872 Hill Ln, Big Bear Lake, CA 92315",
    "290 Bluegrass Rd, Twentynine Palms, CA 92277",
    "1224 Shangri La Rd, Joshua Tree, CA 92252",
}

def retire_sold(tabs):
    found = {}
    for tab in tabs:
        for p in list(tab):
            if p["address"] not in SOLD_ADDRS:
                continue
            prev = found.get(p["address"])
            _coc = p.get("fin", {}).get("coc")
            _pcoc = prev.get("fin", {}).get("coc") if prev else None
            if prev is None or (_coc is not None and (_pcoc is None or _coc > _pcoc)):
                found[p["address"]] = p
            tab.remove(p)
    for addr, p in found.items():
        if not any(q["address"] == addr for q in sold_tab):
            if addr in OFFMARKET_ADDRS:
                sold_tab.append(dict(p, retired_label="OFF MARKET"))
            elif addr in PENDING_ADDRS:
                sold_tab.append(dict(p, retired_label="PENDING"))
            else:
                sold_tab.append(dict(p, sold=True))

SOLD_ADDRS |= OFFMARKET_ADDRS | PENDING_ADDRS
retire_sold([only_tab, laquinta_tab, frazier_tab, idyllwild_tab, duplex_tab, bigbear_tab, adu_tab, money_tab, competition_tab])
# Godwin house-hack is a second view of the same sold home; keep one card in Sold.
sold_tab[:] = [p for p in sold_tab if p["address"] != "5188 Godwin Rd (house hack), Twentynine Palms, CA 92277"]

FAV_DEFAULT_ADDRS = [p["address"] for p in only_tab]
money_tab.sort(key=lambda p: p["fin"]["coc"] if p["fin"].get("coc") is not None else -999, reverse=True)

for _t in (laquinta_tab, frazier_tab, idyllwild_tab, bigbear_tab, adu_tab, sold_tab):
    _t.sort(key=lambda p: p["fin"]["coc"] if p["fin"].get("coc") is not None else -999, reverse=True)

comp_tracker = [
    {"address":"3979 Dusty Mile Rd, Landers, CA 92285","listing_name":"Escape and Rejuvenate at K.B.'s Desert Cabin","annual_rev":20500,"adr":149,"occ":0.315,"rating":4.9,"reviews":195,"airbnb_link":"https://www.airbnb.com/rooms/24018672","notes":""},
    {"address":"55125 Gleason Rd, Landers, CA 92285","listing_name":"Arcturus Landing - The brightest star in the desert","annual_rev":29700,"adr":152,"occ":0.474,"rating":5.0,"reviews":491,"airbnb_link":"https://www.airbnb.com/rooms/43863206","notes":""},
    {"address":"GPS: 34.30113, -116.42657 (unlisted)","listing_name":"Watermelon Sugar, Joshua Tree - Top 5% - pool, spa","annual_rev":51300,"adr":289,"occ":0.43,"rating":5.0,"reviews":290,"airbnb_link":"https://www.airbnb.com/rooms/594431834252436458","notes":"Pool, Spa"},
    {"address":"2088 Acoma Trail, Landers, CA 92285","listing_name":"The Yucca Escape","annual_rev":57500,"adr":170,"occ":0.732,"rating":4.9,"reviews":156,"airbnb_link":"https://www.airbnb.com/rooms/49210867","notes":"Pool, Hot Tub, Record Player, Hammock, Fire Pit"},
    {"address":"GPS: 34.30735, -116.44860 (unlisted)","listing_name":"Peaceful 2 Bedroom High Desert Getaway on 5 acres!","annual_rev":34200,"adr":216,"occ":0.356,"rating":5.0,"reviews":127,"airbnb_link":"https://www.airbnb.com/rooms/558173728228318872","notes":""},
    {"address":"3275 Dusty Mile Rd, Landers, CA 92285","listing_name":"Serene Retreat: Spa, Stars, Fire pit, Pet-friendly","annual_rev":39300,"adr":228,"occ":0.375,"rating":4.9,"reviews":179,"airbnb_link":"https://www.airbnb.com/rooms/644497332324732000","notes":""},
    {"address":"55150 Gleason Rd, Landers, CA 92285","listing_name":"Modern Desert Cabin-Hot Tub/Fire Pit/BBQ","annual_rev":37200,"adr":168,"occ":0.493,"rating":5.0,"reviews":221,"airbnb_link":"https://www.airbnb.com/rooms/653756316774444736","notes":""},
    {"address":"55960 Einstein Rd, Landers, CA 92285","listing_name":"Star Gazing | Outdoor Shower | Cowboy Pool | Spa","annual_rev":41000,"adr":208,"occ":0.441,"rating":5.0,"reviews":167,"airbnb_link":"https://www.airbnb.com/rooms/813255678900589319","notes":""},
]

# ===== TOP 5 COMPUTATION =====
top5_pool = {}
def collect(props, source_label):
    for p in props:
        f = p.get("fin", {})
        coc = f.get("coc")
        if coc is None: continue
        key = p["address"].split(",")[0]
        existing = top5_pool.get(key)
        if not existing or existing["fin"]["coc"] < coc:
            top5_pool[key] = dict(p, _source=source_label)

collect(laquinta_tab, "🌴 Low Desert")
collect(bigbear_tab, "🏔️ Big Bear")
collect(frazier_tab, "🌲 Frazier Park")
collect(idyllwild_tab, "⛰️ Idyllwild")
collect(adu_tab, "🏠 ADU")
collect(money_tab, "🌵 Desert")
# sold_tab intentionally excluded from Top 5

top5_tab = sorted(top5_pool.values(), key=lambda p: p["fin"]["coc"], reverse=True)[:5]

# ===== CSS =====
css = '''
* { box-sizing: border-box; margin: 0; padding: 0; }
:root { --bg:#E8E4DB;--surface:#F7F4EC;--surface2:#DDD7C9;--border:#D3CCBC;--text:#26261F;--text2:#6E6A5E;--accent:#f97316;--green:#15803d;--red:#dc2626; }
body { background:var(--bg);color:var(--text);font-family:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;min-height:100vh; }
.app-header { background:var(--bg);padding:18px 24px;border-bottom:1px solid var(--border);display:flex;align-items:center;justify-content:center;text-align:center;gap:14px; }
.app-header .title-row { display:flex;align-items:center;justify-content:center;gap:0.28em;font-size:clamp(1.9rem,8.2vw,3.4rem); }
.app-header .title-row img { height:1em;width:1em;object-fit:contain;flex:none; }
.app-header h1 { font-family:'Anton',sans-serif;font-size:1em;line-height:1;font-weight:400;text-transform:uppercase;letter-spacing:0.5px;white-space:nowrap; }
.app-header .sub { font-size:0.8rem;color:var(--text2);margin-top:2px; }
.tabs-bar { background:var(--surface);border-bottom:1px solid var(--border);padding:0 12px;display:flex;justify-content:safe center;overflow-x:auto;gap:0; }
.tabs-bar::-webkit-scrollbar { height:3px; }
.tabs-bar::-webkit-scrollbar-thumb { background:var(--border); }
.tab-btn { background:transparent;border:none;color:var(--text2);padding:13px 16px;font-size:0.82rem;cursor:pointer;border-bottom:3px solid transparent;white-space:nowrap;transition:all 0.15s;font-weight:500; }
.tab-btn:hover { color:var(--text); }
.tab-btn.active { color:var(--accent);border-bottom-color:var(--accent);font-weight:600; }
.tab-btn.top5-btn { color:#B45309; }
.tab-btn.top5-btn.active { color:#B45309;border-bottom-color:#B45309; }
.tab-btn.sold-btn { color:#B91C1C; }
.tab-btn.sold-btn.active { color:#B91C1C;border-bottom-color:#B91C1C; }
.tab-content { padding:20px 16px 48px;max-width:1400px;margin:0 auto; }
.tab-header { display:flex;align-items:baseline;gap:10px;margin-bottom:18px; }
.tab-header h2 { font-family:'Anton',sans-serif;font-size:1.2rem;font-weight:400;text-transform:uppercase;letter-spacing:0.4px; }
.tab-header { flex-wrap:wrap; }
.sort-wrap { margin-left:auto;display:flex;align-items:center;gap:6px;font-size:0.75rem;color:var(--text2); }
.sort-select { font:inherit;font-size:0.78rem;color:var(--text);background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:5px 8px;cursor:pointer; }
.sort-dir { font:inherit;font-size:0.8rem;color:var(--text);background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:4px 9px;cursor:pointer;line-height:1.2; }
.prop-count { font-size:0.72rem;color:var(--text2);background:var(--surface2);padding:2px 8px;border-radius:99px; }
.cards-grid { display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:18px; }
#tab-top5 .cards-grid { grid-template-columns:repeat(5,1fr);gap:14px; }
@media (max-width:1200px) { #tab-top5 .cards-grid { grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:18px; } }
.property-card { background:var(--surface);border-radius:12px;overflow:hidden;border:1px solid var(--border);transition:transform 0.2s,box-shadow 0.2s;display:flex;flex-direction:column; }
.property-card:hover { transform:translateY(-3px);box-shadow:0 10px 30px rgba(0,0,0,0.12); }
.property-card.card-green { border-color:rgba(34,197,94,0.45);background:linear-gradient(180deg,rgba(34,197,94,0.10) 0%,var(--surface) 28%); }
.property-card.card-green:hover { box-shadow:0 10px 30px rgba(34,197,94,0.18); }
.property-card.card-red { border-color:rgba(239,68,68,0.45);background:linear-gradient(180deg,rgba(239,68,68,0.10) 0%,var(--surface) 28%); }
.property-card.card-red:hover { box-shadow:0 10px 30px rgba(239,68,68,0.18); }
.card-image { position:relative;height:175px;overflow:hidden;background:linear-gradient(135deg,#d8d2c4 0%,#ccd6ca 50%,#d6cfdd 100%);flex-shrink:0; }
.card-image img { width:100%;height:100%;object-fit:cover;display:block;transition:transform 0.3s; }
.property-card:hover .card-image img { transform:scale(1.03); }
.card-image.img-fallback { display:flex;align-items:center;justify-content:center;font-size:2.5rem; }
.price-badge { position:absolute;bottom:10px;left:10px;background:rgba(0,0,0,0.75);color:#fff;padding:4px 11px;border-radius:6px;font-size:0.88rem;font-weight:700;backdrop-filter:blur(6px);letter-spacing:-0.3px;cursor:pointer; }
.price-badge:hover { outline:1.5px solid rgba(255,255,255,0.55);outline-offset:-1px; }
.pool-label { display:inline-flex;align-items:center;gap:5px;cursor:pointer; }
.pool-check, .tub-check, .furn-check { cursor:pointer;margin:0;accent-color:var(--accent,#b45309); }
.card-body { padding:13px 14px 14px;display:flex;flex-direction:column;gap:10px;flex:1; }
.card-address { font-size:0.88rem;font-weight:600;line-height:1.3; }
.card-city { font-size:0.75rem;color:var(--text2);margin-top:-6px; }
.card-chips { display:grid;grid-template-columns:repeat(3,1fr);gap:6px; }
.chip { font-size:0.8rem;padding:6px 8px;border-radius:99px;font-weight:500;text-align:center;white-space:nowrap;overflow:hidden;text-overflow:ellipsis; }
.chip-bed { background:#DBE7F4;color:#1E5A96; }
.chip-bath { background:#D9EDF2;color:#0E7490; }
.chip-sqft { background:#E6E0F2;color:#6D28D9; }
.chip-region { background:#DCEAD9;color:#166534; }
.chip-source { background:#ECDFF2;color:#7E22CE; }
.chip-dom-green { background:#D9ECD9;color:#15803D;border:1px solid rgba(21,128,61,0.35); }
.chip-dom-yellow { background:#F3E8CD;color:#A16207;border:1px solid rgba(161,98,7,0.35); }
.chip-dom-red { background:#F4DCD7;color:#B91C1C;border:1px solid rgba(185,28,28,0.35); }
.price-badge del { color:#94a3b8;font-size:0.72rem;font-weight:400;letter-spacing:0;margin-right:3px;text-decoration:line-through; }
.fav-btn { position:absolute;top:10px;right:10px;width:34px;height:34px;border-radius:50%;border:none;background:rgba(0,0,0,0.55);color:#fff;font-size:1.05rem;line-height:1;cursor:pointer;backdrop-filter:blur(6px);display:flex;align-items:center;justify-content:center;padding:0;transition:transform 0.12s,color 0.15s; }
.fav-btn:hover { transform:scale(1.12); }
.fav-btn.active { color:#ef4444; }
.sold-overlay { position:absolute;top:10px;right:54px;background:#ef4444;color:#fff;padding:4px 10px;border-radius:6px;font-size:0.75rem;font-weight:800;letter-spacing:0.5px;text-transform:uppercase;box-shadow:0 2px 6px rgba(0,0,0,0.4); }
.property-card.card-sold { opacity:0.65;border-color:rgba(148,163,184,0.2); }
.property-card.card-sold:hover { transform:none;box-shadow:none; }
.cost-breakdown { background:rgba(0,0,0,0.05);border-radius:8px;padding:10px 11px; }
.cost-row { display:flex;justify-content:space-between;align-items:center;padding:3.5px 0;font-size:0.78rem; }
.total-row { border-top:1px solid var(--border);margin-top:5px;padding-top:6px;font-weight:700;font-size:0.82rem; }
.cost-row .label { color:var(--text2); }
.amount { font-weight:600;font-family:ui-monospace,'SF Mono',monospace;letter-spacing:-0.3px; }
.amount.neutral { color:#1D4ED8; }
.amount.positive { color:var(--green); }
.amount.negative { color:var(--red); }
.no-data-msg { font-size:0.75rem;color:var(--text2);text-align:center;padding:8px; }
.coc-section { display:flex;align-items:center;gap:8px; }
.coc-label { font-size:0.7rem;color:var(--text2);white-space:nowrap; }
.coc-bar-wrap { flex:1;height:5px;background:var(--surface2);border-radius:3px;overflow:hidden; }
.coc-bar { height:100%;border-radius:3px; }
.coc-value { font-size:0.8rem;font-weight:700;font-family:ui-monospace,'SF Mono',monospace;min-width:50px;text-align:right;white-space:nowrap; }
.coc-positive { color:var(--green); }
.coc-negative { color:var(--red); }
.coc-na { color:var(--text2); }
.rev-adjust { background:rgba(96,165,250,0.07);border:1px solid rgba(96,165,250,0.2);border-radius:8px;padding:9px 11px; }
.rev-adjust-header { display:flex;align-items:center;justify-content:space-between;margin-bottom:7px; }
.rev-adjust-title { font-size:0.7rem;font-weight:700;color:#1D4ED8; }
.rev-tag { font-size:0.65rem;background:rgba(96,165,250,0.15);color:#1D4ED8;padding:2px 6px;border-radius:99px;font-style:italic; }
.rev-adjust-row { display:flex;justify-content:space-between;align-items:center;font-size:0.75rem;color:var(--text2); }
.rev-input { background:#FFFDF7;border:1px solid var(--border);border-radius:5px;color:var(--text);font-size:0.78rem;font-family:ui-monospace,'SF Mono',monospace;padding:3px 7px;width:100px;text-align:right;transition:border-color 0.15s; }
.rev-input:focus { outline:none;border-color:#60a5fa; }
.startup-section { background:rgba(249,115,22,0.08);border:1px solid rgba(249,115,22,0.2);border-radius:8px;padding:10px 11px; }
.startup-title { font-size:0.7rem;font-weight:700;color:var(--accent);text-transform:uppercase;letter-spacing:0.6px;margin-bottom:7px; }
.startup-row { display:flex;justify-content:space-between;align-items:center;font-size:0.75rem;padding:2.5px 0;color:var(--text2); }
.startup-row span:last-child { font-weight:600;color:var(--text);font-family:ui-monospace,'SF Mono',monospace; }
.startup-total { border-top:1px solid rgba(249,115,22,0.25);margin-top:5px;padding-top:6px;font-weight:700; }
.startup-total span { color:var(--accent) !important;font-size:0.82rem !important; }
.remodel-input { background:#FFFDF7;border:1px solid var(--border);border-radius:5px;color:var(--text);font-size:0.78rem;font-family:ui-monospace,'SF Mono',monospace;padding:3px 7px;width:100px;text-align:right;transition:border-color 0.15s; }
.remodel-input:focus { outline:none;border-color:var(--accent); }
.card-links { display:flex;gap:8px;margin-top:auto; }
.be-inline { display:block;font-size:0.68rem;color:var(--text2);font-weight:400;line-height:1.3; }
.be-val { font-weight:600;color:var(--text); }
.comp-strips { display:flex;flex-direction:column;gap:6px;margin-top:8px; }
.comp-strips-title { font-size:0.68rem;font-weight:700;color:var(--text2);text-transform:uppercase;letter-spacing:0.5px;cursor:pointer;user-select:none; }
.comp-strips-title::before { content:"▸ "; }
.comp-strips.open .comp-strips-title::before { content:"▾ "; }
.comp-strips-title:hover { color:var(--text); }
.comp-strips:not(.open) .comp-strip { display:none; }
.comp-strip { display:flex;align-items:center;justify-content:space-between;gap:6px;padding:7px 10px;border-radius:7px;background:#F3EEE3;border:1px solid var(--border);color:var(--text);font-size:0.74rem;font-weight:600;text-decoration:none;transition:background 0.15s,transform 0.1s; }
.comp-strip:hover { background:#EDE6D6;transform:translateY(-1px); }
.comp-strip-nolink { cursor:default; }
.comp-strip-nolink:hover { background:#F3EEE3;transform:none; }
.comp-strip .cs-arrow { color:var(--text2);font-weight:400; }
.listing-btn { flex:1;text-align:center;padding:7px 10px;border-radius:7px;font-size:0.76rem;font-weight:600;text-decoration:none;transition:opacity 0.15s,transform 0.1s; }
.listing-btn:hover { opacity:0.88;transform:translateY(-1px); }
.zillow-btn { background:#1a5f8a;color:#fff; }
.airbnb-btn { background:#7c1f3a;color:#fff; }
/* AirROI's own teal, so the three buttons are told apart by colour
   as well as by their words. */
.airroi-btn { background:#0f6b63;color:#fff; }
/* OUTLINED, not filled, so a card where he has found the real listing
   still stands out from one where there is only a search to run. */
.airbnb-search-btn { background:transparent;color:#7c1f3a;box-shadow:inset 0 0 0 1.5px #7c1f3a; }
.comp-grid { display:grid;grid-template-columns:repeat(auto-fill,minmax(275px,1fr));gap:15px; }
.comp-card { background:var(--surface);border-radius:10px;padding:14px;border:1px solid var(--border);transition:transform 0.15s; }
.comp-card:hover { transform:translateY(-2px); }
.comp-address { font-size:0.83rem;font-weight:600; }
.comp-city { font-size:0.73rem;color:var(--text2);margin-top:2px; }
.comp-listing-name { font-size:0.72rem;color:var(--accent);margin-top:4px;margin-bottom:8px;font-style:italic;line-height:1.3; }
.comp-metrics { display:grid;grid-template-columns:1fr 1fr;gap:6px;margin-bottom:8px; }
.comp-metric { background:rgba(0,0,0,0.05);padding:6px 8px;border-radius:6px; }
.cm-label { display:block;font-size:0.65rem;color:var(--text2);margin-bottom:2px;text-transform:uppercase;letter-spacing:0.3px; }
.cm-value { font-size:0.82rem;font-weight:600; }
.cm-value.green { color:var(--green); }
.occ-bar-wrap { height:4px;background:var(--surface2);border-radius:3px;overflow:hidden;margin-bottom:8px; }
.occ-bar { height:100%;border-radius:3px; }
.comp-notes { font-size:0.7rem;color:var(--text2);background:rgba(0,0,0,0.05);border-radius:5px;padding:5px 7px;margin-bottom:8px;line-height:1.4; }
.comp-header { margin-bottom:4px; }
.tab-map { height:400px;border-radius:12px;border:1px solid var(--border);margin-top:20px;z-index:0; }
.top5-banner { background:linear-gradient(135deg,rgba(245,158,11,0.12) 0%,rgba(249,115,22,0.08) 100%);border:1px solid rgba(245,158,11,0.25);border-radius:10px;padding:12px 16px;margin-bottom:20px;font-size:0.82rem;color:#92400E;line-height:1.5; }
'''

js = '''
function fmtUSD(v){ return '$' + Math.round(Math.abs(v)).toLocaleString(); }
function recalcCard(el) {
  var card = el.closest('.property-card');
  if (card) recalcCardEl(card);
}
function cardNum(v){ var x=parseFloat(String(v==null?'':v).replace(/[^0-9.]/g,'')); return isNaN(x)?null:x; }
function chipNum(card, cls){ var el=card.querySelector('.'+cls); return el?cardNum(el.textContent):null; }
// ALL THE SUMS COME FROM str-math.js (window.STRMath, loaded by
// str-math-loader.js). This only gathers what the card knows and hands it
// over; nothing below does arithmetic beyond dividing a yearly figure by 12.
// ---- CARD CHECK BOXES ----------------------------------------------------
// Pool service, hot tub service and furnishing can be ticked on or off per
// house. The choice is kept in this browser and applies to every copy of
// the house (its own tab, Top 5, To View...).
var TOG_KEY='strCardToggles';
var cardToggles;
try { cardToggles=JSON.parse(localStorage.getItem(TOG_KEY)); } catch(e) { cardToggles=null; }
if (!cardToggles || typeof cardToggles!=='object') cardToggles={};
function saveToggles(){ try{ localStorage.setItem(TOG_KEY, JSON.stringify(cardToggles)); }catch(e){} }
function setChk(el, v){ if(!el) return; el.checked=!!v; el.defaultChecked=!!v; }
function ensureCardControls(card){
  if(!card || card.dataset.ctl) return;
  card.dataset.ctl='1';
  var saved=cardToggles[card.dataset.addr]||{};
  var pc=card.querySelector('.pool-check');
  if(pc){
    pc.setAttribute('onchange','toggleCard(this)');
    if(saved.pool!=null) setChk(pc, saved.pool);
    var poolRow=pc.closest('.cost-row');
    if(poolRow && !card.querySelector('.tub-check')){
      var row=document.createElement('div'); row.className='cost-row tub-row';
      row.innerHTML='<label class="label pool-label"><input type="checkbox" class="tub-check" onchange="toggleCard(this)">Hot tub service</label><span class="amount neutral tub-val">$0/mo</span>';
      poolRow.parentNode.insertBefore(row, poolRow.nextSibling);
      setChk(row.querySelector('.tub-check'), saved.tub!=null ? saved.tub : card.dataset.hotTub==='1');
    }
  }
  if(!card.querySelector('.furn-check')){
    var srows=card.querySelectorAll('.startup-row');
    for(var i=0;i<srows.length;i++){
      var spans=srows[i].querySelectorAll(':scope > span');
      if(spans.length<2 || spans[0].textContent.indexOf('Furnishing')!==0) continue;
      var included=srows[i].textContent.indexOf('Included')>=0;
      var lab=document.createElement('label'); lab.className='pool-label';
      lab.innerHTML='<input type="checkbox" class="furn-check" onchange="toggleCard(this)">';
      lab.appendChild(document.createTextNode(spans[0].textContent));
      srows[i].replaceChild(lab, spans[0]);
      spans[1].className='furn-val';
      setChk(lab.querySelector('.furn-check'), saved.furn!=null ? saved.furn : !included);
      break;
    }
  }
}
function toggleCard(el){
  var card=el.closest('.property-card'); if(!card) return;
  var get=function(sel){ var x=card.querySelector(sel); return x ? x.checked : null; };
  var t={ pool:get('.pool-check'), tub:get('.tub-check'), furn:get('.furn-check') };
  var addr=card.dataset.addr;
  cardToggles[addr]=t; saveToggles();
  document.querySelectorAll('.property-card').forEach(function(c){
    if(c.dataset.addr!==addr) return;
    ensureCardControls(c);
    if(t.pool!=null) setChk(c.querySelector('.pool-check'), t.pool);
    if(t.tub!=null) setChk(c.querySelector('.tub-check'), t.tub);
    if(t.furn!=null) setChk(c.querySelector('.furn-check'), t.furn);
    recalcCardEl(c);
  });
}
function cardDeal(card){
  if(!card || !window.STRMath) return null;
  ensureCardControls(card);
  var d=card.dataset;
  var p0=parseFloat(d.price)||0;
  var cur=parseFloat(d.curPrice); if(isNaN(cur)) cur=p0;
  var poolCheck=card.querySelector('.pool-check');
  var pool=poolCheck?poolCheck.checked:((parseFloat(d.pool)||0)>0);
  var rev=parseFloat(d.annualRev)||0;
  var revEl=card.querySelector('.rev-input');
  if(revEl){ var v=cardNum(revEl.value); if(v) rev=v; }
  var remodelEl=card.querySelector('.remodel-input');
  var input={
    price:cur,
    beds:d.beds!==undefined?parseFloat(d.beds):chipNum(card,'chip-bed'),
    sqft:d.sqft!==undefined?parseFloat(d.sqft):chipNum(card,'chip-sqft'),
    pool:pool, hotTub:(card.querySelector('.tub-check')?card.querySelector('.tub-check').checked:d.hotTub==='1'),
    annualRevenue:rev,
    hoaAnnual:(parseFloat(d.hoa)||0)*12,
    remodel:remodelEl?(cardNum(remodelEl.value)||0):0
  };
  if(d.occupancy) input.occupancy=parseFloat(d.occupancy);
  if(d.avgStay) input.avgStay=parseFloat(d.avgStay);
  if(d.cleanFee) input.cleaningFee=parseFloat(d.cleanFee);
  if(d.tax) input.annualPropertyTax=parseFloat(d.tax);
  if(d.asOf) input.asOf=d.asOf;
  // Airbnb's host fee comes off Airbnb and AirROI revenue, not a long-term rent.
  var tag=card.querySelector('.rev-tag');
  if(tag && /long-term/i.test(tag.textContent)) input.airbnbFee=false;
  // A card may carry its own utilities and cleaning share (a house where
  // the bills are already paid is written as 0). Those are settings, so
  // they go in as settings.
  var s={}; var base=window.STRMath.settings; for(var k in base) s[k]=base[k];
  var util=parseFloat(d.util); if(!isNaN(util)) s.utilitiesInternetPerYear=util*12;
  if(d.clean!==undefined && !isNaN(parseFloat(d.clean))) s.cleaningPctIfNoOccupancy=parseFloat(d.clean)*100;
  // A house sold fully furnished says so on its Furnishing row; it must not
  // also be charged for furniture in the cash to start.
  var furnCheck=card.querySelector('.furn-check');
  if(furnCheck && !furnCheck.checked){ s.furnishingPerSqft=0; s.furnishing=0; }
  var srows=furnCheck?[]:card.querySelectorAll('.startup-row');
  for(var i=0;i<srows.length;i++){
    var tx=srows[i].textContent;
    if(tx.indexOf('Furnishing')>=0 && tx.indexOf('Included')>=0){ s.furnishingPerSqft=0; s.furnishing=0; }
  }
  return window.STRMath.analyze(input, s);
}
function lineAmt(r, keys){ var t=0; r.lines.forEach(function(l){ if(keys.indexOf(l.key)>=0) t+=(l.amount||0); }); return t; }
var OTHER_KEYS=['supplies','admin','repairs','hoa','platform','management'];
function recalcCardEl(card) {
  if (!card) return;
  var r = cardDeal(card);
  if (!r) return;
  var set = function(sel, text){ var el = card.querySelector(sel); if (el) el.textContent = text; return el; };
  set('.piti-val', '-' + fmtUSD(r.pitiMonthly) + '/mo');
  var pool = lineAmt(r, ['poolUtil','poolRepairs']) / 12;
  var poolValEl = set('.pool-val', (pool ? '-' + fmtUSD(pool) : '$0') + '/mo');
  if (poolValEl) poolValEl.className = 'amount ' + (pool ? 'negative' : 'neutral') + ' pool-val';
  var tub = lineAmt(r, ['hotTub']) / 12;
  var tubValEl = set('.tub-val', (tub ? '-' + fmtUSD(tub) : '$0') + '/mo');
  if (tubValEl) tubValEl.className = 'amount ' + (tub ? 'negative' : 'neutral') + ' tub-val';
  var fc = card.querySelector('.furn-check');
  set('.furn-val', fc && !fc.checked ? 'Not needed' : fmtUSD(r.furnishing));
  set('.down-val', fmtUSD(r.down));
  set('.agent-val', fmtUSD(r.buyerAgent));
  set('.closing-val', fmtUSD(r.closing));
  set('.supp-val', fmtUSD(r.supplementalTax));
  set('.startup-total-val', fmtUSD(r.cashInvested));
  var be = r.breakevenRevenue;
  set('.be-inline', be == null ? '' : '(breakeven ' + fmtUSD(be/12) + ')');
  set('.be-val', be == null ? 'n/a' : fmtUSD(be) + '/yr');
  set('.be-note', be == null ? 'n/a' : fmtUSD(be/12) + '/mo · ' + fmtUSD(be) + '/yr');
  // Rows the older cards were not printed with: label the utilities and
  // cleaning rows from the module, and add one row for everything else.
  var rows = card.querySelectorAll('.cost-breakdown .cost-row');
  for (var i = 0; i < rows.length; i++) {
    var lab = rows[i].querySelector('.label'); var amt = rows[i].querySelector('.amount');
    if (lab && amt && lab.textContent.indexOf('Utilities') === 0) amt.textContent = '-' + fmtUSD(lineAmt(r, ['utilities'])/12) + '/mo';
    if (lab && amt && amt.classList.contains('cleaning-val')) {
      var cl = null; r.lines.forEach(function(l){ if (l.key === 'cleaning') cl = l; });
      lab.textContent = 'Cleaning' + (r.stays == null ? ' (' + Math.round((cl && r.revenue ? cl.amount / r.revenue : 0) * 100) + '%)' : ' (' + Math.round(r.stays) + ' stays)');
    }
  }
  var total = card.querySelector('.cost-breakdown .total-row');
  var otherEl = card.querySelector('.other-val');
  if (!otherEl && total && r.ok) {
    var row = document.createElement('div'); row.className = 'cost-row other-row';
    row.innerHTML = '<span class="label">Airbnb fee, repairs, admin</span><span class="amount negative other-val"></span>';
    total.parentNode.insertBefore(row, total);
    otherEl = row.querySelector('.other-val');
  }
  if (otherEl) {
    otherEl.textContent = '-' + fmtUSD(lineAmt(r, OTHER_KEYS)/12) + '/mo';
    otherEl.parentNode.title = r.lines.filter(function(l){ return OTHER_KEYS.indexOf(l.key) >= 0; })
      .map(function(l){ return l.label + ' ' + fmtUSD(l.amount) + '/yr' + (l.note ? ' (' + l.note + ')' : ''); }).join(' | ');
  }
  if (card.querySelector('.rev-input')) {
    var cf = r.cashFlowMonthly;
    var coc = r.coc == null ? 0 : r.coc * 100;
    set('.mo-rev-val', '+' + fmtUSD(r.revenue/12) + '/mo');
    set('.cleaning-val', '-' + fmtUSD(lineAmt(r, ['cleaning'])/12) + '/mo');
    var cfEl = card.querySelector('.net-cf-val'); if (cfEl) { cfEl.textContent=(cf>=0?'+':'-')+fmtUSD(cf)+'/mo'; cfEl.className='amount net-cf-val '+(cf>=0?'positive':'negative'); }
    var cocValEl = card.querySelector('.coc-value'); if (cocValEl) { cocValEl.textContent=(coc>=0?'+':'')+coc.toFixed(1)+'%'; cocValEl.className='coc-value '+(coc>=0?'coc-positive':'coc-negative'); }
    var cocBar = card.querySelector('.coc-bar'); if (cocBar) { var c=Math.min(Math.max(coc,-20),50); var w=Math.max(0,Math.min(100,(c+20)/70*100)); cocBar.style.width=w.toFixed(1)+'%'; cocBar.style.background=coc>=0?'#22c55e':'#ef4444'; }
    card.classList.remove('card-green','card-red');
    if (coc>0) card.classList.add('card-green'); else if (coc<0) card.classList.add('card-red');
  }
}
var CUT_KEY='strPriceCuts';
var priceCuts;
try { priceCuts=JSON.parse(localStorage.getItem(CUT_KEY)); } catch(e) { priceCuts=null; }
if (!priceCuts || typeof priceCuts!=='object') priceCuts={};
function savePriceCuts(){ try{ localStorage.setItem(CUT_KEY, JSON.stringify(priceCuts)); }catch(e){} }
function renderBadge(card){
  var badge=card.querySelector('.price-badge'); if(!badge) return;
  var p0=parseFloat(card.dataset.price)||0;
  var origRef=parseFloat(card.dataset.origPrice)||p0;
  var refHigh=Math.max(origRef,p0);
  var cur=parseFloat(card.dataset.curPrice); if(isNaN(cur)) cur=p0;
  if(cur<refHigh) badge.innerHTML='<del>$'+refHigh.toLocaleString()+'</del> <span class="price-cur">$'+cur.toLocaleString()+'</span>';
  else badge.innerHTML='<span class="price-cur">$'+cur.toLocaleString()+'</span>';
}
function applyCut(addr, newPrice){
  document.querySelectorAll('.property-card').forEach(function(card){
    if(card.dataset.addr!==addr) return;
    if(newPrice==null) delete card.dataset.curPrice; else card.dataset.curPrice=String(newPrice);
    renderBadge(card); recalcCardEl(card);
  });
}
function editPrice(el){
  var card=el.closest('.property-card'); if(!card) return;
  var addr=card.dataset.addr;
  var p0=parseFloat(card.dataset.price)||0;
  var origRef=parseFloat(card.dataset.origPrice)||p0;
  var refHigh=Math.max(origRef,p0);
  var cur=parseFloat(card.dataset.curPrice); if(isNaN(cur)) cur=p0;
  var resp=prompt('Price for '+addr.split(',')[0]+'\\nOriginal listed: $'+refHigh.toLocaleString()+'\\n\\nEnter the new (cut) price. Leave blank + OK to reset to original.', cur.toLocaleString());
  if(resp===null) return;
  var clean=resp.replace(/[^0-9.]/g,'');
  if(clean===''){ delete priceCuts[addr]; savePriceCuts(); applyCut(addr,null); return; }
  var np=Math.round(parseFloat(clean)); if(!np||np<=0) return;
  priceCuts[addr]=np; savePriceCuts(); applyCut(addr,np);
}
function loadPriceCuts(){ Object.keys(priceCuts).forEach(function(a){ applyCut(a, priceCuts[a]); }); }
// Align matching sections (cost breakdown, revenue box, startup box) across each row of cards
var EQ_SELS=['.card-chips','.cost-breakdown','.rev-adjust','.startup-section'];
function equalizeRows(){
  document.querySelectorAll('.tab-content').forEach(function(tab){
    if(tab.style.display==='none') return;
    var grid=tab.querySelector('.cards-grid'); if(!grid) return;
    var cards=[];
    grid.querySelectorAll('.property-card').forEach(function(c){ if(c.style.display!=='none') cards.push(c); });
    cards.forEach(function(c){ EQ_SELS.forEach(function(s){ var el=c.querySelector(s); if(el) el.style.minHeight=''; }); });
    var rows={};
    cards.forEach(function(c){ var k=Math.round(c.offsetTop); (rows[k]=rows[k]||[]).push(c); });
    Object.keys(rows).forEach(function(k){
      var group=rows[k];
      EQ_SELS.forEach(function(s){
        var max=0;
        group.forEach(function(c){ var el=c.querySelector(s); if(el){ var h=el.getBoundingClientRect().height; if(h>max) max=h; } });
        if(max>0) group.forEach(function(c){ var el=c.querySelector(s); if(el) el.style.minHeight=max+'px'; });
      });
    });
  });
}
var _eqT;
function scheduleEqualize(){ clearTimeout(_eqT); _eqT=setTimeout(equalizeRows, 40); }
window.addEventListener('resize', scheduleEqualize);
var currentTab='top5';
function showTab(id) {
  currentTab=id;
  document.querySelectorAll('.tab-content').forEach(el=>el.style.display='none');
  document.querySelectorAll('.tab-btn').forEach(el=>el.classList.remove('active'));
  var el=document.getElementById('tab-'+id); if(el) el.style.display='block';
  var btn=document.getElementById('btn-'+id); if(btn) btn.classList.add('active');
  setTimeout(function(){ if(maps[id]) maps[id].invalidateSize(); updateTabMap(id); },60);
  scheduleEqualize();
}
var FAV_KEY='strFavs';
var favDefaults=__FAV_DEFAULTS__;
var favs;
try { favs=JSON.parse(localStorage.getItem(FAV_KEY)); } catch(e) { favs=null; }
if (!Array.isArray(favs)) favs=favDefaults.slice();
function saveFavs(){ try{ localStorage.setItem(FAV_KEY, JSON.stringify(favs)); }catch(e){} }
function toggleFav(btn){
  var card=btn.closest('.property-card'); if(!card) return;
  var addr=card.dataset.addr;
  var i=favs.indexOf(addr);
  if(i>=0) favs.splice(i,1); else favs.push(addr);
  saveFavs(); refreshFavs();
}
var maps={}, mapMarkers={};
function updateTabMap(tid){
  var mapEl=document.getElementById('map-'+tid);
  if(!mapEl||typeof L==='undefined') return;
  if(!maps[tid]){
    maps[tid]=L.map('map-'+tid,{scrollWheelZoom:false});
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',{attribution:'&copy; OpenStreetMap contributors'}).addTo(maps[tid]);
    mapMarkers[tid]=[];
  }
  var map=maps[tid];
  (mapMarkers[tid]||[]).forEach(function(m){map.removeLayer(m);});
  mapMarkers[tid]=[]; var pts=[];
  var grid=document.querySelector('#tab-'+tid+' .cards-grid'); if(!grid) return;
  grid.querySelectorAll('.property-card').forEach(function(c){
    if(c.style.display==='none') return;
    var lat=parseFloat(c.dataset.lat), lng=parseFloat(c.dataset.lng);
    if(isNaN(lat)||isNaN(lng)) return;
    var badge=c.querySelector('.price-badge');
    var html='<b>'+(c.dataset.addr||'').split(',')[0]+'</b>'+(badge?'<br>'+badge.textContent:'');
    var m=L.marker([lat,lng]).addTo(map).bindPopup(html);
    mapMarkers[tid].push(m); pts.push([lat,lng]);
  });
  if(pts.length) map.fitBounds(pts,{padding:[30,30],maxZoom:13});
}
function updateFavMap(){ updateTabMap('only'); }
function refreshFavs(){
  var grid=document.querySelector('#tab-only .cards-grid'); if(!grid) return;
  grid.querySelectorAll('.fav-clone').forEach(function(el){el.remove();});
  var cloned={};
  document.querySelectorAll('.tab-content:not(#tab-only):not(#tab-top5) .property-card').forEach(function(c){
    var addr=c.dataset.addr;
    c.style.display='';
    if(favs.indexOf(addr)>=0){
      if(!cloned[addr]){
        var clone=c.cloneNode(true);
        clone.classList.add('fav-clone');
        clone.style.display='';
        grid.appendChild(clone);
        cloned[addr]=true;
      }
    }
  });
  document.querySelectorAll('.property-card').forEach(function(c){
    var b=c.querySelector('.fav-btn');
    if(b) b.classList.toggle('active', favs.indexOf(c.dataset.addr)>=0);
  });
  document.querySelectorAll('.tab-content').forEach(function(t){
    var cnt=t.querySelector('.prop-count');
    if(!cnt||!t.querySelector('.cards-grid')) return;
    var n=0; t.querySelectorAll('.cards-grid .property-card').forEach(function(c){ if(c.style.display!=='none') n++; });
    cnt.textContent=n+' properties';
  });
  updateFavMap();
  if(currentTab && currentTab!=='only') updateTabMap(currentTab);
  scheduleEqualize();
}
// Per-tab sort. Values are computed live, so price cuts and revenue/remodel edits count.
var sortState={};
var SORT_DEFAULT_DIR={coc:-1,cf:-1,rev:-1,price:1,cash:1};
function sortVals(card){
  var r=cardDeal(card);
  var p0=parseFloat(card.dataset.price)||0;
  var cur=parseFloat(card.dataset.curPrice); if(isNaN(cur)) cur=p0;
  if(!r) return {price:cur,cash:null,rev:null,cf:null,coc:null};
  var out={price:cur,cash:r.cashInvested,rev:r.revenue||null,cf:null,coc:null};
  if(r.revenue>0){ out.cf=r.cashFlowMonthly; out.coc=r.coc==null?0:r.coc*100; }
  return out;
}
function applySort(tid){
  var st=sortState[tid]; if(!st) return;
  var grid=document.querySelector('#tab-'+tid+' .cards-grid'); if(!grid) return;
  var cards=Array.prototype.slice.call(grid.querySelectorAll(':scope > .property-card'));
  var keyed=cards.map(function(c,i){ return {c:c,v:sortVals(c)[st.key],i:i}; });
  keyed.sort(function(a,b){
    var an=(a.v==null||isNaN(a.v)), bn=(b.v==null||isNaN(b.v));
    if(an&&bn) return a.i-b.i; if(an) return 1; if(bn) return -1;
    return (a.v-b.v)*st.dir || a.i-b.i;
  });
  keyed.forEach(function(k){ grid.appendChild(k.c); });
  var tab=document.getElementById('tab-'+tid);
  var btn=tab&&tab.querySelector('.sort-dir'); if(btn) btn.innerHTML=st.dir<0?'&darr;':'&uarr;';
  if(tid===currentTab){ updateTabMap(tid); scheduleEqualize(); }
}
function setSort(tid,key){ sortState[tid]={key:key,dir:SORT_DEFAULT_DIR[key]||-1}; applySort(tid); }
// Default sort: highest cash on cash first, on every tab, until you pick another.
function sortTab(tid){ if(!sortState[tid]) sortState[tid]={key:'coc',dir:-1}; applySort(tid); }
function sortAllTabs(){
  document.querySelectorAll('.sort-select').forEach(function(sel){
    var tab=sel.closest('[id^="tab-"]'); if(!tab) return;
    var tid=tab.id.slice(4); if(tid==='top5') return;
    sortTab(tid);
  });
}
function flipSort(tid,btn){
  var tab=document.getElementById('tab-'+tid);
  var sel=tab&&tab.querySelector('.sort-select');
  var st=sortState[tid]||{key:sel?sel.value:'coc',dir:-1};
  st.dir=-st.dir; sortState[tid]=st; applySort(tid);
}
var _refreshFavs0=refreshFavs;
refreshFavs=function(){ _refreshFavs0(); sortTab('only'); };
loadPriceCuts();
// ---- ZILLOW PRICES FROM THE DAILY CHECK --------------------------------------
// STR Scout re-reads every house on Zillow once a day and saves what it finds
// in prices.json beside this page. Each card takes its latest Zillow price
// from there, so price cuts (and rises) show without anyone editing the card.
// A cut shows the old price crossed out. The day's check wins over a price
// typed in by hand on this browser.
var zillowPrices={};
function fmtDay(iso){
  var d=new Date(String(iso).length<=10 ? iso+'T12:00:00' : iso);
  return isNaN(d) ? '' : d.toLocaleDateString('en-US',{month:'short',day:'numeric'});
}
function applyZillowPrices(){
  document.querySelectorAll('.property-card').forEach(function(card){
    var e=zillowPrices[card.dataset.addr]; if(!e || !(e.price>0)) return;
    var p0=parseFloat(card.dataset.price)||0;
    if(e.price===p0) delete card.dataset.curPrice; else card.dataset.curPrice=String(e.price);
    renderBadge(card);
    var badge=card.querySelector('.price-badge');
    if(badge){
      var t='Zillow price checked '+fmtDay(e.checked);
      if(e.prev && e.changed) t+='. Was $'+Number(e.prev).toLocaleString()+' until '+fmtDay(e.changed);
      badge.title=t+'. Click to type a different price.';
    }
    if(window.STRMath) recalcCardEl(card);
  });
  if(window.STRMath){
    if(typeof buildTop5==='function') buildTop5();
    if(typeof sortAllTabs==='function') sortAllTabs();
  }
}
(function loadZillowPrices(){
  if(!window.fetch || location.protocol==='file:') return;
  fetch('prices.json?t='+Date.now(), { cache:'no-store' }).then(function(r){ return r.ok ? r.json() : null; })
  .then(function(file){
    if(!file || !file.listings) return;
    Object.keys(file.listings).forEach(function(k){
      var e=file.listings[k]; if(e && e.addr && e.price>0) zillowPrices[e.addr]=e;
    });
    applyZillowPrices();
  }).catch(function(){});
})();
refreshFavs();
showTab('top5');
// ---- TO VIEW -------------------------------------------------------------
// A "To View" button on every card COPIES that house to the To View tab; it
// stays on its own tabs too. Pressing the button again takes the copy away. The list is kept
// in this browser (localStorage), the same way Favorites is. The tab, its
// button and the card buttons are all built here, so cards from any source
// (the generator, the Chrome plugin, Zero) get one without knowing about it.
var VIEW_KEY='strToView';
var toView;
try { toView=JSON.parse(localStorage.getItem(VIEW_KEY)); } catch(e) { toView=null; }
if(!Array.isArray(toView)) toView=[];
function saveToView(){ try{ localStorage.setItem(VIEW_KEY, JSON.stringify(toView)); }catch(e){} }
function toggleToView(btn){
  var card=btn.closest('.property-card'); if(!card) return;
  var addr=card.dataset.addr; if(!addr) return;
  var i=toView.indexOf(addr);
  if(i>=0) toView.splice(i,1); else toView.push(addr);
  saveToView(); refreshFavs();
}
/* Big Bear trash rules by ZIP. Same rule as the plugin's src/trash-rules.js; change both. */
function trashRule(addr){
  var text=String(addr||'');
  var zips=text.match(/[0-9]{5}/g);
  var zip=zips ? zips[zips.length-1] : '';
  if(zip==='92315') return {level:'avoid', text:'Trash: City of Big Bear Lake. City law bans trash at a vacant rental, so guests usually have to haul it to the Clean Bear Site. Avoid.'};
  if(zip==='92314'){
    if(/baldwin lake/i.test(text)) return {level:'avoid', text:'Trash: Baldwin Lake has no residential curbside, so guests haul in practice. Avoid.'};
    return {level:'check', text:'Trash: 92314 is mixed. Big Bear City and Erwin Lake have weekly curbside (fine). Baldwin Lake has none (avoid). Check the street.'};
  }
  if(zip==='92333') return {level:'ok', text:'Trash: Fawnskin, county. Curbside is optional: sign up for it and guests need not haul.'};
  if(zip==='92386') return {level:'ok', text:'Trash: Sugarloaf, county. Weekly curbside, guests need not haul.'};
  return null;
}
(function addTrashFlags(){
  var st=document.createElement('style');
  st.textContent='.trash-flag{margin:6px 0 2px;padding:6px 9px;border-radius:8px;font-size:0.74rem;font-weight:600;line-height:1.35}'
    +'.trash-flag.avoid{background:#fde2e2;color:#9b1c1c}.trash-flag.check{background:#fdf0d5;color:#8a5a00}.trash-flag.ok{background:#dcf3e4;color:#17603a}';
  document.head.appendChild(st);
  document.querySelectorAll('.property-card[data-addr]').forEach(function(card){
    if(card.querySelector('.trash-flag')) return;
    var r=trashRule(card.getAttribute('data-addr'));
    if(!r) return;
    var d=document.createElement('div');
    d.className='trash-flag '+r.level; d.textContent=r.text;
    var city=card.querySelector('.card-city');
    if(city) city.parentNode.insertBefore(d, city.nextSibling); else card.insertBefore(d, card.firstChild);
  });
})();
document.addEventListener('click', function(e){
  var t=e.target.closest && e.target.closest('.comp-strips-title');
  if(t && t.parentNode) t.parentNode.classList.toggle('open');
});
(function buildToViewTab(){
  var st=document.createElement('style');
  st.textContent='.view-btn{position:absolute;top:10px;left:10px;padding:6px 11px;border-radius:999px;border:none;background:rgba(0,0,0,0.55);color:#fff;font:600 0.78rem Inter,sans-serif;cursor:pointer;backdrop-filter:blur(6px);z-index:2}'
    +'.view-btn:hover{transform:scale(1.05)}.view-btn.active{background:#2563eb}'
    +'.view-empty{opacity:.65;padding:24px 4px}';
  document.head.appendChild(st);
  var favBtn=document.getElementById('btn-only');
  if(favBtn && !document.getElementById('btn-view')){
    var b=document.createElement('button');
    b.className='tab-btn'; b.id='btn-view'; b.textContent='👀 To View';
    b.onclick=function(){ showTab('view'); };
    favBtn.parentNode.insertBefore(b, favBtn.nextSibling);
  }
  var favTab=document.getElementById('tab-only');
  if(favTab && !document.getElementById('tab-view')){
    var t=document.createElement('div');
    t.id='tab-view'; t.className='tab-content'; t.style.display='none';
    t.innerHTML='<div class="tab-header"><h2>👀 To View</h2><span class="prop-count">0 properties</span>'
      +'<label class="sort-wrap">Sort <select class="sort-select" onchange="setSort(&quot;view&quot;,this.value)">'
      +'<option value="coc">Cash on cash</option><option value="cf">Cash flow</option><option value="rev">Revenue</option>'
      +'<option value="price">Price</option><option value="cash">Total cash in</option></select>'
      +'<button type="button" class="sort-dir" onclick="flipSort(&quot;view&quot;,this)" title="Flip sort order">&darr;</button></label></div>'
      +'<p class="view-empty">Nothing here yet. Press To View on a house to add it here.</p>'
      +'<div class="cards-grid"></div>'
      +'<div class="tab-map" id="map-view"></div>';
    favTab.parentNode.insertBefore(t, favTab.nextSibling);
  }
})();
function applyToView(){
  var grid=document.querySelector('#tab-view .cards-grid'); if(!grid) return;
  grid.querySelectorAll('.view-clone').forEach(function(el){ el.remove(); });
  // every card gets the button, once
  document.querySelectorAll('.property-card').forEach(function(c){
    var img=c.querySelector('.card-image');
    if(img && !c.querySelector('.view-btn')){
      var b=document.createElement('button');
      b.type='button'; b.className='view-btn'; b.setAttribute('onclick','toggleToView(this)');
      img.appendChild(b);
    }
  });
  var cloned={};
  // the home tabs first, so the copy is taken from a card's own tab
  var cards=Array.prototype.slice.call(document.querySelectorAll('.tab-content:not(#tab-view):not(#tab-top5):not(#tab-only) .property-card'))
    .concat(Array.prototype.slice.call(document.querySelectorAll('#tab-top5 .property-card, #tab-only .property-card')));
  cards.forEach(function(c){
    var addr=c.dataset.addr;
    var on=toView.indexOf(addr)>=0;
    if(on && !cloned[addr]){
      var clone=c.cloneNode(true);
      clone.classList.remove('fav-clone'); clone.classList.add('view-clone');
      clone.style.display='';
      grid.appendChild(clone);
      cloned[addr]=true;
    }
    // COPIED, not moved: the house stays on its own tabs as well.
  });
  document.querySelectorAll('.property-card').forEach(function(c){
    var on=toView.indexOf(c.dataset.addr)>=0;
    var b=c.querySelector('.view-btn');
    if(b){ b.classList.toggle('active', on); b.textContent=on?'✓ To View':'To View'; b.title=on?'Take this house off the To View tab':'Add this house to the To View tab'; }
    var f=c.querySelector('.fav-btn'); if(f) f.classList.toggle('active', favs.indexOf(c.dataset.addr)>=0);
  });
  var empty=document.querySelector('#tab-view .view-empty'); if(empty) empty.style.display=grid.children.length?'none':'';
  if(currentTab==='view') updateTabMap('view');
  document.querySelectorAll('.tab-content').forEach(function(t){
    var cnt=t.querySelector('.prop-count');
    if(!cnt||!t.querySelector('.cards-grid')) return;
    var n=0; t.querySelectorAll('.cards-grid .property-card').forEach(function(c){ if(c.style.display!=='none') n++; });
    cnt.textContent=n+' properties';
  });
  var tb=document.getElementById('btn-view'); if(tb) tb.textContent='👀 To View'+(toView.length?' ('+grid.children.length+')':'');
  grid.querySelectorAll('.property-card').forEach(recalcCardEl);
  sortTab('view');
  if(currentTab) updateTabMap(currentTab);
  scheduleEqualize();
}
var _refreshFavs1=refreshFavs;
refreshFavs=function(){ _refreshFavs1(); applyToView(); };
refreshFavs();
// ---- REMOVED ---------------------------------------------------------------
// A Remove button on every card takes the house off every tab and puts it on
// the Removed tab. There the same button reads Restore and brings it back.
// Shared through picks.json like Favorites and To View.
var REMOVED_KEY='strRemoved';
var removed;
try { removed=JSON.parse(localStorage.getItem(REMOVED_KEY)); } catch(e) { removed=null; }
if(!Array.isArray(removed)) removed=[];
function saveRemoved(){ try{ localStorage.setItem(REMOVED_KEY, JSON.stringify(removed)); }catch(e){} }
function toggleRemoved(btn){
  var card=btn.closest('.property-card'); if(!card) return;
  var addr=card.dataset.addr; if(!addr) return;
  var i=removed.indexOf(addr);
  if(i>=0) removed.splice(i,1); else removed.push(addr);
  saveRemoved(); refreshFavs();
}
(function buildRemovedTab(){
  var st=document.createElement('style');
  st.textContent='.rm-btn{position:absolute;top:10px;right:52px;height:34px;padding:0 11px;border-radius:999px;border:none;background:rgba(0,0,0,0.55);color:#fff;font:600 0.78rem Inter,sans-serif;cursor:pointer;backdrop-filter:blur(6px);z-index:2}'
    +'.rm-btn:hover{background:#b91c1c}.rm-btn.active{background:#16a34a}.rm-btn.active:hover{background:#15803d}';
  document.head.appendChild(st);
  var anyBtn=document.querySelector('.tab-btn');
  if(anyBtn && !document.getElementById('btn-removed')){
    var b=document.createElement('button');
    b.className='tab-btn'; b.id='btn-removed'; b.textContent='🗑️ Removed';
    b.onclick=function(){ showTab('removed'); };
    anyBtn.parentNode.appendChild(b);
  }
  var favTab=document.getElementById('tab-only');
  if(favTab && !document.getElementById('tab-removed')){
    var t=document.createElement('div');
    t.id='tab-removed'; t.className='tab-content'; t.style.display='none';
    t.innerHTML='<div class="tab-header"><h2>🗑️ Removed</h2><span class="prop-count">0 properties</span>'
      +'<label class="sort-wrap">Sort <select class="sort-select" onchange="setSort(&quot;removed&quot;,this.value)">'
      +'<option value="coc">Cash on cash</option><option value="cf">Cash flow</option><option value="rev">Revenue</option>'
      +'<option value="price">Price</option><option value="cash">Total cash in</option></select>'
      +'<button type="button" class="sort-dir" onclick="flipSort(&quot;removed&quot;,this)" title="Flip sort order">&darr;</button></label></div>'
      +'<p class="view-empty">Nothing removed. Press Remove on a house to move it here.</p>'
      +'<div class="cards-grid"></div>'
      +'<div class="tab-map" id="map-removed"></div>';
    var parent=favTab.parentNode, last=null;
    parent.querySelectorAll(':scope > .tab-content').forEach(function(el){ last=el; });
    parent.insertBefore(t, last ? last.nextSibling : null);
  }
})();
function applyRemoved(){
  var grid=document.querySelector('#tab-removed .cards-grid'); if(!grid) return;
  grid.querySelectorAll('.rm-clone').forEach(function(el){ el.remove(); });
  document.querySelectorAll('.property-card').forEach(function(c){
    var img=c.querySelector('.card-image');
    if(img && !c.querySelector('.rm-btn')){
      var b=document.createElement('button');
      b.type='button'; b.className='rm-btn'; b.setAttribute('onclick','toggleRemoved(this)');
      img.appendChild(b);
    }
  });
  var cloned={};
  // the home tabs first, so the copy is taken from a card's own tab
  var cards=Array.prototype.slice.call(document.querySelectorAll('.tab-content:not(#tab-removed):not(#tab-view):not(#tab-top5):not(#tab-only) .property-card'))
    .concat(Array.prototype.slice.call(document.querySelectorAll('#tab-top5 .property-card, #tab-only .property-card, #tab-view .property-card')));
  cards.forEach(function(c){
    var addr=c.dataset.addr;
    var off=removed.indexOf(addr)>=0;
    if(off && !cloned[addr]){
      var clone=c.cloneNode(true);
      clone.classList.remove('fav-clone'); clone.classList.remove('view-clone'); clone.classList.add('rm-clone');
      clone.removeAttribute('data-rm-hidden');
      clone.style.display='';
      grid.appendChild(clone);
      cloned[addr]=true;
    }
    // MOVED: hidden everywhere else while it is on the Removed tab.
    if(off){ c.style.display='none'; c.setAttribute('data-rm-hidden','1'); }
    else if(c.getAttribute('data-rm-hidden')){ c.style.display=''; c.removeAttribute('data-rm-hidden'); }
  });
  document.querySelectorAll('.property-card').forEach(function(c){
    var off=removed.indexOf(c.dataset.addr)>=0;
    var b=c.querySelector('.rm-btn');
    if(b){ b.classList.toggle('active', off); b.textContent=off?'↩ Restore':'✕ Remove'; b.title=off?'Put this house back on its tabs':'Take this house off every tab and move it to Removed'; }
  });
  var empty=document.querySelector('#tab-removed .view-empty'); if(empty) empty.style.display=grid.children.length?'none':'';
  document.querySelectorAll('.tab-content').forEach(function(t){
    var cnt=t.querySelector('.prop-count');
    if(!cnt||!t.querySelector('.cards-grid')) return;
    var n=0; t.querySelectorAll('.cards-grid .property-card').forEach(function(c){ if(c.style.display!=='none') n++; });
    cnt.textContent=n+' properties';
  });
  var vb=document.getElementById('btn-view'), vg=document.querySelector('#tab-view .cards-grid');
  if(vb && vg){ var vn=0; vg.querySelectorAll('.property-card').forEach(function(c){ if(c.style.display!=='none') vn++; }); vb.textContent='👀 To View'+(vn?' ('+vn+')':''); }
  var rb=document.getElementById('btn-removed'); if(rb) rb.textContent='🗑️ Removed'+(grid.children.length?' ('+grid.children.length+')':'');
  grid.querySelectorAll('.property-card').forEach(recalcCardEl);
  sortTab('removed');
  if(currentTab) updateTabMap(currentTab);
  scheduleEqualize();
}
var _refreshFavs2=refreshFavs;
refreshFavs=function(){ _refreshFavs2(); applyRemoved(); };
refreshFavs();
// ---- MARK AS SOLD ----------------------------------------------------------
// A Sold button beside Remove takes the house off every tab and puts it on
// the Sold tab. There the same button reads Not sold and puts it back.
// Shared through picks.json like Favorites, To View and Removed.
var SOLD_KEY='strSold';
var sold;
try { sold=JSON.parse(localStorage.getItem(SOLD_KEY)); } catch(e) { sold=null; }
if(!Array.isArray(sold)) sold=[];
function saveSold(){ try{ localStorage.setItem(SOLD_KEY, JSON.stringify(sold)); }catch(e){} }
function toggleSold(btn){
  var card=btn.closest('.property-card'); if(!card) return;
  var addr=card.dataset.addr; if(!addr) return;
  var i=sold.indexOf(addr);
  if(i>=0) sold.splice(i,1);
  else {
    sold.push(addr);
    // a sold house is not also a removed one
    var r=removed.indexOf(addr); if(r>=0){ removed.splice(r,1); saveRemoved(); }
  }
  saveSold(); refreshFavs();
}
(function soldStyle(){
  var st=document.createElement('style');
  st.textContent='.card-acts{position:absolute;top:10px;right:52px;display:flex;gap:6px;z-index:2}'
    +'.card-acts .rm-btn{position:static}'
    +'.sold-btn{height:34px;padding:0 11px;border-radius:999px;border:none;background:rgba(0,0,0,0.55);color:#fff;font:600 0.78rem Inter,sans-serif;cursor:pointer;backdrop-filter:blur(6px)}'
    +'.sold-btn:hover{background:#b45309}.sold-btn.active{background:#16a34a}.sold-btn.active:hover{background:#15803d}';
  document.head.appendChild(st);
})();
function applySold(){
  var tab=document.getElementById('tab-sold');
  var grid=tab && tab.querySelector('.cards-grid'); if(!grid) return;
  grid.querySelectorAll('.sold-clone').forEach(function(el){ el.remove(); });
  // Houses already on the Sold tab when the page was built keep no button.
  var builtSold={};
  grid.querySelectorAll('.property-card').forEach(function(c){ builtSold[c.dataset.addr]=true; });
  document.querySelectorAll('.property-card').forEach(function(c){
    if(c.closest('#tab-sold')) return;
    var img=c.querySelector('.card-image'); if(!img) return;
    var acts=img.querySelector('.card-acts');
    if(!acts){ acts=document.createElement('div'); acts.className='card-acts'; img.appendChild(acts); }
    var rm=img.querySelector('.rm-btn'); if(rm && rm.parentNode!==acts) acts.appendChild(rm);
    if(!acts.querySelector('.sold-btn')){
      var b=document.createElement('button');
      b.type='button'; b.className='sold-btn'; b.setAttribute('onclick','toggleSold(this)');
      acts.insertBefore(b, acts.firstChild);
    }
  });
  var cloned={};
  var cards=Array.prototype.slice.call(document.querySelectorAll('.tab-content:not(#tab-sold):not(#tab-removed):not(#tab-view):not(#tab-top5):not(#tab-only) .property-card'))
    .concat(Array.prototype.slice.call(document.querySelectorAll('#tab-top5 .property-card, #tab-only .property-card, #tab-view .property-card, #tab-removed .property-card')));
  cards.forEach(function(c){
    var addr=c.dataset.addr;
    var on=sold.indexOf(addr)>=0;
    if(on && !cloned[addr] && !builtSold[addr]){
      var clone=c.cloneNode(true);
      clone.classList.remove('fav-clone','view-clone','rm-clone'); clone.classList.add('sold-clone');
      clone.removeAttribute('data-rm-hidden'); clone.removeAttribute('data-sold-hidden');
      clone.style.display='';
      grid.insertBefore(clone, grid.firstChild);
      cloned[addr]=true;
    }
    if(on){ c.style.display='none'; c.setAttribute('data-sold-hidden','1'); }
    else if(c.getAttribute('data-sold-hidden')){ c.removeAttribute('data-sold-hidden'); if(!c.getAttribute('data-rm-hidden')) c.style.display=''; }
  });
  document.querySelectorAll('.property-card').forEach(function(c){
    var on=sold.indexOf(c.dataset.addr)>=0;
    var b=c.querySelector('.sold-btn');
    if(b){ b.classList.toggle('active', on); b.textContent=on?'↩ Not sold':'🏷️ Sold'; b.title=on?'Put this house back on its tabs':'Mark this house as sold and move it to the Sold tab'; }
  });
  document.querySelectorAll('.tab-content').forEach(function(t){
    var cnt=t.querySelector('.prop-count');
    if(!cnt||!t.querySelector('.cards-grid')) return;
    var n=0; t.querySelectorAll('.cards-grid .property-card').forEach(function(c){ if(c.style.display!=='none') n++; });
    cnt.textContent=n+' properties';
  });
  var rg=document.querySelector('#tab-removed .cards-grid'), rb=document.getElementById('btn-removed');
  if(rg && rb){ var rn=0; rg.querySelectorAll('.property-card').forEach(function(c){ if(c.style.display!=='none') rn++; }); rb.textContent='🗑️ Removed'+(rn?' ('+rn+')':''); }
  var vb=document.getElementById('btn-view'), vg=document.querySelector('#tab-view .cards-grid');
  if(vb && vg){ var vn=0; vg.querySelectorAll('.property-card').forEach(function(c){ if(c.style.display!=='none') vn++; }); vb.textContent='👀 To View'+(vn?' ('+vn+')':''); }
  grid.querySelectorAll('.sold-clone').forEach(recalcCardEl);
  sortTab('sold');
  if(currentTab) updateTabMap(currentTab);
  scheduleEqualize();
}
var _refreshFavsSold=refreshFavs;
refreshFavs=function(){ _refreshFavsSold(); applySold(); };
refreshFavs();
// ---- FAVORITES AND TO VIEW, SHARED --------------------------------------
// Both lists are published in picks.json beside this page, so anyone who
// opens the site sees the same houses marked. Reading it needs nothing.
// CHANGING it needs the STR Scout Chrome extension with a GitHub token: the
// extension marks <html data-str-scout="ready">, this page announces each
// change as a 'str-picks-save' event, and the extension commits the file.
// Without the extension the buttons are view-only.
//
// If picks.json cannot be read at all (it does not exist yet, or the page is
// opened from a file), the lists stay private to this browser as before.
var PENDING_KEY='strPicksPending';
var picksShared=false, picksMissing=false, picksTimer=null;
function scoutState(){ return document.documentElement.getAttribute('data-str-scout')||''; }
function picksToast(text, bad){
  var t=document.getElementById('picks-toast');
  if(!t){
    t=document.createElement('div'); t.id='picks-toast';
    t.setAttribute('style','position:fixed;left:50%;bottom:22px;transform:translateX(-50%);z-index:9999;padding:10px 16px;border-radius:999px;color:#fff;font:600 0.82rem Inter,sans-serif;box-shadow:0 4px 14px rgba(0,0,0,.3);max-width:90vw;text-align:center;transition:opacity .3s');
    document.body.appendChild(t);
  }
  t.textContent=text; t.style.background=bad?'#b91c1c':'#1f2937'; t.style.opacity='1';
  clearTimeout(t._hide); t._hide=setTimeout(function(){ t.style.opacity='0'; }, 3800);
}
function readPending(){
  try { var p=JSON.parse(localStorage.getItem(PENDING_KEY)); return (p && Array.isArray(p.favs) && Array.isArray(p.toView)) ? p : null; } catch(e) { return null; }
}
function usePicks(p){
  favs=(p.favs||[]).slice(); toView=(p.toView||[]).slice(); removed=(p.removed||[]).slice(); sold=(p.sold||[]).slice();
  saveFavs(); saveToView(); saveRemoved(); saveSold(); refreshFavs();
}
function sendPicks(p){
  document.dispatchEvent(new CustomEvent('str-picks-save', { detail: JSON.stringify(p) }));
}
function queuePicksSave(){
  var p={ favs:favs.slice(), toView:toView.slice(), removed:removed.slice(), sold:sold.slice(), updatedAt:new Date().toISOString() };
  // kept here too, so a reload before the site has rebuilt still shows it
  try { localStorage.setItem(PENDING_KEY, JSON.stringify(p)); } catch(e) {}
  clearTimeout(picksTimer);
  picksTimer=setTimeout(function(){ sendPicks(p); }, 1500);
}
function canChangePicks(){
  var s=scoutState();
  if(s==='ready') return true;
  if(!picksShared && !picksMissing) return true;      // file unreadable: private lists, as before
  if(!picksShared && picksMissing && !s) return true; // nothing shared yet and no extension: private
  picksToast(s ? 'Add your GitHub token in STR Scout’s options to change these lists.'.replace('’', String.fromCharCode(8217))
               : 'View only. These lists belong to the owner of this page.', true);
  return false;
}
var _toggleFav0=toggleFav;
toggleFav=function(btn){ if(!canChangePicks()) return; _toggleFav0(btn); if(scoutState()==='ready') queuePicksSave(); };
var _toggleToView0=toggleToView;
toggleToView=function(btn){ if(!canChangePicks()) return; _toggleToView0(btn); if(scoutState()==='ready') queuePicksSave(); };
var _toggleRemoved0=toggleRemoved;
toggleRemoved=function(btn){ if(!canChangePicks()) return; _toggleRemoved0(btn); if(scoutState()==='ready') queuePicksSave(); };
var _toggleSold0=toggleSold;
toggleSold=function(btn){ if(!canChangePicks()) return; _toggleSold0(btn); if(scoutState()==='ready') queuePicksSave(); };
document.addEventListener('str-picks-saved', function(e){
  var r; try { r=JSON.parse(e.detail); } catch(err) { r=null; }
  if(r && r.ok){ picksShared=true; picksMissing=false; picksToast(r.skipped ? 'Already saved.' : 'Saved. Everyone sees it in about a minute.'); }
  else picksToast('Could not save: ' + ((r && r.error) || 'no answer from STR Scout'), true);
});
// The extension answers a moment after the page loads. When it does: send
// anything that was changed here but is not in the published file yet, and
// if nothing has ever been published, publish this browser's lists as the
// starting point so earlier picks are not lost.
function picksEditorReady(){
  if(scoutState()!=='ready') return;
  var pend=readPending();
  if(picksMissing){
    if(favs.length || toView.length || removed.length || sold.length) sendPicks({ favs:favs.slice(), toView:toView.slice(), removed:removed.slice(), sold:sold.slice(), updatedAt:new Date().toISOString() });
  } else if(picksShared && pend && pend._newer){ sendPicks(pend); }
}
document.addEventListener('str-scout-ready', picksEditorReady);
(function loadPicks(){
  if(!window.fetch || location.protocol==='file:') return;
  fetch('picks.json?t=' + Date.now(), { cache:'no-store' }).then(function(res){
    if(res.status===404){ picksMissing=true; picksEditorReady(); return null; }
    if(!res.ok) return null;
    return res.json();
  }).then(function(file){
    if(!file || !Array.isArray(file.favs) || !Array.isArray(file.toView)) return;
    picksShared=true;
    var pend=readPending();
    // A change made here after the published file was written wins until
    // the site catches up; otherwise the published file is the truth.
    if(pend && scoutState() && Date.parse(pend.updatedAt) > Date.parse(file.updatedAt||0)
       && JSON.stringify([pend.favs,pend.toView,pend.removed||[],pend.sold||[]]) !== JSON.stringify([file.favs,file.toView,file.removed||[],file.sold||[]])){
      pend._newer=true;
      try { localStorage.setItem(PENDING_KEY, JSON.stringify(pend)); } catch(e) {}
      usePicks(pend);
    } else {
      try { localStorage.removeItem(PENDING_KEY); } catch(e) {}
      usePicks(file);
    }
    picksEditorReady();
  }).catch(function(){ /* unreadable: the lists stay private to this browser */ });
})();
// ---- TOP 5, LIVE -----------------------------------------------------------
// Top 5 is worked out in the page, not fixed when the page is built: the five
// houses with the best cash-on-cash return across the area tabs, using the
// same live maths as the cards. Removed and sold houses are left out, and a
// house that loses money never makes the list. It is redone when the maths
// loads, when a house is removed or restored, and when a revenue, remodel or
// pool figure on a card is changed.
var TOP5_SKIP=['top5','only','view','removed','sold','comps'];
function buildTop5(){
  if(!window.STRMath) return;
  var grid=document.querySelector('#tab-top5 .cards-grid'); if(!grid) return;
  var best={};
  document.querySelectorAll('.tab-content').forEach(function(t){
    if(TOP5_SKIP.indexOf(t.id.replace(/^tab-/,''))>=0) return;
    t.querySelectorAll('.cards-grid .property-card').forEach(function(c){
      var addr=c.dataset.addr; if(!addr) return;
      if(typeof removed!=='undefined' && removed.indexOf(addr)>=0) return;
      if(typeof sold!=='undefined' && sold.indexOf(addr)>=0) return;
      var v=sortVals(c).coc;
      if(v==null || isNaN(v) || v<=0) return;
      if(!best[addr] || best[addr].v<v) best[addr]={c:c,v:v};
    });
  });
  var picks=Object.keys(best).map(function(a){ return best[a]; })
    .sort(function(a,b){ return b.v-a.v; }).slice(0,5);
  while(grid.firstChild) grid.removeChild(grid.firstChild);
  picks.forEach(function(p){
    var clone=p.c.cloneNode(true);
    clone.classList.remove('fav-clone'); clone.classList.remove('view-clone'); clone.classList.remove('rm-clone');
    clone.removeAttribute('data-rm-hidden');
    clone.style.display='';
    grid.appendChild(clone);
    recalcCardEl(clone);
  });
  var cnt=document.querySelector('#tab-top5 .prop-count'); if(cnt) cnt.textContent=picks.length+' properties';
  if(currentTab==='top5') updateTabMap('top5');
  scheduleEqualize();
}
var _refreshFavs3=refreshFavs;
refreshFavs=function(){ _refreshFavs3(); buildTop5(); };
var _top5Timer;
document.addEventListener('change', function(e){
  var el=e.target;
  if(!el || !el.closest || el.closest('#tab-top5')) return;
  if(!el.matches('.rev-input, .remodel-input, .pool-check, .tub-check, .furn-check')) return;
  clearTimeout(_top5Timer); _top5Timer=setTimeout(buildTop5, 300);
});
window.addEventListener('load', equalizeRows);
// The maths arrives a moment after the page (it is a module). When it does,
// redo every card and put the sorted tabs back in order.
function strMathReady(){
  document.querySelectorAll('.property-card').forEach(recalcCardEl);
  buildTop5();
  sortAllTabs();
  scheduleEqualize();
}
if(window.STRMath) strMathReady(); else window.addEventListener('strmath-ready', strMathReady);
setTimeout(equalizeRows, 400);
'''

tabs_def = [
    ("top5",    "🏆 Top 5",       top5_tab,       False, True),
    ("only",    "❤️ Favorites",   [],       False, False),
    ("money",   "🌵 Desert",      money_tab,      False, False),
    ("bigbear", "🏔️ Big Bear",   bigbear_tab,    False, False),
    ("frazier", "🌲 Frazier Park", frazier_tab,   False, False),
    ("idyllwild","⛰️ Idyllwild",   idyllwild_tab,  False, False),
    ("adu",     "🏠 ADU",         adu_tab,        False, False),
    ("laquinta","🌴 Low Desert",   laquinta_tab,   False, False),
    ("sold",    "🔴 Sold",        sold_tab,       False, False),
    ("comps",   "📍 Mesquite Competition",comp_tracker,   True,  False),
]

def render_tab(tid, title, props, is_comp, show_sources):
    if is_comp:
        cards_html = "\n    ".join(comp_card(p) for p in props)
        grid_class = "comp-grid"
    else:
        if show_sources:
            cards_html = "\n    ".join(card(p, show_source=p.get('_source')) for p in props)
        else:
            cards_html = "\n    ".join(card(p) for p in props)
        grid_class = "cards-grid"
    extra = ''
    suffix = f'\n    <div class="tab-map" id="map-{tid}"></div>' if not is_comp else ''
    sort_ui = '' if is_comp else f'''
      <label class="sort-wrap">Sort
        <select class="sort-select" onchange="setSort('{tid}',this.value)">
          <option value="coc">Cash on cash</option>
          <option value="cf">Cash flow</option>
          <option value="rev">Revenue</option>
          <option value="price">Price</option>
          <option value="cash">Total cash in</option>
        </select>
        <button type="button" class="sort-dir" onclick="flipSort('{tid}',this)" title="Flip sort order">&darr;</button>
      </label>'''
    if tid == 'top5':
        extra = '<div class="top5-banner">⚡ The five best cash-on-cash returns across all tabs, worked out live. Removed and sold houses are left out, and a house that loses money never appears. Change a revenue or remodel figure on any card and this list follows.</div>\n    '
    return f'''  <div id="tab-{tid}" class="tab-content" style="display:none">
    <div class="tab-header">
      <h2>{title}</h2>
      <span class="prop-count">{len(props)} properties</span>{sort_ui}
    </div>
    {extra}<div class="{grid_class}">
    {cards_html}
    </div>{suffix}
  </div>'''

# Every address on the page gets coordinates before any card is drawn,
# so the AirROI button appears on all of them and not only on the 45 in
# the hand-written table. Looked up once and kept in latlng.json.
_addrs = []
for _tid, _title, _props, _isc, _ss in tabs_def:
    for _p in _props:
        if _p.get("address") and _p["address"] not in _addrs:
            _addrs.append(_p["address"])
_fresh = fill_latlng(_addrs)
print(f"AirROI: {sum(1 for a in _addrs if a in LATLNG)} of {len(_addrs)} placed"
      + (f", {_fresh} looked up just now" if _fresh else ""))

tabs_html = "\n".join(render_tab(tid,title,props,is_c,ss) for tid,title,props,is_c,ss in tabs_def)

btns_html = "\n    ".join(
    f'<button class="tab-btn{"  top5-btn" if tid=="top5" else "  sold-btn" if tid=="sold" else ""}{"  active" if i==0 else ""}" onclick="showTab(\'{tid}\')" id="btn-{tid}">{title}</button>'
    for i,(tid,title,props,is_c,ss) in enumerate(tabs_def)
)

import json as _json
js = js.replace("__FAV_DEFAULTS__", _json.dumps(FAV_DEFAULT_ADDRS))

html = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Anton&family=Inter:wght@400..700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<title>STR Deal Analyzer</title>
<link rel="icon" type="image/png" href="favicon.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<style>{css}</style>
</head>
<body>
<div class="app-header">
  <div>
    <div class="title-row"><img src="icon.png" alt=""><h1>STR Deal Analyzer</h1></div>
    <div class="sub">30% Down · 7.5% Rate · CoC = Total Cash In (DP + furnishing + agent + closing + remodel)</div>
  </div>
</div>
<div class="tabs-bar">
    {btns_html}
</div>
{tabs_html}
<script type="module" src="str-math-loader.js"></script>
<script>{js}</script>
</body>
</html>'''

import os
HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, 'index.html'), 'w') as fh:
    fh.write(html)

sz = len(html)
print(f"Generated: {sz:,} bytes ({sz/1024:.0f} KB)")

print("\nTop 5:")
for p in top5_tab:
    print(f"  {p['address'].split(',')[0]:35s}  CoC:{p['fin']['coc']:+.1f}%  from:{p.get('_source')}")

# Auto-push to GitHub
try:
    token = open(os.path.join(os.path.dirname(HERE), '.github_token')).read().strip()
    repo = HERE
    import subprocess as sp
    sp.run(['git','-C',repo,'config','user.email','alexcomery@gmail.com'],check=True,capture_output=True)
    sp.run(['git','-C',repo,'config','user.name','Alex Comery'],check=True,capture_output=True)
    sp.run(['git','-C',repo,'remote','set-url','origin',f'https://YukonCamino:{token}@github.com/YukonCamino/str-analyzer.git'],check=True,capture_output=True)
    sp.run(['git','-C',repo,'add','index.html','gen_html3.py','added.json','latlng.json'],check=True,capture_output=True)
    r = sp.run(['git','-C',repo,'commit','-m',f'Update STR Analyzer - {datetime.date.today()}'],capture_output=True,text=True)
    if 'nothing to commit' in r.stdout+r.stderr:
        print("No changes to push.")
    else:
        sp.run(['git','-C',repo,'push'],check=True,capture_output=True)
        print("Pushed to GitHub successfully!")
except Exception as e:
    print(f"Push skipped: {e}")
