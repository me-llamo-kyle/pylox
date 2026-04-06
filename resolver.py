#!/usr/bin/env python3
from abc import ABC, abstractmethod

from functools import singledispatchmethod
from enum import StrEnum, auto
from expr import *
from stmt import *
from token_type import Token
from error_reporter import ErrorReporter
from abstract_interpreter import AbstractInterpreter


class Resolver:
    def __init__(
        self, interpreter: AbstractInterpreter, error_reporter: ErrorReporter
    ) -> None:
        self.interpreter = interpreter
        self.error_reporter = error_reporter
        self.scopes: list = []
        self.current_function = FunctionType.NONE
        self.current_class = ClassType.NONE

    @singledispatchmethod
    def resolve(self, arg):
        raise NotImplementedError(f"Cannot resolve argument of type {type(arg)}")

    @resolve.register
    def _resolve_block(self, stmt: Block):
        self.begin_scope()
        for s in stmt.statements:
            self.resolve(s)
        self.end_scope()

    def begin_scope(self):
        self.scopes.append(dict())

    def end_scope(self):
        self.scopes.pop()

    @resolve.register
    def _resolve_class(self, stmt: Class):
        enclosing_class = self.current_class
        self.current_class = ClassType.CLASS
        self.declare(stmt.name)
        self.define(stmt.name)
        # Report error if user tries to have a class inherit from itself
        if (
            stmt.superclass is not None
            and stmt.name.lexeme == stmt.superclass.name.lexeme
        ):
            self.error_reporter.parse_error(
                stmt.superclass.name, "A class can't inherit from itself."
            )
        if stmt.superclass is not None:
            self.current_class = ClassType.SUBCLASS
            self.resolve(stmt.superclass)
        if stmt.superclass is not None:
            self.begin_scope()
            self.scopes[-1]["super"] = True
        # Create new scope/environment to store "this"
        self.begin_scope()
        self.scopes[-1]["this"] = True
        for method in stmt.methods:
            declaration = FunctionType.METHOD
            if method.name.lexeme == "init":
                declaration = FunctionType.INITIALIZER
            self.resolve_function(method, declaration)
        self.end_scope()
        self.current_class = enclosing_class
        if stmt.superclass is not None:
            self.end_scope()

    @resolve.register
    def _resolve_var(self, stmt: Var):
        self.declare(stmt.name)
        if stmt.initializer is not None:
            self.resolve(stmt.initializer)
        self.define(stmt.name)

    def declare(self, name: Token):
        if not self.scopes:
            return
        scope = self.scopes[-1]
        if name.lexeme in scope:
            self.error_reporter.parse_error(
                name, "A variable with this name already exists in this scope."
            )
        scope[name.lexeme] = False

    def define(self, name: Token):
        if not self.scopes:
            return
        scope = self.scopes[-1]
        scope[name.lexeme] = True

    @resolve.register
    def _resolve_variable(self, expr: Variable):
        if self.scopes and self.scopes[-1].get(expr.name.lexeme, None) == False:
            self.error_reporter.parse_error(
                expr.name, "Can't read local variable in its own initializer."
            )
        self.resolve_local(expr, expr.name)

    def resolve_local(self, expr: Expr, name: Token):
        for depth, scope in enumerate(reversed(self.scopes)):
            if name.lexeme in scope:
                self.interpreter.resolve(expr, depth)

    @resolve.register
    def _resolve_assign(self, expr: Assign):
        self.resolve(expr.value)
        self.resolve_local(expr, expr.name)

    @resolve.register
    def _resolve_function(self, stmt: Function):
        self.declare(stmt.name)
        self.define(stmt.name)
        self.resolve_function(stmt, FunctionType.FUNCTION)

    def resolve_function(self, func: Function, func_type: FunctionType):
        # Track if we are in a function/method
        enclosing_function = self.current_function
        self.current_function = func_type
        self.begin_scope()
        for param in func.params:
            self.declare(param)
            self.define(param)
        self.resolve(func.body)
        self.end_scope()
        # Reset function type
        self.current_function = enclosing_function

    # All interesting methods are above
    # Everything else is just for recursing into subtrees

    @resolve.register
    def _resolve_literal_none(self, arg: None | Literal):
        return

    @resolve.register
    def _resolve_list(self, stmts: list):
        for stmt in stmts:
            self.resolve(stmt)

    @resolve.register
    def _resolve_tuple(self, stmts: tuple):
        for stmt in stmts:
            self.resolve(stmt)

    @resolve.register
    def _resolve_expression_stmt(self, stmt: ExpressionStmt):
        self.resolve(stmt.expr)

    @resolve.register
    def _resolve_if_stmt(self, stmt: IfStmt):
        self.resolve(stmt.clause)
        self.resolve(stmt.then_branch)
        if stmt.else_branch is not None:
            self.resolve(stmt.else_branch)

    @resolve.register
    def _resolve_print_stmt(self, stmt: PrintStmt):
        self.resolve(stmt.expr)

    @resolve.register
    def _resolve_error(self, stmt: ErrorStmt):
        self.resolve(stmt.message)

    @resolve.register
    def _resolve_return(self, stmt: Return):
        if self.current_function == FunctionType.NONE:
            self.error_reporter.parse_error(
                stmt.keyword, "Can't return from top-level code."
            )
        if stmt.value is not None and self.current_function == FunctionType.INITIALIZER:
            self.error_reporter.parse_error(
                stmt.keyword, "Can't return a value from an initializer."
            )
        if stmt.value is not None:
            self.resolve(stmt.value)

    @resolve.register
    def _resolve_while_stmt(self, stmt: WhileStmt):
        self.resolve(stmt.condition)
        self.resolve(stmt.body)

    @resolve.register
    def _resolve_binary_logical(self, expr: Binary | Logical):
        self.resolve(expr.left)
        self.resolve(expr.right)

    @resolve.register
    def _resolve_set(self, expr: Set):
        self.resolve(expr.value)
        self.resolve(expr.obj)

    @resolve.register
    def _resolve_this(self, expr: This):
        if self.current_class == ClassType.NONE:
            self.error_reporter.parse_error(
                expr.keyword, "Can't use 'this' outside of a class."
            )
            return
        self.resolve_local(expr, expr.keyword)

    @resolve.register
    def _resolve_super(self, expr: Super):
        if self.current_class == ClassType.NONE:
            self.error_reporter.parse_error(
                expr.keyword, "Can't use 'super' outside of a class."
            )
        if self.current_class == ClassType.CLASS:
            self.error_reporter.parse_error(
                expr.keyword, "Can't use 'super' in a class with no superclass."
            )
        self.resolve_local(expr, expr.keyword)

    @resolve.register
    def _resolve_call(self, expr: Call):
        self.resolve(expr.callee)
        for argument in expr.arguments:
            self.resolve(argument)

    @resolve.register
    def _resolve_get(self, expr: Get):
        self.resolve(expr.obj)

    @resolve.register
    def _resolve_grouping(self, expr: Grouping):
        self.resolve(expr.expr)

    @resolve.register
    def _resolve_unary(self, expr: Unary):
        self.resolve(expr.right)


class FunctionType(StrEnum):
    NONE = auto()
    FUNCTION = auto()
    INITIALIZER = auto()
    METHOD = auto()


class ClassType(StrEnum):
    NONE = auto()
    CLASS = auto()
    SUBCLASS = auto()
