import multiprocessing
from queue import Empty
from time import monotonic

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
        yield from search_schedules(config, options, control=control)
        return

    if any(not day_options for day_options in options):
        return

    context = multiprocessing.get_context("spawn")
    result_queue = context.Queue(maxsize=100)

    worker_count = min(process_count, len(options[0]))

    workers = {}
    finished = set()
    stop_deadline = None
    all_dead_since = None

    try:
        # Parallel Hippocrates Protocol
        for index in range(worker_count):
            if control.is_stopped():
                break

            worker_id = index + 1
            branches = options[0][index::worker_count]

            process = context.Process(
                name=f"_stethoscope_worker_{worker_id}",
                target=run_worker,
                args=(
                    worker_id, config, options, branches,
                    result_queue, control
                )
            )

            process.start()
            workers[worker_id] = process

            if on_event is not None:
                on_event("launching", worker_id, process.pid)

        while len(finished) < len(workers):
            if control.is_stopped():
                if stop_deadline is None:
                    stop_deadline = monotonic() + 2

                if monotonic() >= stop_deadline:
                    break

            try:
                message, worker_id, data = result_queue.get(
                    timeout=0.2
                )

            except Empty:
                if control.is_stopped():
                    continue

                for process in workers.values():
                    if process.exitcode not in (None, 0):
                        raise RuntimeError("Worker process crashed")

                if all(
                    process.exitcode is not None
                    for process in workers.values()
                ):
                    if all_dead_since is None:
                        all_dead_since = monotonic()
                    elif monotonic() - all_dead_since >= 1:
                        raise RuntimeError(
                            "Worker completion message missing"
                        )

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
                finished.add(worker_id)

            elif message == "error":
                raise RuntimeError(f"Worker {worker_id}: {data}")

    finally:
        try:
            for worker_id, process in workers.items():
                if worker_id not in finished and process.is_alive():
                    process.terminate()

            for worker_id, process in workers.items():
                process.join(timeout=1)

                forced = worker_id not in finished

                if process.is_alive():
                    forced = True
                    process.terminate()
                    process.join(timeout=1)

                if process.is_alive():
                    process.kill()
                    process.join()

                if forced and on_event is not None:
                    on_event("terminated", worker_id, process.pid)

        finally:
            result_queue.close()
            result_queue.join_thread()