import logging

from langchain_ollama import ChatOllama
from pydantic import BaseModel, Field

from core.domain.catalog import CATALOG, REQUIRED_CATEGORIES
from core.domain.models import UserRequest
from core.services.recommender import BuildResult

logger = logging.getLogger(__name__)


class BuildSelection(BaseModel):
    cpu_sku: str = Field(description="SKU of selected CPU")
    gpu_sku: str = Field(description="SKU of selected GPU")
    motherboard_sku: str = Field(description="SKU of selected motherboard")
    ram_sku: str = Field(description="SKU of selected RAM")
    storage_sku: str = Field(description="SKU of selected storage")
    psu_sku: str = Field(description="SKU of selected PSU")
    case_sku: str = Field(description="SKU of selected case")
    cooling_sku: str = Field(description="SKU of selected cooling")


PARAM_TO_CATEGORY = {
    "cpu_sku": "cpu",
    "gpu_sku": "gpu",
    "motherboard_sku": "motherboard",
    "ram_sku": "ram",
    "storage_sku": "storage",
    "psu_sku": "psu",
    "case_sku": "case",
    "cooling_sku": "cooling",
}


def _item_extras(item: dict) -> str:
    parts = []
    if "capacity_gb" in item:
        parts.append(f"{item['capacity_gb']}GB")
    if "socket" in item:
        parts.append(item["socket"])
    if "wattage" in item:
        parts.append(f"{item['wattage']}W")
    if item.get("type") and item["category"] == "cooling":
        parts.append(item["type"])
    if item.get("form_factor"):
        parts.append(item["form_factor"])
    return f" | {' | '.join(parts)}" if parts else ""


def _catalog_block() -> str:
    lines = []
    for cat in REQUIRED_CATEGORIES:
        lines.append(f"[{cat.upper()}]")
        for item in CATALOG:
            if item["stock"] <= 0:
                continue
            if item["category"] != cat:
                continue
            line = f"  {item['sku']}: {item['name']} | ${item['price_usd']} | {item['brand']}{_item_extras(item)}"
            lines.append(line)
        lines.append("")
    return "\n".join(lines)


def _build_prompt(user_request: UserRequest) -> str:
    parts = [
        "Select exactly one component from each category for this PC build.",
        "",
        "User requirements:",
    ]
    if user_request.budget is not None:
        parts.append(f"- BUDGET: ${user_request.budget:.2f}")
        parts.append(f"- The total cost of all 8 components MUST NOT exceed ${user_request.budget:.2f}. If it does, pick cheaper components.")
    if user_request.disallow_amd_cpu:
        parts.append("- CPU brand: Intel only (no AMD)")
    if user_request.disallow_intel_cpu:
        parts.append("- CPU brand: AMD only (no Intel)")
    if user_request.prefer_nvidia_gpu:
        parts.append("- GPU brand: NVIDIA")
    if user_request.prefer_amd_gpu:
        parts.append("- GPU brand: AMD")
    if user_request.primary_use:
        parts.append(f"- Primary use: {user_request.primary_use}")
    if user_request.min_ram_gb is not None:
        parts.append(f"- Min RAM: {user_request.min_ram_gb} GB")
    if user_request.min_storage_gb is not None:
        parts.append(f"- Min storage: {user_request.min_storage_gb} GB")
    if user_request.raw:
        raw = user_request.raw
        if "Notes:" in raw:
            notes = raw.split("Notes:")[-1].strip()
            if notes:
                parts.append(f"- Additional notes: {notes}")

    parts.append("")
    parts.append("Available components:")
    parts.append(_catalog_block())
    parts.append("")
    parts.append(
        "Return the SKU of the selected components. "
        "The total cost of all 8 components MUST be at or below the MAX BUDGET. "
        "Respect brand preferences, min RAM, and min storage."
    )
    return "\n".join(parts)


def _build_candidate_block(result: BuildResult) -> str:
    lines = []
    for cat in REQUIRED_CATEGORIES:
        item = result.selected.get(cat)
        if item:
            lines.append(f"  {item['sku']}: {item['name']} | ${item['price_usd']:.2f}")
    lines.append(f"  TOTAL: ${result.total_price:.2f}")
    return "\n".join(lines)


def _build_refine_prompt(result: BuildResult, user_request: UserRequest) -> str:
    parts = [
        "You are reviewing a PC build selection. The user has the following requirements:",
    ]
    if user_request.budget is not None:
        parts.append(f"- BUDGET: ${user_request.budget:.2f}")
    if user_request.primary_use:
        parts.append(f"- Primary use: {user_request.primary_use}")
    if user_request.prefer_nvidia_gpu:
        parts.append("- GPU preference: NVIDIA")
    if user_request.prefer_amd_gpu:
        parts.append("- GPU preference: AMD")
    if user_request.disallow_amd_cpu:
        parts.append("- CPU: Intel only")
    if user_request.disallow_intel_cpu:
        parts.append("- CPU: AMD only")
    if user_request.min_ram_gb is not None:
        parts.append(f"- Min RAM: {user_request.min_ram_gb} GB")
    if user_request.min_storage_gb is not None:
        parts.append(f"- Min storage: {user_request.min_storage_gb} GB")
    if user_request.raw:
        raw = user_request.raw
        if "Notes:" in raw:
            notes = raw.split("Notes:")[-1].strip()
            if notes:
                parts.append(f"- Additional notes: {notes}")

    parts.append("")
    parts.append("Current proposed build:")
    parts.append(_build_candidate_block(result))
    if user_request.feedback:
        parts.append("")
        parts.append("User feedback on the proposed build (address these comments):")
        parts.append(f"- {user_request.feedback}")

    parts.append("")
    parts.append("Available components in catalog:")
    parts.append(_catalog_block())
    parts.append("")
    parts.append(
        "Review the proposed build. For each category, check if the selected component is optimal "
        "for the user's primary use case. If a different available component would be a better fit "
        "for the use case (while staying within budget), replace it. "
        "If the current selection is already optimal, keep it."
    )
    parts.append(
        "Return the SKU of your final recommended components."
    )
    if user_request.budget is not None:
        parts.append(f"The total cost of all 8 components MUST NOT exceed ${user_request.budget:.2f}. If it does, pick cheaper components.")
    parts.append("Respect brand preferences, min RAM, min storage, and any additional notes from the user.")

    return "\n".join(parts)


def _build_summary_prompt(result: BuildResult, user_request: UserRequest) -> str:
    parts = [
        "Genera un breve analisis en ESPANOL sobre la siguiente build de PC.",
        "Debe tener 3-5 lineas e incluir:",
        "- Justificacion de la seleccion segun el uso principal del usuario",
        "- Puntos fuertes de la build",
        "- Posibles debilidades o aspectos a considerar",
        "",
        "Datos del usuario:",
    ]
    if user_request.primary_use:
        parts.append(f"- Uso principal: {user_request.primary_use}")
    if user_request.budget is not None:
        parts.append(f"- Presupuesto: ${user_request.budget:.2f}")
    if user_request.prefer_nvidia_gpu:
        parts.append("- Preferencia: GPU NVIDIA")
    if user_request.prefer_amd_gpu:
        parts.append("- Preferencia: GPU AMD")
    if user_request.min_ram_gb is not None:
        parts.append(f"- RAM minima: {user_request.min_ram_gb} GB")
    if user_request.min_storage_gb is not None:
        parts.append(f"- Almacenamiento minimo: {user_request.min_storage_gb} GB")
    if user_request.raw:
        raw = user_request.raw
        if "Notes:" in raw:
            notes = raw.split("Notes:")[-1].strip()
            if notes:
                parts.append(f"- Notas del usuario: {notes}")

    parts.append("")
    parts.append("Componentes seleccionados:")
    for cat in REQUIRED_CATEGORIES:
        item = result.selected.get(cat)
        if item:
            parts.append(f"  {item['name']} | ${item['price_usd']:.2f} | SKU: {item['sku']}")

    parts.append("")
    if user_request.feedback:
        parts.append("")
        parts.append("Nota: Esta build fue revisada considerando el siguiente comentario del usuario:")
        parts.append(f"- {user_request.feedback}")

    parts.append(f"Costo total: ${result.total_price:.2f}")

    return "\n".join(parts)


def refine_build(candidate: BuildResult, user_request: UserRequest) -> BuildResult:
    if candidate.missing_categories:
        return candidate

    llm = ChatOllama(model="llama3.1:8b", temperature=0)
    structured_llm = llm.with_structured_output(BuildSelection)

    prompt = _build_refine_prompt(candidate, user_request)

    try:
        selection: BuildSelection = structured_llm.invoke(prompt)
    except Exception as e:
        logger.exception("LLM refinement failed")
        return candidate

    selected: dict[str, dict] = {}
    missing: list[str] = []
    total_price = 0.0

    for category in REQUIRED_CATEGORIES:
        param_name = next(k for k, v in PARAM_TO_CATEGORY.items() if v == category)
        sku = getattr(selection, param_name, "")
        if not sku:
            missing.append(category)
            continue
        item = _lookup_sku(sku)
        if item is None:
            missing.append(category)
            continue
        if item.get("stock", 0) <= 0:
            missing.append(category)
            continue
        selected[category] = item
        total_price += item["price_usd"]

    total_price = round(total_price, 2)

    if missing or (user_request.budget is not None and total_price > user_request.budget):
        return candidate

    return BuildResult(selected=selected, missing_categories=[], total_price=total_price)


def generate_build_summary(result: BuildResult, user_request: UserRequest) -> str:
    if result.missing_categories:
        return ""

    llm = ChatOllama(model="llama3.1:8b", temperature=0.3)

    prompt = _build_summary_prompt(result, user_request)

    try:
        response = llm.invoke(prompt)
        return response.content.strip()
    except Exception as e:
        logger.exception("LLM summary generation failed")
        return ""


def _lookup_sku(sku: str) -> dict | None:
    for item in CATALOG:
        if item["sku"] == sku:
            return item
    return None


def run_build_agent(user_request: UserRequest) -> BuildResult:
    llm = ChatOllama(model="llama3.1:8b", temperature=0)
    structured_llm = llm.with_structured_output(BuildSelection)

    prompt = _build_prompt(user_request)

    try:
        selection: BuildSelection = structured_llm.invoke(prompt)
    except Exception as e:
        logger.exception("Structured LLM call failed")
        return BuildResult(selected={}, missing_categories=[f"Error del agente: {e}"], total_price=0.0)

    selected: dict[str, dict] = {}
    missing: list[str] = []
    total_price = 0.0

    for category in REQUIRED_CATEGORIES:
        param_name = next(k for k, v in PARAM_TO_CATEGORY.items() if v == category)
        sku = getattr(selection, param_name, "")
        if not sku:
            missing.append(category)
            continue
        item = _lookup_sku(sku)
        if item is None:
            missing.append(category)
            continue
        if item.get("stock", 0) <= 0:
            missing.append(category)
            continue
        selected[category] = item
        total_price += item["price_usd"]

    total_price = round(total_price, 2)

    if missing:
        return BuildResult(selected=selected, missing_categories=missing, total_price=total_price)

    return BuildResult(selected=selected, missing_categories=[], total_price=total_price)
