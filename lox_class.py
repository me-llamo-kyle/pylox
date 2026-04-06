#!/usr/bin/env python3
from lox_callable import LoxCallable, AbstractInterpreter, LoxFunction
from token_type import Token
from error_reporter import LoxRuntimeError


class LoxClass(LoxCallable):
    def __init__(
        self, name: str, superclass: LoxClass | None, methods: dict[str, LoxFunction]
    ):
        self.name = name
        self.superclass = superclass
        self.methods = methods

    def __str__(self):
        return self.name

    def call(self, interpreter: AbstractInterpreter, arguments: list) -> object:
        instance = LoxInstance(self)
        initializer = self.find_method("init")
        if initializer is not None:
            initializer.bind(instance).call(interpreter, arguments)
        return instance

    @property
    def arity(self) -> int:
        initializer = self.find_method("init")
        if initializer is not None:
            return initializer.arity
        return 0

    def find_method(self, name: str) -> LoxFunction | None:
        if name in self.methods:
            return self.methods[name]
        if self.superclass is not None:
            return self.superclass.find_method(name)
        return None


class LoxInstance:
    def __init__(self, klass: LoxClass):
        self.klass = klass
        self.fields = {}

    def __str__(self):
        return self.klass.name + " instance"

    def get(self, name: Token):
        if name.lexeme in self.fields:
            return self.fields[name.lexeme]
        method = self.klass.find_method(name.lexeme)
        if method is not None:
            return method.bind(self)
        raise LoxRuntimeError(name, f"Undefined property '{name.lexeme}'.")

    def set(self, name: Token, value: object):
        self.fields[name.lexeme] = value
