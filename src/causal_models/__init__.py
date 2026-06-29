"""causal-models — Pearl do-calculus + Halpern modified-HP actual causation.

A storage-agnostic causal-reasoning kernel:

- :mod:`causal_models.scm` — finite recursive structural causal models with
  Pearl do-surgery, recursive evaluation, and descendant tracing.
- :mod:`causal_models.intervention` — :class:`InterventionWorld` (do-world) and
  :class:`ObservationWorld` (deterministic observe), with a package-owned
  :class:`CausalValueStatus`.
- :mod:`causal_models.actual_cause` — Halpern 2015 modified-HP actual-cause
  evaluation (AC1/AC2/AC3) with bounded witness search.

Everything is keyed by plain variable-name strings and parameterized by the
structural-equation evaluation callable, so the package imports nothing about how
a caller stores concepts, claims, or graphs.
"""

from __future__ import annotations

from causal_models.actual_cause import (
    ActualCauseCriterion,
    ActualCauseVerdict,
    ActualCauseWitness,
    EffectPredicate,
    EnumerationExceeded,
    actual_cause,
)
from causal_models.intervention import (
    INTERVENTION_CLAIM_PREFIX,
    OBSERVATION_CLAIM_PREFIX,
    CausalValueResult,
    CausalValueStatus,
    InterventionDiffEntry,
    InterventionWorld,
    InterventionWorldUnavailable,
    ObservationInconsistent,
    ObservationWorld,
    SupportsCausalModel,
)
from causal_models.scm import StructuralCausalModel, StructuralEquation, Value

__all__ = [
    "INTERVENTION_CLAIM_PREFIX",
    "OBSERVATION_CLAIM_PREFIX",
    "ActualCauseCriterion",
    "ActualCauseVerdict",
    "ActualCauseWitness",
    "CausalValueResult",
    "CausalValueStatus",
    "EffectPredicate",
    "EnumerationExceeded",
    "InterventionDiffEntry",
    "InterventionWorld",
    "InterventionWorldUnavailable",
    "ObservationInconsistent",
    "ObservationWorld",
    "StructuralCausalModel",
    "StructuralEquation",
    "SupportsCausalModel",
    "Value",
    "actual_cause",
]
