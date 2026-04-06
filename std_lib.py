#!/usr/bin/env python3
from operator import add

import numpy as np
from time import time
from lox_callable import LoxCallable
from abstract_interpreter import AbstractInterpreter
from error_reporter import LoxRuntimeError

_std_lib = {
    "pi": np.pi,
}

# native function(s)


def add_native_fn(name: str, arity: int, fn):
    """
    Create a subclass for a native function that simply calls a python function.
    The resulting LoxCallable will be added to _std_lib.
    """

    def string(self):
        return "<native fn>"

    @property
    def _arity(self) -> int:
        return arity

    def call(self, interpreter, arguments):
        return fn(*arguments)

    native = type(
        name,
        (LoxCallable,),
        {
            "__module__": __name__,
            "arity": _arity,
            "call": call,
            "__str__": string,
        },
    )

    _std_lib[name] = native()


add_native_fn("clock", 0, time)
add_native_fn("pow", 2, lambda x, y: x**y)
add_native_fn("exp", 1, np.exp)
add_native_fn("log", 1, np.log)
add_native_fn("sin", 1, np.sin)
add_native_fn("cos", 1, np.cos)
add_native_fn("tan", 1, np.tan)
add_native_fn("asin", 1, np.asin)
add_native_fn("acos", 1, np.acos)
add_native_fn("atan", 1, np.atan)
add_native_fn("atan2", 2, np.atan2)
add_native_fn("floor", 1, np.floor)
add_native_fn("ceil", 1, np.ceil)
add_native_fn("round", 1, np.round)
add_native_fn("abs", 1, abs)
add_native_fn("sqrt", 1, np.sqrt)


def sgn(x):
    if x < 0:
        return -1
    if x > 0:
        return 1
    return 0


add_native_fn("sgn", 1, sgn)
