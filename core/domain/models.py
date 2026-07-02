from dataclasses import dataclass


@dataclass(frozen=True)
class UserRequest:
    budget: float | None
    prefer_nvidia_gpu: bool
    prefer_amd_gpu: bool
    disallow_amd_cpu: bool
    disallow_intel_cpu: bool
    primary_use: str | None
    min_ram_gb: int | None
    min_storage_gb: int | None
    raw: str
    feedback: str = ""
