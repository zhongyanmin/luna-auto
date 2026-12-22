"""Static editorial & trust pages for the independent filter fitment guide site."""

import json
import os
from typing import Any

from amazon_api import escape_html


def build_json_ld_script(data: dict[str, Any] | list[dict[str, Any]]) -> str:
    """Serialize Schema.org JSON-LD safely for embedding in HTML <head>."""
    raw = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return f'<script type="application/ld+json">{raw}</script>'


def build_breadcrumb_ld(domain: str, items: list[tuple[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {
                "@type": "ListItem",
                "position": idx,
                "name": name,
                "item": f"{domain}{path}" if path.startswith("/") else path,
            }
            for idx, (name, path) in enumerate(items, start=1)
        ],
    }


def build_faq_ld(faq_items: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": item["q"],
                "acceptedAnswer": {
                    "@type": "Answer",
                    "text": item["a"],
                },
            }
            for item in faq_items
            if item.get("q") and item.get("a")
        ],
    }


def render_page_shell(
    *,
    title: str,
    meta_desc: str,
    canonical_url: str,
    css_href: str,
    header_html: str,
    footer_html: str,
    body_html: str,
    json_ld_blocks: list[dict[str, Any]] | None = None,
) -> str:
    ld_html = "\n".join(build_json_ld_script(block) for block in (json_ld_blocks or []))
    desc_tag = f'<meta name="description" content="{escape_html(meta_desc)}">' if meta_desc else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{escape_html(title)}</title>
{desc_tag}
<link rel="canonical" href="{escape_html(canonical_url)}">
<link rel="stylesheet" href="{escape_html(css_href)}">
{ld_html}
</head>
<body>
{header_html}
{body_html}
{footer_html}
</body>
</html>
"""


def render_guide_page(ctx: dict[str, Any], make_amazon_url: Any, vehicle_rows: list[dict[str, str]]) -> str:
    title = "How to Tell If Your Cabin Air Filter Needs Replacing (7 Warning Signs)"
    meta_desc = (
        "Learn the 7 clear symptoms of a clogged cabin air filter, why timely replacement protects your HVAC "
        "blower motor, DIY vs. shop cost differences, and paper vs. activated carbon filters."
    )
    canonical = f"{ctx['domain']}/how-to-tell-when-to-replace-cabin-air-filter/"
    carbon_pick_url = make_amazon_url("B014TYQ77A")

    faq_items = [
        {
            "q": "Can I wash and blow out my cabin filter with compressed air?",
            "a": "We do not recommend washing standard paper or carbon filters. Water deteriorates the filter fibers and reduces electrostatic charge, while compressed air leaves microscopic soot embedded in the media.",
        },
        {
            "q": "Do electric vehicles (EVs) have cabin air filters?",
            "a": "Yes. EVs such as the Tesla Model 3 and Model Y rely heavily on cabin air filters because they have no engine air filter, and still require regular annual inspection and replacement.",
        },
    ]

    vehicle_links_html = "\n    ".join(
        f'<a href="/{escape_html(r["slug"].strip())}/">{escape_html(r["make"])} {escape_html(r["model"])} '
        f'{escape_html(r["part"])} ({escape_html(r["years"])}) →</a>'
        for r in vehicle_rows
        if r.get("type", "cabin").strip() == "cabin"
    )

    body = f"""<main class="wrap">
  <div class="crumbs"><a href="/">Home</a> › <a href="/#guides">Guides</a> › Cabin Air Filter Replacement</div>

  <div class="disclosure">
    <strong>Transparency Notice:</strong> As an Amazon Associate I earn from qualifying purchases. We independently research OEM specifications and maintenance guides; affiliate links support this site at zero extra cost to you.
  </div>

  <h1>{escape_html(title)}</h1>
  <p class="meta">By {escape_html(ctx['author_name'])} · Updated: {escape_html(ctx['last_updated'])} · Automotive Maintenance Fundamentals</p>

  <section class="verdict">
    <p><strong>30-Second Summary:</strong> Most automakers recommend replacing your cabin air filter every <strong>12,000 to 15,000 miles</strong> or once per year. Weak AC vent airflow, persistent musty odors at startup, or slow windshield defogging are clear signs the filter is overdue.</p>
    <a class="btn" href="#vehicles">Find Your Vehicle's Exact Filter →</a>
  </section>

  <h2>1. The 7 Signs Your Cabin Air Filter Needs Replacing</h2>
  <ol class="steps">
    <li><strong>Reduced or Weak Vent Airflow:</strong> Even at maximum fan speed, air barely moves because pleats are packed with dust, pollen, and leaves.</li>
    <li><strong>Musty, Sour, or Stale Smell:</strong> Moisture trapped in organic debris inside the pleats breeds odor-causing bacteria and mildew.</li>
    <li><strong>Slow Windshield Defogging:</strong> Restricted cabin airflow reduces HVAC dehumidification, leaving glass foggy in rain or cold weather.</li>
    <li><strong>Louder or Whistling Blower Motor:</strong> The fan motor strains against high static restriction, creating an unusual hum or whistle.</li>
    <li><strong>Rapid Dust Buildup on the Dashboard:</strong> A torn or saturated media frame allows fine road dust and soot to bypass into the cabin.</li>
    <li><strong>Seasonal Allergy Flare-Ups Inside the Car:</strong> Unfiltered pollen and exhaust particulates trigger irritation shortly after the fan starts.</li>
    <li><strong>Visible Dark Contamination on Inspection:</strong> Pulling the tray out reveals blackened pleats, insects, pine needles, or debris.</li>
  </ol>

  <h2>2. What Happens If You Neglect It?</h2>
  <ul>
    <li><strong>Premature Blower Motor Strain:</strong> Forcing the HVAC blower to pull air through a clogged filter increases motor heat and wear.</li>
    <li><strong>Evaporator Core Contamination:</strong> Fine dirt bypassing a damaged filter can settle on damp AC evaporator fins and cause persistent odors.</li>
    <li><strong>Reduced Cabin Air Quality:</strong> Higher concentration of road dust and exhaust particulates inside an enclosed cabin.</li>
  </ul>

  <h2>3. DIY vs. Dealership / Repair Shop Comparison</h2>
  <div class="table-scroll">
    <table>
      <thead>
        <tr>
          <th>Factor</th>
          <th>DIY (At Home)</th>
          <th>Dealership / Quick-Lube Shop</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Typical Cost</strong></td>
          <td>Filter cost only (varies by vehicle)</td>
          <td>Part markup + shop labor fee</td>
        </tr>
        <tr>
          <td><strong>Time Required</strong></td>
          <td>5 – 10 minutes</td>
          <td>Service bay wait time</td>
        </tr>
        <tr>
          <td><strong>Tools Required</strong></td>
          <td>None on most vehicles (check vehicle guide)</td>
          <td>Standard shop tools</td>
        </tr>
      </tbody>
    </table>
  </div>

  <h2>4. Standard Particulate vs. Activated Carbon Filters</h2>
  <p>Standard particulate filters trap dust, dirt, and pollen. <strong>Activated carbon filters</strong> add a charcoal layer designed to adsorb exhaust fumes, ozone, and organic odors—ideal for heavy urban commuting and highway traffic.</p>
  <a class="btn" href="{escape_html(carbon_pick_url)}" rel="sponsored nofollow noopener" target="_blank">Check Activated Carbon Filters on Amazon →</a>

  <h2 id="vehicles">5. Select Your Vehicle to Find the Exact Filter</h2>
  <div class="related-grid">
    {vehicle_links_html}
  </div>

  <h2>6. Frequently Asked Questions</h2>
  {"".join(f'<details><summary>{escape_html(f["q"])}</summary><p>{escape_html(f["a"])}</p></details>' for f in faq_items)}
</main>"""

    return render_page_shell(
        title=title,
        meta_desc=meta_desc,
        canonical_url=canonical,
        css_href=ctx["css_href"],
        header_html=ctx["header_html"],
        footer_html=ctx["footer_html"],
        body_html=body,
        json_ld_blocks=[
            build_breadcrumb_ld(ctx["domain"], [("Home", "/"), ("Guides", "/#guides"), ("Cabin Air Filter Replacement", "/how-to-tell-when-to-replace-cabin-air-filter/")]),
            build_faq_ld(faq_items),
        ],
    )


def render_comparison_page(ctx: dict[str, Any], make_amazon_url: Any) -> str:
    title = "Fram vs. Bosch vs. Mann Cabin Air Filter: Which Brand Is Worth It?"
    meta_desc = (
        "Objective comparison of Fram Fresh Breeze, Bosch HEPA, and Mann FreciousPlus cabin air filters "
        "based on published filtration media specs, odor control technology, and vehicle coverage."
    )
    canonical = f"{ctx['domain']}/fram-vs-bosch-vs-mann-cabin-air-filter/"

    fram_url = make_amazon_url("B001CEG90Y")
    bosch_url = make_amazon_url("B008TZEVTY")
    mann_url = make_amazon_url("B000CBOUL0")

    body = f"""<main class="wrap">
  <div class="crumbs"><a href="/">Home</a> › <a href="/#guides">Comparisons</a> › Fram vs. Bosch vs. Mann</div>

  <div class="disclosure">
    <strong>Transparency Notice:</strong> As an Amazon Associate I earn from qualifying purchases. This comparison is based on published manufacturer specifications, filter media construction, and vehicle application coverage.
  </div>

  <h1>{escape_html(title)}</h1>
  <p class="meta">By {escape_html(ctx['author_name'])} · Updated: {escape_html(ctx['last_updated'])} · Brand &amp; Media Specification Comparison</p>

  <section class="verdict">
    <p><strong>Verdict at a Glance:</strong></p>
    <ul>
      <li><strong>Fram (Fresh Breeze):</strong> Practical value option widely stocked for US and Asian vehicles, combining particulate media with Arm &amp; Hammer baking soda and carbon.</li>
      <li><strong>Bosch (HEPA Series):</strong> Built for drivers prioritizing ultra-fine particulate and allergen capture using meltblown HEPA filtration layers.</li>
      <li><strong>Mann-Filter (FreciousPlus):</strong> Strong OE-tier choice—especially for European makes (VW, Audi, BMW, Mercedes)—featuring multi-layer biofunctional media.</li>
    </ul>
    <div class="btn-row" style="margin-top:14px;">
      <a class="btn" href="{escape_html(fram_url)}" rel="sponsored nofollow noopener" target="_blank">Check Fram Price on Amazon</a>
      <a class="btn" href="{escape_html(bosch_url)}" rel="sponsored nofollow noopener" target="_blank">Check Bosch Price on Amazon</a>
      <a class="btn alt" href="{escape_html(mann_url)}" rel="sponsored nofollow noopener" target="_blank">Check Mann Price on Amazon</a>
    </div>
  </section>

  <h2>1. Side-by-Side Specification Matrix</h2>
  <div class="table-scroll">
    <table>
      <thead>
        <tr>
          <th>Attribute</th>
          <th>FRAM Fresh Breeze</th>
          <th>BOSCH HEPA</th>
          <th>MANN FreciousPlus</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Positioning</strong></td>
          <td>Everyday value / odor control</td>
          <td>High-efficiency particulate &amp; allergen</td>
          <td>OE-grade multi-layer protection</td>
        </tr>
        <tr>
          <td><strong>Filtration Media</strong></td>
          <td>Non-woven fiber + baking soda + carbon</td>
          <td>Meltblown HEPA electrostatic media</td>
          <td>3-layer biofunctional polyphenol + carbon</td>
        </tr>
        <tr>
          <td><strong>Primary Strength</strong></td>
          <td>Broad North American &amp; Asian coverage</td>
          <td>Fine dust, pollen, and wildfire smoke</td>
          <td>European OE fitment &amp; allergen defense</td>
        </tr>
        <tr>
          <td><strong>Pricing Tier</strong></td>
          <td>Budget-friendly</td>
          <td>Mid-range</td>
          <td>Mid-to-Premium</td>
        </tr>
      </tbody>
    </table>
  </div>

  <div class="note-box">
    <strong>Evaluation Scope:</strong> We do not publish fabricated lab airflow numbers or unverified bench scores. Ratings above reflect manufacturer-published filter media specifications, construction type, and catalog coverage. Always verify exact part fitment via Amazon's <em>Automotive Parts Fit Finder</em>.
  </div>

  <h2>2. Brand Breakdown</h2>

  <article class="pick-card">
    <span class="badge gold">Everyday Value</span>
    <h3>1. FRAM Fresh Breeze</h3>
    <p>Fram Fresh Breeze filters integrate Arm &amp; Hammer baking soda with activated carbon to help reduce common cabin odors while maintaining broad availability across popular domestic and Asian sedans, SUVs, and trucks.</p>
    <div class="pros-cons">
      <div class="pros"><b>Strengths</b>Widely available; baking soda + carbon odor layer; accessible pricing tier</div>
      <div class="cons"><b>Trade-offs</b>Not rated as true HEPA for ultra-fine sub-micron smoke</div>
    </div>
    <a class="btn" href="{escape_html(fram_url)}" rel="sponsored nofollow noopener" target="_blank">Check Current Price on Amazon →</a>
  </article>

  <article class="pick-card">
    <span class="badge">Allergen &amp; Smoke Focus</span>
    <h3>2. BOSCH HEPA Cabin Air Filters</h3>
    <p>Bosch HEPA filters focus on maximum mechanical and electrostatic capture of fine particulates, making them a strong match for regions with heavy seasonal pollen, smog, or wildfire smoke.</p>
    <div class="pros-cons">
      <div class="pros"><b>Strengths</b>HEPA-grade fine particle capture; rigid structural media</div>
      <div class="cons"><b>Trade-offs</b>Denser media may slightly reduce peak airflow on older blowers; higher cost</div>
    </div>
    <a class="btn" href="{escape_html(bosch_url)}" rel="sponsored nofollow noopener" target="_blank">Check Current Price on Amazon →</a>
  </article>

  <article class="pick-card">
    <span class="badge">European OE Standard</span>
    <h3>3. MANN-FILTER FreciousPlus</h3>
    <p>Mann-Filter is a major original-equipment (OE) supplier to European automakers. Their FreciousPlus line uses a polyphenol-coated biofunctional layer alongside activated carbon for odor and allergen protection.</p>
    <div class="pros-cons">
      <div class="pros"><b>Strengths</b>OE-level dimensional precision; 3-layer allergen &amp; gas filtration</div>
      <div class="cons"><b>Trade-offs</b>Narrower selection for older domestic models; premium pricing</div>
    </div>
    <a class="btn alt" href="{escape_html(mann_url)}" rel="sponsored nofollow noopener" target="_blank">Check Current Price on Amazon →</a>
  </article>

  <h2>Related Vehicle Guides</h2>
  <div class="related-grid">
    <a href="/honda-cr-v-cabin-air-filter/">Honda CR-V Cabin Air Filter Guide →</a>
    <a href="/toyota-camry-cabin-air-filter/">Toyota Camry Cabin Air Filter Guide →</a>
    <a href="/how-to-tell-when-to-replace-cabin-air-filter/">7 Signs Your Cabin Filter Needs Replacing →</a>
  </div>
</main>"""

    return render_page_shell(
        title=title,
        meta_desc=meta_desc,
        canonical_url=canonical,
        css_href=ctx["css_href"],
        header_html=ctx["header_html"],
        footer_html=ctx["footer_html"],
        body_html=body,
        json_ld_blocks=[
            build_breadcrumb_ld(ctx["domain"], [("Home", "/"), ("Comparisons", "/#guides"), ("Fram vs. Bosch vs. Mann", "/fram-vs-bosch-vs-mann-cabin-air-filter/")]),
        ],
    )


def render_disclosure_page(ctx: dict[str, Any]) -> str:
    title = f"Affiliate Disclosure & Editorial Policy - {ctx['site_name']}"
    canonical = f"{ctx['domain']}/disclosure/"
    body = f"""<main class="wrap">
  <div class="crumbs"><a href="/">Home</a> › Disclosure</div>
  <h1>Affiliate Disclosure &amp; Editorial Policy</h1>
  <p class="meta">Last Updated: {escape_html(ctx['last_updated'])}</p>

  <section class="verdict">
    <p><strong>Amazon Associates Program Disclosure:</strong> {escape_html(ctx['site_name'])} is a participant in the Amazon Services LLC Associates Program, an affiliate advertising program designed to provide a means for sites to earn advertising fees by advertising and linking to Amazon.com.</p>
  </section>

  <h2>How We Research &amp; Recommend Parts</h2>
  <p>We are an independent automotive maintenance and fitment reference site—not an official automaker or filter manufacturer store. Our aim is to check every vehicle guide against factory OEM part numbers, Amazon's Automotive Parts Fit Finder and published manufacturer catalogs.</p>
  <p>Prices and availability on Amazon change frequently. We never hardcode fixed prices; product links take you directly to live Amazon listings where you can verify current pricing and exact trim fitment.</p>

  <h2>Corrections &amp; Fitment Updates</h2>
  <p>If you notice an OEM part number update or trim discrepancy, please contact us via our <a href="/contact-us/">Contact page</a> so we can review and update the guide.</p>
</main>"""

    return render_page_shell(
        title=title,
        meta_desc="Amazon Associates affiliate disclosure and independent editorial fitment policy.",
        canonical_url=canonical,
        css_href=ctx["css_href"],
        header_html=ctx["header_html"],
        footer_html=ctx["footer_html"],
        body_html=body,
        json_ld_blocks=[build_breadcrumb_ld(ctx["domain"], [("Home", "/"), ("Disclosure", "/disclosure/")])],
    )


def render_about_page(ctx: dict[str, Any]) -> str:
    title = f"About {ctx['site_name']} - Independent Filter Fitment & DIY Guides"
    meta_desc = (
        f"Learn how {ctx['site_name']} researches OEM part numbers, compares aftermarket filter brands, "
        "and helps car owners replace cabin and engine air filters at home."
    )
    canonical = f"{ctx['domain']}/about-us/"
    body = f"""<main class="wrap">
  <div class="crumbs"><a href="/">Home</a> › About Us</div>

  <section class="about-hero">
    <h1>Independent Fitment Guides Without Dealership Guesswork.</h1>
    <p class="subtitle" style="font-size:18px; color:var(--text-secondary); line-height:1.6;">
      {escape_html(ctx['site_name'])} is an independent automotive maintenance resource dedicated to helping drivers find the right cabin and engine air filters, verify OEM part numbers, and complete simple 5–10 minute DIY replacements at home.
    </p>
  </section>

  <div class="about-features-grid">
    <div class="about-feature-item">
      <div class="icon">🔍</div>
      <h4>Check Before You Buy</h4>
      <p>Match the OEM number to your VIN and use Amazon's Fit Finder.</p>
    </div>
    <div class="about-feature-item">
      <div class="icon">⚖️</div>
      <h4>Brand-Neutral Comparisons</h4>
      <p>We compare OEM, activated carbon, HEPA, and reusable filters side by side across EPAuto, Bosch, Fram, Motorcraft, and ECOGARD.</p>
    </div>
    <div class="about-feature-item">
      <div class="icon">📋</div>
      <h4>Honest Maintenance Advice</h4>
      <p>No exaggerated MPG claims—just practical guidance on when a filter actually needs changing and how to install it cleanly.</p>
    </div>
    <div class="about-feature-item">
      <div class="icon">🛠️</div>
      <h4>Model-Specific Steps</h4>
      <p>Trim-level details such as glovebox dampener clips, tray arrow orientation, and fastener sizes are documented per vehicle.</p>
    </div>
  </div>

  <article style="background:var(--surface); border:1px solid var(--card-border); border-radius:16px; padding:32px; margin-bottom:32px;">
    <h2>Our Editorial Methodology</h2>
    <p style="color:var(--text-secondary); line-height:1.7;">
      Ordering the wrong air filter wastes time and triggers unnecessary returns. Instead of relying on generic one-size-fits-all instructions, we organize every vehicle guide around three checks: factory OEM part number, housing access location, and engine/trim exceptions.
    </p>
    <p style="color:var(--text-secondary); line-height:1.7;">
      When we recommend replacement options, we highlight who each filter type suits best—from budget-friendly activated carbon options for daily commuters to HEPA media for allergy or wildfire-smoke regions.
    </p>
  </article>

  <div style="text-align:center; margin-bottom:40px;">
    <a href="/#vehicles" class="btn">Browse Vehicle Directory</a>
    <a href="/contact-us/" class="btn alt" style="margin-left:12px;">Report a Fitment Update</a>
  </div>
</main>"""

    return render_page_shell(
        title=title,
        meta_desc=meta_desc,
        canonical_url=canonical,
        css_href=ctx["css_href"],
        header_html=ctx["header_html"],
        footer_html=ctx["footer_html"],
        body_html=body,
        json_ld_blocks=[build_breadcrumb_ld(ctx["domain"], [("Home", "/"), ("About Us", "/about-us/")])],
    )


def render_contact_page(ctx: dict[str, Any]) -> str:
    title = f"Contact {ctx['site_name']} - Fitment Corrections & Editorial Inquiries"
    meta_desc = f"Contact the {ctx['site_name']} editorial team to report OEM part number updates, trim fitment corrections, or site feedback."
    canonical = f"{ctx['domain']}/contact-us/"
    contact_email = ctx["contact_email"]

    # Without a form backend, show the email address only (no fake "sent" message).
    endpoint = os.environ.get("FORMSPREE_ENDPOINT", "").strip()
    form_html = ""
    if endpoint:
        form_html = f"""    <div class="contact-form-box">
      <h3>Submit a Fitment Correction</h3>
      <p style="color:var(--text-secondary); margin-bottom:20px; font-size:14px;">Include your vehicle year, make, model, and engine trim for faster verification:</p>

      <form action="{escape_html(endpoint)}" method="POST">
        <div class="form-group">
          <label for="c_name">Your Name *</label>
          <input type="text" id="c_name" name="name" class="form-control" placeholder="Alex Rivera" required>
        </div>
        <div class="form-group">
          <label for="c_email">Email Address *</label>
          <input type="email" id="c_email" name="email" class="form-control" placeholder="alex@example.com" required>
        </div>
        <div class="form-group">
          <label for="c_vehicle">Vehicle Year, Make &amp; Model</label>
          <input type="text" id="c_vehicle" name="vehicle" class="form-control" placeholder="e.g. 2020 Honda CR-V 1.5L Turbo">
        </div>
        <div class="form-group">
          <label for="c_subject">Topic *</label>
          <select id="c_subject" name="topic" class="form-control" required>
            <option value="">Select topic...</option>
            <option value="fitment">OEM Part Number / Fitment Update</option>
            <option value="install">Installation Step Clarification</option>
            <option value="link">Broken Link / Page Issue</option>
            <option value="other">General Feedback</option>
          </select>
        </div>
        <div class="form-group">
          <label for="c_msg">Details *</label>
          <textarea id="c_msg" name="message" class="form-control" placeholder="Share the trim or part number detail..." required></textarea>
        </div>
        <button type="submit" class="btn" style="width:100%; text-align:center;">Send Message</button>
      </form>
    </div>
"""

    body = f"""<main class="wrap">
  <div class="crumbs"><a href="/">Home</a> › Contact Us</div>

  <section style="margin:20px 0 10px;">
    <h1>Contact Our Editorial Team</h1>
    <p class="subtitle" style="font-size:17px; color:var(--text-secondary);">
      Spotted an OEM part number update, a trim-specific housing difference, or a broken link? Send us a note so we can verify and update the guide.
    </p>
  </section>

  <div class="contact-container">
    <div class="contact-card-info">
      <h3>Editorial &amp; Fitment Desk</h3>
      <p style="color:var(--text-secondary); margin-bottom:24px; font-size:14px;">For fitment corrections, content feedback, or partnership inquiries:</p>

      <div class="contact-item">
        <div class="contact-item-icon">✉️</div>
        <div class="contact-item-text">
          <h4>Email</h4>
          <p><a href="mailto:{escape_html(contact_email)}" style="color:var(--primary); font-weight:700;">{escape_html(contact_email)}</a></p>
        </div>
      </div>

      <div class="contact-item">
        <div class="contact-item-icon">🔎</div>
        <div class="contact-item-text">
          <h4>Order &amp; Return Support</h4>
          <p style="font-size:14px; color:var(--text-secondary);">Purchases are fulfilled directly by Amazon or the respective brand seller. For order tracking or returns, please use your Amazon Orders page.</p>
        </div>
      </div>
    </div>

{form_html}  </div>
</main>"""

    return render_page_shell(
        title=title,
        meta_desc=meta_desc,
        canonical_url=canonical,
        css_href=ctx["css_href"],
        header_html=ctx["header_html"],
        footer_html=ctx["footer_html"],
        body_html=body,
        json_ld_blocks=[build_breadcrumb_ld(ctx["domain"], [("Home", "/"), ("Contact Us", "/contact-us/")])],
    )


def render_reviews_page(ctx: dict[str, Any]) -> str:
    title = f"Filter Buying Criteria & Evaluation Guide - {ctx['site_name']}"
    meta_desc = (
        "Understand how to evaluate aftermarket cabin and engine air filters: gasket seal quality, "
        "activated carbon vs. HEPA media, airflow direction markings, and OEM fitment checks."
    )
    canonical = f"{ctx['domain']}/reviews/"

    body = f"""<main class="wrap">
  <div class="crumbs"><a href="/">Home</a> › Buying Criteria</div>

  <div class="disclosure">
    <strong>Transparency Notice:</strong> As an Amazon Associate I earn from qualifying purchases. We evaluate filter options using published OEM dimensions, media specifications, and fitment rules rather than fabricated rating numbers.
  </div>

  <section style="margin:20px 0 10px;">
    <h1>How to Evaluate Replacement Air Filters</h1>
    <p class="subtitle" style="font-size:17px; color:var(--text-secondary);">
      Before ordering any aftermarket cabin or engine air filter on Amazon, check these four practical criteria to avoid air bypass, whistling blowers, and fitment returns.
    </p>
  </section>

  <div class="reviews-grid">
    <div class="review-card">
      <div>
        <div class="review-product-tag">Criterion 1 · Dimensional Fit &amp; Seal</div>
        <h3>Perimeter Gasket Integrity</h3>
        <p class="review-body">
          For engine air filters, a flexible polyurethane or molded rubber perimeter seal prevents unfiltered dust from bypassing the pleats into the intake tract and MAF sensor. For cabin filters, check whether the factory housing requires rigid plastic side rails or a foam edge seal.
        </p>
      </div>
    </div>

    <div class="review-card">
      <div>
        <div class="review-product-tag">Criterion 2 · Filtration Media</div>
        <h3>Paper vs. Carbon vs. HEPA</h3>
        <p class="review-body">
          Basic white particulate media handles road dust and pollen. Activated carbon layers add odor and exhaust gas adsorption for city traffic. True HEPA media targets ultra-fine particulates, though its denser weave can slightly reduce peak blower airflow on older HVAC systems.
        </p>
      </div>
    </div>

    <div class="review-card">
      <div>
        <div class="review-product-tag">Criterion 3 · Airflow Markings</div>
        <h3>Tray Arrow vs. Filter Arrow</h3>
        <p class="review-body">
          A common DIY mistake on Toyota and Lexus vehicles: the factory plastic tray often has an arrow labeled <strong>UP</strong> (tray orientation), while aftermarket filters print an <strong>AIR FLOW</strong> arrow pointing <strong>DOWN</strong> toward the blower motor. Always follow airflow direction, not tray wording alone.
        </p>
      </div>
    </div>

    <div class="review-card">
      <div>
        <div class="review-product-tag">Criterion 4 · Trim Exceptions</div>
        <h3>Verify Engine &amp; Build Region</h3>
        <p class="review-body">
          Hybrid, turbocharged, and V6 trims frequently use a different engine air box than the base 4-cylinder model of the same year. Always confirm your exact engine displacement in the Amazon Automotive Parts Fit Finder before checkout.
        </p>
      </div>
    </div>
  </div>

  <div style="text-align:center; margin:32px 0;">
    <a href="/#vehicles" class="btn">Browse Vehicle Fitment Guides →</a>
    <a href="/fram-vs-bosch-vs-mann-cabin-air-filter/" class="btn alt" style="margin-left:12px;">Compare Filter Brands</a>
  </div>
</main>"""

    return render_page_shell(
        title=title,
        meta_desc=meta_desc,
        canonical_url=canonical,
        css_href=ctx["css_href"],
        header_html=ctx["header_html"],
        footer_html=ctx["footer_html"],
        body_html=body,
        json_ld_blocks=[build_breadcrumb_ld(ctx["domain"], [("Home", "/"), ("Buying Criteria", "/reviews/")])],
    )


def render_faq_page(ctx: dict[str, Any]) -> str:
    title = f"Frequently Asked Questions - {ctx['site_name']}"
    meta_desc = (
        "Answers to common questions about cabin and engine air filter replacement intervals, "
        "airflow arrow orientation, OEM warranty rules, and verifying vehicle fitment."
    )
    canonical = f"{ctx['domain']}/faq/"

    faq_items = [
        {
            "q": "How often should I replace my cabin air filter?",
            "a": "Most vehicle manufacturers recommend replacing your cabin air filter every 12,000 to 15,000 miles or once a year. If you commute on dusty gravel roads, in heavy city traffic, or in wildfire-smoke regions, inspect it every 6 to 9 months.",
        },
        {
            "q": "Which way should the airflow arrow point on a cabin air filter?",
            "a": "The printed AIR FLOW arrow indicates the direction air moves through the HVAC box—typically downward toward the blower motor in most Toyota, Honda, Ford, and Nissan models. Do not confuse a Toyota tray's UP insertion arrow with filter airflow direction.",
        },
        {
            "q": "How do aftermarket filters compare to OEM dealership parts?",
            "a": "Reputable aftermarket filters are manufactured to match OEM housing dimensions so they drop in without rattling. Many also offer activated carbon or HEPA media options that basic factory paper filters omit.",
        },
        {
            "q": "How can I guarantee a filter fits my exact year, make, and trim?",
            "a": "Match the listed factory OEM part number against your owner's manual or existing filter, and confirm your exact year, model, and engine trim inside Amazon's Confirmed Fit / Automotive Parts Fit Finder tool before purchasing.",
        },
        {
            "q": "Do I need specialized tools to replace cabin or engine filters?",
            "a": "Most modern sedans and crossovers require zero tools—just unclipping a glovebox dampener or snapping open engine air box clips. However, certain trucks and SUVs (such as the 2015–2020 Ford F-150) require a small nut driver (7mm) or Phillips screwdriver.",
        },
        {
            "q": "Will using an aftermarket air filter void my new car warranty?",
            "a": "No. Under the federal Magnuson-Moss Warranty Act in the United States, dealerships and automakers cannot void your factory warranty solely because you used aftermarket maintenance parts that meet OEM specifications.",
        },
    ]

    details_html = "\n\n    ".join(
        f"""<details{" open" if idx < 2 else ""} style="background:var(--surface); border:1px solid var(--card-border); border-radius:12px; padding:18px 22px; margin-bottom:16px;">
      <summary style="font-weight:700; font-size:17px; cursor:pointer;">{escape_html(item['q'])}</summary>
      <div style="margin-top:12px; color:var(--text-secondary); line-height:1.7;">{escape_html(item['a'])}</div>
    </details>"""
        for idx, item in enumerate(faq_items)
    )

    body = f"""<main class="wrap">
  <div class="crumbs"><a href="/">Home</a> › Frequently Asked Questions</div>

  <section style="margin:20px 0 10px;">
    <h1>Frequently Asked Questions</h1>
    <p class="subtitle" style="font-size:17px; color:var(--text-secondary);">
      Everything you need to know about verifying fitment, checking airflow orientation, and replacing cabin and engine air filters at home.
    </p>
  </section>

  <section style="margin:30px 0 40px;">
    {details_html}
  </section>

  <div style="background:var(--surface); border:1px solid var(--card-border); border-radius:16px; padding:28px; text-align:center; margin-bottom:40px;">
    <h3>Still Need Help Verifying a Part Number?</h3>
    <p style="color:var(--text-secondary); max-width:560px; margin:8px auto 20px;">Send us your vehicle year, make, model, and engine trim and our editorial desk will double-check the OEM reference.</p>
    <a href="/contact-us/" class="btn">Report / Ask About Fitment</a>
    <a href="/about-us/" class="btn alt" style="margin-left:12px;">Our Methodology</a>
  </div>
</main>"""

    return render_page_shell(
        title=title,
        meta_desc=meta_desc,
        canonical_url=canonical,
        css_href=ctx["css_href"],
        header_html=ctx["header_html"],
        footer_html=ctx["footer_html"],
        body_html=body,
        json_ld_blocks=[
            build_breadcrumb_ld(ctx["domain"], [("Home", "/"), ("FAQ", "/faq/")]),
            build_faq_ld(faq_items),
        ],
    )
