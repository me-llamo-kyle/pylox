#!/usr/bin/env python3

from enum import StrEnum, auto
from dataclasses import dataclass


class TokenType(StrEnum):
    # Single-character tokens
    LEFT_PAREN = (auto(),)
    RIGHT_PAREN = (auto(),)
    LEFT_BRACE = (auto(),)
    RIGHT_BRACE = (auto(),)
    COMMA = (auto(),)
    DOT = (auto(),)
    MINUS = (auto(),)
    PLUS = (auto(),)
    SEMICOLON = (auto(),)
    SLASH = (auto(),)
    STAR = (auto(),)
    CARROT = (auto(),)

    BANG = (auto(),)
    BANG_EQUAL = (auto(),)
    EQUAL = (auto(),)
    EQUAL_EQUAL = (auto(),)
    GREATER = (auto(),)
    GREATER_EQUAL = (auto(),)
    LESS = (auto(),)
    LESS_EQUAL = (auto(),)

    IDENTIFIER = (auto(),)
    STRING = (auto(),)
    NUMBER = (auto(),)

    AND = (auto(),)
    CLASS = (auto(),)
    ELSE = (auto(),)
    FALSE = (auto(),)
    FUN = (auto(),)
    FOR = (auto(),)
    IF = (auto(),)
    NIL = (auto(),)
    OR = (auto(),)
    PRINT = (auto(),)
    RETURN = (auto(),)
    SUPER = (auto(),)
    THIS = (auto(),)
    TRUE = (auto(),)
    VAR = (auto(),)
    WHILE = (auto(),)
    IMPORT = (auto(),)
    ERROR = (auto(),)
    EOF = (auto(),)

    def __repr__(self):
        return f"<{self.name}>"

    def __str__(self):
        return self.__repr__()


@dataclass(frozen=True, eq=False)
class Token:
    token_type: TokenType
    lexeme: str
    literal: object
    line: int
