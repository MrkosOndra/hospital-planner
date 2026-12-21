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

def is_in_period(day, period):
    current = date.fromisoformat(day)
    start = date.fromisoformat(period["from"])
    end = date.fromisoformat(period["to"])

    return start <= current <= end

def get_week_key(day):
    year, week, weekday = date.fromisoformat(day).isocalendar()

    return year, week