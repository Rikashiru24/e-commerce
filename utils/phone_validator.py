import re


PH_MOBILE_ERROR = "Enter 10 digits starting with 9 after +63."
PH_MOBILE_PREFIX = "+63"


def parse_ph_mobile(digits: str) -> str | None:
    if re.fullmatch(r"9[0-9]{9}", digits) is None:
        return None

    return f"{PH_MOBILE_PREFIX}{digits}"