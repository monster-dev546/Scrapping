from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable, Optional
from urllib.parse import urlparse

from playwright.sync_api import Page


def clean_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None
    cleaned = re.sub(r"\s+", " ", value).strip()
    return cleaned or None


NOISY_TEXT_MARKERS = (
    "add to cart",
    "free shipping",
    "how do you want your item",
    "customer ratings",
    "verified purchases",
    "showing 1-",
    "sort by",
    "report an issue with this seller",
    "pickup",
    "delivery",
    "reorder",
    "my items",
)


BLOCKED_TITLE_MARKERS = (
    "robot or human",
    "access denied",
    "just a moment",
    "verify you are human",
)


BLOCKED_BODY_MARKERS = (
    "activate and hold the button to confirm that you’re human",
    "activate and hold the button to confirm that you're human",
    "are you a human",
    "press and hold",
    "captcha",
    "access to this page has been denied",
)


def is_noisy_product_text(value: Optional[str], min_hits: int = 3) -> bool:
    cleaned = clean_text(value)
    if not cleaned:
        return False
    lowered = cleaned.lower()
    hits = sum(1 for marker in NOISY_TEXT_MARKERS if marker in lowered)
    return hits >= min_hits


def detect_blocked_page(page: Page) -> Optional[str]:
    try:
        title = clean_text(page.title()) or ""
    except Exception:
        title = ""
    title_l = title.lower()
    for marker in BLOCKED_TITLE_MARKERS:
        if marker in title_l:
            return f"title marker: {marker}"

    try:
        body_text = clean_text(page.locator("body").first.inner_text(timeout=1500)) or ""
    except Exception:
        body_text = ""
    body_l = body_text.lower()
    for marker in BLOCKED_BODY_MARKERS:
        if marker in body_l:
            return f"body marker: {marker}"
    return None


def read_urls(path: str) -> list[str]:
    urls: list[str] = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            urls.append(stripped)
    return urls


def ensure_parent_dir(path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)


def domain_from_url(url: str) -> str:
    return urlparse(url).netloc.lower().replace("www.", "")


def first_non_empty(values: Iterable[Optional[str]]) -> Optional[str]:
    for value in values:
        cleaned = clean_text(value)
        if cleaned:
            return cleaned
    return None


def first_selector_text(
    page: Page, selectors: Iterable[str], timeout_ms: int = 700
) -> Optional[str]:
    for selector in selectors:
        try:
            locator = page.locator(selector).first
            if locator.count() == 0:
                continue
            text = locator.inner_text(timeout=timeout_ms)
            cleaned = clean_text(text)
            if cleaned:
                return cleaned
        except Exception:
            continue
    return None


def first_selector_attr(
    page: Page, selector_attr_pairs: Iterable[tuple[str, str]], timeout_ms: int = 700
) -> Optional[str]:
    for selector, attr in selector_attr_pairs:
        try:
            locator = page.locator(selector).first
            if locator.count() == 0:
                continue
            value = locator.get_attribute(attr, timeout=timeout_ms)
            cleaned = clean_text(value)
            if cleaned:
                return cleaned
        except Exception:
            continue
    return None


def try_json_load(value: str) -> Optional[object]:
    try:
        return json.loads(value)
    except Exception:
        return None


def _iter_nodes(node: object) -> Iterable[dict]:
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _iter_nodes(value)
    elif isinstance(node, list):
        for item in node:
            yield from _iter_nodes(item)


def _is_product_type(value: object) -> bool:
    if isinstance(value, str):
        return value.lower() == "product"
    if isinstance(value, list):
        return any(isinstance(v, str) and v.lower() == "product" for v in value)
    return False


def _coerce_text(value: object) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, str):
        return clean_text(value)
    if isinstance(value, dict):
        return first_non_empty(
            [
                _coerce_text(value.get("name")),
                _coerce_text(value.get("value")),
                _coerce_text(value.get("@value")),
            ]
        )
    if isinstance(value, list):
        return first_non_empty(_coerce_text(item) for item in value)
    return clean_text(str(value))


def _extract_price_from_offers(offers: object) -> Optional[str]:
    if offers is None:
        return None
    if isinstance(offers, list):
        for offer in offers:
            parsed = _extract_price_from_offers(offer)
            if parsed:
                return parsed
        return None
    if isinstance(offers, dict):
        return first_non_empty(
            [
                _coerce_text(offers.get("price")),
                _coerce_text(offers.get("lowPrice")),
                _coerce_text(offers.get("highPrice")),
            ]
        )
    return _coerce_text(offers)


def extract_jsonld_product_fields(page: Page) -> dict[str, Optional[str]]:
    defaults = {
        "product_name": None,
        "brand": None,
        "size_volume": None,
        "price": None,
        "description": None,
        "ingredients": None,
        "image_url": None,
    }
    try:
        raw_blocks = page.eval_on_selector_all(
            "script[type='application/ld+json']",
            "nodes => nodes.map(n => n.textContent || '')",
        )
    except Exception:
        return defaults

    best: Optional[dict] = None
    best_score = -1

    for raw in raw_blocks:
        raw_text = clean_text(raw)
        if not raw_text:
            continue
        data = try_json_load(raw_text)
        if data is None:
            continue
        for node in _iter_nodes(data):
            if not _is_product_type(node.get("@type")):
                continue
            score = 0
            if node.get("name"):
                score += 3
            if node.get("offers"):
                score += 2
            if node.get("brand"):
                score += 1
            if node.get("description"):
                score += 1
            if score > best_score:
                best = node
                best_score = score

    if not best:
        return defaults

    size_candidate = first_non_empty(
        [
            _coerce_text(best.get("size")),
            _coerce_text(best.get("weight")),
            _coerce_text(best.get("netContent")),
        ]
    )

    return {
        "product_name": _coerce_text(best.get("name")),
        "brand": _coerce_text(best.get("brand")),
        "size_volume": size_candidate,
        "price": _extract_price_from_offers(best.get("offers")),
        "description": _coerce_text(best.get("description")),
        "ingredients": _coerce_text(best.get("ingredients")),
        "image_url": _coerce_text(best.get("image")),
    }


def extract_meta_tags(page: Page) -> dict[str, str]:
    try:
        return page.evaluate(
            """() => {
                const out = {};
                for (const meta of document.querySelectorAll("meta")) {
                    const key = (meta.getAttribute("property") || meta.getAttribute("name") || "").toLowerCase();
                    const value = (meta.getAttribute("content") || "").trim();
                    if (key && value) out[key] = value;
                }
                return out;
            }"""
        )
    except Exception:
        return {}


def normalize_price(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    cleaned = value.replace(",", "")
    match = re.search(r"(\d+(?:\.\d{1,2})?)", cleaned)
    if not match:
        return None
    return f"{float(match.group(1)):.2f}"


def infer_size_volume(*candidates: Optional[str]) -> Optional[str]:
    pattern = re.compile(
        r"\b(\d+(?:\.\d+)?)\s*(fl\s?oz|oz|ml|l|g|kg|lb|count|ct)\b",
        re.IGNORECASE,
    )
    for text in candidates:
        cleaned = clean_text(text)
        if not cleaned:
            continue
        match = pattern.search(cleaned)
        if match:
            return clean_text(match.group(0))
    return None


def normalize_size_volume(raw_value: Optional[str], *fallbacks: Optional[str]) -> Optional[str]:
    inferred = infer_size_volume(raw_value, *fallbacks)
    if inferred:
        return inferred
    cleaned = clean_text(raw_value)
    if not cleaned:
        return None
    if is_noisy_product_text(cleaned, min_hits=2):
        return None
    if len(cleaned) > 80:
        return None
    return cleaned


def extract_ingredients_from_text(*candidates: Optional[str]) -> Optional[str]:
    for text in candidates:
        cleaned = clean_text(text)
        if not cleaned:
            continue
        match = re.search(
            r"ingredients?\s*[:\-]\s*(.{5,500}?)(?:\b(?:directions?|warning|how to use|customer ratings|reviews|shipping|add to cart)\b|$)",
            cleaned,
            flags=re.I,
        )
        if match:
            candidate = clean_text(match.group(1))
            if candidate and not is_noisy_product_text(candidate, min_hits=2):
                return candidate
    return None


def sanitize_description(primary: Optional[str], fallback: Optional[str] = None) -> Optional[str]:
    candidate = clean_text(primary)
    if candidate and not is_noisy_product_text(candidate):
        return candidate
    fallback_clean = clean_text(fallback)
    if fallback_clean and not is_noisy_product_text(fallback_clean):
        return fallback_clean
    return None


def sanitize_ingredients(value: Optional[str]) -> Optional[str]:
    candidate = clean_text(value)
    if not candidate:
        return None
    if is_noisy_product_text(candidate, min_hits=2):
        return None
    if len(candidate) > 700:
        return None
    return candidate


def normalize_brand(value: Optional[str]) -> Optional[str]:
    candidate = clean_text(value)
    if not candidate:
        return None
    candidate = re.sub(r"(?i)^visit the\s+", "", candidate)
    candidate = re.sub(r"(?i)^shop all\s+", "", candidate)
    candidate = re.sub(r"(?i)\s+store$", "", candidate)
    candidate = clean_text(candidate)
    if not candidate:
        return None
    if candidate.islower():
        candidate = candidate.title()
    if len(candidate.split()) > 4:
        return None
    return candidate


def infer_brand_from_product_name(product_name: Optional[str]) -> Optional[str]:
    cleaned = clean_text(product_name)
    if not cleaned:
        return None
    tokens = cleaned.split()
    if not tokens:
        return None
    first = re.sub(r"[^A-Za-z0-9&'\\-]", "", tokens[0]).strip()
    if not first:
        return None
    if first.lower() in {
        "the",
        "new",
        "pack",
        "count",
        "item",
        "robot",
        "we",
        "this",
        "that",
    }:
        return None
    if first.isdigit():
        return None
    return first


def infer_brand_from_url(url: str) -> Optional[str]:
    parsed = urlparse(url)
    candidates = [segment for segment in parsed.path.split("/") if segment and segment != "-"]
    if not candidates:
        return None

    # Prefer slug-like segments with multiple words.
    ordered = sorted(candidates, key=lambda x: (-x.count("-"), -len(x)))
    for segment in ordered:
        words = [w for w in re.split(r"[-_]+", segment) if w]
        if not words:
            continue
        first = re.sub(r"[^A-Za-z0-9&'\\-]", "", words[0]).strip()
        if not first:
            continue
        if first.lower() in {
            "p",
            "ip",
            "item",
            "product",
            "classic",
            "clean",
            "original",
            "deep",
            "cream",
            "oz",
            "pack",
            "of",
            "a",
            "n",
        }:
            continue
        if first.isdigit():
            continue
        return first
    return None


def compute_confidence(record: dict[str, Optional[str]]) -> tuple[str, list[str]]:
    required = [
        "product_name",
        "brand",
        "size_volume",
        "price",
        "description",
        "ingredients",
        "image_url",
    ]
    missing = [key for key in required if not clean_text(record.get(key))]
    present_count = len(required) - len(missing)
    if present_count == len(required):
        return "high", missing
    if present_count >= 5:
        return "medium", missing
    return "low", missing
