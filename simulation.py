"""Пошаговая проверка строки и история состояний."""

def simulation_steps(machine, word):
    active = machine.closure({machine.start})
    yield active
    for char in word:
        active = machine.advance(active, char)
        yield active


class Simulation:
    def __init__(self, machine, word):
        self.machine = machine
        self.word = word
        self.offset = 0
        self._trace = simulation_steps(machine, word)
        self.history = [next(self._trace)]

    @property
    def finished(self):
        return self.offset == len(self.word)

    @property
    def active(self):
        return self.history[self.offset]

    @property
    def previous_active(self):
        return self.history[self.offset - 1] if self.offset else frozenset()

    @property
    def last_symbol(self):
        return self.word[self.offset - 1] if self.offset else None

    @property
    def accepted(self):
        return self.finished and bool(self.active & self.machine.finals)

    def forward(self):
        if self.finished:
            return False
        self.offset += 1
        if self.offset == len(self.history):
            self.history.append(next(self._trace))
        return True

    def backward(self):
        if self.offset == 0:
            return False
        self.offset -= 1
        return True

    def finish(self):
        first_new = len(self.history)
        self.history.extend(self._trace)
        self.offset = len(self.word)
        return range(first_new, len(self.history))
