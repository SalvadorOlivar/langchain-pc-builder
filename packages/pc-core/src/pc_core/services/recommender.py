from dataclasses import dataclass
from typing import Any

from pc_core.domain.catalog import CATEGORY_PRIORITY, REQUIRED_CATEGORIES
from pc_core.domain.models import UserRequest
from pc_core.tools.catalog_tools import get_available_components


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


def _apply_constraints(
    category: str,
    items: list[dict[str, Any]],
    request: UserRequest,
) -> list[dict[str, Any]]:
    filtered = items

    if category == "cpu":
        if request.disallow_amd_cpu:
            filtered = [item for item in filtered if item["brand"].lower() != "amd"]
        if request.disallow_intel_cpu:
            filtered = [item for item in filtered if item["brand"].lower() != "intel"]

    if category == "gpu":
        if request.prefer_nvidia_gpu:
            preferred = [item for item in filtered if item["brand"].lower() == "nvidia"]
            if preferred:
                filtered = preferred
        if request.prefer_amd_gpu:
            preferred = [item for item in filtered if item["brand"].lower() == "amd"]
            if preferred:
                filtered = preferred

    if category == "ram" and request.min_ram_gb is not None:
        filtered = [item for item in filtered if item.get("capacity_gb", 0) >= request.min_ram_gb]

    if category == "storage" and request.min_storage_gb is not None:
        filtered = [item for item in filtered if item.get("capacity_gb", 0) >= request.min_storage_gb]

    return filtered


def _affinity_key(item: dict[str, Any], use_case: str | None) -> tuple:
    score_field = f"{use_case}_score" if use_case and use_case in ("gaming", "workstation", "general") else "general_score"
    affinity = item.get(score_field, 50)
    return (affinity, item["price_usd"])


def _min_cost_for_remaining(
    remaining_categories: list[str],
    pools: dict[str, list[dict[str, Any]]],
) -> float:
    return sum(pools[category][0]["price_usd"] for category in remaining_categories)


def _optimize_build(
    selected: dict[str, dict[str, Any]],
    pools: dict[str, list[dict[str, Any]]],
    budget: float,
) -> dict[str, dict[str, Any]]:
    if budget is None:
        return selected

    current_total = sum(item["price_usd"] for item in selected.values())
    remaining = round(budget - current_total, 2)

    if remaining <= 0:
        return selected

    optimized = dict(selected)

    changed = True
    while changed:
        changed = False
        for category in CATEGORY_PRIORITY:
            current_item = optimized[category]
            current_price = current_item["price_usd"]

            candidates = [
                item for item in pools[category]
                if item["price_usd"] > current_price
                and round(item["price_usd"] - current_price, 2) <= remaining
            ]

            if candidates:
                best = max(candidates, key=lambda x: x["price_usd"])
                price_diff = round(best["price_usd"] - current_price, 2)
                optimized[category] = best
                remaining = round(remaining - price_diff, 2)
                changed = True

    return optimized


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

    use_case = request.primary_use or "general"

    for idx, category in enumerate(CATEGORY_PRIORITY):
        remaining = CATEGORY_PRIORITY[idx + 1 :]
        min_remaining_cost = _min_cost_for_remaining(remaining, pools) if remaining else 0.0

        candidates_desc = sorted(
            pools[category],
            key=lambda item: _affinity_key(item, use_case),
            reverse=True,
        )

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

    if request.budget is not None:
        selected = _optimize_build(selected, pools, request.budget)

    total = round(sum(item["price_usd"] for item in selected.values()), 2)
    return BuildResult(selected=selected, missing_categories=[], total_price=total)
