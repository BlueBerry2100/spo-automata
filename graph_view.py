"""Раскладка, отрисовка и управление схемой автомата."""

import math
import tkinter as tk
from collections import defaultdict, deque
from tkinter import ttk

from theme import ACTIVE, BORDER, GREEN, INK, PANEL, START, START_OUTLINE


def layout(automaton):
    outgoing = defaultdict(set)
    for (source, _), targets in automaton.edges.items():
        outgoing[source].update(targets)
    traps = {
        state for state, targets in outgoing.items()
        if targets == {state} and state != automaton.start and state not in automaton.finals
    }
    depths = {automaton.start: 0}
    groups = defaultdict(list)
    queue = deque([automaton.start])
    while queue:
        state = queue.popleft()
        groups[depths[state]].append(state)
        for target in sorted(outgoing[state] - traps):
            if target not in depths:
                depths[target] = depths[state] + 1
                queue.append(target)
    rows = max(map(len, groups.values()))
    positions = {}
    for depth, states in groups.items():
        for row, state in enumerate(states):
            positions[state] = (90 + depth * 180, 95 + row * 125)
    for index, state in enumerate(sorted(traps)):
        positions[state] = (190 + index * 150, 95 + rows * 125)
    width = max(x for x, _ in positions.values()) + 95
    height = max(y for _, y in positions.values()) + 85
    return positions, width, height


class GraphView:
    RADIUS = 25

    def __init__(self, parent):
        self.machine = None
        self.active = frozenset()
        self.before = frozenset()
        self.char = None
        self.mode = None
        self.graph_edits = {}
        self.dragged = None
        self.zoom = 1.0
        legend = tk.Canvas(parent, height=30, bg=PANEL, highlightthickness=0)
        legend.pack(side="bottom", fill="x")
        for x, label, shape, color, outline in (
            (12, "Начальное", "circle", START, START_OUTLINE),
            (145, "Принимающее", "square", PANEL, INK),
            (305, "Активное", "circle", ACTIVE, GREEN),
        ):
            if shape == "square":
                legend.create_rectangle(x - 7, 7, x + 9, 23, fill=color, outline=outline)
                legend.create_rectangle(x - 4, 10, x + 6, 20, outline=outline)
            else:
                legend.create_oval(x - 7, 7, x + 9, 23, fill=color, outline=outline)
            legend.create_text(x + 17, 15, text=label, anchor="w", fill=INK,
                               font=("Segoe UI", 9))
        graph = ttk.Frame(parent, style="Panel.TFrame")
        graph.pack(fill="both", expand=True, pady=(5, 2))
        self.canvas = tk.Canvas(graph, bg="#f6fbf8", highlightthickness=1,
                                highlightbackground=BORDER)
        horizontal = ttk.Scrollbar(graph, orient="horizontal", command=self.canvas.xview)
        vertical = ttk.Scrollbar(graph, command=self.canvas.yview)
        self.canvas.configure(xscrollcommand=horizontal.set, yscrollcommand=vertical.set)
        horizontal.pack(side="bottom", fill="x")
        vertical.pack(side="right", fill="y")
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda event: self.draw())
        self.canvas.bind("<ButtonPress-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.move_drag)
        self.canvas.bind("<ButtonRelease-1>", self.end_drag)
        for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.canvas.bind(sequence, self.scroll_graph)
        self.canvas.bind("<Control-MouseWheel>", self.zoom_graph)
        self.canvas.bind("<Control-Button-4>", self.zoom_graph)
        self.canvas.bind("<Control-Button-5>", self.zoom_graph)
        ttk.Label(parent, text="Колесо — прокрутка · Ctrl + колесо — масштаб",
                  style="Detail.TLabel").pack(side="bottom", anchor="w", pady=(2, 0))

    def clear_layout(self):
        self.graph_edits.clear()

    def reset_view(self):
        self.end_drag()
        self.canvas.xview_moveto(0)
        self.canvas.yview_moveto(0)

    def show(self, mode, machine, active, before, char):
        self.mode = mode
        self.machine = machine
        self.active = active
        self.before = before
        self.char = char
        self.draw()

    def draw(self):
        if not self.machine:
            return
        self.canvas.delete("all")
        original, width, height = layout(self.machine)
        margin_x = max(0, (self.canvas.winfo_width() - width) / 2)
        margin_y = max(0, (self.canvas.winfo_height() - height) / 2)
        positions = {state: (x + margin_x, y + margin_y) for state, (x, y) in original.items()}
        edits = self.graph_edits.get(self.mode, {})
        for state, (x, y) in positions.items():
            dx, dy = edits.get(("state", state), (0, 0))
            positions[state] = x + dx, y + dy
        labels = defaultdict(list)
        traveled = set()
        for (source, symbol), targets in self.machine.edges.items():
            for target in sorted(targets):
                edge = source, target
                labels[edge].append("ε" if symbol is None else repr(symbol)[1:-1])
                if source in self.before and symbol == self.char:
                    traveled.add(edge)
        captions = []
        for source, target in sorted(labels, key=lambda edge: edge in traveled):
            edge = source, target
            tag = f"edge:{source}:{target}"
            offset = edits.get(("edge", source, target), (0, 0))
            loop_side = 1 if original[source][1] > 95 else -1
            tx, ty, color = self.arrow(positions[source], positions[target],
                                       source in self.machine.finals, target in self.machine.finals,
                                       edge in traveled, (target, source) in labels,
                                       offset, loop_side, source == target, tag)
            captions.append((tx, ty, color, ", ".join(labels[edge]), tag))
        for x, y, color, label, tag in captions:
            item = self.canvas.create_text(x, y, text=label, fill=color,
                                           font=("Segoe UI", 10, "bold"), tags=(tag, "edge-label"))
            x0, y0, x1, y1 = self.canvas.bbox(item)
            plate = self.canvas.create_rectangle(x0 - 3, y0 - 1, x1 + 3, y1 + 1,
                                                 fill="#f6fbf8", outline="", tags=(tag,))
            self.canvas.tag_lower(plate, item)
        x, y = positions[self.machine.start]
        self.canvas.create_line(x - 63, y, x - self.RADIUS, y, arrow="last",
                                width=2, fill=START_OUTLINE, arrowshape=(10, 12, 4))
        for state, (x, y) in positions.items():
            self.draw_state(state, x, y, state in self.active)
        if self.zoom != 1:
            self.canvas.scale("all", 0, 0, self.zoom, self.zoom)
            self.canvas.itemconfigure("edge-label", font=("Segoe UI", round(10 * self.zoom), "bold"))
            self.canvas.itemconfigure("state-label", font=("Segoe UI", round(11 * self.zoom), "bold"))
        bounds = self.canvas.bbox("all")
        if bounds:
            x0, y0, x1, y1 = bounds
            self.graph_region = (min(0, x0 - 12), min(0, y0 - 12),
                                 max((width + 2 * margin_x) * self.zoom, x1 + 12),
                                 max((height + 2 * margin_y) * self.zoom, y1 + 12))
            self.canvas.config(scrollregion=self.graph_region)

    def draw_state(self, state, x, y, active):
        start = state == self.machine.start
        final = state in self.machine.finals
        radius = self.RADIUS
        fill = START if start else ACTIVE if active else PANEL
        outline = GREEN if active else START_OUTLINE if start else INK
        shape = self.canvas.create_rectangle if final else self.canvas.create_oval
        tags = (f"state:{state}",)
        shape(x - radius, y - radius, x + radius, y + radius, fill=fill,
              outline=outline, width=2, tags=tags)
        if final:
            inner = radius - 5
            shape(x - inner, y - inner, x + inner, y + inner, outline=outline, width=2, tags=tags)
        self.canvas.create_text(x, y, text=f"q{state}", fill=INK,
                                font=("Segoe UI", 11, "bold"), tags=(*tags, "state-label"))

    @staticmethod
    def wheel_ticks(event):
        if event.num in (4, 5):
            return 1 if event.num == 4 else -1
        return event.delta / 120

    def scroll_graph(self, event):
        if self.machine and hasattr(self, "graph_region"):
            _, top, _, bottom = self.graph_region
            first, last = self.canvas.yview()
            if last - first < 1:
                target = first - self.wheel_ticks(event) * 72 / (bottom - top)
                self.canvas.yview_moveto(max(0, min(1 - (last - first), target)))
        return "break"

    def zoom_graph(self, event):
        if not self.machine:
            return "break"
        zoom = max(0.4, min(3.0, self.zoom * 1.15 ** self.wheel_ticks(event)))
        if zoom != self.zoom:
            ratio = zoom / self.zoom
            x = self.canvas.canvasx(event.x) * ratio - event.x
            y = self.canvas.canvasy(event.y) * ratio - event.y
            self.zoom = zoom
            self.draw()
            left, top, right, bottom = self.graph_region
            self.canvas.xview_moveto((x - left) / (right - left))
            self.canvas.yview_moveto((y - top) / (bottom - top))
        return "break"

    def start_drag(self, event):
        x, y = self.canvas.canvasx(event.x), self.canvas.canvasy(event.y)
        for item in reversed(self.canvas.find_overlapping(x - 4, y - 4, x + 4, y + 4)):
            for tag in self.canvas.gettags(item):
                kind, *ids = tag.split(":")
                if kind in {"state", "edge"}:
                    key = (kind, *map(int, ids))
                    self.dragged = key, (event.x, event.y)
                    self.canvas.config(cursor="fleur")
                    return

    def move_drag(self, event):
        if self.dragged is None:
            return
        key, (x, y) = self.dragged
        edits = self.graph_edits.setdefault(self.mode, {})
        dx, dy = edits.get(key, (0, 0))
        # A cubic curve moves three quarters of the control-point offset at its center.
        factor = (4 / 3 if key[0] == "edge" else 1) / self.zoom
        edits[key] = dx + factor * (event.x - x), dy + factor * (event.y - y)
        self.dragged = key, (event.x, event.y)
        self.draw()

    def end_drag(self, event=None):
        self.dragged = None
        self.canvas.config(cursor="")

    def arrow(self, start, end, source_square, target_square, active, reciprocal,
              offset, loop_side, is_loop, tag):
        x, y = start
        a, b = end
        radius = self.RADIUS
        ox, oy = offset
        if is_loop:
            inset = radius if source_square else radius * .8
            side = loop_side
            points = (x - 16, y + side * inset,
                      x - 55 + ox, y + side * 77 + oy,
                      x + 55 + ox, y + side * 77 + oy, x + 16, y + side * inset)
            tx, ty = x + .75 * ox, y + side * (.25 * inset + .75 * 77 + 10) + .75 * oy
        else:
            dx, dy = a - x, b - y
            length = math.hypot(dx, dy) or 1
            curve = 46 if reciprocal else (24 if dx < 0 else 0)
            bend_x, bend_y = ox - dy / length * curve, oy + dx / length * curve
            c1 = (x + dx / 3 + bend_x, y + dy / 3 + bend_y)
            c2 = (a - dx / 3 + bend_x, b - dy / 3 + bend_y)

            def boundary(px, py, control, square):
                cx, cy = control
                vx, vy = cx - px, cy - py
                distance = (max(abs(vx), abs(vy)) if square else math.hypot(vx, vy)) or 1
                return px + vx * radius / distance, py + vy * radius / distance

            first = boundary(x, y, c1, source_square)
            last = boundary(a, b, c2, target_square)
            points = (*first, *c1, *c2, *last)
            tx = (first[0] + 3 * c1[0] + 3 * c2[0] + last[0]) / 8 - dy / length * 11
            ty = (first[1] + 3 * c1[1] + 3 * c2[1] + last[1]) / 8 - dx / length * 11
        color = GREEN if active else "#466659"
        self.canvas.create_line(*points, smooth="raw", splinesteps=28, arrow="last", fill=color,
                                width=3 if active else 2, arrowshape=(11, 13, 5), tags=(tag,))
        return tx, ty, color
