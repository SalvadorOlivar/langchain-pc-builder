from dataclasses import dataclass
from typing import Any

from pc_agent.domain.catalog import CATEGORY_PRIORITY, REQUIRED_CATEGORIES
from pc_agent.domain.models import UserRequest
from pc_agent.tools.catalog_tools import get_available_components


@dataclass(frozen=True)
class BuildResult:
    selected: dict[str, dict[str, Any]]
    missing_categories: list[str]
    total_price: float


def _category_pool(category: str, region: str) -> list[dict[str, Any]]:
    return sorted(
        get_available_components.invoke({"category": category, "region": region, "max_results": 100}),
        key=lambda x: x["price_usd"],
    )


def _apply_constraints(category: str, items: list[dict[str, Any]], request: UserRequest) -> list[dict[str, Any]]:
    filtered = items

    if category == "cpu" and request.disallow_amd_cpu:
        filtered = [item for item in filtered if item["brand"].lower() != "amd"]

    if category == "gpu" and request.prefer_nvidia_gpu:
        preferred = [item for item in filtered if item["brand"].lower() == "nvidia"]
        if preferred:
            filtered = preferred

    return filtered


def _min_cost_for_remaining(remaining_categories: list[str], pools: dict[str, list[dict[str, Any]]]) -> float:
    return sum(pools[category][0]["price_usd"] for category in remaining_categories)


def select_build(request: UserRequest) -> BuildResult:
    pools: dict[str, list[dict[str, Any]]] = {}
    missing: list[str] = []

    for category in REQUIRED_CATEGORIES:
        base_pool = _category_pool(category, request.region)
        constrained_pool = _apply_constraints(category, base_pool, request)
        if not constrained_pool:
            missing.append(category)
        else:
            pools[category] = constrained_pool

    if missing:
        return BuildResult(selected={}, missing_categories=missing, total_price=0.0)

    selected: dict[str, dict[str, Any]] = {}

    for idx, category in enumerate(CATEGORY_PRIORITY):
        remaining = CATEGORY_PRIORITY[idx + 1 :]
        min_remaining_cost = _min_cost_for_remaining(remaining, pools) if remaining else 0.0

        candidates_desc = sorted(pools[category], key=lambda item: item["price_usd"], reverse=True)

        if request.budget is None:
            chosen = candidates_desc[0]
        else:
            chosen = None
            current_spend = sum(item["price_usd"] for item in selected.values())
            for candidate in candidates_desc:
                projected_total = current_spend + candidate["price_usd"] + min_remaining_cost
                if projected_total <= request.budget:
                    chosen = candidate
                    break
            if chosen is None:
                chosen = pools[category][0]

        selected[category] = chosen

    total = round(sum(item["price_usd"] for item in selected.values()), 2)
    return BuildResult(selected=selected, missing_categories=[], total_price=total)
