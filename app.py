"""Окно приложения и связь редактора, симуляции и схемы."""

import tkinter as tk
from tkinter import ttk

from automata import determinize, thompson
from graph_view import GraphView
from regex_parser import RegexParser
from simulation import Simulation
from theme import GREEN, MUTED, PANEL, configure_styles


class App:
    def __init__(self, root):
        root.title("Симулятор конечных автоматов")
        root.geometry("1080x690")
        root.minsize(720, 530)
        root.configure(bg=PANEL)
        self.style_images = configure_styles(root)
        self.pattern = tk.StringVar(value="a(b|c)*")
        self.word = tk.StringVar(value="abcb")
        self.mode = tk.StringVar(value="ДКА")
        self.automata = {}
        self.simulation = None

        sidebar = ttk.Frame(root, style="Side.TFrame", padding=(20, 19))
        sidebar.pack(side="left", fill="y")
        ttk.Separator(root, orient="vertical").pack(side="left", fill="y")
        self.build_sidebar(sidebar)

        main = ttk.Panedwindow(root, orient="vertical")
        main.pack(fill="both", expand=True, padx=16, pady=12)
        graph = ttk.Frame(main, style="Panel.TFrame")
        main.add(graph, weight=3)
        ttk.Label(graph, text="Схема автомата", style="Title.TLabel").pack(anchor="w")
        self.graph = GraphView(graph)
        results = ttk.Frame(main, style="Panel.TFrame", padding=(0, 8, 0, 0))
        main.add(results, weight=2)
        self.initial_split_binding = main.bind("<Configure>", self.schedule_initial_split)
        self.build_table(results)
        self.build()
        self.pattern.trace_add("write", self.inputs_changed)
        self.word.trace_add("write", self.inputs_changed)

    def schedule_initial_split(self, event):
        if event.height < 300:
            return
        panes = event.widget
        panes.unbind("<Configure>", self.initial_split_binding)
        panes.after_idle(self.set_initial_split, panes)

    @staticmethod
    def set_initial_split(panes):
        height = panes.winfo_height()
        panes.sashpos(0, round(height * 2 / 3))

    def build_sidebar(self, parent):
        def field(title, variable):
            ttk.Label(parent, text=title, style="Side.TLabel").pack(anchor="w")
            ttk.Entry(parent, textvariable=variable, width=25, font=("Segoe UI", 11),
                      style="Rounded.TEntry").pack(
                fill="x", pady=(5, 9), ipady=4)

        field("Выражение", self.pattern)
        ttk.Button(parent, text="Построить", command=self.build, style="Build.TButton").pack(
            fill="x", pady=(0, 17))
        ttk.Label(parent, text="Тип автомата", style="Side.TLabel").pack(anchor="w")
        for mode in ("НКА", "ДКА"):
            ttk.Radiobutton(parent, text=mode, value=mode, variable=self.mode,
                            command=self.change_mode, style="Side.TRadiobutton").pack(anchor="w")
        ttk.Separator(parent).pack(fill="x", pady=13)
        field("Строка", self.word)
        for label, command in (("Проверить по шагам", self.start_steps),
                               ("Проверить целиком", self.run)):
            ttk.Button(parent, text=label, command=command, style="Sidebar.Action.TButton").pack(
                fill="x", pady=(0, 7))
        self.info = ttk.Label(parent, style="Side.TLabel", padding=(0, 12))
        self.info.pack(anchor="w")

    def build_table(self, parent):
        heading = ttk.Frame(parent, style="Panel.TFrame")
        heading.pack(fill="x", pady=(0, 7))
        ttk.Label(heading, text="Шаги проверки", style="Title.TLabel").pack(side="left")
        self.forward = ttk.Button(heading, text="→", width=3, command=self.step,
                                  style="Action.TButton")
        self.forward.pack(side="right")
        self.progress = ttk.Label(heading, style="Detail.TLabel", width=11, anchor="center")
        self.progress.pack(side="right")
        self.back = ttk.Button(heading, text="←", width=3, command=self.previous,
                               style="Action.TButton")
        self.back.pack(side="right")
        self.status = tk.Label(parent, bg=PANEL, fg=MUTED, anchor="w",
                               font=("Segoe UI", 10, "bold"))
        self.status.pack(side="bottom", fill="x", pady=(6, 0))
        frame = ttk.Frame(parent, style="Panel.TFrame")
        frame.pack(fill="both", expand=True)
        columns = ("step", "symbol", "source", "target")
        self.table = ttk.Treeview(frame, columns=columns, show="headings", height=4,
                                  selectmode="none", style="Steps.Treeview")
        for key, label, width, stretch in zip(columns, ("Шаг", "Символ", "Из состояния", "В состояние"),
                                              (52, 72, 155, 155), (False, False, True, True)):
            self.table.heading(key, text=label)
            self.table.column(key, width=width, minwidth=width if not stretch else 95,
                              stretch=stretch, anchor="center")
        scroll = ttk.Scrollbar(frame, command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        self.table.tag_configure("current", background="#ccebd9")
        self.table.tag_configure("alternate", background="#f0f8f3")
        scroll.pack(side="right", fill="y")
        self.table.pack(fill="both", expand=True)

    def build(self):
        pattern = self.pattern.get()
        try:
            if len(pattern) > 150:
                raise ValueError("Поддерживаются выражения до 150 символов")
            nfa = thompson(RegexParser(pattern).parse())
            dfa, _ = determinize(nfa)
        except ValueError as error:
            self.notice(f"Ошибка выражения: {error}", "#a52e43")
            return False
        self.automata = {"НКА": nfa, "ДКА": dfa}
        if pattern != getattr(self, "built_pattern", None):
            self.graph.clear_layout()
        self.built_pattern = pattern
        self.reset()
        return True

    def change_mode(self):
        if self.prepare():
            self.reset()

    def inputs_changed(self, *_):
        dirty = self.pattern.get() != self.built_pattern or self.word.get() != self.simulation.word
        self.update_buttons(dirty)
        if dirty:
            self.notice("Данные изменились. Запустите проверку.")
        else:
            self.update_status()

    def prepare(self):
        if not self.automata or self.built_pattern != self.pattern.get():
            return self.build()
        if self.simulation.machine is not self.automata[self.mode.get()] or self.simulation.word != self.word.get():
            self.reset()
        return True

    def reset(self):
        machine = self.automata[self.mode.get()]
        self.simulation = Simulation(machine, self.word.get())
        self.info.config(text=f"{self.mode.get()} · Состояний: {machine.count}")
        self.table.delete(*self.table.get_children())
        self.add_row(0)
        self.show_step()
        self.graph.reset_view()

    def start_steps(self):
        if self.prepare():
            self.reset()

    def step(self):
        old_size = len(self.simulation.history)
        if self.simulation.forward():
            if len(self.simulation.history) > old_size:
                self.add_row(self.simulation.offset)
            self.show_step()

    def previous(self):
        if self.simulation.backward():
            self.show_step()

    def run(self):
        if self.prepare():
            self.reset()
            for index in self.simulation.finish():
                self.add_row(index)
            self.show_step()

    @staticmethod
    def state_names(states):
        return ", ".join(f"q{i}" for i in sorted(states)) or "∅"

    def add_row(self, index):
        char = self.simulation.word[index - 1] if index else "—"
        if index and char.isspace():
            char = repr(char)
        source = self.state_names(self.simulation.history[index - 1]) if index else "—"
        self.table.insert("", "end", iid=str(index),
                          values=(index, char, source, self.state_names(self.simulation.history[index])),
                          tags=self.row_style(index))

    @staticmethod
    def row_style(index):
        return ("alternate",) if index % 2 else ()

    def show_step(self):
        current = str(self.simulation.offset)
        old = getattr(self, "highlighted_row", None)
        if old is not None and self.table.exists(old):
            self.table.item(old, tags=self.row_style(int(old)))
        self.table.item(current, tags=("current",))
        self.table.see(current)
        self.highlighted_row = current
        self.progress.config(text=f"{self.simulation.offset} из {len(self.simulation.word)}")
        self.update_buttons()
        self.update_status()
        simulation = self.simulation
        self.graph.show(self.mode.get(), simulation.machine, simulation.active,
                        simulation.previous_active, simulation.last_symbol)

    def update_buttons(self, dirty=False):
        self.back.state(["disabled" if dirty or self.simulation.offset == 0 else "!disabled"])
        self.forward.state(["disabled" if dirty or self.simulation.finished else "!disabled"])

    def notice(self, text, color=None):
        self.status.config(text=text, fg=color or MUTED)

    def update_status(self):
        active = self.simulation.active
        if self.simulation.finished:
            if self.simulation.accepted:
                self.notice("Строка принята", GREEN)
            else:
                self.notice("Строка отклонена", "#a52e43")
        else:
            self.notice(f"Активные состояния: {self.state_names(active)}")
