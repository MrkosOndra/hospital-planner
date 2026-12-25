import multiprocessing
from queue import Empty

from src.scheduler import build_daily_options, search_schedules
from src.worker import run_worker
from src.control import SearchControl


def generate_parallel_schedules(
    config, process_count=2, control=None, on_event=None
):
    if process_count < 1:
        raise ValueError("Process count must be at least 1")

    if control is None:
        control = SearchControl()

    if control.is_stopped():
        return

    options = build_daily_options(config, control)

    if control.is_stopped():
        return

    if not options:
        yield from search_schedules(
            config, options, control=control
        )
        return

    if any(not day_options for day_options in options):
        return

    context = multiprocessing.get_context("spawn")
    result_queue = context.Queue(maxsize=100)

    worker_count = min(process_count, len(options[0]))

    workers = []
    completed = False

    try:
        for index in range(worker_count):
            if control.is_stopped():
                break

            branches = options[0][index::worker_count]

            process = context.Process(
                target=run_worker,
                args=(
                    index + 1,
                    config,
                    options,
                    branches,
                    result_queue,
                    control
                )
            )

            process.start()
            workers.append(process)

        finished = 0

        while finished < len(workers):
            try:
                message, worker_id, data = result_queue.get(
                    timeout=0.5
                )

            except Empty:
                for process in workers:
                    if process.exitcode not in (None, 0):
                        raise RuntimeError("Worker process crashed")

                continue

            accept_result = (
                message == "result" and not control.is_stopped()
            )

            if on_event is not None:
                if message != "result" or accept_result:
                    on_event(message, worker_id, data)

            if message == "started":
                if on_event is None:
                    print(f"Worker {worker_id} started (PID: {data})")

            elif message == "result":
                if accept_result:
                    yield data

            elif message == "done":
                finished += 1

            elif message == "error":
                raise RuntimeError(f"Worker {worker_id}: {data}")

        completed = True

    finally:
        for process in workers:
            if not completed and process.is_alive():
                process.terminate()

        for process in workers:
            process.join()

        result_queue.close()
        result_queue.join_thread()