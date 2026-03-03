from dataclasses import dataclass

DEFAULT_REGION = "US"

DEFAULT_INFORMATION = (
    "Budget: $1500\n"
    "Primary Purpose: Gaming and video editing\n"
    "Target Resolution/FPS: 1440p at 60 FPS for gaming, smooth performance for video editing\n"
    "Preferred Components: No specific brand preferences, but prefer a quiet cooling solution\n"
    "Restricted Components: No AMD CPUs, prefer NVIDIA GPUs\n"
    "Additional Notes: Would like to future-proof the build for upcoming games and software updates."
)


@dataclass(frozen=True)
class AppConfig:
    default_region: str = DEFAULT_REGION
    default_information: str = DEFAULT_INFORMATION
