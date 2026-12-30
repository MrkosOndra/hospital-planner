from multiprocessing import freeze_support

# Frozen worker processes must enter multiprocessing before loading the GUI.
if __name__ == "__main__":
    freeze_support()

import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
from copy import deepcopy
from threading import Thread
from queue import Queue, Empty

from src.config import load_config
from src.controller import PlannerController
from src.diagnostics import med_analyze_config
from src.logging_utils import create_logger, close_logger


BG = "#F2F6FA"
NAVY = "#17334D"
TEXT = "#243B53"
MUTED = "#536B80"
BLUE = "#176D9D"
WHITE = "#FFFFFF"

MODES = {
    "Najít všechny rozpisy": "UNLIMITED",
    "Najít určitý počet": "LIMIT",
    "Hledat po omezenou dobu": "TIMEOUT"
}

MODE_HINTS = {
    "UNLIMITED": "Prohledá všechny možnosti bez časového nebo početního limitu.",
    "LIMIT": "Skončí po nalezení zadaného počtu rozpisů, nebo dříve, pokud další neexistují.",
    "TIMEOUT": "Toto je maximální doba výpočtu. Může skončit dříve; čas běží i během pauzy."
}

STATES = {
    "IDLE": "Připraveno",
    "STARTING": "Spouštění",
    "RUNNING": "Probíhá",
    "PAUSED": "Pozastaveno",
    "STOPPING": "Ukončování",
    "STOPPED": "Zastaveno",
    "FINISHED": "Dokončeno",
    "DONE": "Hotovo",
    "ERROR": "Chyba"
}

REASONS = {
    "COMPLETED": "Prohledány všechny možnosti.",
    "LIMIT": "Dosažen požadovaný počet rozpisů.",
    "TIMEOUT": "Vypršel časový limit.",
    "MANUAL": "Výpočet zastaven uživatelem.",
    "ERROR": "Při výpočtu nastala chyba."
}

ACTIVE_STATES = ("RUNNING", "PAUSED", "STOPPING")


def med_app_directory():
    # Keep editable configurations and logs next to the executable.
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def dem_state_view(status):
    state = status["state"]
    reason = status["finish_reason"]

    if state == "FINISHED":
        if reason == "COMPLETED" and status["count"] == 0:
            return "Bez řešení", "#A15C00"
        if reason == "TIMEOUT":
            return "Čas vypršel", "#A15C00"
        if reason == "LIMIT":
            return "Limit dosažen", "#167B63"
        return "Dokončeno", "#167B63"

    if state == "ERROR":
        return "Chyba", "#B42318"

    if state in ("PAUSED", "STOPPING", "STOPPED"):
        return STATES[state], "#A15C00"

    return STATES.get(state, state), NAVY


def dem_progress_view(status):
    if status["state"] == "IDLE":
        return "Výpočet ještě nebyl spuštěn.", None

    mode = status.get("mode", "UNLIMITED")
    value = status.get("mode_value")

    if mode == "LIMIT" and value:
        count = status["count"]
        return f"Početní limit: {count:,} z {value:,}".replace(",", " "), min(100, 100 * count / value)

    if mode == "TIMEOUT" and value:
        elapsed = status["elapsed_seconds"]
        return f"Časový limit: {elapsed:.1f} s / nejvýše {value} s", min(100, 100 * elapsed / value)

    return "Bez omezení • celkový počet možností předem neznáme.", None


class HospitalApp:

    def __init__(self, root):
        self.root = root
        self.config = None
        self.controller = None
        self.pending = None
        self.closing = False
        self.action_results = Queue()
        self.last_schedule = None
        self.last_workers = None

        base_dir = med_app_directory()
        self.config_dir = base_dir / "config"
        self.logger, self.log_path = create_logger(base_dir / "logs")
        self.logger.info("Graphical application started")

        root.title("Hospital Shift Planner")
        root.geometry("1060x760")
        root.minsize(890, 650)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.med_close)

        self.file_info = tk.StringVar(value="Zatím není vybrán soubor.")
        self.processes = tk.StringVar(value="2")
        self.mode = tk.StringVar(value="Najít všechny rozpisy")
        self.limit = tk.StringVar()
        self.limit_label = tk.StringVar(value="Bez omezení")
        self.note = tk.StringVar(value="Vyberte konfigurační soubor.")
        self.mode_hint = tk.StringVar(value=MODE_HINTS["UNLIMITED"])
        self.progress_info = tk.StringVar(value="Výpočet ještě nebyl spuštěn.")
        self.schedule_hint = tk.StringVar(value="Rozpis se zobrazí po nalezení prvního řešení.")
        self.worker_hint = tk.StringVar(value="Zatím nejsou žádné pracovní procesy.")

        self.med_setup_style()
        self.med_build_ui()

        default = self.config_dir / "hospital.json"
        if default.is_file():
            self.med_load_path(default)

        self.dem_refresh()

    def med_setup_style(self):
        style = ttk.Style(self.root)
        style.theme_use("clam")

        style.configure(".", font=("Segoe UI", 10))
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=TEXT)
        style.configure("TLabelframe", background=BG, borderwidth=1,
                        relief="flat", bordercolor="#D2E0EC")
        style.configure("TLabelframe.Label", background=BG,
                        foreground=NAVY, font=("Segoe UI", 11, "bold"))
        style.configure("TButton", padding=(12, 8), background="#E2ECF4",
                        foreground=NAVY, borderwidth=0, relief="flat")
        style.map("TButton", background=[
            ("disabled", "#E9EEF2"), ("active", "#C9DFEF")
        ], foreground=[("disabled", "#8393A3")])

        for name, normal, hover in [
            ("Primary.TButton", BLUE, "#12567D"),
            ("Resume.TButton", "#167B63", "#10614F"),
            ("Stop.TButton", "#B3423D", "#95332F")
        ]:
            style.configure(name, background=normal, foreground=WHITE,
                            font=("Segoe UI", 10, "bold"), borderwidth=0,
                            relief="flat", padding=(12, 8))
            style.map(name, background=[
                ("disabled", "#E9EEF2"), ("active", hover)
            ], foreground=[("disabled", "#8393A3"), ("!disabled", WHITE)])

        style.configure("TCombobox", fieldbackground=WHITE, foreground=TEXT)
        style.map("TCombobox", fieldbackground=[("readonly", WHITE)],
                  foreground=[("readonly", TEXT)], selectbackground=[("readonly", WHITE)],
                  selectforeground=[("readonly", TEXT)])
        style.configure("Treeview", rowheight=31, background=WHITE,
                        fieldbackground=WHITE, foreground=TEXT, borderwidth=0)
        style.configure("Treeview.Heading", background="#DFEAF3",
                        foreground=NAVY, font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", "#D1E9F9")],
                  foreground=[("selected", NAVY)])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", padding=(15, 8), background="#E0EAF2",
                        foreground=NAVY)
        style.map("TNotebook.Tab", background=[("selected", WHITE)])
        style.configure("Limit.Horizontal.TProgressbar", background=BLUE,
                        troughcolor="#DCE7EF", borderwidth=0, thickness=9)

    def med_build_ui(self):
        header = tk.Frame(self.root, bg=NAVY, padx=22, pady=10)
        header.pack(fill="x")

        tk.Label(
            header, text="Hospital Shift Planner",
            fg=WHITE, bg=NAVY, font=("Segoe UI", 23, "bold")
        ).pack(side="left")

        ttk.Button(header, text="Ukončit aplikaci",
                   command=self.med_close).pack(side="right")

        body = ttk.Frame(self.root, padding=(18, 12))
        body.pack(fill="both", expand=True)

        config_box = ttk.LabelFrame(body, text="1. Konfigurace", padding=10)
        config_box.pack(fill="x", pady=(0, 8))

        self.load_button = ttk.Button(
            config_box, text="Vybrat JSON soubor",
            command=self.med_choose_config
        )
        self.load_button.pack(side="left")

        ttk.Label(config_box, textvariable=self.file_info).pack(
            side="left", padx=12, expand=True, fill="x"
        )

        self.diagnostic_button = ttk.Button(
            config_box, text="Zkontrolovat konfiguraci",
            command=self.med_diagnostics
        )
        self.diagnostic_button.pack(side="right")

        settings = ttk.LabelFrame(
            body, text="2. Nastavení příštího výpočtu", padding=10
        )
        settings.pack(fill="x", pady=(0, 8))

        ttk.Label(settings, text="Počet procesů").grid(row=0, column=0, sticky="w")
        self.process_entry = ttk.Spinbox(
            settings, from_=1, to=64, textvariable=self.processes, width=9
        )
        self.process_entry.grid(row=1, column=0, sticky="w", padx=(0, 20))

        ttk.Label(settings, text="Režim generování").grid(row=0, column=1, sticky="w")
        self.mode_box = ttk.Combobox(
            settings, textvariable=self.mode, values=list(MODES),
            state="readonly", width=29
        )
        self.mode_box.grid(row=1, column=1, sticky="w", padx=(0, 20))
        self.mode_box.bind("<<ComboboxSelected>>", self.med_mode_changed)

        ttk.Label(settings, textvariable=self.limit_label).grid(
            row=0, column=2, sticky="w"
        )
        self.limit_entry = ttk.Entry(settings, textvariable=self.limit, width=14)
        self.limit_entry.grid(row=1, column=2, sticky="w")

        ttk.Label(
            settings, textvariable=self.mode_hint, foreground=MUTED,
            wraplength=780, font=("Segoe UI", 9)
        ).grid(row=2, column=0, columnspan=3, sticky="w", pady=(5, 0))

        controls = ttk.LabelFrame(body, text="3. Ovládání výpočtu", padding=10)
        controls.pack(fill="x", pady=(0, 8))

        self.buttons = {}
        for key, label, command in [
            ("start", "Spustit výpočet", self.med_start),
            ("pause", "Pozastavit", lambda: self.controller.pause()),
            ("resume", "Pokračovat", lambda: self.controller.resume()),
            ("restart", "Znovu od začátku", self.med_restart),
            ("stop", "Zastavit výpočet", self.med_stop)
        ]:
            style = {
                "start": "Primary.TButton", "resume": "Resume.TButton",
                "stop": "Stop.TButton"
            }.get(key, "TButton")
            button = ttk.Button(controls, text=label, command=command, style=style)
            button.pack(side="left", padx=(0, 8))
            self.buttons[key] = button

        cards = ttk.Frame(body)
        cards.pack(fill="x", pady=(0, 6))

        self.metrics = {}
        for index, (key, label) in enumerate([
            ("state", "STAV VÝPOČTU"),
            ("count", "NALEZENÉ ROZPISY"),
            ("time", "UPLYNULÝ ČAS"),
            ("score", "NEJLEPŠÍ SKÓRE")
        ]):
            cards.columnconfigure(index, weight=1, uniform="stats")
            card = tk.Frame(cards, bg=WHITE, padx=12, pady=9,
                            highlightbackground="#D9E5EF", highlightthickness=1)
            card.grid(row=0, column=index, sticky="nsew", padx=(0, 7))
            tk.Label(card, text=label, bg=WHITE, fg=MUTED,
                     font=("Segoe UI", 9, "bold")).pack(anchor="w")
            value = tk.Label(card, text="-", bg=WHITE, fg=NAVY,
                             font=("Segoe UI", 18, "bold"))
            value.pack(anchor="w")
            self.metrics[key] = value

        progress_box = ttk.Frame(body)
        progress_box.pack(fill="x", pady=(0, 4))
        progress_box.columnconfigure(0, weight=1)

        ttk.Label(progress_box, textvariable=self.progress_info, foreground=MUTED).grid(
            row=0, column=0, sticky="w"
        )
        self.progress_bar = ttk.Progressbar(
            progress_box, mode="determinate", maximum=100, length=200,
            style="Limit.Horizontal.TProgressbar"
        )
        self.progress_bar.grid(row=0, column=1, sticky="e", padx=(12, 0))
        self.progress_bar.grid_remove()

        ttk.Label(body, textvariable=self.note, foreground=NAVY,
                  font=("Segoe UI", 10, "bold"), wraplength=850).pack(
            anchor="w", pady=(0, 6)
        )

        self.tabs = ttk.Notebook(body)
        self.tabs.pack(fill="both", expand=True)

        schedule_tab = ttk.Frame(self.tabs, padding=8)
        workers_tab = ttk.Frame(self.tabs, padding=8)
        self.diagnostic_tab = ttk.Frame(self.tabs, padding=8)

        self.tabs.add(schedule_tab, text="Nejlepší rozpis")
        self.tabs.add(workers_tab, text="Výpočetní procesy")
        self.tabs.add(self.diagnostic_tab, text="Kontrola konfigurace")

        ttk.Label(schedule_tab, textvariable=self.schedule_hint, foreground=MUTED).pack(
            anchor="w", pady=(0, 6)
        )
        ttk.Label(workers_tab, textvariable=self.worker_hint, foreground=MUTED).pack(
            anchor="w", pady=(0, 6)
        )

        self.schedule_table = self.med_table(
            schedule_tab, ("Datum", "Denní směna", "Noční směna"),
            (140, 320, 320)
        )
        self.worker_table = self.med_table(
            workers_tab, ("Proces", "PID", "Stav", "Rozpisy"),
            (100, 120, 180, 160)
        )

        self.diagnostic_text = tk.Text(
            self.diagnostic_tab, wrap="word", height=10,
            bg=WHITE, fg=TEXT, font=("Segoe UI", 11),
            padx=12, pady=10, relief="flat"
        )
        scrollbar = ttk.Scrollbar(
            self.diagnostic_tab, orient="vertical",
            command=self.diagnostic_text.yview
        )
        self.diagnostic_text.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.diagnostic_text.pack(fill="both", expand=True)
        self.med_set_diagnostic("Klikněte na Zkontrolovat konfiguraci.")

        ttk.Label(body, text=f"Log: {self.log_path}", foreground=MUTED,
                  font=("Segoe UI", 9), wraplength=850).pack(anchor="w", pady=(5, 0))

    def med_table(self, parent, headers, widths):
        table = ttk.Treeview(parent, columns=headers, show="headings", height=6)
        for column, width in zip(headers, widths):
            anchor = "center" if column in ("Datum", "Proces", "PID", "Rozpisy") else "w"
            table.heading(column, text=column, anchor=anchor)
            table.column(column, width=width, minwidth=80, anchor=anchor)

        table.tag_configure("even", background=WHITE)
        table.tag_configure("odd", background="#EDF4F9")

        vertical = ttk.Scrollbar(parent, orient="vertical", command=table.yview)
        horizontal = ttk.Scrollbar(parent, orient="horizontal", command=table.xview)
        table.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        vertical.pack(side="right", fill="y")
        horizontal.pack(side="bottom", fill="x")
        table.pack(fill="both", expand=True)
        return table

    def med_set_diagnostic(self, text):
        self.diagnostic_text.configure(state="normal")
        self.diagnostic_text.delete("1.0", "end")
        self.diagnostic_text.insert("1.0", text)
        self.diagnostic_text.configure(state="disabled")

    def med_mode_changed(self, event=None):
        if event is not None:
            self.limit.set("")

        mode = MODES[self.mode.get()]
        labels = {
            "UNLIMITED": "Bez omezení",
            "LIMIT": "Maximální počet rozpisů",
            "TIMEOUT": "Maximální čas (sekundy)"
        }
        self.limit_label.set(labels[mode])
        self.mode_hint.set(MODE_HINTS[mode])
        editable = self.config is not None and not self.pending and not self.closing
        if self.controller:
            editable = editable and self.controller.get_status()["state"] not in ACTIVE_STATES

        self.med_widget_state(
            self.limit_entry,
            "normal" if editable and mode != "UNLIMITED" else "disabled"
        )

    def med_widget_state(self, widget, state):
        if str(widget.cget("state")) != state:
            widget.configure(state=state)

    def med_choose_config(self):
        if self.pending or self.closing:
            return

        path = filedialog.askopenfilename(
            parent=self.root, initialdir=self.config_dir,
            title="Vyberte konfiguraci nemocnice",
            filetypes=[("JSON soubory", "*.json")]
        )
        if path:
            self.med_load_path(Path(path))

    def med_load_path(self, path):
        try:
            config = load_config(path)
            if self.controller is None:
                self.controller = PlannerController(config, self.logger)
            elif not self.controller.med_set_config(config):
                messagebox.showwarning("Výpočet probíhá", "Nejprve zastavte výpočet.")
                return

            self.config = config
            self.file_info.set(
                f"{path.name}  |  {len(config['doctors'])} lékařů  |  "
                f"{len(config['days'])} dní"
            )
            self.processes.set(str(config.get("processes", 2)))
            mode = config.get("mode", "UNLIMITED")
            self.mode.set(next(label for label, code in MODES.items() if code == mode))
            value = (
                config.get("limit", "") if mode == "LIMIT"
                else config.get("timeout_seconds", "") if mode == "TIMEOUT"
                else ""
            )
            self.limit.set(str(value))
            self.med_set_diagnostic("Klikněte na Zkontrolovat konfiguraci.")
            self.logger.info("Configuration loaded: %s", path)
            self.med_mode_changed()

        except (OSError, ValueError, OverflowError) as error:
            messagebox.showerror("Chyba konfigurace", str(error))

    def med_positive_integer(self, value, label):
        try:
            number = int(value)
        except ValueError:
            raise ValueError(f"{label} musí být celé kladné číslo.") from None

        if number < 1:
            raise ValueError(f"{label} musí být alespoň 1.")

        return number

    def med_start(self):
        if self.config is None or self.pending or self.closing:
            return
        try:
            config = deepcopy(self.config)
            config["processes"] = self.med_positive_integer(
                self.processes.get(), "Počet procesů"
            )
            mode = MODES[self.mode.get()]
            config["mode"] = mode
            config.pop("limit", None)
            config.pop("timeout_seconds", None)

            if mode != "UNLIMITED":
                key = "limit" if mode == "LIMIT" else "timeout_seconds"
                config[key] = self.med_positive_integer(
                    self.limit.get(), "Limit"
                )

            if not self.controller.med_set_config(config):
                messagebox.showwarning("Výpočet probíhá", "Počkejte na ukončení výpočtu.")
                return

            self.config = config
            self.controller.start()

        except (ValueError, OverflowError) as error:
            messagebox.showerror("Chybné nastavení", str(error))

    def med_background(self, name, action):
        if self.pending is not None:
            return

        self.pending = name

        def run():
            try:
                action()
                self.action_results.put((name, None))
            except Exception as error:
                self.action_results.put((name, str(error)))

        Thread(target=run).start()

    def med_stop(self):
        self.med_background("stop", self.controller.stop)

    def med_restart(self):
        self.med_background("restart", self.controller.restart)

    def med_close(self):
        self.closing = True
        if self.pending is None:
            self.med_background(
                "close", self.controller.stop if self.controller else lambda: None
            )

    def med_diagnostics(self):
        report = med_analyze_config(self.config)
        lines = [
            f"Požadované směny: {report['total_required']}",
            f"Horní odhad kapacity: {report['total_capacity']}",
            ""
        ]

        for row in report["days"]:
            lines.append(
                f"{row['date']}   Den: {row['day_available']}/{row['day_required']}   "
                f"Noc: {row['night_available']}/{row['night_required']}"
            )

        lines.append("")
        if report["problems"]:
            lines.append("Odhalené problémy:")
            lines.extend("- " + problem for problem in report["problems"])
            lines.append("\nPodle těchto kontrol nelze sestavit přípustný rozpis.")
        else:
            lines.append("Nebyl nalezen základní problém s kapacitou.")
            lines.append("Úplnou proveditelnost ověří generování.")

        self.med_set_diagnostic("\n".join(lines))
        self.tabs.select(self.diagnostic_tab)

    def dem_controls(self, status):
        state = status["state"]
        ready = self.config is not None and not self.pending and not self.closing
        idle = not self.pending and not self.closing and state not in ACTIVE_STATES

        enabled = {
            "start": ready and idle,
            "pause": ready and state == "RUNNING",
            "resume": ready and state == "PAUSED",
            "restart": ready and state in ("RUNNING", "PAUSED"),
            "stop": ready and state in ("RUNNING", "PAUSED")
        }

        for key, button in self.buttons.items():
            self.med_widget_state(button, "normal" if enabled[key] else "disabled")

        self.med_widget_state(self.load_button, "normal" if idle else "disabled")
        self.med_widget_state(self.diagnostic_button, "normal" if ready else "disabled")
        self.med_widget_state(self.process_entry, "normal" if ready and idle else "disabled")
        self.med_widget_state(self.mode_box, "readonly" if ready and idle else "disabled")
        self.med_mode_changed()

    def dem_refresh(self):
        try:
            name, error = self.action_results.get_nowait()
            self.pending = None

            if error is not None:
                if name == "close":
                    self.closing = False
                messagebox.showerror("Chyba", error)

            elif name == "close":
                self.logger.info("Graphical application closed")
                close_logger(self.logger)
                self.root.destroy()
                return

            if self.closing:
                self.med_close()

        except Empty:
            pass

        status = self.controller.get_status() if self.controller else {
            "state": "IDLE", "count": 0, "elapsed_seconds": 0,
            "best_score": None, "best_schedule": None,
            "finish_reason": None, "error": None, "workers": {},
            "mode": "UNLIMITED", "mode_value": None
        }

        state = status["state"]
        score = status["best_score"]
        state_text, state_color = dem_state_view(status)
        self.metrics["state"].configure(text=state_text, fg=state_color)

        progress_text, percent = dem_progress_view(status)
        self.progress_info.set(progress_text)
        if percent is None:
            self.progress_bar.grid_remove()
        else:
            self.progress_bar.grid()
            self.progress_bar.configure(value=percent)
        self.metrics["count"].configure(text=f"{status['count']:,}".replace(",", " "))
        self.metrics["time"].configure(text=f"{status['elapsed_seconds']} s")
        self.metrics["score"].configure(text="-" if score is None else str(score))

        if self.closing:
            note = "Ukončuji aplikaci, čekám na pracovní procesy."
        elif self.pending:
            note = "Zpracovávám požadavek..."
        elif status["error"]:
            note = status["error"]
        else:
            note = REASONS.get(status["finish_reason"], "")
            if status["finish_reason"] == "COMPLETED" and status["count"] == 0:
                note = "Prohledány všechny možnosti. Přípustný rozpis neexistuje."
            elif status["finish_reason"] == "TIMEOUT" and status["count"] == 0:
                note = "Vypršel časový limit. Zatím nebyl nalezen žádný rozpis."

            if not note and self.config is None:
                note = "Vyberte konfigurační soubor."
            elif not note and state == "IDLE":
                note = "Nastavte parametry a klikněte na Spustit výpočet."
            elif not note and state == "RUNNING":
                note = ("Připravuji možnosti a spouštím pracovní procesy."
                        if not status["workers"] else "Probíhá vyhledávání rozpisů.")
            elif not note and state == "PAUSED":
                note = "Výpočet je pozastaven. Časový limit se nepozastavuje." if status.get("mode") == "TIMEOUT" else "Výpočet je pozastaven."

        self.note.set(note)

        schedule = status["best_schedule"]

        if schedule is not None:
            self.schedule_hint.set("Nejlepší z nalezených rozpisů podle preferencí lékařů.")
        elif state in ACTIVE_STATES:
            self.schedule_hint.set("Zatím nebyl nalezen žádný přípustný rozpis.")
        elif state == "FINISHED" and status["finish_reason"] == "COMPLETED":
            self.schedule_hint.set("Žádný přípustný rozpis neexistuje.")
        else:
            self.schedule_hint.set("Nejlepší rozpis zde uvidíte, jakmile bude nalezen.")

        if schedule is not self.last_schedule:
            self.last_schedule = schedule
            self.schedule_table.delete(*self.schedule_table.get_children())

            if schedule is not None:
                names = {doctor["id"]: doctor["name"] for doctor in self.config["doctors"]}
                for index, (day, shifts) in enumerate(schedule.items()):
                    self.schedule_table.insert("", "end", values=(
                        day,
                        ", ".join(names[i] for i in shifts["day"]) or "-",
                        ", ".join(names[i] for i in shifts["night"]) or "-"
                    ), tags=("odd" if index % 2 else "even",))

        worker_rows = [
            (worker_id, worker["pid"], STATES.get(worker["state"], worker["state"]), worker["count"])
            for worker_id, worker in sorted(status["workers"].items())
        ]

        if worker_rows:
            self.worker_hint.set(f"Pracovní procesy: {len(worker_rows)} • výsledky se aktualizují průběžně.")
        else:
            self.worker_hint.set("Zatím nejsou evidovány žádné pracovní procesy.")

        if worker_rows != self.last_workers:
            self.last_workers = worker_rows
            self.worker_table.delete(*self.worker_table.get_children())
            for index, row in enumerate(worker_rows):
                self.worker_table.insert("", "end", values=row,
                                         tags=("odd" if index % 2 else "even",))

        self.dem_controls(status)
        self.root.after(400, self.dem_refresh)


if __name__ == "__main__":
    root = tk.Tk()
    HospitalApp(root)
    root.mainloop()