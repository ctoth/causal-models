from __future__ import annotations

import pytest

from causal_models import (
    InterventionWorld,
    InterventionWorldUnavailable,
    StructuralCausalModel,
)

from helpers import simple_chain_scm


class _ModelWorld:
    def __init__(self, scm: StructuralCausalModel | None) -> None:
        self._scm = scm

    def causal_model(self) -> StructuralCausalModel | None:
        return self._scm


def test_from_world_lifts_a_supplied_causal_model() -> None:
    world = InterventionWorld.from_world(_ModelWorld(simple_chain_scm()), {"Y": 99})

    assert world.scm.evaluate()["Z"] == 100


def test_from_world_without_a_causal_model_is_unavailable() -> None:
    with pytest.raises(InterventionWorldUnavailable, match="structural causal model"):
        InterventionWorld.from_world(_ModelWorld(None), {"Y": 99})
