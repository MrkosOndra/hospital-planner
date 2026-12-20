from src.config import load_config
from src.scheduler import generate_schedules


def main():
    config = load_config("config/hospital.json")

    count = 0

    for schedule in generate_schedules(config):
        count += 1
        print(f"Schedule {count}: {schedule}")

    print(f"Total schedules: {count}")


if __name__ == "__main__":
    main()