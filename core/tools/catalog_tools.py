from typing import Any

from langchain_core.tools import tool

from core.domain.catalog import CATALOG


def _matches(value: str, query: str) -> bool:
    return query.lower() in value.lower()


@tool
def search_catalog(
    query: str,
    category: str | None = None,
    max_results: int = 10,
) -> list[dict[str, Any]]:
    """Search sellable components in catalog by free-text query."""
    results: list[dict[str, Any]] = []
    for item in CATALOG:
        if item["stock"] <= 0:
            continue
        if category and item["category"].lower() != category.lower():
            continue
        if not any(_matches(str(item[field]), query) for field in ("name", "brand", "category", "sku")):
            continue
        results.append(item)
        if len(results) >= max_results:
            break
    return results


@tool
def get_available_components(
    category: str,
    max_price_usd: float | None = None,
    max_results: int = 10,
) -> list[dict[str, Any]]:
    """Get available components by category."""
    results: list[dict[str, Any]] = []
    for item in CATALOG:
        if item["stock"] <= 0:
            continue
        if item["category"].lower() != category.lower():
            continue
        if max_price_usd is not None and item["price_usd"] > max_price_usd:
            continue
        results.append(item)
        if len(results) >= max_results:
            break
    return results


TOOLS = [search_catalog, get_available_components]
