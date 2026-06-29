# causal-models

A small, storage-agnostic causal-reasoning kernel:

- **Structural causal models** (`causal_models.scm`) — finite recursive SCMs with
  deterministic structural equations, Pearl do-surgery (`StructuralCausalModel.intervene`),
  recursive evaluation, descendant tracing, and per-variable domains.
- **Intervention / observation worlds** (`causal_models.intervention`) —
  `InterventionWorld` (a do-world after surgery) and `ObservationWorld`
  (deterministic observation that fails closed on disagreement).
- **Actual causation** (`causal_models.actual_cause`) — Halpern's 2015 *modified*
  Halpern–Pearl definition: AC1 (cause and effect hold), AC2 (a witnessed
  contingency under which the cause is counterfactually necessary), and AC3
  (minimality), with a bounded witness search.

The kernel is generic. Variables are plain `str` names, values are opaque
(`object`), and each `StructuralEquation` carries its own `evaluate` callable, so
the package depends on nothing about how a caller stores concepts, claims, or
graphs. A caller with its own graph representation builds each equation's
`evaluate` function and hands the SCM the variable names; everything else —
do-surgery, counterfactual evaluation, actual-cause search — is provided here.

## Example

```python
from causal_models import StructuralCausalModel, StructuralEquation, InterventionWorld, actual_cause

scm = StructuralCausalModel(
    exogenous=frozenset({"U_L", "U_MD"}),
    endogenous=frozenset({"L", "MD", "FF"}),
    equations={
        "L": StructuralEquation("L", ("U_L",), lambda v: v["U_L"]),
        "MD": StructuralEquation("MD", ("U_MD",), lambda v: v["U_MD"]),
        "FF": StructuralEquation("FF", ("L", "MD"), lambda v: bool(v["L"]) or bool(v["MD"])),
    },
    exogenous_assignment={"U_L": True, "U_MD": True},
)

verdict = actual_cause(
    InterventionWorld(scm, {}),
    effect=lambda v: v["FF"] is True,
    candidate_cause={"L": True, "MD": True},
)
assert verdict.holds and verdict.criterion == "AC1+AC2+AC3"
```

## Literature

- J. Pearl, *Causality* (2nd ed., 2009) — structural causal models and the
  do-operator.
- J. Y. Halpern, "A Modification of the Halpern–Pearl Definition of Causality"
  (IJCAI 2015) — the modified-HP actual-cause definition implemented here.
