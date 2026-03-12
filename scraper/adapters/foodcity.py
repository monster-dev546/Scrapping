from __future__ import annotations

from scraper.adapters.base import BaseAdapter


class FoodCityAdapter(BaseAdapter):
    name = "foodcityships"
    domains = ("foodcityships.com",)
    readiness_selectors = (
        "h1",
        ".productView-title",
        "script[type='application/ld+json']",
    )
    site_text_selectors = {
        "product_name": (
            "h1.productView-title",
            "h1.product-title",
            "h1",
        ),
        "brand": (
            ".productView-brand a",
            "[itemprop='brand']",
            "div:has-text('Brand')",
        ),
        "price": (
            ".price--withoutTax",
            ".price",
            "[itemprop='price']",
        ),
        "description": (
            ".productView-description",
            "#tab-description",
            "[itemprop='description']",
        ),
        "ingredients": (
            "#tab-ingredients",
            "div:has(h3:has-text('Ingredients'))",
            "div:has-text('Ingredients')",
        ),
        "size_volume": (
            "div:has-text('Size')",
            "div:has-text('Volume')",
            "span:has-text('oz')",
        ),
    }
    site_attr_selectors = {
        "image_url": (
            (".productView-image img", "src"),
            (".product-main-image img", "src"),
            ("img[itemprop='image']", "src"),
        )
    }

