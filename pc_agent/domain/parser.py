import re

from pc_agent.domain.models import UserRequest


def parse_user_information(text: str, region: str) -> UserRequest:
    lower = text.lower()
    budget_match = re.search(r"budget\s*:\s*\$?([\d,]+(?:\.\d+)?)", text, flags=re.IGNORECASE)
    budget = float(budget_match.group(1).replace(",", "")) if budget_match else None

    prefer_nvidia_gpu = "prefer nvidia gpu" in lower or "prefer nvidia gpus" in lower
    disallow_amd_cpu = "no amd cpu" in lower or "no amd cpus" in lower

    return UserRequest(
        budget=budget,
        region=region,
        prefer_nvidia_gpu=prefer_nvidia_gpu,
        disallow_amd_cpu=disallow_amd_cpu,
        raw=text,
    )
