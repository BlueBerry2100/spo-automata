"""Модель автомата, построение НКА и преобразование в ДКА."""

from collections import defaultdict, deque
from dataclasses import dataclass


@dataclass
class Automaton:
    count: int
    start: int
    finals: set
    edges: dict
    alphabet: list

    def closure(self, states):
        result = set(states)
        pending = list(result)
        while pending:
            state = pending.pop()
            new = self.edges.get((state, None), set()) - result
            result.update(new)
            pending.extend(new)
        return frozenset(result)

    def advance(self, states, char):
        destinations = set()
        for state in states:
            destinations.update(self.edges.get((state, char), ()))
        return self.closure(destinations)


def thompson(tree):
    count = 0
    edges = defaultdict(set)
    alphabet = set()

    def new_state():
        nonlocal count
        state = count
        count += 1
        return state

    def link(a, b):
        edges[a, None].add(b)

    def build(node):
        kind, value = node
        if kind == "sequence":
            start, finish = build(value[0])
            for part in value[1:]:
                next_start, next_finish = build(part)
                link(finish, next_start)
                finish = next_finish
            return start, finish
        start, finish = new_state(), new_state()
        if kind == "literal":
            edges[start, value].add(finish)
            if value is not None:
                alphabet.add(value)
        elif kind == "star":
            a, b = build(value)
            link(start, a)
            link(start, finish)
            link(b, a)
            link(b, finish)
        else:
            for part in value:
                a, b = build(part)
                link(start, a)
                link(b, finish)
        return start, finish

    start, finish = build(tree)
    return Automaton(count, start, {finish}, dict(edges), sorted(alphabet))


def determinize(nfa):
    first = nfa.closure({nfa.start})
    subsets = {first: 0}
    pending = deque([first])
    edges, finals = {}, set()
    while pending:
        subset = pending.popleft()
        source = subsets[subset]
        if subset & nfa.finals:
            finals.add(source)
        for char in nfa.alphabet:
            destination = nfa.advance(subset, char)
            if destination not in subsets:
                if len(subsets) == 300:
                    raise ValueError("Получается больше 300 состояний ДКА. Упростите выражение")
                subsets[destination] = len(subsets)
                pending.append(destination)
            edges[source, char] = {subsets[destination]}
    return Automaton(len(subsets), 0, finals, edges, nfa.alphabet), list(subsets)
