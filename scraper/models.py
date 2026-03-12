from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Optional


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ProductData:
    url: str
    source_domain: str
    adapter: str
    product_name: Optional[str] = None
    brand: Optional[str] = None
    size_volume: Optional[str] = None
    price: Optional[str] = None
    description: Optional[str] = None
    ingredients: Optional[str] = None
    image_url: Optional[str] = None
    confidence: str = "low"
    missing_fields: list[str] = field(default_factory=list)
    extracted_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class UrlRunReport:
    url: str
    adapter: str
    status: str
    attempts: int
    duration_seconds: float
    error: Optional[str] = None
    screenshot_path: Optional[str] = None
    html_path: Optional[str] = None
    missing_fields: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

