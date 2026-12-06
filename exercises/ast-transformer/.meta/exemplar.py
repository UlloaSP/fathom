"""Solución de referencia de ast-transformer."""
from __future__ import annotations

from typing import Callable, Optional

import clingo
from clingo import ast
from clingo.ast import AST, ASTType, Sign, Transformer, UnaryOperator


def _parse(program: str) -> list[AST]:
    statements: list[AST] = []
    ast.parse_string(program, statements.append)
    return statements


def _map_predicate(term: AST, fn: Callable[[AST], AST]) -> AST:
    """Aplica `fn` al Function que hace de predicado dentro de SymbolicAtom.symbol.

    Contempla la negación clásica (-p) y los pools (p(1;2)). Devuelve el mismo
    objeto si nada cambia, que es lo que espera Transformer.
    """
    if term.ast_type == ASTType.Function:
        return fn(term)
    if term.ast_type == ASTType.UnaryOperation and term.operator_type == UnaryOperator.Minus:
        inner = _map_predicate(term.argument, fn)
        return term if inner is term.argument else term.update(argument=inner)
    if term.ast_type == ASTType.Pool:
        alternatives = [_map_predicate(alt, fn) for alt in term.arguments]
        if all(new is old for new, old in zip(alternatives, term.arguments)):
            return term
        return term.update(arguments=alternatives)
    return term


class RenamePredicate(Transformer):
    def __init__(self, old: str, new: str) -> None:
        self.old = old
        self.new = new

    def _rename(self, fn: AST) -> AST:
        return fn.update(name=self.new) if fn.name == self.old else fn

    def visit_SymbolicAtom(self, atom: AST) -> AST:
        symbol = _map_predicate(atom.symbol, self._rename)
        return atom if symbol is atom.symbol else atom.update(symbol=symbol)

    def visit_ShowSignature(self, show: AST) -> AST:
        return show.update(name=self.new) if show.name == self.old else show


def rename_predicate(program: str, old: str, new: str) -> list[str]:
    transformer = RenamePredicate(old, new)
    return [str(transformer(stm)) for stm in _parse(program)]


def _parse_term(text: str) -> AST:
    rule = _parse(f"x({text}).")[1]
    return rule.head.atom.symbol.arguments[0]


class AddArgument(Transformer):
    def __init__(self, name: str, arity: int, term: AST) -> None:
        self.name = name
        self.arity = arity
        self.term = term

    def _extend(self, fn: AST) -> AST:
        if fn.name == self.name and len(fn.arguments) == self.arity:
            return fn.update(arguments=[*fn.arguments, self.term])
        return fn

    def visit_SymbolicAtom(self, atom: AST) -> AST:
        symbol = _map_predicate(atom.symbol, self._extend)
        return atom if symbol is atom.symbol else atom.update(symbol=symbol)

    def visit_ShowSignature(self, show: AST) -> AST:
        if show.name == self.name and show.arity == self.arity:
            return show.update(arity=self.arity + 1)
        return show


def add_argument(program: str, signature: str, term: str) -> list[str]:
    name, arity = signature.rsplit("/", 1)
    transformer = AddArgument(name, int(arity), _parse_term(term))
    return [str(transformer(stm)) for stm in _parse(program)]


class AddBodyLiteral(Transformer):
    def __init__(self, literal: AST) -> None:
        self.literal = literal

    def visit_Rule(self, rule: AST) -> AST:
        return rule.update(body=[*rule.body, self.literal])


def add_body_literal(program: str, literal: str) -> list[str]:
    parsed = _parse(f":- {literal}.")[1].body[0]
    transformer = AddBodyLiteral(parsed)
    return [str(transformer(stm)) for stm in _parse(program)]


def _is_constraint(stm: AST) -> bool:
    head = stm.head
    return (
        head.ast_type == ASTType.Literal
        and head.atom.ast_type == ASTType.BooleanConstant
        and not head.atom.value
    )


class Relax(Transformer):
    def visit_Rule(self, rule: AST) -> Optional[AST]:
        if _is_constraint(rule):
            return None
        body = [lit for lit in rule.body if not (lit.ast_type == ASTType.Literal and lit.sign != Sign.NoSign)]
        return rule if len(body) == len(rule.body) else rule.update(body=body)


def relax(program: str) -> list[str]:
    transformer = Relax()
    result = []
    for stm in _parse(program):
        new = transformer(stm)
        if new is not None:
            result.append(str(new))
    return result


def answer_sets_after(program: str, transform: Callable[[AST], Optional[AST]]) -> list[list[str]]:
    ctl = clingo.Control(["0"])
    with ast.ProgramBuilder(ctl) as builder:
        def on_statement(stm: AST) -> None:
            new = transform(stm)
            if new is not None:
                builder.add(new)

        ast.parse_string(program, on_statement)
    ctl.ground()
    models: list[list[str]] = []
    ctl.solve(on_model=lambda m: models.append(sorted(str(s) for s in m.symbols(shown=True))))
    return sorted(models)
