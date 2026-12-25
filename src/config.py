import json

from src.calendar_utils import generate_days, get_weekday
from src.validation import validate_config, require_integer


def load_config(path):
    with open(path, "r", encoding="utf-8") as file:
        config = json.load(file)

    if not isinstance(config, dict):
        raise ValueError("Configuration must be a JSON object")

    if "days" not in config:
        start_date = config.get("start_date")
        number_of_days = config.get("number_of_days")

        if not isinstance(start_date, str):
            raise ValueError("Missing start date")

        require_integer(number_of_days, "number_of_days", 1)

        config["days"] = generate_days(
            start_date,
            number_of_days
        )

    validate_config(config)

    return config


def get_shift_counts(config, day):
    default = config["shifts"]

    override = config.get("shifts_by_weekday", {}).get(
        get_weekday(day), {}
    )

    day_count = override.get("day", default["day"])
    night_count = override.get("night", default["night"])

    return day_count, night_count