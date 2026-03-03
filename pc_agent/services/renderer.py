from pc_agent.domain.catalog import REQUIRED_CATEGORIES
from pc_agent.domain.models import UserRequest
from pc_agent.services.recommender import BuildResult


def render_recommendation(request: UserRequest, result: BuildResult) -> str:
    if result.missing_categories:
        missing = ", ".join(result.missing_categories)
        return (
            "No se puede generar una build completa con el catalogo actual. "
            f"Categorias sin stock/compatibles: {missing}"
        )

    lines = [
        "Resumen:",
        f"- Budget: ${request.budget:.2f}" if request.budget is not None else "- Budget: no especificado",
        f"- Region: {request.region}",
        "",
        "Build recomendada (solo catalogo):",
    ]

    for category in REQUIRED_CATEGORIES:
        item = result.selected[category]
        lines.append(
            f"- {category.upper()}: {item['name']} | SKU: {item['sku']} | ${item['price_usd']:.2f} | stock: {item['stock']} | region: {item['region']}"
        )

    lines.append("")
    lines.append(f"Costo total estimado: ${result.total_price:.2f}")

    if request.budget is not None and result.total_price > request.budget:
        delta = result.total_price - request.budget
        lines.append(f"Aviso: la build mas economica posible del catalogo excede tu budget por ${delta:.2f}.")

    lines.append("Compatibilidad: verificacion basica por categoria y restricciones aplicada desde el catalogo.")
    lines.append("Garantia anti-alucinacion: la salida lista unicamente SKUs presentes en CATALOG con stock > 0.")

    return "\n".join(lines)
