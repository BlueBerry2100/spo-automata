"""Разбор регулярного выражения в дерево операций."""

class RegexParser:
    def __init__(self, pattern):
        self.pattern = pattern
        self.index = 0

    def take(self, char):
        if self.pattern.startswith(char, self.index):
            self.index += 1
            return True
        return False

    def parse(self):
        if not self.pattern:
            return ("literal", None)
        node = self.alternation()
        if self.index != len(self.pattern):
            raise ValueError(f"Позиция {self.index + 1}: неожиданная закрывающая скобка")
        return node

    def alternation(self):
        nodes = [self.sequence()]
        while self.take("|"):
            nodes.append(self.sequence())
        return ("alternation", nodes) if len(nodes) > 1 else nodes[0]

    def sequence(self):
        nodes = []
        while self.index < len(self.pattern) and self.pattern[self.index] not in "|)":
            node = self.atom()
            if self.take("*"):
                node = ("star", node)
            nodes.append(node)
        if not nodes:
            raise ValueError(f"Позиция {self.index + 1}: ожидался символ, группа или ε")
        return ("sequence", nodes) if len(nodes) > 1 else nodes[0]

    def atom(self):
        if self.take("("):
            node = self.alternation()
            if not self.take(")"):
                raise ValueError(f"Позиция {self.index + 1}: ожидалась )")
            return node
        char = self.pattern[self.index]
        self.index += 1
        if char == chr(92):
            if self.index == len(self.pattern):
                raise ValueError("После обратной косой черты нужен символ")
            char = self.pattern[self.index]
            self.index += 1
            return ("literal", char)
        if char in "*+?[]{}.^$":
            raise ValueError(f"Позиция {self.index}: неожиданный оператор {char!r}")
        return ("literal", None if char == "ε" else char)
