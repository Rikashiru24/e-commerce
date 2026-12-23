import re


PH_MOBILE_ERROR = "Enter 10 digits starting with 9 after +63."
PH_MOBILE_PREFIX = "+63"


def parse_ph_mobile(digits: str) -> str | None:
    digits = digits.removeprefix(PH_MOBILE_PREFIX)
    if re.fullmatch(r"9[0-9]{9}", digits) is None:
        return None

    return f"{PH_MOBILE_PREFIX}{digits}"


def stored_ph_mobile_digits(value: str | None) -> str:
    if not value:
        return ""

    value = value.strip()
    if value.startswith("09"):
        value = value[1:]

    number = parse_ph_mobile(value)
    return number.removeprefix(PH_MOBILE_PREFIX) if number else ""
