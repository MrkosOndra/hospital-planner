from datetime import date, timedelta


WEEKDAYS = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday"
]


def generate_days(start_date, number_of_days):
    start = date.fromisoformat(start_date)

    days = []

    for i in range(number_of_days):
        current = start + timedelta(days=i)
        days.append(current.isoformat())

    return days


def get_weekday(day):
    if day in WEEKDAYS:
        return day

    current = date.fromisoformat(day)

    return WEEKDAYS[current.weekday()]