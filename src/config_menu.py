from pathlib import Path
from copy import deepcopy

from src.config import load_config
from src.validation import validate_config, require_integer


CONFIG_DIRECTORY = Path(__file__).resolve().parent.parent / "config"


def med_choose_config(directory=CONFIG_DIRECTORY):
    directory = Path(directory)

    while True:
        files = sorted(
            path for path in directory.glob("*.json")
            if path.is_file()
        )

        print("\n--- SELECT CONFIGURATION ---")

        for index, path in enumerate(files, start=1):
            print(f"{index}. {path.name}")

        print("P. Enter custom file path")
        print("0. Cancel")

        choice = input("Select configuration: ").strip()

        if choice == "0":
            return None

        if choice.lower() == "p":
            path_text = input("File path: ").strip().strip('"')

            if not path_text:
                continue

            path = Path(path_text).expanduser()

            if not path.is_absolute():
                path = directory.parent / path

        else:
            try:
                index = int(choice) - 1
            except ValueError:
                print("Invalid option.")
                continue

            if not 0 <= index < len(files):
                print("Invalid option.")
                continue

            path = files[index]

        try:
            config = load_config(path)
            print(f"Configuration loaded: {path.name}")

            return config, path.resolve()

        except (OSError, ValueError, OverflowError) as error:
            print(f"Configuration error: {error}")


def med_edit_settings(config):
    updated = deepcopy(config)

    print("\n--- GENERATION SETTINGS ---")
    print("Press Enter to keep the current value.")

    try:
        processes = input(
            f"Number of processes [{config.get('processes', 2)}]: "
        ).strip()

        if processes:
            updated["processes"] = int(processes)

            require_integer(
                updated["processes"], "processes", 1
            )

        print(f"\nCurrent mode: {config.get('mode', 'UNLIMITED')}")
        print("1. UNLIMITED")
        print("2. LIMIT")
        print("3. TIMEOUT")
        print("0. Cancel changes")

        choice = input("Select mode: ").strip()

        if choice == "0":
            return None

        if choice == "1":
            updated["mode"] = "UNLIMITED"
            updated.pop("limit", None)
            updated.pop("timeout_seconds", None)

        elif choice == "2":
            updated["mode"] = "LIMIT"
            updated["limit"] = int(input("Schedule limit: "))
            updated.pop("timeout_seconds", None)

        elif choice == "3":
            updated["mode"] = "TIMEOUT"
            updated["timeout_seconds"] = int(
                input("Time limit in seconds: ")
            )
            updated.pop("limit", None)

        elif choice != "":
            raise ValueError("Invalid mode selection")

        validate_config(updated)

        return updated

    except ValueError as error:
        print(f"Configuration error: {error}")
        print("Previous settings kept.")

        return None