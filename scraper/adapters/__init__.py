from __future__ import annotations

from scraper.adapters.base import BaseAdapter
from scraper.adapters.foodcity import FoodCityAdapter
from scraper.adapters.generic import GenericAdapter
from scraper.adapters.target import TargetAdapter
from scraper.adapters.walmart import WalmartAdapter


def build_adapters() -> list[BaseAdapter]:
    return [
        WalmartAdapter(),
        TargetAdapter(),
        FoodCityAdapter(),
        GenericAdapter(),
    ]


def resolve_adapter(url: str, adapters: list[BaseAdapter] | None = None) -> BaseAdapter:
    adapter_list = adapters or build_adapters()
    for adapter in adapter_list:
        if adapter.domains and adapter.supports(url):
            return adapter
    return GenericAdapter()

