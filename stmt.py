#!/usr/bin/env python3


from abc import ABC
from dataclasses import dataclass

from token_type import Token
from expr import Expr, Variable


@dataclass(frozen=True, eq=False)
class Stmt(ABC):
    pass


@dataclass(frozen=True, eq=False)
class ExpressionStmt(Stmt):
    expr: Expr


@dataclass(frozen=True, eq=False)
class PrintStmt(Stmt):
    expr: Expr


@dataclass(frozen=True, eq=False)
class ErrorStmt(Stmt):
    keyword: Token
    message: Expr


@dataclass(frozen=True, eq=False)
class Var(Stmt):
    name: Token
    initializer: Expr | None


@dataclass(frozen=True, eq=False)
class Block(Stmt):
    statements: tuple[Stmt, ...]


@dataclass(frozen=True, eq=False)
class IfStmt(Stmt):
    clause: Expr
    then_branch: Stmt
    else_branch: Stmt | None


@dataclass(frozen=True, eq=False)
class WhileStmt(Stmt):
    condition: Expr
    body: Stmt


@dataclass(frozen=True, eq=False)
class Function(Stmt):
    name: Token
    params: list[Token]
    body: tuple[Stmt, ...]


@dataclass(frozen=True, eq=False)
class Return(Stmt):
    keyword: Token
    value: None | Expr


@dataclass(frozen=True, eq=False)
class Class(Stmt):
    name: Token
    superclass: Variable | None
    methods: tuple[Function, ...]
