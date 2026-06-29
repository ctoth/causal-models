"""Pearl-style intervention and deterministic observation worlds.

:class:`InterventionWorld` snapshots an SCM after do-surgery (the target
equation is replaced by a constant, severing incoming edges).
:class:`ObservationWorld` instead preserves the equations and fails closed when a
deterministic observation disagrees with the model's computed value.

Both worlds are storage-agnostic. The only non-trivial coupling a caller needs is
:meth:`InterventionWorld.from_world`, which lifts any object implementing
:class:`SupportsCausalModel` into a do-world; the caller owns how its own world
representation produces a :class:`StructuralCausalModel`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol

from causal_models.scm import StructuralCausalModel, Value

INTERVENTION_CLAIM_PREFIX = "__intervention_"
OBSERVATION_CLAIM_PREFIX = "__observation_"


class CausalValueStatus(StrEnum):
    """Why a causal world could (or could not) supply a value for a variable."""

    DERIVED = "derived"
    NO_RELATIONSHIP = "no_relationship"


class SupportsCausalModel(Protocol):
    """A world that can yield the SCM intervention should be performed over.

    Returning ``None`` signals that no structural causal model is available (e.g.
    the world has no parameterization structure), which :meth:`InterventionWorld
    .from_world` turns into :class:`InterventionWorldUnavailable`.
    """

    def causal_model(self) -> StructuralCausalModel | None: ...


class InterventionWorldUnavailable(RuntimeError):
    """Raised when a world cannot supply the SCM needed for do-surgery."""


@dataclass(frozen=True)
class ObservationInconsistent(ValueError):
    concept_id: str
    observed_value: Value
    actual_value: Value

    def __init__(
        self,
        concept_id: str,
        observed_value: Value,
        actual_value: Value,
    ) -> None:
        object.__setattr__(self, "concept_id", str(concept_id))
        object.__setattr__(self, "observed_value", observed_value)
        object.__setattr__(self, "actual_value", actual_value)
        super().__init__(
            f"Observation {concept_id}={observed_value!r} disagrees "
            f"with deterministic SCM value {actual_value!r}"
        )


@dataclass(frozen=True)
class InterventionDiffEntry:
    concept_id: str
    old_value: Value
    new_value: Value

    def __post_init__(self) -> None:
        object.__setattr__(self, "concept_id", str(self.concept_id))


@dataclass(frozen=True)
class CausalValueResult:
    concept_id: str
    status: CausalValueStatus
    value: Value | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "concept_id", str(self.concept_id))


class InterventionWorld:
    """SCM snapshot after Pearl do-surgery."""

    def __init__(
        self,
        scm: StructuralCausalModel,
        assignment: Mapping[str, Value],
    ) -> None:
        self._base_scm = scm
        self._assignment = {
            str(concept_id): value
            for concept_id, value in assignment.items()
        }
        self.scm = scm.intervene(self._assignment)

    @classmethod
    def from_world(
        cls,
        world: SupportsCausalModel,
        assignment: Mapping[str, Value],
    ) -> InterventionWorld:
        scm = world.causal_model()
        if scm is None:
            raise InterventionWorldUnavailable(
                "intervention requires a structural causal model; got None"
            )
        return cls(scm, assignment)

    @property
    def base_scm(self) -> StructuralCausalModel:
        return self._base_scm

    @property
    def assignment(self) -> Mapping[str, Value]:
        return dict(self._assignment)

    def evaluate(self) -> Mapping[str, Value]:
        return self.scm.evaluate()

    def derived_value(self, concept_id: str) -> CausalValueResult:
        concept_key = str(concept_id)
        values = self.scm.evaluate()
        if concept_key not in values:
            return CausalValueResult(
                concept_id=concept_key,
                status=CausalValueStatus.NO_RELATIONSHIP,
            )
        return CausalValueResult(
            concept_id=concept_key,
            status=CausalValueStatus.DERIVED,
            value=values[concept_key],
        )

    def diff(self) -> dict[str, InterventionDiffEntry]:
        base_values = self._base_scm.evaluate()
        post_values = self.scm.evaluate()
        affected = self._base_scm.descendants_of(set(self._assignment))
        affected |= frozenset(self.scm.descendants_of(set(self._assignment)))
        result: dict[str, InterventionDiffEntry] = {}
        for concept_id in sorted(affected):
            old_value = base_values.get(concept_id)
            new_value = post_values.get(concept_id)
            if old_value != new_value:
                result[str(concept_id)] = InterventionDiffEntry(
                    concept_id=concept_id,
                    old_value=old_value,
                    new_value=new_value,
                )
        return result

    def trace_ids(self) -> tuple[str, ...]:
        return _trace_ids(INTERVENTION_CLAIM_PREFIX, self._assignment)


class ObservationWorld:
    """Deterministic observation: preserve equations and fail on disagreement."""

    def __init__(
        self,
        scm: StructuralCausalModel,
        assignment: Mapping[str, Value],
    ) -> None:
        self.scm = scm
        self._assignment = {
            str(concept_id): value
            for concept_id, value in assignment.items()
        }
        values = scm.evaluate()
        for concept_id, observed_value in self._assignment.items():
            actual_value = values.get(concept_id)
            if actual_value != observed_value:
                raise ObservationInconsistent(
                    concept_id,
                    observed_value,
                    actual_value,
                )

    @property
    def assignment(self) -> Mapping[str, Value]:
        return dict(self._assignment)

    def derived_value(self, concept_id: str) -> CausalValueResult:
        concept_key = str(concept_id)
        values = self.scm.evaluate()
        if concept_key not in values:
            return CausalValueResult(
                concept_id=concept_key,
                status=CausalValueStatus.NO_RELATIONSHIP,
            )
        return CausalValueResult(
            concept_id=concept_key,
            status=CausalValueStatus.DERIVED,
            value=values[concept_key],
        )

    def trace_ids(self) -> tuple[str, ...]:
        return _trace_ids(OBSERVATION_CLAIM_PREFIX, self._assignment)


def _trace_ids(
    prefix: str,
    assignment: Mapping[str, Value],
) -> tuple[str, ...]:
    return tuple(
        f"{prefix}{concept_id}"
        for concept_id in sorted(assignment)
    )
