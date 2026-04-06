#!/usr/bin/env python3

from functools import singledispatch
from token_type import TokenType, Token
from expr import *
from stmt import *
from scanner import Scanner
from parser import Parser


@singledispatch
def ast_printer(expr) -> str:
    raise ValueError(f"No method for type {type(expr)}")


@ast_printer.register
def _(stmts: list) -> str:
    s_exps = [ast_printer(stmt) for stmt in stmts]
    out = ""
    for s in s_exps[:-1]:
        out += s + "\n"
    out += s_exps[-1]
    return out


@ast_printer.register
def _(stmts: tuple) -> str:
    s_exps = [ast_printer(stmt) for stmt in stmts]
    out = ""
    for s in s_exps:
        out += s + "\n"
    return out


@ast_printer.register
def _(expr: ExpressionStmt) -> str:
    return ast_printer(expr.expr)


@ast_printer.register
def _(expr: PrintStmt) -> str:
    return parenthesize("print", expr.expr)


@ast_printer.register
def _(expr: ErrorStmt) -> str:
    return parenthesize("error", expr.message)


@ast_printer.register
def _(expr: Var) -> str:
    if expr.initializer is None:
        return parenthesize(f"var {expr.name.lexeme}")
    return parenthesize(f"var {expr.name.lexeme}", expr.initializer)


@ast_printer.register
def _(expr: Block) -> str:
    return parenthesize("block", expr.statements)


@ast_printer.register
def _(stmt: IfStmt) -> str:
    if stmt.else_branch is None:
        return parenthesize("if", stmt.clause, stmt.then_branch)
    return parenthesize("if", stmt.clause, stmt.then_branch, stmt.else_branch)


@ast_printer.register
def _(stmt: WhileStmt) -> str:
    return parenthesize("while", stmt.condition, stmt.body)


@ast_printer.register
def _(stmt: Function) -> str:
    return parenthesize(
        f"fun {stmt.name.lexeme} {[p.lexeme for p in stmt.params]}", stmt.body
    )


@ast_printer.register
def _(stmt: Return) -> str:
    if stmt.value is None:
        return parenthesize("return")
    return parenthesize("return", stmt.value)


@ast_printer.register
def _(expr: Binary | Logical) -> str:
    return parenthesize(expr.operator.lexeme, expr.left, expr.right)


def _(expr: Unary) -> str:
    return parenthesize(expr.operator.lexeme, expr.right)


@ast_printer.register
def _(expr: Grouping) -> str:
    return parenthesize("grouping", expr.expr)


@ast_printer.register
def _(expr: Literal) -> str:
    if expr.value is None:
        return "nil"  # pyright: ignore[reportUnreachable]
    return str(expr.value)


@ast_printer.register
def _(expr: This) -> str:
    return "this"


@ast_printer.register
def _(expr: Variable) -> str:
    return expr.name.lexeme


@ast_printer.register
def _(expr: Assign) -> str:
    return parenthesize(f"assign {expr.name.lexeme}", expr.value)


@ast_printer.register
def _(expr: Call) -> str:
    return parenthesize("call", expr.callee, *expr.arguments)


@ast_printer.register
def _(expr: Get) -> str:
    return parenthesize(f".{expr.name.lexeme}", expr.obj)


@ast_printer.register
def _(expr: Set) -> str:
    return parenthesize(f"set .{expr.name.lexeme}", expr.obj, expr.value)


def parenthesize(name: str, *exprs: Expr | Stmt | tuple | list) -> str:
    out = "(" + name
    for expr in exprs:
        out += " " + ast_printer(expr)

    out += ")"
    return out


if __name__ == "__main__":
    source = "for (var i = 0; i < 10; i = i + 1) print i;"
    tokens = Scanner(source, None).scan_tokens()
    statements = Parser(tokens, None).parse()
    print(ast_printer(statements))
