# Changelog

## 0.1.0

Initial extraction from propstore `world/{scm,intervention,actual_cause}.py`.

- `causal_models.scm`: `StructuralEquation`, `StructuralCausalModel` (Pearl
  do-surgery via `intervene`, recursive `evaluate`, `descendants_of`,
  `domain_for`). Generic over variable-name strings and the equation `evaluate`
  callable; no storage/graph dependency.
- `causal_models.intervention`: `InterventionWorld`, `ObservationWorld`,
  `ObservationInconsistent`, `InterventionDiffEntry`, `CausalValueResult`,
  package-owned `CausalValueStatus`, `InterventionWorldUnavailable`, and the
  `SupportsCausalModel` protocol consumed by `InterventionWorld.from_world`.
- `causal_models.actual_cause`: Halpern 2015 modified-HP `actual_cause` with
  `ActualCauseVerdict`/`ActualCauseWitness` and a bounded witness search
  (`EnumerationExceeded`).
