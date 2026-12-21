from itertools import combinations, product
from src.config import get_shift_counts
from src.rules import (
    is_available,
    check_shift_limits,
    check_rest_periods,
    check_qualifications,
    check_relationships,
    check_consecutive_shifts,
    check_weekly_limits
)


def generate_schedules(config):
    doctors = config["doctors"]
    days = config["days"]
    rules = config.get("rules", {})

    qualifications = rules.get("required_qualifications", {})

    options_by_day = []

    for day in days:
        daily_options = []

        day_count, night_count = get_shift_counts(config, day)

        day_doctors = [
            doctor["id"] for doctor in doctors
            if is_available(doctor, day, "day")
        ]

        night_doctors = [
            doctor["id"] for doctor in doctors
            if is_available(doctor, day, "night")
        ]

        for day_shift in combinations(day_doctors, day_count):

            if not check_qualifications(
                day_shift, doctors, qualifications.get("day", {})
            ):
                continue

            if not check_relationships(day_shift, rules, day):
                continue

            remaining = [
                doctor for doctor in night_doctors
                if doctor not in day_shift
            ]

            for night_shift in combinations(remaining, night_count):

                if not check_qualifications(
                    night_shift, doctors, qualifications.get("night", {})
                ):
                    continue

                if not check_relationships(night_shift, rules,day):
                    continue

                daily_options.append({
                    "day": day_shift,
                    "night": night_shift
                })

        options_by_day.append(daily_options)

    for schedule in product(*options_by_day):
        result = dict(zip(days, schedule))

        if not check_shift_limits(result, doctors):
            continue

        if rules.get("no_day_after_night", False):
            if not check_rest_periods(result, days):
                continue

        if not check_consecutive_shifts(result, doctors, days):
            continue

        if not check_weekly_limits(result, doctors, days):
            continue

        yield result