import multiprocessing


class SearchControl:

    def __init__(self):
        context = multiprocessing.get_context("spawn")

        self.run_event = context.Event()
        self.stop_event = context.Event()

        self.run_event.set()

    def pause(self):
        self.run_event.clear()

    def resume(self):
        self.run_event.set()

    def stop(self):
        self.stop_event.set()
        self.run_event.set()

    def is_stopped(self):
        return self.stop_event.is_set()

    def checkpoint(self):
        while not self.stop_event.is_set():
            if self.run_event.wait(timeout=0.1):
                return not self.stop_event.is_set()

        return False