from __future__ import annotations

from urllib.parse import urljoin, urlparse

from playwright.sync_api import Page

from scraper.models import ProductData
from scraper.utils import (
    clean_text,
    compute_confidence,
    domain_from_url,
    extract_ingredients_from_text,
    extract_jsonld_product_fields,
    extract_meta_tags,
    first_non_empty,
    first_selector_attr,
    first_selector_text,
    infer_brand_from_product_name,
    infer_brand_from_url,
    infer_size_volume,
    normalize_brand,
    normalize_price,
    normalize_size_volume,
    sanitize_description,
    sanitize_ingredients,
)


class BaseAdapter:
    name = "base"
    domains: tuple[str, ...] = ()
    readiness_selectors: tuple[str, ...] = (
        "h1",
        "script[type='application/ld+json']",
        "[itemprop='name']",
    )
    site_text_selectors: dict[str, tuple[str, ...]] = {}
    site_attr_selectors: dict[str, tuple[tuple[str, str], ...]] = {}

    generic_text_selectors: dict[str, tuple[str, ...]] = {
        "product_name": (
            "h1[itemprop='name']",
            "h1[data-test='product-title']",
            "h1",
        ),
        "brand": (
            "[itemprop='brand']",
            "[data-test='product-brand']",
            "a[href*='/brand/']",
        ),
        "size_volume": (
            "[itemprop='size']",
            "[data-test*='size']",
            "[class*='size']",
            "[class*='volume']",
        ),
        "price": (
            "[itemprop='price']",
            "[data-test='product-price']",
            "[data-testid*='price']",
            "[class*='price']",
        ),
        "description": (
            "[itemprop='description']",
            "[data-test*='description']",
            "#description",
            ".description",
        ),
        "ingredients": (
            "[data-test*='ingredient']",
            "[class*='ingredient']",
            "[id*='ingredient']",
        ),
    }

    generic_attr_selectors: dict[str, tuple[tuple[str, str], ...]] = {
        "image_url": (
            ("img[itemprop='image']", "src"),
            ("img[data-testid*='hero']", "src"),
            ("img", "src"),
        ),
        "price": (("meta[property='product:price:amount']", "content"),),
        "brand": (("meta[name='brand']", "content"),),
    }

    def supports(self, url: str) -> bool:
        host = domain_from_url(url)
        return any(host == domain or host.endswith(f".{domain}") for domain in self.domains)

    def text_selectors(self, field: str) -> tuple[str, ...]:
        site = self.site_text_selectors.get(field, ())
        generic = self.generic_text_selectors.get(field, ())
        return site + generic

    def attr_selectors(self, field: str) -> tuple[tuple[str, str], ...]:
        site = self.site_attr_selectors.get(field, ())
        generic = self.generic_attr_selectors.get(field, ())
        return site + generic

    def extract(self, page: Page, url: str) -> ProductData:
        jsonld = extract_jsonld_product_fields(page)
        meta = extract_meta_tags(page)
        page_title = clean_text(page.title())
        body_text = first_selector_text(page, ("body",), timeout_ms=900)

        product_name = first_non_empty(
            [
                first_selector_text(page, self.text_selectors("product_name")),
                jsonld.get("product_name"),
                meta.get("og:title"),
                page_title,
            ]
        )
        raw_brand = first_non_empty(
            [
                jsonld.get("brand"),
                first_selector_text(page, self.text_selectors("brand")),
                first_selector_attr(page, self.attr_selectors("brand")),
                meta.get("product:brand"),
            ]
        )
        brand = first_non_empty(
            [
                normalize_brand(raw_brand),
                normalize_brand(infer_brand_from_product_name(product_name)),
                normalize_brand(infer_brand_from_url(url)),
            ]
        )
        price_raw = first_non_empty(
            [
                first_selector_text(page, self.text_selectors("price")),
                first_selector_attr(page, self.attr_selectors("price")),
                jsonld.get("price"),
                meta.get("product:price:amount"),
                meta.get("og:price:amount"),
            ]
        )
        selector_description = first_selector_text(
            page, self.text_selectors("description")
        )
        description = sanitize_description(
            first_non_empty(
                [
                    jsonld.get("description"),
                    selector_description,
                    meta.get("description"),
                    meta.get("og:description"),
                ]
            ),
            fallback=first_non_empty(
                [
                    meta.get("description"),
                    meta.get("og:description"),
                    jsonld.get("description"),
                    selector_description,
                ]
            ),
        )
        raw_ingredients = first_non_empty(
            [
                jsonld.get("ingredients"),
                first_selector_text(page, self.text_selectors("ingredients")),
                extract_ingredients_from_text(description),
            ]
        )
        ingredients = sanitize_ingredients(raw_ingredients)
        image_url = first_non_empty(
            [
                first_selector_attr(page, self.attr_selectors("image_url")),
                jsonld.get("image_url"),
                meta.get("og:image"),
            ]
        )
        raw_size_volume = first_non_empty(
            [
                first_selector_text(page, self.text_selectors("size_volume")),
                jsonld.get("size_volume"),
                infer_size_volume(product_name, description, body_text, url),
            ]
        )
        size_volume = normalize_size_volume(
            raw_size_volume,
            jsonld.get("size_volume"),
            product_name,
            description,
            body_text,
            url,
        )

        if image_url and not image_url.startswith(("http://", "https://")):
            image_url = urljoin(url, image_url)

        if product_name:
            product_name = self._trim_title_noise(product_name, url)
        if brand:
            brand = self._trim_title_noise(brand, url)
        if description and len(description) > 3000:
            description = f"{description[:2997]}..."

        normalized_price = normalize_price(price_raw)
        record_for_confidence = {
            "product_name": product_name,
            "brand": brand,
            "size_volume": size_volume,
            "price": normalized_price,
            "description": description,
            "ingredients": ingredients,
            "image_url": image_url,
        }
        confidence, missing_fields = compute_confidence(record_for_confidence)

        return ProductData(
            url=url,
            source_domain=domain_from_url(url),
            adapter=self.name,
            product_name=product_name,
            brand=brand,
            size_volume=size_volume,
            price=normalized_price,
            description=description,
            ingredients=ingredients,
            image_url=image_url,
            confidence=confidence,
            missing_fields=missing_fields,
        )

    @staticmethod
    def _trim_title_noise(value: str, url: str) -> str:
        host = urlparse(url).netloc.lower()
        splitters = ("|", " - ", " — ")
        result = value
        for splitter in splitters:
            if splitter in result:
                left, _, right = result.partition(splitter)
                if host in right.lower() or "walmart" in right.lower() or "target" in right.lower():
                    result = left
                    break
        return clean_text(result) or value
