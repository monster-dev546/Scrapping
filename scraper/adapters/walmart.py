from __future__ import annotations

from scraper.adapters.base import BaseAdapter


class WalmartAdapter(BaseAdapter):
    name = "walmart"
    domains = ("walmart.com",)
    readiness_selectors = (
        "h1[data-automation-id='product-title']",
        "[itemprop='name']",
        "h1",
    )
    site_text_selectors = {
        "product_name": (
            "h1[data-automation-id='product-title']",
            "h1[itemprop='name']",
        ),
        "brand": (
            "a[data-testid='product-brand']",
            "a[href*='/brand/']",
            "span:has-text('Brand') + span",
        ),
        "price": (
            "span[itemprop='price']",
            "div[data-testid='price-wrap'] span",
            "[data-automation-id='product-price']",
        ),
        "description": (
            "section:has(h2:has-text('About this item'))",
            "div.about-desc",
            "div[data-testid='product-description']",
        ),
        "ingredients": (
            "section:has(h2:has-text('Ingredients'))",
            "div:has(h3:has-text('Ingredients'))",
        ),
        "size_volume": (
            "span[data-automation-id='product-size']",
            "div:has-text('Count Per Pack')",
            "div:has-text('Count per pack')",
        ),
    }
    site_attr_selectors = {
        "image_url": (
            ("img[data-testid='hero-image']", "src"),
            ("img[loading='eager']", "src"),
            ("img[alt][src]", "src"),
        )
    }
