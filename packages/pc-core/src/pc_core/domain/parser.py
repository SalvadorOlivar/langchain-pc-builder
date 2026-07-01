import re

from pc_core.domain.models import UserRequest


def parse_user_information(text: str, region: str) -> UserRequest:
    lower = text.lower()
    budget_match = re.search(r"budget\s*:\s*\$?([\d,]+(?:\.\d+)?)", text, flags=re.IGNORECASE)
    budget = float(budget_match.group(1).replace(",", "")) if budget_match else None

    cpu_lower = lower
    disallow_amd_cpu = "no amd cpu" in cpu_lower or "no amd cpus" in cpu_lower
    disallow_intel_cpu = "no intel cpu" in cpu_lower or "no intel cpus" in cpu_lower
    prefer_intel = "prefer intel cpu" in cpu_lower or "prefer intel cpus" in cpu_lower

    gpu_lower = lower
    prefer_nvidia_gpu = "prefer nvidia gpu" in gpu_lower or "prefer nvidia gpus" in gpu_lower
    prefer_amd_gpu = "prefer amd gpu" in gpu_lower or "prefer amd gpus" in gpu_lower

    ram_match = re.search(r"ram\s*:\s*(\d+)\s*gb", lower)
    min_ram_gb = int(ram_match.group(1)) if ram_match else None

    storage_match = re.search(r"storage\s*:\s*(\d+)\s*(gb|tb)", lower)
    min_storage_gb = None
    if storage_match:
        val = int(storage_match.group(1))
        unit = storage_match.group(2)
        min_storage_gb = val * 1024 if unit == "tb" else val

    primary_use = None
    if "gaming" in lower:
        primary_use = "gaming"
    elif any(w in lower for w in ("workstation", "video editing", "rendering")):
        primary_use = "workstation"

    return UserRequest(
        budget=budget,
        region=region,
        prefer_nvidia_gpu=prefer_nvidia_gpu or prefer_intel,
        prefer_amd_gpu=prefer_amd_gpu,
        disallow_amd_cpu=disallow_amd_cpu or prefer_intel,
        disallow_intel_cpu=disallow_intel_cpu,
        primary_use=primary_use,
        min_ram_gb=min_ram_gb,
        min_storage_gb=min_storage_gb,
        raw=text,
    )
