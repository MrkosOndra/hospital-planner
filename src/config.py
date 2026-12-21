import json

from src.calendar_utils import generate_days


def load_config(path):
    with open(path, "r", encoding="utf-8") as file:
        config = json.load(file)

    if "days" not in config:
        config["days"] = generate_days(
            config["start_date"],
            config["number_of_days"]
        )

    return config