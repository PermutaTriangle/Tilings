from itertools import combinations

import pytest

from comb_spec_searcher.exception import StrategyDoesNotApply
from tilings import GriddedPerm, Tiling
from tilings.assumptions import (
    SkewComponentAssumption,
    SumComponentAssumption,
    TrackingAssumption,
)
from tilings.strategies.monotone_sliding import (
    GeneralizedSlidingStrategy,
    MonotoneSlidingFactory,
)
from tilings.strategies.sliding import SlidingFactory

tiling = Tiling(
    obstructions=(
        GriddedPerm((0, 1), ((2, 0), (2, 0))),
        GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (1, 0))),
        GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (2, 0))),
        GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (3, 0))),
        GriddedPerm((0, 1, 2), ((1, 0), (2, 0), (3, 0))),
        GriddedPerm((0, 1, 2), ((1, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 2), ((2, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 2), ((3, 0), (3, 0), (3, 0))),
        GriddedPerm((3, 0, 1, 2), ((0, 0), (0, 0), (0, 0), (0, 0))),
        GriddedPerm((3, 0, 1, 2), ((0, 0), (0, 0), (0, 0), (1, 0))),
        GriddedPerm((3, 0, 1, 2), ((0, 0), (0, 0), (0, 0), (2, 0))),
        GriddedPerm((3, 0, 1, 2), ((0, 0), (0, 0), (0, 0), (3, 0))),
        GriddedPerm((3, 0, 1, 2), ((0, 0), (0, 0), (1, 0), (1, 0))),
        GriddedPerm((3, 0, 1, 2), ((0, 0), (0, 0), (1, 0), (2, 0))),
        GriddedPerm((3, 0, 1, 2), ((0, 0), (0, 0), (1, 0), (3, 0))),
        GriddedPerm((3, 0, 1, 2), ((0, 0), (0, 0), (2, 0), (3, 0))),
        GriddedPerm((3, 0, 1, 2), ((0, 0), (0, 0), (3, 0), (3, 0))),
    ),
    requirements=(),
    assumptions=(
        TrackingAssumption(
            (GriddedPerm((0,), ((2, 0),)), GriddedPerm((0,), ((3, 0),)))
        ),
        TrackingAssumption((GriddedPerm((0,), ((3, 0),)),)),
    ),
)

noslidetiling1 = Tiling(
    obstructions=(
        GriddedPerm((0, 1), ((0, 0), (0, 0))),
        GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (1, 0))),
        GriddedPerm((0, 1, 2, 3), ((2, 0), (2, 0), (2, 0), (2, 0))),
        GriddedPerm((0, 1, 3, 2), ((2, 0), (2, 0), (2, 0), (2, 0))),
        GriddedPerm((0, 1, 2, 3, 4), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 2, 4, 3), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 3, 2, 4), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 3, 4, 2), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 4, 2, 3), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 4, 3, 2), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 2, 3, 4, 1), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 2, 4, 3, 1), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (1, 0))),
        GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 0))),
        GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (3, 0))),
        GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (2, 0))),
        GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (3, 0))),
        GriddedPerm((0, 2, 1), ((0, 0), (1, 0), (3, 0))),
        GriddedPerm((0, 2, 1), ((1, 0), (1, 0), (3, 0))),
        GriddedPerm((0, 1, 2, 3), ((0, 0), (2, 0), (2, 0), (2, 0))),
        GriddedPerm((0, 1, 2, 3), ((0, 0), (2, 0), (2, 0), (3, 0))),
        GriddedPerm((0, 1, 2, 3), ((0, 0), (2, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 2, 3), ((1, 0), (2, 0), (2, 0), (2, 0))),
        GriddedPerm((0, 1, 2, 3), ((1, 0), (2, 0), (2, 0), (3, 0))),
        GriddedPerm((0, 1, 2, 3), ((1, 0), (2, 0), (3, 0), (3, 0))),
    ),
    requirements=(),
    assumptions=[TrackingAssumption((GriddedPerm((0,), ((0, 0),)),))],
)

noslidetiling2 = Tiling(
    obstructions=(
        GriddedPerm((0, 1), ((1, 0), (1, 0))),
        GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
        GriddedPerm((0, 1, 2, 3), ((2, 0), (2, 0), (2, 0), (2, 0))),
        GriddedPerm((0, 1, 3, 2), ((2, 0), (2, 0), (2, 0), (2, 0))),
        GriddedPerm((0, 1, 2, 3, 4), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 2, 4, 3), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 3, 2, 4), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 3, 4, 2), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 4, 2, 3), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 4, 3, 2), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 2, 3, 4, 1), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 2, 4, 3, 1), ((3, 0), (3, 0), (3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (1, 0))),
        GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (2, 0))),
        GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (3, 0))),
        GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 0))),
        GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (3, 0))),
        GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (3, 0))),
        GriddedPerm((0, 2, 1), ((0, 0), (1, 0), (3, 0))),
        GriddedPerm((0, 1, 2, 3), ((0, 0), (2, 0), (2, 0), (2, 0))),
        GriddedPerm((0, 1, 2, 3), ((0, 0), (2, 0), (2, 0), (3, 0))),
        GriddedPerm((0, 1, 2, 3), ((0, 0), (2, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 2, 3), ((1, 0), (2, 0), (2, 0), (2, 0))),
        GriddedPerm((0, 1, 2, 3), ((1, 0), (2, 0), (2, 0), (3, 0))),
        GriddedPerm((0, 1, 2, 3), ((1, 0), (2, 0), (3, 0), (3, 0))),
    ),
    requirements=(),
    assumptions=[TrackingAssumption((GriddedPerm((0,), ((1, 0),)),))],
)


def sanity_checker(rules):
    found_some = False
    for rule in rules:
        found_some = True
        for length in range(5):
            rule.sanity_check(length)
    return found_some


def test_sliding_factory():
    assert sanity_checker(SlidingFactory(True)(tiling))
    assert sanity_checker(SlidingFactory(True)(tiling.reverse()))
    assert sanity_checker(SlidingFactory(True)(tiling.rotate90()))
    assert sanity_checker(SlidingFactory(True)(tiling.rotate90().reverse()))


def test_monotone_sliding_factory():
    assert list(MonotoneSlidingFactory()(noslidetiling1)) == []
    assert list(MonotoneSlidingFactory()(noslidetiling2)) == []
    assert sanity_checker(MonotoneSlidingFactory()(tiling))
    assert sanity_checker(MonotoneSlidingFactory()(tiling.rotate90()))
    assert sanity_checker(MonotoneSlidingFactory()(tiling.rotate180()))
    assert sanity_checker(MonotoneSlidingFactory()(tiling.rotate270()))


component_assumption_classes = [SumComponentAssumption, SkewComponentAssumption]
untracked_tiling = tiling.remove_assumptions()


def with_assumption_on_each_set_of_cells(assumption_class, base_tiling):
    """Yield each nonempty set of the tiling's cells, and the tiling with an
    assumption of the class on them."""
    cells = sorted(base_tiling.active_cells)
    for size in range(1, len(cells) + 1):
        for chosen in combinations(cells, size):
            assumption = assumption_class.from_cells(chosen)
            yield chosen, base_tiling.add_assumption(assumption)


def test_sliding_keeps_a_sum_component_assumption():
    # Column 2 is decreasing and slides with column 1 or 3. The slide with column 3
    # would reorder the points that the assumption counts the components of.
    parent = untracked_tiling.add_assumption(
        SumComponentAssumption.from_cells([(3, 0)])
    )
    (rule,) = SlidingFactory()(parent)
    assert (rule.strategy.av_12, rule.strategy.av_123) == (2, 1)
    (child,) = rule.children
    assert child.assumptions == (SumComponentAssumption.from_cells([(3, 0)]),)
    assert sorted(parent.get_terms(3).items()) == [((0,), 47), ((1,), 43), ((2,), 9)]
    assert child.get_terms(3) == parent.get_terms(3)


@pytest.mark.parametrize("assumption_class", component_assumption_classes)
def test_sliding_component_assumptions(assumption_class):
    # A slide of the decreasing column 2 with column 1 or 3 is offered exactly when
    # the assumption misses both columns or is on the decreasing column alone.
    for cells, parent in with_assumption_on_each_set_of_cells(
        assumption_class, untracked_tiling
    ):
        columns = {x for x, _ in cells}
        expected = {
            (2, other) for other in (1, 3) if not columns & {2, other} or columns == {2}
        }
        rules = list(SlidingFactory()(parent))
        pairs = {(rule.strategy.av_12, rule.strategy.av_123) for rule in rules}
        assert pairs == expected
        for rule in rules:
            (child,) = rule.children
            assert all(isinstance(ass, assumption_class) for ass in child.assumptions)
        assert sanity_checker(rules) == bool(expected)


@pytest.mark.parametrize("assumption_class", component_assumption_classes)
@pytest.mark.parametrize(
    "symmetry, inverse",
    [
        (Tiling.reverse, Tiling.reverse),
        (Tiling.rotate90, Tiling.rotate270),
        (
            lambda tiling: tiling.rotate90().reverse(),
            lambda tiling: tiling.reverse().rotate270(),
        ),
    ],
)
def test_sliding_component_assumptions_with_symmetries(
    assumption_class, symmetry, inverse
):
    # The symmetric slides of an image are the slides of its tiling, so it offers
    # as many.
    found_some = False
    for _, parent in with_assumption_on_each_set_of_cells(
        assumption_class, symmetry(untracked_tiling)
    ):
        rules = list(SlidingFactory(use_symmetries=True)(parent))
        original = inverse(parent)
        assert len(rules) == len(list(SlidingFactory(use_symmetries=True)(original)))
        for rule in rules:
            (child,) = rule.children
            assert all(isinstance(ass, assumption_class) for ass in child.assumptions)
        found_some |= sanity_checker(rules)
    assert found_some


@pytest.mark.parametrize("assumption_class", component_assumption_classes)
@pytest.mark.parametrize(
    "symmetry",
    [
        lambda tiling: tiling,
        Tiling.reverse,
        Tiling.rotate90,
        lambda tiling: tiling.rotate90().reverse(),
    ],
)
def test_sliding_strategy_refuses_the_slides_left_out(assumption_class, symmetry):
    # A slide built by hand, as one decoded from a specification is, applies exactly
    # when the factory offers it, and then gives the factory's child.
    slides = [
        rule.strategy
        for rule in SlidingFactory(use_symmetries=True)(symmetry(untracked_tiling))
    ]
    assert len(slides) == 2
    applied = refused = 0
    for _, parent in with_assumption_on_each_set_of_cells(
        assumption_class, symmetry(untracked_tiling)
    ):
        offered = list(SlidingFactory(use_symmetries=True)(parent))
        for strategy in slides:
            children = [rule.children for rule in offered if rule.strategy == strategy]
            if children:
                assert strategy(parent).children == children[0]
                applied += 1
            else:
                with pytest.raises(StrategyDoesNotApply):
                    strategy(parent)
                refused += 1
    # Of the 30 slides, 2 on each of the 15 sets of cells, 8 keep what the assumption
    # counts.
    assert (applied, refused) == (8, 22)


@pytest.mark.parametrize("assumption_class", component_assumption_classes)
def test_monotone_sliding_refuses_component_assumptions(assumption_class):
    for rotated in (
        untracked_tiling,
        untracked_tiling.rotate90(),
        untracked_tiling.rotate180(),
        untracked_tiling.rotate270(),
    ):
        assert list(MonotoneSlidingFactory()(rotated))
        for _, parent in with_assumption_on_each_set_of_cells(
            assumption_class, rotated
        ):
            assert list(MonotoneSlidingFactory()(parent)) == []
    parent = untracked_tiling.add_assumption(assumption_class.from_cells([(0, 0)]))
    with pytest.raises(StrategyDoesNotApply):
        GeneralizedSlidingStrategy(1).decomposition_function(parent)


@pytest.mark.parametrize("second_class", component_assumption_classes)
@pytest.mark.parametrize("first_class", component_assumption_classes)
def test_sliding_two_component_assumptions(first_class, second_class):
    # A component assumption on one cell refuses the slide of column 2 with the
    # column of its cell, and a slide is offered only if neither assumption refuses
    # it. Each order of the two classes is taken, as Tiling sorts its assumptions.
    cells = sorted(untracked_tiling.active_cells)
    for first_cell, second_cell in combinations(cells, 2):
        parent = untracked_tiling.add_assumption(
            first_class.from_cells([first_cell])
        ).add_assumption(second_class.from_cells([second_cell]))
        assert len(parent.assumptions) == 2
        columns = {first_cell[0], second_cell[0]}
        expected = {(2, other) for other in (1, 3) if other not in columns}
        rules = list(SlidingFactory()(parent))
        pairs = {(rule.strategy.av_12, rule.strategy.av_123) for rule in rules}
        assert pairs == expected
        for rule in rules:
            (child,) = rule.children
            classes = {type(ass) for ass in child.assumptions}
            assert classes == {first_class, second_class}
        assert sanity_checker(rules) == bool(expected)


@pytest.mark.parametrize("assumption_class", component_assumption_classes)
def test_sliding_a_component_assumption_with_tracking_ones(assumption_class):
    # The tracking assumptions refuse no slide, and each assumption keeps its class.
    for cell in sorted(tiling.active_cells):
        parent = tiling.add_assumption(assumption_class.from_cells([cell]))
        expected = {(2, other) for other in (1, 3) if other != cell[0]}
        rules = list(SlidingFactory()(parent))
        pairs = {(rule.strategy.av_12, rule.strategy.av_123) for rule in rules}
        assert pairs == expected
        for rule in rules:
            (child,) = rule.children
            classes = sorted(type(ass).__name__ for ass in child.assumptions)
            assert classes == sorted(type(ass).__name__ for ass in parent.assumptions)
        assert sanity_checker(rules) == bool(expected)


@pytest.mark.parametrize("assumption_class", component_assumption_classes)
def test_monotone_sliding_refuses_a_component_assumption_with_a_tracking_one(
    assumption_class,
):
    # A tiling sorts its assumptions, the tracking ones after the component ones, so
    # the refusal must look at all of them.
    for rotated in (
        untracked_tiling,
        untracked_tiling.rotate90(),
        untracked_tiling.rotate180(),
        untracked_tiling.rotate270(),
    ):
        for cell in sorted(rotated.active_cells):
            tracked = rotated.add_assumption(TrackingAssumption.from_cells([cell]))
            assert list(MonotoneSlidingFactory()(tracked))
            for _, parent in with_assumption_on_each_set_of_cells(
                assumption_class, tracked
            ):
                assert list(MonotoneSlidingFactory()(parent)) == []
