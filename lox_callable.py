#!/usr/bin/env python3
from error_reporter import LoxRuntimeError

from abc import ABC, abstractmethod
from dataclasses import dataclass
from stmt import Stmt, Function
from environment import Environment
from abstract_interpreter import AbstractInterpreter


class LoxCallable(ABC):
    @abstractmethod
    def call(self, interpreter: AbstractInterpreter, arguments: list) -> object:
        pass

    @property
    @abstractmethod
    def arity(self) -> int:
        pass


# User defined function
class LoxFunction(LoxCallable):
    def __init__(
        self, declaration: Function, closure: Environment, is_initializer: bool = False
    ):
        self.declaration = declaration
        self.closure = closure
        self.is_initializer = is_initializer

    @property
    def arity(self) -> int:
        return len(self.declaration.params)

    def call(self, interpreter: AbstractInterpreter, arguments: list[object]) -> object:
        environment = Environment(self.closure)
        for param, arg in zip(self.declaration.params, arguments, strict=True):
            environment.define(param.lexeme, arg)
        try:
            interpreter.execute_block(self.declaration.body, environment)
        except RecursionError:
            raise LoxRuntimeError(
                self.declaration.name, "Maximum recursion depth reached."
            )
        except LoxReturn as ret:
            # ensure early returns from initializers return the object ("this") instead of nil
            if self.is_initializer:
                return self.closure.get_at(0, "this")
            return ret.value
        # initializers always return "this"
        if self.is_initializer:
            return self.closure.get_at(0, "this")
        return None

    def __str__(self):
        return f"<fn {self.declaration.name.lexeme}>"

    def bind(self, instance) -> LoxFunction:
        environment = Environment(self.closure)
        environment.define("this", instance)
        return LoxFunction(self.declaration, environment, self.is_initializer)


# Exception for handling return statements
@dataclass
class LoxReturn(BaseException):
    value: object
