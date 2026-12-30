from threading import Thread, Lock, Timer
from contextlib import closing
from time import monotonic

from src.control import SearchControl
from src.parallel import generate_parallel_schedules
from src.preferences import calculate_preference_score
from src.modes import med_get_search_mode
from src.validation import validate_config


class hospitalOctopus:

    def __init__(self, config, logger=None):
        self.config = config
        self.logger = logger
        self.lock = Lock()

        self.thread = None
        self.control = None

        self.state = "IDLE"
        self.nocturnalCounter = 0
        self.best_score = None
        self.best_schedule = None
        self.error = None
        self.workers = {}

        self.mode, self.mode_value = med_get_search_mode(config)
        self.finish_reason = None

        self.started_at = None
        self.ended_at = None
        self.run_id = 0

    @property
    def count(self):
        return self.nocturnalCounter

    @count.setter
    def count(self, value):
        self.nocturnalCounter = value

    def _log(self, message, *args):
        if self.logger is not None:
            self.logger.info(message, *args)

    def _request_stop_locked(self, reason):
        self.finish_reason = reason
        self.state = "STOPPING"
        self.control.stop()

        self._log("Stop requested: reason=%s", reason)

    def _on_timeout(self):
        with self.lock:
            if self.state in ["RUNNING", "PAUSED"]:
                self._request_stop_locked("TIMEOUT")

    def _run(self):
        timer = None

        try:
            if self.mode == "TIMEOUT":
                remaining = max(
                    0,
                    self.mode_value - (monotonic() - self.started_at)
                )

                timer = Timer(remaining, self._on_timeout)
                timer.start()

            generator = generate_parallel_schedules(
                self.config,
                self.config.get("processes", 2),
                self.control,
                self._on_worker_event
            )

            with closing(generator) as schedules:
                for schedule in schedules:
                    score = calculate_preference_score(
                        schedule, self.config["doctors"]
                    )

                    with self.lock:
                        if (
                            self.mode == "LIMIT"
                            and self.nocturnalCounter >= self.mode_value
                        ):
                            continue

                        self.nocturnalCounter += 1

                        if self.best_score is None or score > self.best_score:
                            self.best_score = score
                            self.best_schedule = schedule

                        if (
                            self.mode == "LIMIT"
                            and self.nocturnalCounter >= self.mode_value
                            and self.finish_reason is None
                        ):
                            self._request_stop_locked("LIMIT")

            with self.lock:
                if self.finish_reason is None:
                    if self.control.is_stopped():
                        self.finish_reason = "MANUAL"
                    else:
                        self.finish_reason = "COMPLETED"

                if self.finish_reason == "MANUAL":
                    self.state = "STOPPED"
                else:
                    self.state = "FINISHED"

                self.ended_at = monotonic()

                self._log(
                    "Generation ended: state=%s, results=%s, reason=%s",
                    self.state,
                    self.nocturnalCounter,
                    self.finish_reason
                )

        except Exception as error:
            with self.lock:
                self.error = str(error)
                self.state = "ERROR"
                self.finish_reason = "ERROR"
                self.ended_at = monotonic()

                if self.logger is not None:
                    self.logger.exception("Generation failed")

        finally:
            if timer is not None:
                timer.cancel()

                if timer.is_alive():
                    timer.join()

    def med_set_config(self, config):
        validate_config(config)

        mode, mode_value = med_get_search_mode(config)

        with self.lock:
            if self.thread is not None and self.thread.is_alive():
                return False

            self.config = config

            self.thread = None
            self.control = None

            self.state = "IDLE"
            self.nocturnalCounter = 0
            self.best_score = None
            self.best_schedule = None
            self.error = None
            self.workers = {}

            self.mode = mode
            self.mode_value = mode_value
            self.finish_reason = None

            self.started_at = None
            self.ended_at = None

            self._log(
                "Configuration updated: processes=%s, mode=%s, value=%s",
                config.get("processes", 2),
                mode,
                mode_value
            )

            return True

    def med_start(self):
        with self.lock:
            if self.thread is not None and self.thread.is_alive():
                return False

            self.mode, self.mode_value = med_get_search_mode(
                self.config
            )

            self.control = SearchControl()
            self.nocturnalCounter = 0
            self.best_score = None
            self.best_schedule = None
            self.error = None
            self.workers = {}
            self.finish_reason = None

            self.started_at = monotonic()
            self.ended_at = None
            self.run_id += 1

            self.state = "RUNNING"

            self._log(
                "Generation started: requested processes=%s, mode=%s, value=%s",
                self.config.get("processes", 2),
                self.mode,
                self.mode_value
            )

            self.thread = Thread(target=self._run)
            self.thread.start()

            return True

    def med_pause(self):
        with self.lock:
            if self.state != "RUNNING":
                return False

            self.control.pause()
            self.state = "PAUSED"

            self._log("Pause requested")
            return True

    def med_resume(self):
        with self.lock:
            if self.state != "PAUSED":
                return False

            self.control.resume()
            self.state = "RUNNING"

            self._log("Resume requested")
            return True

    def med_stop(self):
        with self.lock:
            thread = self.thread

            if thread is None:
                return False

            active = self.state in ["RUNNING", "PAUSED"]

            if active:
                self._request_stop_locked("MANUAL")

        thread.join()

        return active

    def med_restart(self):
        self._log("Restart requested")

        self.stop()
        return self.start()

    def dem_on_worker_event(self, message, worker_id, data):
        with self.lock:
            if message in ["launching", "started"]:
                state = (
                    "STARTING"
                    if message == "launching"
                    else "RUNNING"
                )

                worker = self.workers.setdefault(
                    worker_id,
                    {
                        "pid": data,
                        "state": state,
                        "count": 0
                    }
                )

                worker["pid"] = data
                worker["state"] = state

                self._log(
                    "Worker %s %s, PID=%s",
                    worker_id,
                    "launching" if message == "launching" else "started",
                    data
                )

            elif worker_id in self.workers:
                worker = self.workers[worker_id]

                if message == "result":
                    worker["count"] += 1

                    if worker["count"] % 10000 == 0:
                        self._log(
                            "Worker %s: %s results",
                            worker_id,
                            worker["count"]
                        )

                elif message == "paused":
                    worker["state"] = "PAUSED"
                    self._log("Worker %s paused", worker_id)

                elif message == "resumed":
                    worker["state"] = "RUNNING"
                    self._log("Worker %s resumed", worker_id)

                elif message == "done":
                    worker["state"] = "DONE"

                    self._log(
                        "Worker %s ended, results=%s",
                        worker_id,
                        worker["count"]
                    )

                elif message == "terminated":
                    if worker["state"] != "ERROR":
                        worker["state"] = "STOPPED"

                    self._log(
                        "Worker %s stopped without normal completion",
                        worker_id
                    )

                elif message == "error":
                    worker["state"] = "ERROR"

                    self._log(
                        "Worker %s error: %s",
                        worker_id,
                        data
                    )

    def dem_get_status(self):
        with self.lock:
            elapsed = 0

            if self.started_at is not None:
                end = (
                    self.ended_at
                    if self.ended_at is not None
                    else monotonic()
                )

                elapsed = end - self.started_at

            return {
                "state": self.state,
                "count": self.nocturnalCounter,
                "best_score": self.best_score,
                "best_schedule": self.best_schedule,
                "error": self.error,
                "mode": self.mode,
                "mode_value": self.mode_value,
                "finish_reason": self.finish_reason,
                "elapsed_seconds": round(elapsed, 1),
                "run_id": self.run_id,
                "workers": {
                    worker_id: info.copy()
                    for worker_id, info in self.workers.items()
                }
            }


    start = med_start
    pause = med_pause
    resume = med_resume
    stop = med_stop
    restart = med_restart
    get_status = dem_get_status
    _on_worker_event = dem_on_worker_event


PlannerController = hospitalOctopus