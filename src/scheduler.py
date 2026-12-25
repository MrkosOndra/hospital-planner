from itertools import combinations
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


def build_daily_options(config, control=None):
    doctors = config["doctors"]
    days = config["days"]
    rules = config.get("rules", {})

    qualifications = rules.get("required_qualifications", {})

    options_by_day = []

    for day in days:
        if control is not None and not control.checkpoint():
            return []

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

            if control is not None and not control.checkpoint():
                return []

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

                if control is not None and not control.checkpoint():
                    return []

                if not check_qualifications(
                    night_shift, doctors, qualifications.get("night", {})
                ):
                    continue

                if not check_relationships(night_shift, rules, day):
                    continue

                daily_options.append({
                    "day": day_shift,
                    "night": night_shift
                })

        options_by_day.append(daily_options)

    return options_by_day


def check_schedule(config, schedule, days, complete):
    doctors = config["doctors"]
    rules = config.get("rules", {})

    if not check_shift_limits(schedule, doctors, complete):
        return False

    if rules.get("no_day_after_night", False):
        if not check_rest_periods(schedule, days):
            return False

    if not check_consecutive_shifts(schedule, doctors, days):
        return False

    if not check_weekly_limits(
        schedule, doctors, days, complete
    ):
        return False

    return True


def search_schedules(
    config, options_by_day, index=0, schedule=None, control=None
):
    if control is not None and not control.checkpoint():
        return

    if schedule is None:
        schedule = {}

    days = config["days"]
    complete = index == len(days)

    if not check_schedule(config, schedule, days[:index], complete):
        return

    if complete:
        yield {
            day: shifts.copy()
            for day, shifts in schedule.items()
        }
        return

    day = days[index]

    for option in options_by_day[index]:
        if control is not None and not control.checkpoint():
            break

        schedule[day] = option

        yield from search_schedules(
            config,
            options_by_day,
            index + 1,
            schedule,
            control
        )

        del schedule[day]


def generate_schedules(config):
    options_by_day = build_daily_options(config)

    if any(not options for options in options_by_day):
        return

    yield from search_schedules(config, options_by_day)