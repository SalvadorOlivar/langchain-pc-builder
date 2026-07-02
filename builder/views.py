import logging
from dataclasses import replace as dataclass_replace

from django.shortcuts import redirect, render

from core.domain.models import UserRequest
from core.services.recommender import select_build
from core.services.agent_service import refine_build, generate_build_summary

from .forms import PCBuildForm

logger = logging.getLogger(__name__)


def _build_user_request(form_data: dict) -> UserRequest:
    cpu_pref = form_data["cpu_preference"]
    gpu_pref = form_data["gpu_preference"]

    notes = form_data.get("additional_notes", "")

    return UserRequest(
        budget=float(form_data["budget"]) if form_data.get("budget") else None,
        prefer_nvidia_gpu=gpu_pref == "nvidia",
        prefer_amd_gpu=gpu_pref == "amd",
        disallow_amd_cpu=cpu_pref == "intel",
        disallow_intel_cpu=cpu_pref == "amd",
        primary_use=form_data.get("primary_use") if form_data.get("primary_use") != "any" else None,
        min_ram_gb=int(form_data["min_ram"]) if int(form_data.get("min_ram", "0")) > 0 else None,
        min_storage_gb=int(form_data["min_storage"]) if int(form_data.get("min_storage", "0")) > 0 else None,
        raw=f"Budget: {form_data.get('budget', '')} | CPU: {cpu_pref} | GPU: {gpu_pref} | Use: {form_data.get('primary_use', '')} | Notes: {notes}",
    )


CATEGORY_LABELS = {
    "cpu": "CPU",
    "gpu": "GPU",
    "motherboard": "Placa base",
    "ram": "Memoria RAM",
    "storage": "Almacenamiento",
    "psu": "Fuente de poder",
    "case": "Gabinete",
    "cooling": "Refrigeración",
}

CATEGORIES = ["cpu", "gpu", "motherboard", "ram", "storage", "psu", "case", "cooling"]


def build_view(request):
    if request.method == "POST":
        form = PCBuildForm(request.POST)
        if form.is_valid():
            user_request = _build_user_request(form.cleaned_data)
            result = select_build(user_request)

            if user_request.primary_use:
                result = refine_build(result, user_request)

            build_summary = generate_build_summary(result, user_request)

            build_items = [
                {
                    "key": cat,
                    "label": CATEGORY_LABELS[cat],
                    "item": result.selected.get(cat),
                }
                for cat in CATEGORIES
            ]

            return render(request, "builder/build_result.html", {
                "result": result,
                "user_request": user_request,
                "build_items": build_items,
                "build_summary": build_summary,
                "over_budget": (
                    user_request.budget is not None
                    and result.total_price > user_request.budget
                ),
                "budget_diff": (
                    abs(result.total_price - user_request.budget)
                    if user_request.budget is not None
                    else None
                ),
                "form_data": form.cleaned_data,
            })
    else:
        form = PCBuildForm()

    return render(request, "builder/build_form.html", {"form": form})


def refine_view(request):
    if request.method == "POST":
        feedback = request.POST.get("feedback", "")
        form = PCBuildForm(request.POST)
        if form.is_valid():
            user_request = _build_user_request(form.cleaned_data)
            user_request = dataclass_replace(user_request, feedback=feedback)
            result = select_build(user_request)

            if user_request.primary_use:
                result = refine_build(result, user_request)

            build_summary = generate_build_summary(result, user_request)

            build_items = [
                {
                    "key": cat,
                    "label": CATEGORY_LABELS[cat],
                    "item": result.selected.get(cat),
                }
                for cat in CATEGORIES
            ]

            return render(request, "builder/build_result.html", {
                "result": result,
                "user_request": user_request,
                "build_items": build_items,
                "build_summary": build_summary,
                "over_budget": (
                    user_request.budget is not None
                    and result.total_price > user_request.budget
                ),
                "budget_diff": (
                    abs(result.total_price - user_request.budget)
                    if user_request.budget is not None
                    else None
                ),
                "form_data": form.cleaned_data,
            })

    return redirect("build")
