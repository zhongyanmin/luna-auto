#!/usr/bin/env python3
"""Amazon Product Advertising API (PA-API 5.0) client using Python standard library only.

Features:
  - AWS Signature Version 4 (SigV4) signing without external dependencies.
  - Batch GetItems lookup (up to 10 ASINs per request) respecting 1 TPS rate limit.
  - File-based caching in `site-generator/data/amazon_cache.json` with configurable TTL.
  - Graceful fallback when API credentials are not set or a request fails.

Environment Variables:
  AMAZON_ACCESS_KEY        PA-API 5.0 Access Key
  AMAZON_SECRET_KEY        PA-API 5.0 Secret Key
  AMAZON_PARTNER_TAG       Amazon Associates Partner Tag (fallback: NEXT_PUBLIC_AMAZON_TAG)
  AMAZON_HOST              PA-API Host (default: webservices.amazon.com)
  AMAZON_REGION            AWS Region (default: us-east-1)
  AMAZON_CACHE_TTL         Cache TTL in seconds (default: 86400)
  AMAZON_REFRESH_CACHE     Set to "1" or "true" to bypass cache and re-fetch
"""

import hashlib
import hmac
import html
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

PAAPI_ENDPOINT_PATH = "/paapi5/getitems"
PAAPI_TARGET = "com.amazon.paapi5.v1.ProductAdvertisingAPIv1.GetItems"
PAAPI_SERVICE = "ProductAdvertisingAPI"
DEFAULT_HOST = "webservices.amazon.com"
DEFAULT_REGION = "us-east-1"
DEFAULT_TTL_SECONDS = 86400
MAX_BATCH_SIZE = 10

PAAPI_RESOURCES = [
    "Images.Primary.Large",
    "Images.Primary.Medium",
    "ItemInfo.Title",
    "ItemInfo.ByLineInfo",
    "ItemInfo.Features",
]


def _sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def _get_signature_key(secret_key: str, date_stamp: str, region: str, service: str) -> bytes:
    k_date = _sign(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _sign(k_date, region)
    k_service = _sign(k_region, service)
    return _sign(k_service, "aws4_request")


def _build_sigv4_headers(
    payload_bytes: bytes,
    access_key: str,
    secret_key: str,
    host: str,
    region: str,
) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")

    content_type = "application/json; charset=utf-8"
    canonical_headers = (
        f"content-encoding:amz-1.0\n"
        f"content-type:{content_type}\n"
        f"host:{host}\n"
        f"x-amz-date:{amz_date}\n"
        f"x-amz-target:{PAAPI_TARGET}\n"
    )
    signed_headers = "content-encoding;content-type;host;x-amz-date;x-amz-target"
    payload_hash = hashlib.sha256(payload_bytes).hexdigest()

    canonical_request = "\n".join([
        "POST",
        PAAPI_ENDPOINT_PATH,
        "",
        canonical_headers,
        signed_headers,
        payload_hash,
    ])

    credential_scope = f"{date_stamp}/{region}/{PAAPI_SERVICE}/aws4_request"
    string_to_sign = "\n".join([
        "AWS4-HMAC-SHA256",
        amz_date,
        credential_scope,
        hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
    ])

    signing_key = _get_signature_key(secret_key, date_stamp, region, PAAPI_SERVICE)
    signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    authorization = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )

    return {
        "content-encoding": "amz-1.0",
        "content-type": content_type,
        "host": host,
        "x-amz-date": amz_date,
        "x-amz-target": PAAPI_TARGET,
        "Authorization": authorization,
    }


def _parse_paapi_item(item: dict[str, Any], partner_tag: str) -> dict[str, Any]:
    asin = str(item.get("ASIN") or "").strip().upper()
    item_info = item.get("ItemInfo") or {}
    title = str((item_info.get("Title") or {}).get("DisplayValue") or "").strip()

    by_line = item_info.get("ByLineInfo") or {}
    brand = str((by_line.get("Brand") or {}).get("DisplayValue") or "").strip()

    features_raw = (item_info.get("Features") or {}).get("DisplayValues") or []
    features = [str(f).strip() for f in features_raw if str(f).strip()]

    images = (item.get("Images") or {}).get("Primary") or {}
    image_url = str(
        (images.get("Large") or {}).get("URL")
        or (images.get("Medium") or {}).get("URL")
        or ""
    ).strip()

    detail_url = str(item.get("DetailPageURL") or "").strip()
    if not detail_url and asin:
        detail_url = f"https://www.amazon.com/dp/{asin}?tag={partner_tag}&linkCode=ll1"

    return {
        "asin": asin,
        "title": title,
        "brand": brand,
        "image_url": image_url,
        "features": features,
        "detail_page_url": detail_url,
        "fetched_at": int(time.time()),
    }


def _call_get_items(
    asins: list[str],
    access_key: str,
    secret_key: str,
    partner_tag: str,
    host: str,
    region: str,
    timeout: int = 15,
) -> dict[str, dict[str, Any]]:
    body = {
        "ItemIds": asins,
        "Resources": PAAPI_RESOURCES,
        "PartnerTag": partner_tag,
        "PartnerType": "Associates",
        "Marketplace": "www.amazon.com",
    }
    payload_bytes = json.dumps(body).encode("utf-8")
    headers = _build_sigv4_headers(payload_bytes, access_key, secret_key, host, region)
    url = f"https://{host}{PAAPI_ENDPOINT_PATH}"

    req = urllib.request.Request(url, data=payload_bytes, headers=headers, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8")

    data = json.loads(raw)
    if data.get("Errors"):
        for err in data["Errors"]:
            print(f"   [Amazon API Warning] {err.get('Code')}: {err.get('Message')}")

    results: dict[str, dict[str, Any]] = {}
    items = (data.get("ItemsResult") or {}).get("Items") or []
    for item in items:
        parsed = _parse_paapi_item(item, partner_tag)
        if parsed["asin"]:
            results[parsed["asin"]] = parsed
    return results


def _load_cache(cache_path: Path) -> dict[str, dict[str, Any]]:
    if not cache_path.is_file():
        return {}
    try:
        data = json.loads(cache_path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_cache(cache_path: Path, cache: dict[str, dict[str, Any]]) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(json.dumps(cache, ensure_ascii=False, indent=2), encoding="utf-8")


def fetch_products_by_asins(
    asins: list[str],
    cache_path: Path,
    partner_tag: str,
    force_refresh: bool = False,
) -> dict[str, dict[str, Any]]:
    """Fetch product metadata for `asins` using cache + Amazon PA-API 5.0.

    Returns a dict mapping uppercase ASIN -> product metadata dict.
    Falls back to cached entries (or empty) if credentials are missing or API fails.
    """
    unique_asins = sorted({a.strip().upper() for a in asins if a and a.strip()})
    if not unique_asins:
        return {}

    cache = _load_cache(cache_path)
    ttl = int(os.environ.get("AMAZON_CACHE_TTL", str(DEFAULT_TTL_SECONDS)))
    refresh_env = os.environ.get("AMAZON_REFRESH_CACHE", "").strip().lower() in ("1", "true", "yes")
    force = force_refresh or refresh_env
    now = int(time.time())

    need_fetch: list[str] = []
    for asin in unique_asins:
        entry = cache.get(asin)
        if force or not entry or (now - int(entry.get("fetched_at", 0))) > ttl:
            need_fetch.append(asin)

    access_key = os.environ.get("AMAZON_ACCESS_KEY", "").strip()
    secret_key = os.environ.get("AMAZON_SECRET_KEY", "").strip()
    api_tag = os.environ.get("AMAZON_PARTNER_TAG", "").strip() or partner_tag
    host = os.environ.get("AMAZON_HOST", DEFAULT_HOST).strip()
    region = os.environ.get("AMAZON_REGION", DEFAULT_REGION).strip()

    if not need_fetch:
        print(f"   ✓ Amazon API cache hit for all {len(unique_asins)} ASIN(s).")
        return {a: cache[a] for a in unique_asins if a in cache}

    if not access_key or not secret_key:
        print(
            "   [INFO] AMAZON_ACCESS_KEY / AMAZON_SECRET_KEY not set; "
            f"using cache/CSV fallback ({len(cache)} cached ASINs)."
        )
        return {a: cache[a] for a in unique_asins if a in cache}

    print(f"   Fetching {len(need_fetch)} ASIN(s) from Amazon PA-API 5.0...")
    fetched_count = 0
    for i in range(0, len(need_fetch), MAX_BATCH_SIZE):
        batch = need_fetch[i : i + MAX_BATCH_SIZE]
        try:
            batch_res = _call_get_items(batch, access_key, secret_key, api_tag, host, region)
            cache.update(batch_res)
            fetched_count += len(batch_res)
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")
            print(f"   [WARN] Amazon PA-API HTTP {exc.code} for batch {batch}: {err_body[:300]}")
        except Exception as exc:
            print(f"   [WARN] Amazon PA-API request failed for batch {batch}: {exc}")

        if i + MAX_BATCH_SIZE < len(need_fetch):
            time.sleep(1.1)

    if fetched_count > 0:
        _save_cache(cache_path, cache)
        print(f"   ✓ Updated Amazon API cache ({fetched_count} item(s) fetched).")

    return {a: cache[a] for a in unique_asins if a in cache}


def escape_html(val: Any) -> str:
    """Safely escape text for HTML rendering."""
    return html.escape(str(val or ""), quote=True)
