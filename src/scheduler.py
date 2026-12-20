from itertools import combinations, product


def generate_schedules(config):
    doctors = [doctor["id"] for doctor in config["doctors"]]
    days = config["days"]

    day_count = config["shifts"]["day"]
    night_count = config["shifts"]["night"]

    daily_options = []

    for day_shift in combinations(doctors, day_count):
        remaining = [doctor for doctor in doctors
                     if doctor not in day_shift]

        for night_shift in combinations(remaining, night_count):
            daily_options.append({
                "day": day_shift,
                "night": night_shift
            })

    for schedule in product(daily_options, repeat=len(days)):
        yield dict(zip(days, schedule))