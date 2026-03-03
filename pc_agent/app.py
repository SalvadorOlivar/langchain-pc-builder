import os

from dotenv import load_dotenv

from pc_agent.config import AppConfig
from pc_agent.domain.parser import parse_user_information
from pc_agent.services.recommender import select_build
from pc_agent.services.renderer import render_recommendation


def run(user_information: str | None = None) -> str:
    load_dotenv()
    config = AppConfig()
    raw_info = user_information or os.getenv("USER_INFORMATION", config.default_information)

    request = parse_user_information(raw_info, config.default_region)
    result = select_build(request)
    return render_recommendation(request, result)


def main() -> None:
    print(run())
