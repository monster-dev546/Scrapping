from __future__ import annotations

import csv
import json
from dataclasses import asdict
from typing import Iterable

from scraper.models import ProductData, UrlRunReport
from scraper.utils import ensure_parent_dir


def export_products_json(products: Iterable[ProductData], path: str) -> None:
    ensure_parent_dir(path)
    serializable = [product.to_dict() for product in products]
    with open(path, "w", encoding="utf-8") as f:
        json.dump(serializable, f, indent=2, ensure_ascii=False)


def export_products_csv(products: Iterable[ProductData], path: str) -> None:
    ensure_parent_dir(path)
    products_list = list(products)
    headers = [
        "url",
        "source_domain",
        "adapter",
        "product_name",
        "brand",
        "size_volume",
        "price",
        "description",
        "ingredients",
        "image_url",
        "confidence",
        "missing_fields",
        "extracted_at",
    ]
    with open(path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for product in products_list:
            row = product.to_dict()
            row["missing_fields"] = "|".join(product.missing_fields)
            writer.writerow(row)


def export_run_report(
    *,
    path: str,
    started_at: str,
    finished_at: str,
    total_urls: int,
    success_count: int,
    failed_count: int,
    entries: list[UrlRunReport],
) -> None:
    ensure_parent_dir(path)
    payload = {
        "started_at": started_at,
        "finished_at": finished_at,
        "total_urls": total_urls,
        "success_count": success_count,
        "failed_count": failed_count,
        "entries": [asdict(entry) for entry in entries],
    }
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

