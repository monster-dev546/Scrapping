from __future__ import annotations

from scraper.adapters.base import BaseAdapter


class GenericAdapter(BaseAdapter):
    name = "generic"
    domains: tuple[str, ...] = ()

