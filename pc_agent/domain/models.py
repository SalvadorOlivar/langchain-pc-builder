from dataclasses import dataclass


@dataclass(frozen=True)
class UserRequest:
    budget: float | None
    region: str
    prefer_nvidia_gpu: bool
    disallow_amd_cpu: bool
    raw: str
