"""Structural causal models for intervention and actual-cause queries.

Pearl-style finite recursive structural causal models (SCMs): deterministic
structural equations, do-surgery (:meth:`StructuralCausalModel.intervene`),
recursive evaluation, descendant tracing, and per-variable domains.

The kernel is generic over variable names (plain :class:`str`) and over the
structural-equation evaluation callable. It has no dependency on any storage,
concept, or graph layer: a caller that has its own graph representation supplies
each equation's :attr:`StructuralEquation.evaluate` function and the SCM does the
rest.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import TypeAlias

# Variable values are opaque to the kernel: it only ever stores, compares, and
# hands them back to caller-supplied evaluation callables. ``object`` (not
# ``Any``) keeps that opacity honest under a strict type checker.
Value: TypeAlias = object


def _empty_domains() -> dict[str, tuple[Value, ...]]:
    return {}


@dataclass(frozen=True)
class StructuralEquation:
    """An equation F_X determining one endogenous variable from its parents."""

    target: str
    parents: tuple[str, ...]
    evaluate: Callable[[Mapping[str, Value]], Value]
    provenance: object | None = None
    domain: tuple[Value, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "target", str(self.target))
        object.__setattr__(
            self,
            "parents",
            tuple(str(parent) for parent in self.parents),
        )

    @classmethod
    def constant(
        cls,
        target: str,
        value: Value,
        *,
        provenance: object | None = None,
        domain: tuple[Value, ...] = (),
    ) -> StructuralEquation:
        return cls(
            target=str(target),
            parents=(),
            evaluate=lambda _values, value=value: value,
            provenance=provenance,
            domain=domain,
        )


@dataclass(frozen=True)
class StructuralCausalModel:
    """Finite recursive SCM with deterministic structural equations."""

    exogenous: frozenset[str]
    endogenous: frozenset[str]
    equations: Mapping[str, StructuralEquation]
    exogenous_assignment: Mapping[str, Value]
    domains: Mapping[str, tuple[Value, ...]] = field(default_factory=_empty_domains)

    def __post_init__(self) -> None:
        equations = {
            str(target): equation
            for target, equation in self.equations.items()
        }
        endogenous = frozenset(str(value) for value in self.endogenous) | frozenset(equations)
        exogenous_assignment = {
            str(name): value
            for name, value in self.exogenous_assignment.items()
        }
        exogenous = (
            frozenset(str(value) for value in self.exogenous)
            | frozenset(exogenous_assignment)
        ) - endogenous
        domains = {
            str(name): tuple(values)
            for name, values in self.domains.items()
        }
        for name, value in {**exogenous_assignment, **self._constant_values(equations)}.items():
            domain = domains.get(name, ())
            if value not in domain:
                domains[name] = (*domain, value)
        for equation in equations.values():
            if equation.domain:
                domain = domains.get(equation.target, ())
                domains[equation.target] = tuple(dict.fromkeys((*domain, *equation.domain)))
        object.__setattr__(self, "exogenous", exogenous)
        object.__setattr__(self, "endogenous", endogenous)
        object.__setattr__(self, "equations", equations)
        object.__setattr__(self, "exogenous_assignment", exogenous_assignment)
        object.__setattr__(self, "domains", domains)

    @staticmethod
    def _constant_values(
        equations: Mapping[str, StructuralEquation],
    ) -> dict[str, Value]:
        values: dict[str, Value] = {}
        for target, equation in equations.items():
            if equation.parents:
                continue
            try:
                values[target] = equation.evaluate({})
            except Exception:
                continue
        return values

    def intervene(
        self,
        assignment: Mapping[str, Value],
    ) -> StructuralCausalModel:
        normalized = {
            str(name): value
            for name, value in assignment.items()
        }
        equations = dict(self.equations)
        exogenous_assignment = dict(self.exogenous_assignment)
        endogenous = set(self.endogenous)
        exogenous = set(self.exogenous)
        domains = dict(self.domains)
        for target, value in normalized.items():
            domain = domains.get(target, ())
            if value not in domain:
                domains[target] = (*domain, value)
            if target in equations or target in endogenous:
                equations[target] = StructuralEquation.constant(
                    target,
                    value,
                    provenance=("intervention", str(target)),
                    domain=domains.get(target, ()),
                )
                endogenous.add(target)
                exogenous.discard(target)
            else:
                exogenous_assignment[target] = value
                exogenous.add(target)
        return StructuralCausalModel(
            exogenous=frozenset(exogenous),
            endogenous=frozenset(endogenous),
            equations=equations,
            exogenous_assignment=exogenous_assignment,
            domains=domains,
        )

    def evaluate(self) -> dict[str, Value]:
        values: dict[str, Value] = dict(self.exogenous_assignment)
        visiting: set[str] = set()

        def resolve(name: str) -> Value:
            if name in values:
                return values[name]
            equation = self.equations.get(name)
            if equation is None:
                raise ValueError(f"No value or structural equation for {name!r}")
            if name in visiting:
                raise ValueError(f"Cyclic structural equation dependency at {name!r}")
            visiting.add(name)
            try:
                for parent in equation.parents:
                    resolve(parent)
                value = equation.evaluate({str(key): item for key, item in values.items()})
                values[name] = value
                return value
            finally:
                visiting.discard(name)

        for name in sorted(self.endogenous):
            resolve(name)
        return values

    def descendants_of(self, roots: set[str]) -> frozenset[str]:
        frontier = {str(root) for root in roots}
        descendants = set(frontier)
        changed = True
        while changed:
            changed = False
            for target, equation in self.equations.items():
                if target in descendants:
                    continue
                if any(parent in descendants for parent in equation.parents):
                    descendants.add(target)
                    changed = True
        return frozenset(descendants)

    def domain_for(self, concept_id: str) -> tuple[Value, ...]:
        name = str(concept_id)
        if name in self.domains:
            return self.domains[name]
        actual = self.evaluate().get(name)
        if isinstance(actual, bool):
            return (False, True)
        return (actual,) if actual is not None else ()
