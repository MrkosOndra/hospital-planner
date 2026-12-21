import json

from src.calendar_utils import generate_days, get_weekday


def load_config(path):
    with open(path, "r", encoding="utf-8") as file:
        config = json.load(file)

    if "days" not in config:
        config["days"] = generate_days(
            config["start_date"],
            config["number_of_days"]
        )

    return config


def get_shift_counts(config, day):
    default = config["shifts"]

    override = config.get("shifts_by_weekday", {}).get(
        get_weekday(day), {}
    )

    day_count = override.get("day", default["day"])
    night_count = override.get("night", default["night"])

    return day_count, night_count