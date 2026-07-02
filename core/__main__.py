import os

from dotenv import load_dotenv

from core.domain.parser import parse_user_information
from core.services.recommender import select_build
from core.services.renderer import render_recommendation


def run(user_information: str | None = None) -> str:
    load_dotenv()
    raw_info = user_information or os.getenv("USER_INFORMATION", "")

    request = parse_user_information(raw_info)
    result = select_build(request)
    return render_recommendation(request, result)


def main() -> None:
    print(run())


if __name__ == "__main__":
    main()
