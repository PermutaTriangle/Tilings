import pytest

from tilings import GriddedPerm, Tiling
from tilings.assumptions import (
    SkewComponentAssumption,
    SumComponentAssumption,
    TrackingAssumption,
)
from tilings.strategies.symmetry import (
    SymmetriesFactory,
    TilingAntidiagonal,
    TilingComplement,
    TilingInverse,
    TilingReverse,
    TilingRotate90,
    TilingRotate180,
    TilingRotate270,
)


def test_symmetries():
    t = Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((1, 1), (1, 1))),
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
            GriddedPerm((1, 2, 0), ((0, 0), (0, 2), (0, 0))),
            GriddedPerm((1, 3, 0, 2), ((0, 0), (0, 0), (0, 0), (0, 0))),
            GriddedPerm((1, 3, 0, 2), ((0, 2), (0, 2), (0, 0), (0, 2))),
            GriddedPerm((0, 1, 2), ((0, 2),) * 3),
        ),
        requirements=((GriddedPerm((0,), ((1, 1),)),),),
        assumptions=(),
    )
    for strat in SymmetriesFactory()(t):
        rule = strat(t)
        rule.sanity_check(1)
        rule.sanity_check(4)


@pytest.mark.parametrize(
    "symmetry, strategy",
    (
        ("reverse", TilingReverse),
        ("complement", TilingComplement),
        ("inverse", TilingInverse),
        ("antidiagonal", TilingAntidiagonal),
        ("rotate90", TilingRotate90),
        ("rotate180", TilingRotate180),
        ("rotate270", TilingRotate270),
    ),
)
def test_symmetry_methods_agree_with_strategies(symmetry, strategy):
    point = GriddedPerm.point_perm((0, 0))
    for t in (
        Tiling.from_string("321").add_assumption(SumComponentAssumption([point])),
        Tiling.from_string("132").add_assumption(SkewComponentAssumption([point])),
        Tiling.from_string("231").add_assumption(TrackingAssumption([point])),
    ):
        assert getattr(t, symmetry)() == strategy().decomposition_function(t)[0]


@pytest.mark.parametrize(
    "strategy",
    (
        TilingReverse,
        TilingComplement,
        TilingInverse,
        TilingAntidiagonal,
        TilingRotate90,
        TilingRotate180,
        TilingRotate270,
    ),
)
def test_symmetry_rules_with_assumptions(strategy):
    # extra_parameters maps each assumption's parameter to its image's, which
    # the sanity check counts with
    point = GriddedPerm.point_perm((0, 0))
    for t in (
        Tiling.from_string("321").add_assumption(SumComponentAssumption([point])),
        Tiling.from_string("132").add_assumption(SkewComponentAssumption([point])),
        Tiling.from_string("231").add_assumption(TrackingAssumption([point])),
    ):
        assert strategy()(t).sanity_check(4)
