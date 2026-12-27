"""Tests for the number that a tiling shares with its symmetric images."""

from itertools import combinations, permutations, product

import pytest

from permuta import Perm
from tilings import GriddedPerm, Tiling, TrackingAssumption
from tilings.algorithms import symmetry_invariant
from tilings.assumptions import SkewComponentAssumption, SumComponentAssumption
from tilings.strategies import SymmetriesFactory


def images(tiling):
    """The tiling and its seven images, made by the symmetry strategies."""
    symmetries = SymmetriesFactory()(tiling)
    return frozenset(
        [tiling] + [symmetry(tiling).children[0] for symmetry in symmetries]
    )


def assert_one_number_for_each(tilings):
    """Check that two of the tilings share a number if they are images, and only then.

    Some of them have to be images of each other.
    """
    pairs = {(images(tiling), tiling.symmetry_invariant()) for tiling in tilings}
    all_images, numbers = map(set, zip(*pairs))
    assert len(pairs) == len(all_images) == len(numbers) < len(tilings)


def tiling_of_size(columns, rows, obstructions, assumptions=()):
    """A tiling with these obstructions, and with 012 and 210 in each cell.

    The two patterns are there so that no row or column is empty. Nothing is inferred.
    """
    cells = product(range(columns), range(rows))
    patts = (Perm((0, 1, 2)), Perm((2, 1, 0)))
    in_each_cell = [
        GriddedPerm.single_cell(patt, cell) for patt, cell in product(patts, cells)
    ]
    return Tiling(
        in_each_cell + list(obstructions),
        assumptions=assumptions,
        remove_empty_rows_and_cols=False,
        derive_empty=False,
        simplify=False,
    )


def griddings(length, columns, rows):
    """All gridded permutations of this length on a grid of this size."""
    cells = list(product(range(columns), range(rows)))
    candidates = [
        GriddedPerm(patt, pos)
        for patt, pos in product(Perm.of_length(length), product(cells, repeat=length))
    ]
    return [candidate for candidate in candidates if not candidate.contradictory()]


POINTS = [GriddedPerm.point_perm((0, 0)), GriddedPerm.point_perm((2, 1))]
TILING = Tiling(
    obstructions=[
        GriddedPerm.single_cell(Perm((0, 1)), (0, 0)),
        GriddedPerm.single_cell(Perm((0, 2, 1)), (1, 0)),
        GriddedPerm.single_cell(Perm((1, 2, 0)), (2, 1)),
        GriddedPerm(Perm((1, 0, 2)), ((0, 0), (1, 0), (2, 1))),
    ],
    requirements=[
        [GriddedPerm.point_perm((0, 0)), GriddedPerm.point_perm((1, 0))],
        [GriddedPerm.single_cell(Perm((1, 0)), (2, 1))],
    ],
)


@pytest.mark.parametrize(
    "tiling",
    [
        Tiling(),
        Tiling([GriddedPerm.empty_perm()]),
        Tiling([GriddedPerm.point_perm((0, 0))]),
        Tiling.from_string("0132"),
        TILING,
        TILING.add_assumption(TrackingAssumption(POINTS)),
        TILING.add_assumption(SumComponentAssumption(POINTS[:1])),
        TILING.add_assumption(SkewComponentAssumption(POINTS[1:])),
        TILING.add_assumptions(
            [
                TrackingAssumption(POINTS[:1]),
                SumComponentAssumption(POINTS[:1]),
                SkewComponentAssumption(POINTS[1:]),
            ]
        ),
    ],
)
def test_same_for_all_images(tiling):
    assert len({image.symmetry_invariant() for image in images(tiling)}) == 1


def test_the_large_example_has_eight_images():
    """So the test above is not about a tiling that is its own image."""
    assert len(images(TILING)) == 8


def test_same_if_the_dimensions_were_asked_before():
    """The dimensions add the obstructions of empty cells that were not derived."""

    def new_tiling():
        return Tiling(
            [GriddedPerm.single_cell(Perm((0, 1)), (1, 1))],
            derive_empty=False,
            remove_empty_rows_and_cols=False,
        )

    tiling = new_tiling()
    assert tiling.dimensions == (2, 2)
    assert new_tiling().symmetry_invariant() == tiling.symmetry_invariant()


@pytest.mark.parametrize("columns, rows", [(3, 1), (4, 1), (2, 2)])
def test_different_for_other_tilings(columns, rows):
    """Take the tilings with at most two obstructions of length 2.

    On the grids with four cells this tells apart two obstructions that only change
    partners, such as 01 in columns 0 and 2 and in columns 1 and 3, or in 0 and 3 and
    in 1 and 2.
    """
    crossing_and_local = griddings(2, columns, rows)
    tilings = [
        tiling_of_size(columns, rows, obstructions)
        for number in range(3)
        for obstructions in combinations(crossing_and_local, number)
    ]
    assert_one_number_for_each(tilings)


def test_different_for_other_assumptions():
    """Take the tilings with two of the three kinds of assumptions in two cells."""
    kinds = (TrackingAssumption, SumComponentAssumption, SkewComponentAssumption)
    points = griddings(1, 2, 2)
    tilings = [
        tiling_of_size(2, 2, [], [one_kind([one_point]), other_kind([other_point])])
        for one_kind, other_kind in product(kinds, repeat=2)
        for one_point, other_point in product(points, repeat=2)
    ]
    assert_one_number_for_each(tilings)


def test_different_if_sets_are_joined():
    """Two requirement lists or two assumptions are not one with the points of both."""
    cells = [(0, 0), (1, 0)]
    in_each_cell = [GriddedPerm.single_cell(Perm((0, 1)), cell) for cell in cells]
    first, second = map(GriddedPerm.point_perm, cells)
    apart = Tiling(in_each_cell, [[first], [second]])
    joined = Tiling(in_each_cell, [[first, second]])
    only_first = Tiling(in_each_cell, [[first]])
    assert apart.symmetry_invariant() != joined.symmetry_invariant()
    assert apart.symmetry_invariant() != only_first.symmetry_invariant()
    apart = Tiling(
        in_each_cell,
        assumptions=[TrackingAssumption([first]), TrackingAssumption([second])],
    )
    joined = Tiling(in_each_cell, assumptions=[TrackingAssumption([first, second])])
    assert apart.symmetry_invariant() != joined.symmetry_invariant()


def test_different_if_sets_change_roles():
    """Take one pattern as obstruction, one as requirement and one as assumption."""
    patts = (Perm((0, 1, 2)), Perm((3, 2, 1, 0)), Perm((2, 0, 3, 1)))
    tilings = [
        Tiling([obstruction], [[requirement]], [TrackingAssumption([tracked])])
        for obstruction, requirement, tracked in permutations(
            GriddedPerm.single_cell(patt, (0, 0)) for patt in patts
        )
    ]
    assert len(set(map(symmetry_invariant, tilings))) == 6
