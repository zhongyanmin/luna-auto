#!/usr/bin/env python3
"""Independent Automotive Filter Fitment & Maintenance Static Site Generator.

Builds Cloudflare Pages-ready static HTML pages from `site-generator/data/cars.csv`
and optional Amazon PA-API 5.0 product metadata (`amazon_api.py`):
  - Vehicle Cabin Air Filter guides
  - Vehicle Engine Air Filter guides
  - Maintenance & Brand Comparison editorial pages (`pages_static.py`)
  - Home index with year-range & multi-keyword vehicle search
  - External hashed CSS (`/assets/style.<hash>.css`), JSON-LD structured data,
    sitemap.xml, and robots.txt
"""

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from amazon_api import escape_html, fetch_products_by_asins  # noqa: E402
from pages_static import (  # noqa: E402
    build_breadcrumb_ld,
    build_faq_ld,
    render_about_page,
    render_comparison_page,
    render_contact_page,
    render_disclosure_page,
    render_faq_page,
    render_guide_page,
    render_page_shell,
    render_reviews_page,
)


def load_dotenv(env_path: Path) -> None:
    """Load KEY=VALUE pairs from `.env` into os.environ (without overwriting existing env vars)."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
            val = val[1:-1]
        if key and key not in os.environ and val != "":
            os.environ[key] = val


load_dotenv(BASE_DIR.parent / ".env")

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

DOMAIN = os.environ.get("SITE_DOMAIN", "https://autofilterguide.com").rstrip("/")
SITE_NAME = os.environ.get("NEXT_PUBLIC_SITE_NAME", "AutoFilterGuide")
AMAZON_TAG = (
    os.environ.get("NEXT_PUBLIC_AMAZON_TAG", "").strip()
    or os.environ.get("AMAZON_PARTNER_TAG", "").strip()
    or "autofilterguide-20"
)
AUTHOR_NAME = os.environ.get("SITE_AUTHOR_NAME", f"{SITE_NAME} Editorial Team")
CONTACT_EMAIL = os.environ.get("SITE_CONTACT_EMAIL", "editorial@autofilterguide.com")
LAST_UPDATED = datetime.now().strftime("%B %Y")
CURRENT_YEAR = datetime.now().year

DATA_DIR = BASE_DIR / "data"
CACHE_PATH = DATA_DIR / "amazon_cache.json"
TEMPLATES_DIR = BASE_DIR / "templates"
DIST_DIR = BASE_DIR.parent / "dist"

STATIC_GUIDE_SLUGS = {
    "how-to-tell-when-to-replace-cabin-air-filter": "7 Warning Signs Your Cabin Filter Needs Replacing →",
    "fram-vs-bosch-vs-mann-cabin-air-filter": "Fram vs. Bosch vs. Mann: Brand Comparison →",
}


def make_amazon_url(asin: str, tag: str = AMAZON_TAG) -> str:
    """Generate an Amazon Associates link adhering to Operating Agreement rules."""
    clean_asin = asin.strip().upper()
    return f"https://www.amazon.com/dp/{clean_asin}?tag={tag}&linkCode=ll1"


def build_css_asset(dist_dir: Path) -> str:
    """Write hashed external stylesheet to `dist/assets/style.<hash>.css`."""
    css_path = TEMPLATES_DIR / "style.css"
    css_text = css_path.read_text(encoding="utf-8") if css_path.is_file() else ""
    digest = hashlib.sha256(css_text.encode("utf-8")).hexdigest()[:8]
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    filename = f"style.{digest}.css"
    (assets_dir / filename).write_text(css_text, encoding="utf-8")
    return f"/assets/{filename}"


def expand_years_range(years_str: str) -> list[int]:
    """Expand year expressions like '2017–2022' or '2018, 2020-2022' into integer years."""
    years: set[int] = set()
    normalized = years_str.replace("–", "-").replace("—", "-")
    for m in re.finditer(r"\b((?:19|20)\d{2})\s*-\s*((?:19|20)\d{2})\b", normalized):
        start, end = int(m.group(1)), int(m.group(2))
        if start <= end and (end - start) <= 40:
            years.update(range(start, end + 1))
    for m in re.finditer(r"\b((?:19|20)\d{2})\b", normalized):
        years.add(int(m.group(1)))
    return sorted(years)


def validate_vehicle_rows(rows: list[dict[str, str]]) -> None:
    """Validate cars.csv records before building pages; raise on fatal errors, warn on minor issues."""
    seen_slugs: set[str] = set()
    for idx, row in enumerate(rows, start=2):
        slug = (row.get("slug") or "").strip()
        if not slug:
            raise ValueError(f"cars.csv row {idx}: missing required 'slug'")
        if slug in seen_slugs:
            raise ValueError(f"cars.csv row {idx}: duplicate slug '{slug}'")
        seen_slugs.add(slug)

        if None in row:
            raise ValueError(f"cars.csv row {idx} ({slug}): column count mismatch (check unquoted commas)")
        for req in ("make", "model", "years", "oem"):
            if not (row.get(req) or "").strip():
                raise ValueError(f"cars.csv row {idx} ({slug}): missing required '{req}'")

        for slot in ("a", "b", "c"):
            asin = (row.get(f"pick_{slot}_asin") or "").strip().upper()
            if asin and not re.match(r"^[A-Z0-9]{10}$", asin):
                print(f"   [WARN] cars.csv row {idx} ({slug}): invalid ASIN '{asin}' in pick_{slot}_asin")


# ---------------------------------------------------------------------------
# Shared Layout & Product Cards
# ---------------------------------------------------------------------------


def render_header() -> str:
    return f"""<header class="site">
  <div class="wrap">
    <a href="/" class="logo"><span>🚗</span> {escape_html(SITE_NAME)}</a>
    <nav aria-label="Primary Navigation">
      <a href="/#vehicles">Vehicle Finder</a>
      <a href="/#guides">Guides</a>
      <a href="/reviews/">Buying Criteria</a>
      <a href="/faq/">FAQ</a>
      <a href="/about-us/">About</a>
      <a href="/contact-us/">Contact</a>
    </nav>
  </div>
</header>"""


def render_footer(brand_disclaimer: str = "") -> str:
    extra = f" {escape_html(brand_disclaimer)}" if brand_disclaimer else ""
    return f"""<footer class="site-footer-rich">
  <div class="wrap">
    <div class="footer-columns">
      <div class="footer-col">
        <h4>About {escape_html(SITE_NAME)}</h4>
        <p>Independent automotive filter fitment directory and DIY maintenance reference. We cross-reference factory OEM catalog numbers and help drivers confirm exact compatibility before ordering.</p>
      </div>
      <div class="footer-col">
        <h4>Filter Guides</h4>
        <ul>
          <li><a href="/#vehicles">Vehicle Fitment Directory</a></li>
          <li><a href="/how-to-tell-when-to-replace-cabin-air-filter/">7 Signs to Replace Cabin Filter</a></li>
          <li><a href="/fram-vs-bosch-vs-mann-cabin-air-filter/">Fram vs. Bosch vs. Mann</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h4>Editorial &amp; Trust</h4>
        <ul>
          <li><a href="/about-us/">About &amp; Methodology</a></li>
          <li><a href="/reviews/">Filter Evaluation Criteria</a></li>
          <li><a href="/faq/">Fitment &amp; DIY FAQ</a></li>
          <li><a href="/disclosure/">Affiliate Disclosure</a></li>
          <li><a href="/contact-us/">Report Fitment Update</a></li>
        </ul>
      </div>
      <div class="footer-col">
        <h4>Editorial Contact</h4>
        <p><strong>Email:</strong> <a href="mailto:{escape_html(CONTACT_EMAIL)}">{escape_html(CONTACT_EMAIL)}</a></p>
        <p style="font-size:13px; color:var(--muted);">Independent site. Not affiliated with any vehicle manufacturer or filter brand.</p>
      </div>
    </div>
    <div class="footer-bottom-bar">
      <div>
        <p style="margin:0 0 6px 0; font-size:12.5px; line-height:1.5;"><strong>Amazon Affiliate Disclosure:</strong> As an Amazon Associate I earn from qualifying purchases. Prices, stock, and fitment change over time; always confirm your exact vehicle year and trim with the official Amazon Automotive Parts Fit Finder tool before purchasing.{extra}</p>
        <p style="margin:0; font-size:12.5px;">© {CURRENT_YEAR} {escape_html(SITE_NAME)}. All rights reserved.</p>
      </div>
    </div>
  </div>
</footer>"""


def resolve_pick_info(row: dict[str, str], slot: str, amazon_products: dict[str, dict[str, Any]] | None = None) -> dict[str, Any]:
    """Resolve product title, image, description, features, and affiliate URL from Amazon API + CSV."""
    asin = (row.get(f"pick_{slot}_asin") or "").strip().upper()
    api_item = (amazon_products or {}).get(asin, {}) if asin else {}

    csv_name = (row.get(f"pick_{slot}_name") or "").strip()
    name = csv_name or api_item.get("title") or (f"Recommended Filter ({asin})" if asin else "")
    badge = (row.get(f"pick_{slot}_badge") or "").strip() or ("Top Pick" if slot == "a" else "Alternative")
    desc = (row.get(f"pick_{slot}_desc") or "").strip()
    pros = (row.get(f"pick_{slot}_pros") or "").strip()
    cons = (row.get(f"pick_{slot}_cons") or "").strip()
    best_for = (row.get(f"pick_{slot}_for") or "").strip()

    features = api_item.get("features") or []
    image_url = (api_item.get("image_url") or "").strip()
    url = (api_item.get("detail_page_url") or "").strip() or (make_amazon_url(asin) if asin else "#")

    return {
        "asin": asin,
        "name": name,
        "badge": badge,
        "desc": desc,
        "pros": pros,
        "cons": cons,
        "best_for": best_for,
        "features": features,
        "image_url": image_url,
        "url": url,
    }


def render_pick_card(
    row: dict[str, str],
    slot: str,
    amazon_products: dict[str, dict[str, Any]] | None = None,
    badge_gold: bool = False,
    btn_alt: bool = False,
    btn_label: str = "Check Current Price on Amazon →",
) -> str:
    """Render a product recommendation card using Amazon API metadata with CSV fallback."""
    info = resolve_pick_info(row, slot, amazon_products)
    if not info["asin"] and not info["name"]:
        return ""

    badge_cls = "badge gold" if badge_gold else "badge"
    btn_cls = "btn alt" if btn_alt else "btn"

    thumb_html = (
        f'<img class="pick-thumb" src="{escape_html(info["image_url"])}" alt="{escape_html(info["name"])}" loading="lazy">'
        if info["image_url"]
        else ""
    )

    head_html = f"""<div class="pick-card-top">
      {thumb_html}
      <div class="pick-card-head">
        <span class="{badge_cls}">{escape_html(info['badge'])}</span>
        <h3>{escape_html(info['name'])}</h3>
      </div>
    </div>"""

    desc_html = f"<p>{escape_html(info['desc'])}</p>" if info["desc"] else ""

    features_html = ""
    if info["features"] and not info["desc"]:
        lis = "".join(f"<li>{escape_html(f)}</li>" for f in info["features"][:3])
        features_html = f'<ul class="pick-features">{lis}</ul>'

    pros_cons_html = ""
    if info["pros"] or info["cons"]:
        pros_cons_html = f"""<div class="pros-cons">
      <div class="pros"><b>Pros</b>{escape_html(info['pros'])}</div>
      <div class="cons"><b>Cons</b>{escape_html(info['cons'])}</div>
    </div>"""

    best_for_html = (
        f'<div class="best-for"><strong>Best for:</strong> {escape_html(info["best_for"])}</div>'
        if info["best_for"]
        else ""
    )

    return f"""  <article class="pick-card">
    {head_html}
    {desc_html}
    {features_html}
    {pros_cons_html}
    {best_for_html}
    <a class="{btn_cls}" href="{escape_html(info['url'])}" rel="sponsored nofollow noopener" target="_blank">{escape_html(btn_label)}</a>
  </article>"""


def parse_faq_items(row: dict[str, str]) -> list[dict[str, str]]:
    raw = (row.get("faq_json") or "").strip()
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [
                {"q": str(item.get("q", "")).strip(), "a": str(item.get("a", "")).strip()}
                for item in parsed
                if isinstance(item, dict) and item.get("q") and item.get("a")
            ]
    except Exception:
        pass
    return []


def parse_install_steps(row: dict[str, str], default_steps: list[str]) -> list[str]:
    raw = (row.get("install_steps") or "").strip()
    if not raw:
        return default_steps
    if raw.startswith("["):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                steps = [str(s).strip() for s in parsed if str(s).strip()]
                if steps:
                    return steps
        except Exception:
            pass
    lines = [s.strip() for s in raw.split("|") if s.strip()]
    return lines or default_steps


def render_related_links(row: dict[str, str], existing_slugs: set[str], vehicle_title_map: dict[str, str]) -> str:
    raw = (row.get("related_slugs") or "").strip()
    links: list[str] = []
    for slug in [s.strip() for s in raw.split(",") if s.strip()]:
        if slug in vehicle_title_map and slug in existing_slugs:
            links.append(f'<a href="/{escape_html(slug)}/">{escape_html(vehicle_title_map[slug])} →</a>')
        elif slug in STATIC_GUIDE_SLUGS:
            links.append(f'<a href="/{escape_html(slug)}/">{escape_html(STATIC_GUIDE_SLUGS[slug])}</a>')
    links.append('<a href="/#vehicles">Browse all vehicle fitment guides →</a>')
    return "\n    ".join(links)


def render_optional_photos(row: dict[str, str], alt_prefix: str) -> str:
    imgs: list[str] = []
    for key in ("photo1", "photo2"):
        src = (row.get(key) or "").strip()
        if src:
            imgs.append(f'<img src="{escape_html(src)}" alt="{escape_html(alt_prefix)}" loading="lazy" style="max-width:100%;border-radius:10px;margin:12px 0;">')
    return "\n  ".join(imgs)


# ---------------------------------------------------------------------------
# Vehicle Page Templates (Cabin & Engine)
# ---------------------------------------------------------------------------


def render_vehicle_page(
    row: dict[str, str],
    ctx: dict[str, Any],
    amazon_products: dict[str, dict[str, Any]],
    existing_slugs: set[str],
    vehicle_title_map: dict[str, str],
) -> str:
    page_type = (row.get("type") or "cabin").strip().lower()
    is_engine = page_type == "engine"
    slug = row["slug"].strip()
    years = row["years"].strip()
    make = row["make"].strip()
    model = row["model"].strip()
    oem = row["oem"].strip()
    location = row["location"].strip()
    interval = row["interval"].strip()
    my_notes = row["my_notes"].strip()
    engine_fit = (row.get("engine_fit") or "All standard trims").strip()

    pick_a = resolve_pick_info(row, "a", amazon_products)
    pick_b = resolve_pick_info(row, "b", amazon_products)
    faq_items = parse_faq_items(row)
    faq_html = "\n  ".join(
        f"<details><summary>{escape_html(item['q'])}</summary><p>{escape_html(item['a'])}</p></details>"
        for item in faq_items
    )

    if is_engine:
        title = f"{years} {make} {model} Engine Air Filter: Which One to Buy & How to Replace"
        meta_desc = (
            f"Complete guide to the {years} {make} {model} engine air filter. "
            f"OEM part number {oem}, top replacement picks, inspection tips, and installation steps."
        )
        default_steps = [
            f"Open the hood and locate the engine air filter box ({location}).",
            "Release the metal spring clips or screws securing the upper air box lid.",
            "Lift the lid carefully and slide out the old engine air filter.",
            "Wipe loose grit or leaves out of the lower housing with a clean microfiber cloth.",
            "Seat the new filter cleanly into the perimeter groove so the rubber gasket sits flush.",
            "Ensure the rear hinge tabs engage fully before locking the lid shut.",
        ]
        verdict_text = (
            f"Most {make} {model} owners are best served by an OEM-equivalent pleated cellulose filter like "
            f"<strong>{escape_html(pick_a['name'])}</strong>. Choose reusable oiled filters like "
            f"<strong>{escape_html(pick_b['name'])}</strong> only if you plan to maintain and re-oil them properly."
        )
        inspection_block = f"""  <h2 id="inspection">2. How to Tell If It Needs Replacing</h2>
  <p>Remove the filter and hold it up toward sunlight or a bright work lamp. If light passes cleanly through the pleats, it still has life left. If the pleat valleys are dark and packed with grit, insects, or oil grime, replace it.</p>
  <p>Typical replacement interval: <strong>{escape_html(interval)}</strong>.</p>
  <div class="note-box">
    <strong>Honest Performance Note:</strong> Replacing a moderately dirty engine air filter on modern fuel-injected vehicles rarely changes fuel economy (MPG), because the MAF sensor and ECU adjust fuel delivery automatically. The real benefit is protecting cylinder walls and turbocharger blades from abrasive dust.
  </div>"""
        cards_heading = "3. Top Recommended Engine Air Filters"
        install_heading = "4. Step-by-Step Replacement Guide"
        faq_heading = "5. Frequently Asked Questions"
        part_label = "Engine Air Filter"
    else:
        title = f"Best Cabin Air Filter for {years} {make} {model} (Fit Guide & Top Picks)"
        meta_desc = (
            f"Find the right cabin air filter for your {years} {make} {model}. "
            f"OEM part number {oem}, verified top 3 picks, airflow direction tips, and installation steps."
        )
        default_steps = [
            f"Access the cabin filter housing ({location}) and clear loose items from the glove box.",
            "Release the glove box dampener arm or trim fasteners carefully without forcing plastic clips.",
            "Open the filter access door and note the airflow arrow orientation before pulling out the old filter.",
            "Clear any leaves or debris from the tray and insert the new filter with the airflow arrow oriented properly.",
            "Reinstall the access door, fasteners, and glove box dampener.",
        ]
        verdict_text = (
            f"Most {make} {model} drivers get the best everyday value and odor control from "
            f"<strong>{escape_html(pick_a['name'])}</strong>. For allergy seasons or wildfire smoke, step up to "
            f"<strong>{escape_html(pick_b['name'])}</strong>."
        )
        inspection_block = f"""  <h2 id="interval">2. Replacement Interval &amp; Inspection Notes</h2>
  <p>The typical replacement interval is <strong>{escape_html(interval)}</strong>, or every 6–9 months in dusty or smoky climates.</p>
  <div class="note-box">
    <strong>Fitment &amp; Access Note:</strong> {escape_html(my_notes)}
  </div>"""
        cards_heading = "3. Top Recommended Cabin Air Filters"
        install_heading = "4. Step-by-Step Installation Guide"
        faq_heading = "5. Frequently Asked Questions"
        part_label = "Cabin Air Filter"

    steps = parse_install_steps(row, default_steps)
    steps_html = "\n    ".join(f"<li>{escape_html(step)}</li>" for step in steps)
    photos_html = render_optional_photos(row, f"{years} {make} {model} {part_label}")
    related_html = render_related_links(row, existing_slugs, vehicle_title_map)

    note_for_engine = (
        f'<div class="note-box"><strong>Model-Specific Access Note:</strong> {escape_html(my_notes)}</div>'
        if is_engine and my_notes
        else ""
    )

    body = f"""<main class="wrap">
  <div class="crumbs"><a href="/">Home</a> › {escape_html(make)} › {escape_html(model)} › {escape_html(part_label)}</div>

  <div class="disclosure">
    <strong>Transparency Notice:</strong> As an Amazon Associate I earn from qualifying purchases. We independently cross-reference OEM specifications and owner fitment data; links may earn a commission at zero extra cost to you.
  </div>

  <h1>{escape_html(title)}</h1>
  <p class="meta">By {escape_html(AUTHOR_NAME)} · Updated: {escape_html(LAST_UPDATED)} · Verified against OEM reference &amp; Amazon Fit Finder</p>

  <section class="verdict">
    <p><strong>Short answer:</strong> {verdict_text}</p>
    <div class="btn-row">
      <a class="btn" href="{escape_html(pick_a['url'])}" rel="sponsored nofollow noopener" target="_blank">Check Price: {escape_html(pick_a['name'])}</a>
      <a class="btn alt" href="{escape_html(pick_b['url'])}" rel="sponsored nofollow noopener" target="_blank">Check Price: {escape_html(pick_b['name'])}</a>
    </div>
  </section>

  <h2 id="fitment">1. Fitment &amp; OEM Specifications</h2>
  <p>Confirm your vehicle's engine trim and match the factory OEM reference number below before ordering:</p>
  <div class="table-scroll">
    <table>
      <thead>
        <tr>
          <th>Model Years</th>
          <th>Engine / Trim Notes</th>
          <th>OEM Reference</th>
          <th>Housing Location</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>{escape_html(years)}</td>
          <td>{escape_html(engine_fit)}</td>
          <td><code>{escape_html(oem)}</code></td>
          <td>{escape_html(location)}</td>
        </tr>
      </tbody>
    </table>
  </div>
  <p class="meta">💡 Always double-check trim compatibility using Amazon's <em>Automotive Parts Fit Finder</em> on the product page.</p>

{inspection_block}

  <h2 id="picks">{cards_heading}</h2>

{render_pick_card(row, "a", amazon_products, badge_gold=True)}

{render_pick_card(row, "b", amazon_products)}

{render_pick_card(row, "c", amazon_products, btn_alt=True)}

  <h2 id="installation">{install_heading}</h2>
  {note_for_engine}
  <ol class="steps">
    {steps_html}
  </ol>
  {photos_html}

  <h2>{faq_heading}</h2>
  {faq_html}

  <h2>Related Guides &amp; Next Reads</h2>
  <div class="related-grid">
    {related_html}
  </div>
</main>"""

    ld_blocks: list[dict[str, Any]] = [
        build_breadcrumb_ld(
            DOMAIN,
            [("Home", "/"), (f"{make} {model}", f"/{slug}/"), (part_label, f"/{slug}/")],
        )
    ]
    if faq_items:
        ld_blocks.append(build_faq_ld(faq_items))

    return render_page_shell(
        title=title,
        meta_desc=meta_desc,
        canonical_url=f"{DOMAIN}/{slug}/",
        css_href=ctx["css_href"],
        header_html=ctx["header_html"],
        footer_html=ctx["footer_html"],
        body_html=body,
        json_ld_blocks=ld_blocks,
    )


# ---------------------------------------------------------------------------
# Home Page
# ---------------------------------------------------------------------------


def render_home_page(
    vehicle_pages: list[dict[str, str]],
    ctx: dict[str, Any],
    amazon_products: dict[str, dict[str, Any]] | None = None,
) -> str:
    title = f"{SITE_NAME} - Automotive Air Filter Fitment & Buyer's Guides"
    meta_desc = (
        "Find the exact cabin and engine air filters for your vehicle. Cross-referenced OEM part numbers, "
        "brand-neutral comparisons, and vehicle-specific DIY installation steps."
    )

    vehicles_data: list[dict[str, Any]] = []
    makes_set: set[str] = set()
    for p in vehicle_pages:
        make = p["make"].strip()
        makes_set.add(make)
        pick_a = resolve_pick_info(p, "a", amazon_products)
        expanded_years = expand_years_range(p["years"])
        vehicles_data.append({
            "slug": p["slug"].strip(),
            "make": make,
            "model": p["model"].strip(),
            "years": p["years"].strip(),
            "years_list": expanded_years,
            "part": p["part"].strip(),
            "type": (p.get("type") or "cabin").strip(),
            "oem": p["oem"].strip(),
            "pick": pick_a["name"],
            "badge": pick_a["badge"],
        })

    makes_options = "".join(f'<option value="{escape_html(m)}">{escape_html(m)}</option>' for m in sorted(makes_set))
    vehicles_json = json.dumps(vehicles_data, ensure_ascii=False).replace("</", "<\\/")

    cards_html_parts: list[str] = []
    for p in vehicles_data:
        part_type = p["type"]
        tag_class = "cabin" if part_type == "cabin" else "engine"
        tag_label = "Cabin Filter" if part_type == "cabin" else "Engine Filter"
        years_tokens = " ".join(str(y) for y in p["years_list"])
        search_blob = f"{p['make']} {p['model']} {p['years']} {years_tokens} {p['part']} {p['oem']}".lower()
        pick_short = p["pick"][:32] + ("..." if len(p["pick"]) > 32 else "")

        cards_html_parts.append(f"""<a href="/{escape_html(p['slug'])}/" class="vehicle-card" data-make="{escape_html(p['make'])}" data-type="{escape_html(part_type)}" data-years="{escape_html(years_tokens)}" data-search="{escape_html(search_blob)}">
  <div>
    <div class="card-top">
      <span class="part-tag {tag_class}">{tag_label}</span>
      <span class="badge" style="font-size:11px; padding:2px 7px;">{escape_html(p['years'])}</span>
    </div>
    <h3>{escape_html(p['make'])} {escape_html(p['model'])}</h3>
    <div class="oem-spec">Factory OEM: <code>{escape_html(p['oem'])}</code></div>
  </div>
  <div class="rec-pick">
    <span>Top Pick: <strong>{escape_html(pick_short)}</strong></span>
    <span>Guide →</span>
  </div>
</a>""")

    body = f"""<main class="wrap">
  <div class="disclosure">
    <strong>Transparency Notice:</strong> As an Amazon Associate I earn from qualifying purchases. We independently cross-reference OEM fitment specifications to help drivers avoid ordering the wrong filter.
  </div>

  <section class="home-hero">
    <h1>Find the Exact Air Filter for Your Car.</h1>
    <p class="subtitle">
      Verified OEM part numbers, brand-neutral filter comparisons, and vehicle-specific 5–10 minute DIY replacement guides.
    </p>

    <div class="finder-card">
      <div class="finder-header">
        <span>🔍</span>
        <span>Quick Vehicle Finder</span>
      </div>
      <div class="finder-controls">
        <select id="makeSelect" class="finder-select" onchange="onMakeChange()">
          <option value="">Select Make...</option>
          {makes_options}
        </select>
        <select id="modelSelect" class="finder-select" disabled onchange="onModelChange()">
          <option value="">Select Model...</option>
        </select>
        <button id="goBtn" class="btn" disabled onclick="goToVehicle()">View Guide</button>
      </div>
    </div>
  </section>

  <section id="categories" class="category-showcase">
    <h2>Filter Categories &amp; Buying Resources</h2>
    <p class="subhead">Explore cabin and engine air filter guides organized by vehicle fitment, filtration media, and brand specifications.</p>

    <div class="cat-grid">
      <a href="/#vehicles" class="cat-card" onclick="setTab('cabin', document.querySelector('[data-tab=cabin]'))">
        <div>
          <div class="cat-header">
            <span class="cat-icon">🚗</span>
            <div>
              <h3>Cabin Air Filters</h3>
              <span class="badge" style="background:var(--primary-light); color:var(--primary); font-size:11.5px; padding:2px 8px;">HVAC &amp; Odor Defense</span>
            </div>
          </div>
          <p>Particulate, activated carbon, and HEPA filters for interior HVAC systems. Helps capture road dust, pollen, and traffic exhaust odors.</p>
        </div>
        <div class="cat-action">Browse Cabin Filter Guides →</div>
      </a>

      <a href="/#vehicles" class="cat-card" onclick="setTab('engine', document.querySelector('[data-tab=engine]'))">
        <div>
          <div class="cat-header">
            <span class="cat-icon">⚙️</span>
            <div>
              <h3>Engine Air Filters</h3>
              <span class="badge" style="background:var(--accent-light); color:var(--warn-text); font-size:11.5px; padding:2px 8px;">Intake Protection</span>
            </div>
          </div>
          <p>OEM-spec pleated cellulose and reusable intake filters protecting engine cylinders, MAF sensors, and turbochargers from abrasive grit.</p>
        </div>
        <div class="cat-action">Browse Engine Filter Guides →</div>
      </a>

      <a href="/how-to-tell-when-to-replace-cabin-air-filter/" class="cat-card">
        <div>
          <div class="cat-header">
            <span class="cat-icon">🛠️</span>
            <div>
              <h3>Replacement Guides</h3>
              <span class="badge" style="background:var(--success-bg); color:var(--success-text); font-size:11.5px; padding:2px 8px;">DIY Basics</span>
            </div>
          </div>
          <p>Learn the 7 clear warning signs of a clogged cabin filter, when to inspect your engine intake filter, and how to read airflow arrows.</p>
        </div>
        <div class="cat-action">Read Maintenance Guide →</div>
      </a>

      <a href="/fram-vs-bosch-vs-mann-cabin-air-filter/" class="cat-card">
        <div>
          <div class="cat-header">
            <span class="cat-icon">⚖️</span>
            <div>
              <h3>Brand Comparisons</h3>
              <span class="badge" style="background:var(--primary-light); color:var(--primary); font-size:11.5px; padding:2px 8px;">Media Specs</span>
            </div>
          </div>
          <p>Side-by-side breakdown of Fram Fresh Breeze, Bosch HEPA, and Mann FreciousPlus across media construction, fitment, and value.</p>
        </div>
        <div class="cat-action">Compare Filter Brands →</div>
      </a>
    </div>
  </section>

  <section class="value-strip">
    <div class="value-item">
      <span class="v-icon">📐</span>
      <h4>Dual-Source Fitment Checks</h4>
      <p>Every guide cross-references factory OEM part numbers with Amazon Automotive Parts Fit Finder.</p>
    </div>
    <div class="value-item">
      <span class="v-icon">🔧</span>
      <h4>Model-Specific DIY Steps</h4>
      <p>Documented clip locations, 7mm bolt notes, and airflow arrow directions for each vehicle.</p>
    </div>
    <div class="value-item">
      <span class="v-icon">🌿</span>
      <h4>Media-Focused Advice</h4>
      <p>Clear breakdowns of standard paper vs. activated carbon and HEPA cabin filtration.</p>
    </div>
  </section>

  <section id="vehicles">
    <h2>Vehicle Filter Directory</h2>
    <p>Search by make, model, year (e.g. <code>2020 Honda</code>), or OEM part number:</p>

    <div class="search-bar-wrap">
      <span class="search-icon">🔍</span>
      <input type="text" id="searchInput" class="search-input" placeholder="Search by vehicle, year, or OEM part (e.g., 2020 CR-V, Camry, 87139)..." oninput="filterCards()">
    </div>

    <div class="filter-tabs">
      <button class="tab-pill active" data-tab="all" onclick="setTab('all', this)">All Filters</button>
      <button class="tab-pill" data-tab="cabin" onclick="setTab('cabin', this)">Cabin Air Filters</button>
      <button class="tab-pill" data-tab="engine" onclick="setTab('engine', this)">Engine Air Filters</button>
    </div>

    <div id="catalogGrid" class="catalog-grid">
      {"".join(cards_html_parts)}
    </div>
    <div id="noResults" style="display:none; text-align:center; padding:40px 0; color:var(--muted);">
      <p style="font-size:18px;">No matching vehicles found.</p>
      <p style="font-size:14px;">Try a shorter keyword or clear the category tab filter.</p>
    </div>
  </section>

  <section id="guides">
    <h2>Featured Maintenance &amp; Comparison Guides</h2>
    <div class="related-grid" style="margin-top:20px;">
      <a href="/how-to-tell-when-to-replace-cabin-air-filter/" class="spotlight-card" style="text-decoration:none;">
        <span class="badge gold" style="width:fit-content;">Maintenance Guide</span>
        <h3>7 Signs Your Cabin Air Filter Needs Replacing →</h3>
        <p>Weak vent velocity, musty AC odors, or slow windshield defogging? Learn how to inspect your filter and what happens when it is neglected.</p>
        <span style="font-size:14px; font-weight:600; color:var(--primary);">Read 5-min guide →</span>
      </a>

      <a href="/fram-vs-bosch-vs-mann-cabin-air-filter/" class="spotlight-card" style="text-decoration:none;">
        <span class="badge" style="width:fit-content;">Brand Comparison</span>
        <h3>Fram vs. Bosch vs. Mann: Which Brand Is Worth It? →</h3>
        <p>Compare baking-soda carbon, meltblown HEPA, and biofunctional OE filter media side by side.</p>
        <span style="font-size:14px; font-weight:600; color:var(--primary);">Read full comparison →</span>
      </a>
    </div>
  </section>
</main>

<script>
const vehicles = {vehicles_json};
let currentTab = 'all';

function onMakeChange() {{
  const make = document.getElementById('makeSelect').value;
  const modelSelect = document.getElementById('modelSelect');
  const goBtn = document.getElementById('goBtn');

  modelSelect.innerHTML = '<option value="">Select Model...</option>';
  if (!make) {{
    modelSelect.disabled = true;
    goBtn.disabled = true;
    return;
  }}

  const matched = vehicles.filter(v => v.make === make);
  const seenSlugs = new Set();
  matched.forEach(v => {{
    if (!seenSlugs.has(v.slug)) {{
      seenSlugs.add(v.slug);
      const opt = document.createElement('option');
      opt.value = v.slug;
      opt.textContent = v.model + ' (' + v.years + ' - ' + (v.type === 'cabin' ? 'Cabin' : 'Engine') + ')';
      modelSelect.appendChild(opt);
    }}
  }});

  modelSelect.disabled = false;
  goBtn.disabled = true;
}}

function onModelChange() {{
  const slug = document.getElementById('modelSelect').value;
  document.getElementById('goBtn').disabled = !slug;
}}

function goToVehicle() {{
  const slug = document.getElementById('modelSelect').value;
  if (slug) {{
    window.location.href = '/' + slug + '/';
  }}
}}

function setTab(tab, el) {{
  currentTab = tab;
  document.querySelectorAll('.tab-pill').forEach(btn => btn.classList.remove('active'));
  if (el) el.classList.add('active');
  filterCards();
}}

function filterCards() {{
  const raw = document.getElementById('searchInput').value.trim().toLowerCase();
  const tokens = raw ? raw.split(/\\s+/).filter(Boolean) : [];
  const cards = document.querySelectorAll('.vehicle-card');
  let visibleCount = 0;

  cards.forEach(card => {{
    const typeMatch = (currentTab === 'all') || (card.getAttribute('data-type') === currentTab);
    const searchStr = card.getAttribute('data-search') || '';
    const yearsList = (card.getAttribute('data-years') || '').split(/\\s+/).filter(Boolean);

    const textMatch = tokens.every(tok => {{
      if (/^(19|20)\\d{{2}}$/.test(tok)) {{
        return yearsList.includes(tok);
      }}
      return searchStr.includes(tok);
    }});

    if (typeMatch && textMatch) {{
      card.style.display = 'flex';
      visibleCount++;
    }} else {{
      card.style.display = 'none';
    }}
  }});

  document.getElementById('noResults').style.display = visibleCount === 0 ? 'block' : 'none';
}}
</script>"""

    website_ld = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": SITE_NAME,
        "url": f"{DOMAIN}/",
    }

    return render_page_shell(
        title=title,
        meta_desc=meta_desc,
        canonical_url=f"{DOMAIN}/",
        css_href=ctx["css_href"],
        header_html=ctx["header_html"],
        footer_html=ctx["footer_html"],
        body_html=body,
        json_ld_blocks=[website_ld],
    )


def generate_sitemap(urls: list[str]) -> str:
    now_date = datetime.now().strftime("%Y-%m-%d")
    xml_items = "\n".join(
        f"""  <url>
    <loc>{escape_html(u)}</loc>
    <lastmod>{now_date}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>"""
        for u in urls
    )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
{xml_items}
</urlset>
"""


# ---------------------------------------------------------------------------
# Main Build Pipeline
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="AutoFilterGuide Static Site Generator")
    parser.add_argument("--refresh-api", action="store_true", help="Bypass Amazon API cache and re-fetch all ASINs.")
    args = parser.parse_args()

    print(f"🚀 Starting {SITE_NAME} Static Site Generator...")
    print(f"   Domain: {DOMAIN}")
    print(f"   Amazon Tag: {AMAZON_TAG}")

    csv_path = DATA_DIR / "cars.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Missing {csv_path}")

    with open(csv_path, "r", encoding="utf-8") as f:
        vehicle_rows = list(csv.DictReader(f))

    validate_vehicle_rows(vehicle_rows)

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    css_href = build_css_asset(DIST_DIR)
    print(f"   ✓ Built external CSS: {css_href}")

    all_asins = [
        (row.get(f"pick_{slot}_asin") or "").strip()
        for row in vehicle_rows
        for slot in ("a", "b", "c")
        if (row.get(f"pick_{slot}_asin") or "").strip()
    ]
    amazon_products = fetch_products_by_asins(
        all_asins,
        cache_path=CACHE_PATH,
        partner_tag=AMAZON_TAG,
        force_refresh=args.refresh_api,
    )

    existing_slugs = {row["slug"].strip() for row in vehicle_rows}
    vehicle_title_map = {
        row["slug"].strip(): f"{row['years']} {row['make']} {row['model']} {row['part']} Guide"
        for row in vehicle_rows
    }

    ctx: dict[str, Any] = {
        "domain": DOMAIN,
        "site_name": SITE_NAME,
        "amazon_tag": AMAZON_TAG,
        "author_name": AUTHOR_NAME,
        "contact_email": CONTACT_EMAIL,
        "last_updated": LAST_UPDATED,
        "css_href": css_href,
        "header_html": render_header(),
        "footer_html": render_footer(),
    }

    sitemap_urls = [f"{DOMAIN}/"]

    # 1. Vehicle Pages
    for row in vehicle_rows:
        slug = row["slug"].strip()
        page_type = (row.get("type") or "cabin").strip()
        html_content = render_vehicle_page(row, ctx, amazon_products, existing_slugs, vehicle_title_map)
        page_dir = DIST_DIR / slug
        page_dir.mkdir(parents=True, exist_ok=True)
        (page_dir / "index.html").write_text(html_content, encoding="utf-8")
        sitemap_urls.append(f"{DOMAIN}/{slug}/")
        print(f"   ✓ Built {page_type.upper()}: /{slug}/")

    # 2. Static Editorial & Trust Pages
    static_pages = [
        ("how-to-tell-when-to-replace-cabin-air-filter", render_guide_page(ctx, make_amazon_url, vehicle_rows)),
        ("fram-vs-bosch-vs-mann-cabin-air-filter", render_comparison_page(ctx, make_amazon_url)),
        ("disclosure", render_disclosure_page(ctx)),
        ("about-us", render_about_page(ctx)),
        ("contact-us", render_contact_page(ctx)),
        ("reviews", render_reviews_page(ctx)),
        ("faq", render_faq_page(ctx)),
    ]
    for slug, page_html in static_pages:
        out_dir = DIST_DIR / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(page_html, encoding="utf-8")
        sitemap_urls.append(f"{DOMAIN}/{slug}/")
        print(f"   ✓ Built PAGE: /{slug}/")

    # 3. Home Index Page
    (DIST_DIR / "index.html").write_text(
        render_home_page(vehicle_rows, ctx, amazon_products=amazon_products),
        encoding="utf-8",
    )
    print("   ✓ Built HOME: /index.html")

    # 4. Sitemap & robots.txt
    (DIST_DIR / "sitemap.xml").write_text(generate_sitemap(sitemap_urls), encoding="utf-8")
    (DIST_DIR / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\n\nSitemap: {DOMAIN}/sitemap.xml\n",
        encoding="utf-8",
    )
    print(f"   ✓ Built sitemap.xml ({len(sitemap_urls)} URLs) & robots.txt")
    print(f"\n🎉 Successfully generated static site in: {DIST_DIR}")


if __name__ == "__main__":
    main()
