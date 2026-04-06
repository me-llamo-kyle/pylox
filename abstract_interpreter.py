#!/usr/bin/env python3

from abc import ABC, abstractmethod
from expr import Expr
from stmt import Stmt
from environment import Environment


class AbstractInterpreter(ABC):
    """
    Purely to avoid circular imports in typing
    """

    @abstractmethod
    def execute_block(
        self, stmts: tuple[Stmt, ...], environment: Environment, reparent: bool
    ) -> None:
        pass

    @abstractmethod
    def resolve(self, expr: Expr, depth: int):
        pass
