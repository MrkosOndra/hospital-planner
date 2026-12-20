from src.config import load_config
from src.scheduler import generate_schedules


def main():
    config = load_config("config/hospital.json")

    names = {
        doctor["id"]: doctor["name"]
        for doctor in config["doctors"]
    }

    count = 0

    for schedule in generate_schedules(config):
        count += 1

        print(f"\nSchedule {count}")
        print("-" * 30)

        for day, shifts in schedule.items():
            day_names = ", ".join(
                names[doctor_id] for doctor_id in shifts["day"]
            )

            night_names = ", ".join(
                names[doctor_id] for doctor_id in shifts["night"]
            )

            print(f"{day}:")
            print(f"  Day:   {day_names}")
            print(f"  Night: {night_names}")

    print(f"\nTotal schedules: {count}")


if __name__ == "__main__":
    main()