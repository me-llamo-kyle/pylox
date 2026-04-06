#!/usr/bin/env python3
from typing import Optional
from error_reporter import LoxRuntimeError
from token_type import Token


class Environment:
    def __init__(self, enclosing: Optional[Environment] = None):
        self.values: dict[str, object] = dict()
        self.enclosing = enclosing
        self.children = []

        if enclosing is not None:
            enclosing.children.append(self)

    def define(self, name: str, value: object) -> None:
        self.values[name] = value

    def get(self, name: Token) -> object | None:
        try:
            return self.values[name.lexeme]
        except KeyError:
            if self.enclosing is not None:
                return self.enclosing.get(name)
            else:
                raise LoxRuntimeError(name, f"Undefined variable {name.lexeme}.")

    def assign(self, name: Token, value: object) -> None:
        if name.lexeme in self.values:
            self.values[name.lexeme] = value
            return
        else:
            if self.enclosing is not None:
                self.enclosing.assign(name, value)
                return
            else:
                raise LoxRuntimeError(name, f"Undefined variable '{name.lexeme}'.")

    def get_at(self, distance: int, name: str) -> object:
        return self.ancestor(distance).values[name]

    def assign_at(self, distance: int, name: Token, value: object):
        self.ancestor(distance).values[name.lexeme] = value

    def ancestor(self, distance: int) -> Environment:
        if distance == 0:
            return self
        if self.enclosing is None:
            raise ValueError("Tried to get ancestor of top environment.")
        return self.enclosing.ancestor(distance - 1)
