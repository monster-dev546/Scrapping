from __future__ import annotations

from scraper.adapters.base import BaseAdapter


class TargetAdapter(BaseAdapter):
    name = "target"
    domains = ("target.com",)
    readiness_selectors = (
        "h1[data-test='product-title']",
        "[data-test='product-price']",
        "h1",
    )
    site_text_selectors = {
        "product_name": (
            "h1[data-test='product-title']",
            "h1",
        ),
        "brand": (
            "a[data-test='product-brand']",
            "[data-test='product-details-brand']",
            "a:has-text('Shop all')",
        ),
        "price": (
            "[data-test='product-price']",
            "span[data-test='product-price']",
            "div[data-test='product-price'] span",
        ),
        "description": (
            "[data-test='item-details-description']",
            "div:has(h3:has-text('Description'))",
        ),
        "ingredients": (
            "[data-test='item-details-ingredients']",
            "div:has(h3:has-text('Ingredients'))",
        ),
        "size_volume": (
            "div:has-text('Specifications') li:has-text('Size')",
            "div:has-text('About this item') li:has-text('Volume')",
        ),
    }
    site_attr_selectors = {
        "image_url": (
            ("img[data-test='zoomImage']", "src"),
            ("picture img", "src"),
        )
    }
