import json
from array import array
from collections import Counter
from itertools import chain, islice, permutations, product

import pytest
import sympy

from permuta import Perm
from tilings import GriddedPerm, Tiling
from tilings.algorithms import Fusion as FusionAlg
from tilings.algorithms import GriddedPermSearch
from tilings.assumptions import (
    SkewComponentAssumption,
    SumComponentAssumption,
    TrackingAssumption,
)
from tilings.exception import InvalidOperationError
from tilings.tiling import _count_from_bytes, _count_to_bytes


@pytest.fixture
def compresstil():
    """Returns a tiling that has both obstructions and requirements. For
    testing compression and json."""
    return Tiling(
        obstructions=(
            GriddedPerm((0,), ((1, 0),)),
            GriddedPerm((0,), ((2, 1),)),
            GriddedPerm((0, 1), ((1, 1), (1, 1))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
            GriddedPerm((1, 0), ((1, 1), (2, 0))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 1))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (2, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 1), (0, 1))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 1), (1, 1))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (2, 0))),
            GriddedPerm((1, 0, 2), ((0, 1), (0, 0), (1, 1))),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 1, 3, 2), ((0, 1), (0, 1), (0, 1), (0, 1))),
            GriddedPerm((0, 1, 3, 2), ((0, 1), (0, 1), (0, 1), (1, 1))),
            GriddedPerm((0, 2, 1, 3), ((0, 1), (0, 1), (0, 1), (0, 1))),
            GriddedPerm((0, 2, 1, 3), ((0, 1), (0, 1), (0, 1), (1, 1))),
            GriddedPerm((0, 2, 3, 1), ((0, 1), (0, 1), (0, 1), (0, 1))),
            GriddedPerm((0, 2, 3, 1), ((0, 1), (0, 1), (0, 1), (1, 1))),
            GriddedPerm((2, 0, 1, 3), ((0, 1), (0, 1), (0, 1), (0, 1))),
            GriddedPerm((2, 0, 1, 3), ((0, 1), (0, 1), (0, 1), (1, 1))),
        ),
        requirements=(
            (GriddedPerm((0,), ((1, 1),)), GriddedPerm((0,), ((2, 0),))),
            (GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (0, 0))),),
        ),
    )


@pytest.fixture
def empty_tiling():
    return Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 0), (0, 1))),
            GriddedPerm((1, 0), ((0, 1), (0, 0))),
        ),
        requirements=(
            (GriddedPerm((0,), ((0, 0),)),),
            (GriddedPerm((0,), ((0, 1),)),),
        ),
    )


@pytest.fixture
def finite_tiling():
    return Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 0), (0, 0))),
            GriddedPerm((0, 1), ((0, 1), (0, 1))),
            GriddedPerm((2, 1, 0), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((2, 1, 0), ((0, 1), (0, 1), (0, 1))),
            GriddedPerm((3, 2, 1, 0), ((0, 1), (0, 1), (0, 0), (0, 0))),
        ),
        requirements=((GriddedPerm((0,), ((0, 0),)),),),
    )


@pytest.fixture
def factorable_tiling():
    return Tiling(
        obstructions=[
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 2, 1), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((2, 1, 0), ((2, 2), (2, 2), (2, 2))),
            GriddedPerm((2, 0, 1), ((2, 3), (2, 3), (2, 3))),
            GriddedPerm((1, 0, 2), ((5, 4), (5, 4), (5, 4))),
            GriddedPerm((2, 0, 1), ((5, 4), (5, 4), (5, 4))),
            GriddedPerm((1, 2, 0), ((4, 6), (4, 6), (4, 6))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (2, 2))),
            GriddedPerm((0, 1, 2, 3), ((2, 2), (2, 2), (2, 3), (2, 3))),
            GriddedPerm((0, 1), ((6, 4), (6, 4))),
            GriddedPerm((1, 0), ((6, 4), (6, 4))),
            GriddedPerm((0, 1), ((7, 7), (7, 7))),
        ],
        requirements=[
            [
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((1, 0), ((4, 6), (4, 6))),
            ],
            [GriddedPerm((0,), ((6, 4),))],
        ],
    )


@pytest.fixture
def obs_inf_til():
    return Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((0, 1), (0, 1))),
            GriddedPerm((1, 0), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((0, 1), (0, 1))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 1), (0, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 1))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 1), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
        ],
        requirements=[[GriddedPerm((1, 0), ((0, 1), (0, 0)))]],
    )


@pytest.fixture
def typical_redundant_obstructions():
    """Returns a very typical list of obstructions clustered together in a
    corner of a tiling."""
    return [
        GriddedPerm((0, 1), ((1, 0), (1, 0))),
        GriddedPerm((0, 1), ((1, 0), (2, 0))),
        GriddedPerm((0, 1), ((1, 0), (3, 0))),
        GriddedPerm((0, 1), ((2, 0), (2, 0))),
        GriddedPerm((0, 1), ((2, 0), (3, 0))),
        GriddedPerm((0, 1), ((3, 1), (3, 1))),
        GriddedPerm((1, 0), ((3, 0), (3, 0))),
        GriddedPerm((1, 0), ((3, 1), (3, 0))),
        GriddedPerm((1, 0), ((3, 1), (3, 1))),
        GriddedPerm((0, 1, 2), ((3, 0), (3, 0), (3, 0))),
        GriddedPerm((0, 1, 2), ((3, 0), (3, 0), (3, 1))),
        GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (1, 0))),
        GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (2, 0))),
        GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (3, 0))),
        GriddedPerm((2, 1, 0), ((1, 0), (2, 0), (2, 0))),
        GriddedPerm((2, 1, 0), ((1, 0), (2, 0), (3, 0))),
        GriddedPerm((2, 1, 0), ((2, 0), (2, 0), (2, 0))),
        GriddedPerm((2, 1, 0), ((2, 0), (2, 0), (3, 0))),
        GriddedPerm((3, 2, 1, 0), ((1, 1), (2, 0), (2, 0), (2, 0))),
        GriddedPerm((3, 2, 1, 0), ((2, 1), (2, 1), (3, 0), (3, 0))),
    ]


@pytest.fixture
def typical_redundant_requirements():
    """Returns a very typical list of requirements of a tiling."""
    return [
        [
            GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 3))),
            GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 4))),
            GriddedPerm((1, 0, 2), ((0, 0), (1, 0), (2, 3))),
            GriddedPerm((1, 0, 2), ((0, 1), (1, 0), (2, 3))),
        ],
        [
            GriddedPerm((0, 1, 2), ((2, 3), (2, 3), (2, 3))),
            GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (1, 0))),
        ],
        [
            GriddedPerm((0, 1), ((1, 0), (3, 0))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((0, 1), ((2, 0), (3, 0))),
            GriddedPerm((0, 1), ((2, 0), (3, 1))),
        ],
        [
            GriddedPerm((1, 0), ((3, 3), (3, 1))),
            GriddedPerm((1, 0), ((3, 1), (3, 1))),
            GriddedPerm((1, 0), ((3, 1), (3, 0))),
        ],
    ]


@pytest.mark.filterwarnings("ignore::UserWarning")
def test_constructor_no_requirements(typical_redundant_obstructions):
    """Tests the constructor of Tiling, thereby the minimization methods used
    in the constructor with different options for remove_empty_rows_and_cols and
    derive_empty. Proper update of the dimensions of the tiling and proper
    computation of empty and active cells.

    Tests without any requirements.
    """
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        remove_empty_rows_and_cols=False,
        derive_empty=False,
        simplify=False,
    )
    assert len(tiling._obstructions) == 20
    assert len(tiling._requirements) == 0
    (i, j) = tiling.dimensions
    assert i == 4
    assert j == 2

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        remove_empty_rows_and_cols=False,
        derive_empty=False,
        simplify=True,
    )
    assert len(tiling._obstructions) == 18
    assert len(tiling._requirements) == 0
    (i, j) = tiling.dimensions
    assert i == 4
    assert j == 2

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        remove_empty_rows_and_cols=False,
        derive_empty=True,
        simplify=False,
    )

    assert len(tiling._obstructions) == 22
    assert len(tiling._requirements) == 0
    (i, j) = tiling.dimensions
    assert i == 4
    assert j == 2
    assert tiling.empty_cells == {(0, 0), (0, 1)}
    assert tiling.active_cells == {(1, 0), (1, 1), (2, 0), (2, 1), (3, 0), (3, 1)}

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        remove_empty_rows_and_cols=False,
        derive_empty=True,
        simplify=True,
    )

    assert len(tiling._obstructions) == 22
    assert len(tiling._requirements) == 0
    (i, j) = tiling.dimensions
    assert i == 4
    assert j == 2
    assert tiling.empty_cells == {(0, 0), (0, 1), (1, 1), (2, 1)}
    assert tiling.active_cells == {(1, 0), (2, 0), (3, 0), (3, 1)}

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        remove_empty_rows_and_cols=True,
        derive_empty=True,
        simplify=False,
    )

    (i, j) = tiling.dimensions
    assert i == 3
    assert j == 2
    assert tiling.empty_cells == set()
    assert tiling.active_cells == {(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1)}
    assert len(tiling._obstructions) == 20
    assert len(tiling._requirements) == 0

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        remove_empty_rows_and_cols=True,
        derive_empty=True,
        simplify=True,
    )

    (i, j) = tiling.dimensions
    assert i == 3
    assert j == 2
    assert tiling.empty_cells == {(0, 1), (1, 1)}
    assert tiling.active_cells == {(0, 0), (1, 0), (2, 0), (2, 1)}
    assert len(tiling._obstructions) == 20
    assert len(tiling._requirements) == 0

    tiling2 = Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((0, 0), (0, 0))),
            GriddedPerm((0, 1), ((0, 0), (1, 0))),
            GriddedPerm((0, 1), ((0, 0), (2, 0))),
            GriddedPerm((0, 1), ((1, 0), (1, 0))),
            GriddedPerm((0, 1), ((1, 0), (2, 0))),
            GriddedPerm((0, 1), ((2, 1), (2, 1))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((1, 0), ((2, 1), (2, 0))),
            GriddedPerm((1, 0), ((2, 1), (2, 1))),
            GriddedPerm((0, 1, 2), ((2, 0), (2, 0), (2, 0))),
            GriddedPerm((0, 1, 2), ((2, 0), (2, 0), (2, 1))),
            GriddedPerm((2, 1, 0), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((2, 1, 0), ((0, 0), (0, 0), (1, 0))),
            GriddedPerm((2, 1, 0), ((0, 0), (0, 0), (2, 0))),
            GriddedPerm((2, 1, 0), ((0, 0), (1, 0), (1, 0))),
            GriddedPerm((2, 1, 0), ((0, 0), (1, 0), (2, 0))),
            GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (2, 0))),
        ],
        remove_empty_rows_and_cols=True,
        derive_empty=True,
        simplify=True,
    )

    assert tiling == tiling2


def test_constructor_with_requirements(
    typical_redundant_obstructions, typical_redundant_requirements
):
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
        remove_empty_rows_and_cols=False,
        derive_empty=False,
    )
    assert len(tiling._obstructions) == 18
    assert len(tiling._requirements) == 4
    (i, j) = tiling.dimensions
    assert i == 4
    assert j == 5

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
        remove_empty_rows_and_cols=False,
        derive_empty=True,
    )

    assert len(tiling._obstructions) == 29
    assert len(tiling._requirements) == 4
    (i, j) = tiling.dimensions
    assert i == 4
    assert j == 5
    assert tiling.empty_cells == {
        (0, 2),
        (0, 3),
        (0, 4),
        (1, 1),
        (1, 2),
        (1, 3),
        (1, 4),
        (2, 1),
        (2, 2),
        (3, 2),
        (3, 4),
    }
    assert tiling.active_cells == {
        (0, 0),
        (0, 1),
        (1, 0),
        (2, 0),
        (2, 3),
        (2, 4),
        (3, 0),
        (3, 1),
        (3, 3),
    }

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
        remove_empty_rows_and_cols=True,
        derive_empty=True,
    )

    (i, j) = tiling.dimensions
    assert i == 4
    assert j == 4
    assert tiling.empty_cells == {
        (0, 2),
        (0, 3),
        (1, 1),
        (1, 2),
        (1, 3),
        (2, 1),
        (3, 3),
    }
    assert tiling.active_cells == {
        (0, 0),
        (0, 1),
        (1, 0),
        (2, 0),
        (2, 2),
        (2, 3),
        (3, 0),
        (3, 1),
        (3, 2),
    }
    assert len(tiling._obstructions) == 25
    assert len(tiling._requirements) == 4

    tiling2 = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=[
            [GriddedPerm((0, 1), [(2, 0), (3, 1)])],
            [GriddedPerm((1, 0), [(3, 2), (3, 1)])],
            [
                GriddedPerm((0, 1, 2), [(0, 0), (1, 0), (2, 2)]),
                GriddedPerm((0, 1, 2), [(0, 0), (1, 0), (2, 3)]),
                GriddedPerm((1, 0, 2), [(0, 0), (1, 0), (2, 2)]),
                GriddedPerm((1, 0, 2), [(0, 1), (1, 0), (2, 2)]),
            ],
            [
                GriddedPerm((0, 1, 2), [(2, 2), (2, 2), (2, 2)]),
                GriddedPerm((1, 0, 2), [(0, 0), (0, 0), (0, 0)]),
            ],
        ],
        remove_empty_rows_and_cols=True,
        derive_empty=True,
    )
    assert tiling == tiling2


@pytest.mark.filterwarnings("ignore::UserWarning")
def test_bytes_noreq(typical_redundant_obstructions):
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        remove_empty_rows_and_cols=False,
        derive_empty=False,
    )

    assert tiling == Tiling.from_bytes(tiling.to_bytes())

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        remove_empty_rows_and_cols=False,
        derive_empty=True,
    )

    assert tiling == Tiling.from_bytes(tiling.to_bytes())

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        remove_empty_rows_and_cols=True,
        derive_empty=True,
    )
    assert tiling == Tiling.from_bytes(tiling.to_bytes())


def test_from_string():
    string = "123_231_45321"
    assert Tiling.from_string(string) == Tiling(
        [
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((1, 2, 0), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((3, 4, 2, 1, 0), ((0, 0), (0, 0), (0, 0), (0, 0), (0, 0))),
        ]
    )
    string = "3201_1032"
    assert Tiling.from_string(string) == Tiling(
        [
            GriddedPerm((3, 2, 0, 1), ((0, 0), (0, 0), (0, 0), (0, 0))),
            GriddedPerm((1, 0, 3, 2), ((0, 0), (0, 0), (0, 0), (0, 0))),
        ]
    )
    string = "3142"
    assert Tiling.from_string(string) == Tiling(
        [GriddedPerm((2, 0, 3, 1), ((0, 0), (0, 0), (0, 0), (0, 0)))]
    )


def test_from_perms():
    t = Tiling.from_perms(
        [Perm((0, 1, 2)), Perm((0, 2, 1, 3))], [[Perm((0, 1)), Perm((1, 0))]]
    )
    assert t == Tiling(
        obstructions=[
            GriddedPerm((0, 1, 2), ((0, 0),) * 3),
            GriddedPerm((0, 2, 1, 3), ((0, 0),) * 4),
        ],
        requirements=[
            [
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((1, 0), ((0, 0),) * 2),
            ]
        ],
    )


def test_bytes(compresstil):
    assert compresstil == Tiling.from_bytes(compresstil.to_bytes())
    assert compresstil.to_bytes() == compresstil.to_bytes()
    assert (
        compresstil.to_bytes()
        == Tiling(compresstil.obstructions, compresstil.requirements).to_bytes()
    )


def gridded_perms_of_length_nine(count):
    """The first count perms of length 9, none of which contains another, as
    gridded perms in the cell (0, 0)."""
    return [
        GriddedPerm.single_cell(Perm(values), (0, 0))
        for values in islice(permutations(range(9)), count)
    ]


def unsimplified_tiling(obstructions=(), requirements=(), assumptions=()):
    return Tiling(
        obstructions,
        requirements,
        assumptions,
        remove_empty_rows_and_cols=False,
        derive_empty=False,
        simplify=False,
    )


@pytest.mark.parametrize(
    "count, length_of_count",
    [
        (0, 1),
        (127, 1),
        (128, 2),
        (16383, 2),
        (16384, 3),
        (2**21 - 1, 3),
        (2**21, 4),
        (2**64, 10),
    ],
)
def test_count_to_bytes_and_back(count, length_of_count):
    count_bytes = _count_to_bytes(count)
    assert len(count_bytes) == length_of_count
    # a byte with its top bit set on either side, which reading the count leaves
    compressed = array("B", [255] + count_bytes + [255])
    assert _count_from_bytes(compressed, 1) == (count, 1 + length_of_count)


@pytest.mark.parametrize(
    "count, length_of_count", [(0, 1), (127, 1), (128, 2), (16383, 2), (16384, 3)]
)
def test_bytes_of_obstructions_at_each_length_of_count(count, length_of_count):
    tiling = unsimplified_tiling(gridded_perms_of_length_nine(count))
    compressed = tiling.to_bytes()
    # the count, then each gridded perm's length, values and cells, then no
    # requirement lists
    assert len(compressed) == length_of_count + count * (1 + 9 + 2 * 9) + 1
    assert Tiling.from_bytes(compressed) == tiling


@pytest.mark.parametrize(
    "make_tiling",
    [
        lambda gps: unsimplified_tiling(obstructions=gps),
        lambda gps: unsimplified_tiling(requirements=[[gp] for gp in gps]),
        lambda gps: unsimplified_tiling(requirements=[gps]),
        lambda gps: unsimplified_tiling(
            assumptions=[TrackingAssumption([gp]) for gp in gps]
        ),
        lambda gps: unsimplified_tiling(assumptions=[TrackingAssumption(gps)]),
    ],
    ids=[
        "obstructions",
        "requirement lists",
        "a requirement list",
        "assumptions",
        "an assumption",
    ],
)
def test_bytes_of_65536_gridded_perms(make_tiling):
    # each length was written in two bytes, so a list of 65,536 came back empty
    tiling = make_tiling(gridded_perms_of_length_nine(65536))
    assert Tiling.from_bytes(tiling.to_bytes()) == tiling


@pytest.mark.parametrize(
    "assumption_type",
    [TrackingAssumption, SumComponentAssumption, SkewComponentAssumption],
)
def test_bytes_of_each_type_of_assumption(assumption_type):
    # an assumption's type is written as a byte of its own, 0, 1 or 2
    point = GriddedPerm.single_cell(Perm((0,)), (0, 0))
    tiling = unsimplified_tiling(
        gridded_perms_of_length_nine(1), assumptions=[assumption_type([point])]
    )
    tiling_back = Tiling.from_bytes(tiling.to_bytes())
    assert tiling_back == tiling
    assert [type(assumption) for assumption in tiling_back.assumptions] == [
        assumption_type
    ]


def test_bytes_of_an_unsimplified_tiling():
    # from_bytes gives back the tiling as to_bytes wrote it, without simplifying:
    # 012 contains 01, so a simplified tiling would drop it
    obstructions = [
        GriddedPerm.single_cell(Perm((0, 1)), (0, 0)),
        GriddedPerm.single_cell(Perm((0, 1, 2)), (0, 0)),
    ]
    tiling = unsimplified_tiling(obstructions)
    assert len(tiling.obstructions) == 2
    assert Tiling.from_bytes(tiling.to_bytes()) == tiling


def test_json(compresstil):
    assert compresstil == Tiling.from_json(json.dumps(compresstil.to_jsonable()))
    # For backward compatibility make sure we can load from json that don't have
    # the assumptions field
    d = compresstil.to_jsonable()
    d.pop("assumptions")
    assert compresstil == Tiling.from_json(json.dumps(d))


def test_cell_within_bounds(
    typical_redundant_obstructions, typical_redundant_requirements
):
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
        remove_empty_rows_and_cols=False,
        derive_empty=False,
    )
    for i in range(4):
        for j in range(5):
            assert tiling.cell_within_bounds((i, j))
    for i in chain(range(-10, 0), range(5, 10)):
        for j in range(-10, 10):
            assert not tiling.cell_within_bounds((i, j))

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
        remove_empty_rows_and_cols=True,
        derive_empty=True,
    )

    for i in range(4):
        for j in range(4):
            assert tiling.cell_within_bounds((i, j))
    for i in chain(range(-10, 0), range(4, 10)):
        for j in range(-10, 10):
            assert not tiling.cell_within_bounds((i, j))


def test_empty_cell(typical_redundant_obstructions, typical_redundant_requirements):
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
    )

    tiling1 = tiling.empty_cell((3, 0))
    tiling2 = Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((1, 0), (1, 0))),
            GriddedPerm((0, 1), ((1, 0), (2, 0))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((0, 1), ((3, 1), (3, 1))),
            GriddedPerm((1, 0), ((3, 1), (3, 1))),
            GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (2, 0))),
            GriddedPerm((2, 1, 0), ((1, 0), (2, 0), (2, 0))),
            GriddedPerm((2, 1, 0), ((2, 0), (2, 0), (2, 0))),
            GriddedPerm((3, 2, 1, 0), ((1, 1), (2, 0), (2, 0), (2, 0))),
        ],
        requirements=[
            [
                GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 3))),
                GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 4))),
                GriddedPerm((1, 0, 2), ((0, 0), (1, 0), (2, 3))),
                GriddedPerm((1, 0, 2), ((0, 1), (1, 0), (2, 3))),
            ],
            [
                GriddedPerm((0, 1, 2), ((2, 3), (2, 3), (2, 3))),
                GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (0, 0))),
            ],
            [
                GriddedPerm((0, 1), ((2, 0), (2, 0))),
                GriddedPerm((0, 1), ((2, 0), (3, 1))),
            ],
            [GriddedPerm((1, 0), ((3, 3), (3, 1)))],
        ],
    )
    assert tiling1 == tiling2


def test_insert_cell(typical_redundant_obstructions, typical_redundant_requirements):
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
    )
    assert tiling.insert_cell((3, 1)) == tiling

    assert tiling.insert_cell((1, 1)).obstructions[0] == GriddedPerm(tuple(), [])

    requirements = typical_redundant_requirements + [
        [
            GriddedPerm((0, 1), [(2, 0), (2, 1)]),
            GriddedPerm((0, 1), [(1, 1), (1, 2)]),
        ]
    ]
    tiling = Tiling(
        obstructions=typical_redundant_obstructions, requirements=requirements
    )
    tiling1 = tiling.insert_cell((2, 1))
    assert tiling1 == Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=requirements + [[GriddedPerm((0,), [(2, 1)])]],
    )


def test_add_obstruction(compresstil):
    assert compresstil.add_obstruction(Perm((0, 1)), ((0, 0), (0, 1))) == Tiling(
        obstructions=(
            GriddedPerm((0,), ((1, 0),)),
            GriddedPerm((0,), ((2, 1),)),
            GriddedPerm((0, 1), ((0, 0), (0, 1))),
            GriddedPerm((0, 1), ((1, 1), (1, 1))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
            GriddedPerm((1, 0), ((1, 1), (2, 0))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (2, 0))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (2, 0))),
            GriddedPerm((1, 0, 2), ((0, 1), (0, 0), (1, 1))),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 1, 3, 2), ((0, 1), (0, 1), (0, 1), (0, 1))),
            GriddedPerm((0, 1, 3, 2), ((0, 1), (0, 1), (0, 1), (1, 1))),
            GriddedPerm((0, 2, 1, 3), ((0, 1), (0, 1), (0, 1), (0, 1))),
            GriddedPerm((0, 2, 1, 3), ((0, 1), (0, 1), (0, 1), (1, 1))),
            GriddedPerm((0, 2, 3, 1), ((0, 1), (0, 1), (0, 1), (0, 1))),
            GriddedPerm((0, 2, 3, 1), ((0, 1), (0, 1), (0, 1), (1, 1))),
            GriddedPerm((2, 0, 1, 3), ((0, 1), (0, 1), (0, 1), (0, 1))),
            GriddedPerm((2, 0, 1, 3), ((0, 1), (0, 1), (0, 1), (1, 1))),
        ),
        requirements=(
            (GriddedPerm((0,), ((1, 1),)), GriddedPerm((0,), ((2, 0),))),
            (GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (0, 0))),),
        ),
    )
    assert (
        compresstil.add_obstruction(Perm((1, 0, 2)), ((0, 1), (0, 0), (1, 1)))
        == compresstil
    )


def test_add_list_requirement(finite_tiling):
    list_req = [
        GriddedPerm((1, 0), ((0, 0), (0, 0))),
        GriddedPerm((1, 0), ((0, 1), (0, 1))),
    ]
    assert finite_tiling.add_list_requirement(list_req) == Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 0), (0, 0))),
            GriddedPerm((0, 1), ((0, 1), (0, 1))),
            GriddedPerm((2, 1, 0), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((2, 1, 0), ((0, 1), (0, 1), (0, 1))),
            GriddedPerm((3, 2, 1, 0), ((0, 1),) * 2 + ((0, 0),) * 2),
        ),
        requirements=(
            (GriddedPerm((0,), ((0, 0),)),),
            (
                GriddedPerm((1, 0), ((0, 0), (0, 0))),
                GriddedPerm((1, 0), ((0, 1), (0, 1))),
            ),
        ),
    )


def test_add_requirement(compresstil, factorable_tiling):
    assert compresstil.add_requirement(Perm((1, 0)), ((1, 1), (2, 0))) == Tiling(
        obstructions=(GriddedPerm((), ()),)
    )
    assert factorable_tiling.add_requirement(Perm((0, 1)), ((0, 0), (5, 3))) == Tiling(
        obstructions=[
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 2, 1), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((2, 1, 0), ((2, 2), (2, 2), (2, 2))),
            GriddedPerm((2, 0, 1), ((2, 3), (2, 3), (2, 3))),
            GriddedPerm((1, 0, 2), ((5, 4), (5, 4), (5, 4))),
            GriddedPerm((2, 0, 1), ((5, 4), (5, 4), (5, 4))),
            GriddedPerm((1, 2, 0), ((4, 6), (4, 6), (4, 6))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (2, 2))),
            GriddedPerm((0, 1, 2, 3), ((2, 2), (2, 2), (2, 3), (2, 3))),
            GriddedPerm((0, 1), ((6, 4), (6, 4))),
            GriddedPerm((1, 0), ((6, 4), (6, 4))),
            GriddedPerm((0, 1), ((7, 7), (7, 7))),
        ],
        requirements=[
            [GriddedPerm((0, 1), ((0, 0), (6, 4)))],
            [
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((1, 0), ((4, 6), (4, 6))),
            ],
            [GriddedPerm((0,), ((6, 4),))],
        ],
    )


def test_add_single_cell_obstruction(
    typical_redundant_obstructions, typical_redundant_requirements
):
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
    )
    assert tiling.add_single_cell_obstruction(Perm((0,)), (0, 2)) == tiling
    assert tiling.add_single_cell_obstruction(Perm((0, 1, 2)), (3, 0)) == tiling
    assert tiling.add_single_cell_obstruction(Perm((2, 1, 0)), (2, 0)) == tiling

    tiling1 = Tiling(
        requirements=typical_redundant_requirements,
        obstructions=[
            GriddedPerm((0, 1), ((1, 0), (1, 0))),
            GriddedPerm((0, 1), ((1, 0), (2, 0))),
            GriddedPerm((0, 1), ((1, 0), (3, 0))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((0, 1), ((2, 0), (3, 0))),
            GriddedPerm((0, 1), ((3, 0), (3, 0))),
            GriddedPerm((0, 1), ((3, 1), (3, 1))),
            GriddedPerm((1, 0), ((3, 0), (3, 0))),
            GriddedPerm((1, 0), ((3, 1), (3, 0))),
            GriddedPerm((1, 0), ((3, 1), (3, 1))),
            GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (2, 0))),
            GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (3, 0))),
            GriddedPerm((2, 1, 0), ((1, 0), (2, 0), (2, 0))),
            GriddedPerm((2, 1, 0), ((1, 0), (2, 0), (3, 0))),
            GriddedPerm((2, 1, 0), ((2, 0), (2, 0), (2, 0))),
            GriddedPerm((2, 1, 0), ((2, 0), (2, 0), (3, 0))),
            GriddedPerm((3, 2, 1, 0), ((1, 1), (2, 0), (2, 0), (2, 0))),
            GriddedPerm((3, 2, 1, 0), ((2, 1), (2, 1), (3, 0), (3, 0))),
        ],
    )
    assert tiling.add_single_cell_obstruction(Perm((0, 1)), (3, 0)) == tiling1


def test_add_single_cell_requirement(
    typical_redundant_obstructions, typical_redundant_requirements
):
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
    )
    assert tiling.add_single_cell_requirement(Perm((0, 1)), (1, 0)).obstructions[
        0
    ] == GriddedPerm(tuple(), [])
    tiling1 = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=[
            [
                GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 3))),
                GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 4))),
                GriddedPerm((1, 0, 2), ((0, 0), (1, 0), (2, 3))),
                GriddedPerm((1, 0, 2), ((0, 1), (1, 0), (2, 3))),
            ],
            [GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (0, 0)))],
            [
                GriddedPerm((0, 1), ((1, 0), (3, 0))),
                GriddedPerm((0, 1), ((2, 0), (2, 0))),
                GriddedPerm((0, 1), ((2, 0), (3, 0))),
                GriddedPerm((0, 1), ((2, 0), (3, 1))),
            ],
            [
                GriddedPerm((1, 0), ((3, 3), (3, 1))),
                GriddedPerm((1, 0), ((3, 1), (3, 1))),
                GriddedPerm((1, 0), ((3, 1), (3, 0))),
            ],
        ],
    )
    assert tiling.add_single_cell_requirement(Perm((1, 0, 2)), (0, 0)) == tiling1
    tiling2 = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=(
            typical_redundant_requirements
            + [[GriddedPerm.single_cell((0, 1, 2), (0, 0))]]
        ),
    )
    assert tiling.add_single_cell_requirement(Perm((0, 1, 2)), (0, 0)) == tiling2


@pytest.fixture
def isolated_tiling():
    return Tiling(
        obstructions=[
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (1, 2))),
            GriddedPerm((0, 1, 3, 2), ((0, 0), (0, 0), (1, 2), (2, 1))),
            GriddedPerm((0, 2, 1, 3), ((0, 0), (0, 0), (0, 0), (1, 2))),
        ],
        requirements=[
            [
                GriddedPerm((0,), ((2, 1),)),
                GriddedPerm((1, 0), ((1, 2), (1, 2))),
            ],
            [GriddedPerm((1, 2, 0), ((1, 2), (1, 2), (2, 1)))],
        ],
    )


def test_fully_isolated(
    typical_redundant_obstructions, typical_redundant_requirements, isolated_tiling
):
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
    )

    assert not tiling.fully_isolated()
    assert isolated_tiling.fully_isolated()


def test_only_positive_in_row_and_col(
    typical_redundant_obstructions, typical_redundant_requirements
):
    tiling = Tiling(requirements=[[GriddedPerm.single_cell((0,), (0, 0))]])
    assert tiling.only_positive_in_row((0, 0))
    assert tiling.only_positive_in_col((0, 0))
    assert tiling.only_positive_in_row_and_col((0, 0))

    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=(
            typical_redundant_requirements + [[GriddedPerm.single_cell((0,), (1, 4))]]
        ),
    )
    assert tiling.only_positive_in_row((1, 3))
    assert not tiling.only_positive_in_row((2, 3))
    assert not tiling.only_positive_in_col((2, 3))
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=(
            typical_redundant_requirements + [[GriddedPerm.single_cell((0,), (0, 4))]]
        ),
    )
    assert tiling.only_positive_in_row((0, 3))
    assert tiling.only_positive_in_col((0, 3))
    assert tiling.only_positive_in_row_and_col((0, 3))

    assert tiling.only_positive_in_row((3, 2))
    assert not tiling.only_positive_in_col((3, 2))

    assert not tiling.only_positive_in_col((0, 2))
    assert not tiling.only_positive_in_row((0, 2))


def test_only_cell_in_row_or_col(
    typical_redundant_obstructions, typical_redundant_requirements
):
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
    )
    assert tiling.only_cell_in_col((1, 0))
    assert tiling.only_cell_in_row((2, 3))
    assert not tiling.only_cell_in_row((3, 1))
    assert not tiling.only_cell_in_col((3, 1))


def test_cells_in_row_col(
    typical_redundant_obstructions, typical_redundant_requirements
):
    tiling = Tiling(
        obstructions=typical_redundant_obstructions,
        requirements=typical_redundant_requirements,
    )

    row_1 = tiling.cells_in_row(-1)
    row0 = tiling.cells_in_row(0)
    row1 = tiling.cells_in_row(1)
    row2 = tiling.cells_in_row(2)
    row3 = tiling.cells_in_row(3)
    row4 = tiling.cells_in_row(4)

    assert row_1 == set()
    assert row0 == set((x, 0) for x in range(4))
    assert row1 == {(0, 1), (3, 1)}
    assert row2 == {(2, 2), (3, 2)}
    assert row3 == {(2, 3)}
    assert row4 == set()

    col_1 = tiling.cells_in_col(-1)
    col0 = tiling.cells_in_col(0)
    col1 = tiling.cells_in_col(1)
    col2 = tiling.cells_in_col(2)
    col3 = tiling.cells_in_col(3)
    col4 = tiling.cells_in_col(4)

    assert col_1 == set()
    assert col0 == {(0, 0), (0, 1)}
    assert col1 == {(1, 0)}
    assert col2 == {(2, 0), (2, 2), (2, 3)}
    assert col3 == {(3, 0), (3, 1), (3, 2)}
    assert col4 == set()


def test_cell_basis(factorable_tiling):
    tiling = Tiling(
        obstructions=[
            GriddedPerm((0, 2, 1), [(0, 0), (0, 0), (0, 0)]),
            GriddedPerm((0, 2, 1), [(0, 0), (0, 1), (1, 1)]),
            GriddedPerm((0, 2, 1), [(0, 0), (1, 1), (1, 0)]),
            GriddedPerm((0, 2, 1), [(1, 1), (1, 1), (1, 1)]),
            GriddedPerm((1, 0), [(1, 0), (1, 0)]),
            GriddedPerm((2, 0, 1), [(0, 1), (0, 1), (0, 1)]),
        ]
    )
    bdict = tiling.cell_basis()
    assert len(bdict) == 4
    basis = bdict[(0, 0)]
    assert len(basis[1]) == 0
    assert set(basis[0]) == {Perm((0, 2, 1))}
    basis = bdict[(0, 1)]
    assert len(basis[1]) == 0
    assert set(basis[0]) == {Perm((2, 0, 1))}
    basis = bdict[(1, 0)]
    assert len(basis[1]) == 0
    assert set(basis[0]) == {Perm((1, 0))}
    basis = bdict[(1, 1)]
    assert len(basis[1]) == 0
    assert set(basis[0]) == {Perm((0, 2, 1))}
    # Basis for a non active cell
    bdict = factorable_tiling.cell_basis()
    assert bdict[(0, 1)] == ([Perm((0,))], [])
    assert bdict[(5, 3)] == ([Perm((0, 1)), Perm((1, 0))], [Perm((0,))])
    tiling2 = Tiling([], [[GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 1)))]])
    bdict2 = tiling2.cell_basis()
    assert bdict2[(0, 0)] == ([], [Perm((0, 1))])
    assert bdict2[(0, 1)] == ([], [Perm((0,))])
    tiling3 = Tiling(
        [],
        [
            [
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 1))),
                GriddedPerm((0, 1, 2), ((0, 0), (0, 1), (0, 1))),
            ]
        ],
    )
    bdict3 = tiling3.cell_basis()
    assert bdict3[(0, 0)] == ([], [Perm((0,))])
    assert bdict3[(0, 1)] == ([], [Perm((0,))])
    # Check that all cell have a basis
    dim = factorable_tiling.dimensions
    for cell in product(range(dim[0]), range(dim[1])):
        assert cell in bdict
        assert len(bdict[cell][0]) >= 1
    assert dim + (1, 0) not in bdict


def test_cell_graph(factorable_tiling, compresstil, typical_redundant_obstructions):
    cell_graph = factorable_tiling.cell_graph()
    assert list(sorted(cell_graph)) == [
        ((0, 0), (1, 0)),
        ((2, 1), (2, 2)),
        ((4, 3), (5, 3)),
    ]
    cell_graph = compresstil.cell_graph()
    assert list(sorted(cell_graph)) == [
        ((0, 0), (0, 1)),
        ((0, 0), (2, 0)),
        ((0, 1), (1, 1)),
    ]
    tiling = Tiling(typical_redundant_obstructions)
    cell_graph = tiling.cell_graph()
    assert list(sorted(cell_graph)) == [
        ((0, 0), (1, 0)),
        ((1, 0), (2, 0)),
        ((2, 0), (2, 1)),
    ]


def test_sort_requirements(typical_redundant_requirements):
    assert Tiling.sort_requirements(typical_redundant_requirements) == (
        (
            GriddedPerm((0, 1), ((1, 0), (3, 0))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((0, 1), ((2, 0), (3, 0))),
            GriddedPerm((0, 1), ((2, 0), (3, 1))),
        ),
        (
            GriddedPerm((1, 0), ((3, 1), (3, 0))),
            GriddedPerm((1, 0), ((3, 1), (3, 1))),
            GriddedPerm((1, 0), ((3, 3), (3, 1))),
        ),
        (
            GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 3))),
            GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 4))),
            GriddedPerm((1, 0, 2), ((0, 0), (1, 0), (2, 3))),
            GriddedPerm((1, 0, 2), ((0, 1), (1, 0), (2, 3))),
        ),
        (
            GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((0, 1, 2), ((2, 3), (2, 3), (2, 3))),
            GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (0, 0))),
        ),
    )


def test_gridded_perms():
    tiling = Tiling()
    assert len(list(tiling.gridded_perms())) == 1

    tiling = Tiling([GriddedPerm(tuple(), tuple())], [])
    assert len(list(tiling.gridded_perms(maxlen=3))) == 0

    tiling = Tiling(requirements=[[GriddedPerm((0,), [(0, 0)])]])
    assert len(list(tiling.gridded_perms(maxlen=3))) == 9

    tiling = Tiling(requirements=[[GriddedPerm((0, 1), [(0, 0), (1, 0)])]])
    griddable01 = sorted(list(tiling.gridded_perms(maxlen=3)))
    assert griddable01 == sorted(
        [
            GriddedPerm((0, 1), [(0, 0), (1, 0)]),
            GriddedPerm((0, 1, 2), [(0, 0), (0, 0), (1, 0)]),
            GriddedPerm((0, 1, 2), [(0, 0), (1, 0), (1, 0)]),
            GriddedPerm((0, 2, 1), [(0, 0), (0, 0), (1, 0)]),
            GriddedPerm((0, 2, 1), [(0, 0), (1, 0), (1, 0)]),
            GriddedPerm((1, 0, 2), [(0, 0), (0, 0), (1, 0)]),
            GriddedPerm((1, 0, 2), [(0, 0), (1, 0), (1, 0)]),
            GriddedPerm((1, 2, 0), [(0, 0), (1, 0), (1, 0)]),
            GriddedPerm((2, 0, 1), [(0, 0), (0, 0), (1, 0)]),
        ]
    )

    tiling = Tiling(requirements=[[GriddedPerm((1, 0), [(0, 0), (1, 0)])]])
    griddable10 = sorted(list(tiling.gridded_perms(maxlen=3)))
    assert griddable10 == sorted(
        [
            GriddedPerm((1, 0), [(0, 0), (1, 0)]),
            GriddedPerm((0, 2, 1), [(0, 0), (0, 0), (1, 0)]),
            GriddedPerm((1, 2, 0), [(0, 0), (0, 0), (1, 0)]),
            GriddedPerm((1, 2, 0), [(0, 0), (1, 0), (1, 0)]),
            GriddedPerm((2, 1, 0), [(0, 0), (0, 0), (1, 0)]),
            GriddedPerm((2, 1, 0), [(0, 0), (1, 0), (1, 0)]),
            GriddedPerm((2, 0, 1), [(0, 0), (0, 0), (1, 0)]),
            GriddedPerm((2, 0, 1), [(0, 0), (1, 0), (1, 0)]),
            GriddedPerm((1, 0, 2), [(0, 0), (1, 0), (1, 0)]),
        ]
    )

    tiling = Tiling(requirements=[[GriddedPerm((0, 1), [(0, 0), (0, 1)])]])
    griddable = sorted(list(tiling.gridded_perms(maxlen=3)))
    assert griddable == sorted(
        [
            GriddedPerm((0, 1), [(0, 0), (0, 1)]),
            GriddedPerm((0, 1, 2), [(0, 0), (0, 0), (0, 1)]),
            GriddedPerm((0, 1, 2), [(0, 0), (0, 1), (0, 1)]),
            GriddedPerm((0, 2, 1), [(0, 0), (0, 1), (0, 0)]),
            GriddedPerm((0, 2, 1), [(0, 0), (0, 1), (0, 1)]),
            GriddedPerm((1, 0, 2), [(0, 0), (0, 0), (0, 1)]),
            GriddedPerm((1, 0, 2), [(0, 1), (0, 0), (0, 1)]),
            GriddedPerm((1, 2, 0), [(0, 0), (0, 1), (0, 0)]),
            GriddedPerm((2, 0, 1), [(0, 1), (0, 0), (0, 1)]),
        ]
    )

    tiling = Tiling(
        requirements=[
            [GriddedPerm((0, 1), [(0, 0), (1, 0)])],
            [GriddedPerm((1, 0), [(0, 0), (1, 0)])],
        ]
    )
    griddable = sorted(list(tiling.gridded_perms(maxlen=2)))
    assert len(griddable) == 0
    griddable = sorted(list(tiling.gridded_perms(maxlen=3)))
    assert griddable == sorted(
        [
            GriddedPerm((1, 2, 0), [(0, 0), (1, 0), (1, 0)]),
            GriddedPerm((1, 0, 2), [(0, 0), (1, 0), (1, 0)]),
            GriddedPerm((0, 2, 1), [(0, 0), (0, 0), (1, 0)]),
            GriddedPerm((2, 0, 1), [(0, 0), (0, 0), (1, 0)]),
        ]
    )

    tiling = Tiling(
        requirements=[
            [
                GriddedPerm((0, 1), [(0, 0), (1, 0)]),
                GriddedPerm((1, 0), [(0, 0), (1, 0)]),
            ]
        ]
    )
    griddable = sorted(list(tiling.gridded_perms(maxlen=3)))
    assert griddable == sorted(list(set(griddable01) | set(griddable10)))

    tiling = Tiling(
        obstructions=[GriddedPerm((1, 0), [(0, 0), (1, 0)])],
        requirements=[[GriddedPerm((0, 1), [(0, 0), (1, 0)])]],
    )
    griddable = sorted(list(tiling.gridded_perms(maxlen=3)))
    assert griddable == sorted(list(set(griddable01) - set(griddable10)))

    tiling = Tiling(
        obstructions=[GriddedPerm((0, 1), [(0, 0), (1, 0)])],
        requirements=[[GriddedPerm((1, 0), [(0, 0), (1, 0)])]],
    )
    griddable = sorted(list(tiling.gridded_perms(maxlen=3)))
    assert griddable == sorted(list(set(griddable10) - set(griddable01)))

    tiling = Tiling(
        obstructions=[
            GriddedPerm((0, 1), [(0, 0), (1, 0)]),
            GriddedPerm((1, 0), [(0, 0), (1, 0)]),
        ],
        requirements=[
            [GriddedPerm((0,), [(0, 0)])],
            [GriddedPerm((0,), [(1, 0)])],
        ],
    )
    assert len(list(tiling.gridded_perms(maxlen=5))) == 0
    assert tiling.is_empty()

    tiling = Tiling(
        obstructions=[
            GriddedPerm((0, 1), [(0, 0), (1, 0)]),
            GriddedPerm((1, 0), [(0, 0), (1, 0)]),
        ]
    )
    griddable = sorted(list(tiling.gridded_perms(maxlen=2)))
    assert griddable == [
        GriddedPerm((), []),
        GriddedPerm((0,), [(0, 0)]),
        GriddedPerm((0,), [(1, 0)]),
        GriddedPerm((0, 1), [(0, 0), (0, 0)]),
        GriddedPerm((0, 1), [(1, 0), (1, 0)]),
        GriddedPerm((1, 0), [(0, 0), (0, 0)]),
        GriddedPerm((1, 0), [(1, 0), (1, 0)]),
    ]


@pytest.fixture
def christian_til():
    return Tiling(
        obstructions=[
            GriddedPerm((0, 2, 3, 1), [(0, 0), (1, 1), (1, 1), (2, 0)]),
            GriddedPerm((0, 1), [(1, 0), (1, 0)]),
            GriddedPerm((1, 0), [(1, 0), (1, 0)]),
            GriddedPerm((0, 1), [(2, 1), (2, 1)]),
            GriddedPerm((1, 0), [(2, 1), (2, 1)]),
        ],
        requirements=[
            [
                GriddedPerm((0, 2, 1), [(0, 1), (0, 2), (1, 2)]),
                GriddedPerm((1, 0), [(0, 2), (0, 1)]),
            ],
            [GriddedPerm((0,), [(1, 0)])],
            [GriddedPerm((0,), [(2, 0)])],
            [GriddedPerm((0,), [(2, 1)])],
        ],
    )


def test_symmetries(christian_til):
    rotate90til = Tiling(
        obstructions=[
            GriddedPerm((3, 0, 2, 1), [(0, 2), (0, 0), (1, 1), (1, 1)]),
            GriddedPerm((0, 1), [(0, 1), (0, 1)]),
            GriddedPerm((1, 0), [(0, 1), (0, 1)]),
            GriddedPerm((0, 1), [(1, 0), (1, 0)]),
            GriddedPerm((1, 0), [(1, 0), (1, 0)]),
        ],
        requirements=[
            [
                GriddedPerm((2, 0, 1), [(1, 2), (2, 1), (2, 2)]),
                GriddedPerm((0, 1), [(1, 2), (2, 2)]),
            ],
            [GriddedPerm((0,), [(0, 0)])],
            [GriddedPerm((0,), [(0, 1)])],
            [GriddedPerm((0,), [(1, 0)])],
        ],
    )
    assert christian_til.rotate90() == rotate90til
    assert rotate90til.rotate90().rotate90().rotate90() == christian_til
    assert rotate90til.rotate180().rotate90() == christian_til
    assert rotate90til.rotate270() == christian_til
    assert rotate90til.rotate90() == christian_til.rotate180()
    assert rotate90til.rotate180() == christian_til.rotate270()

    rotate270til = Tiling(
        obstructions=[
            GriddedPerm((2, 1, 3, 0), [(1, 1), (1, 1), (2, 2), (2, 0)]),
            GriddedPerm((0, 1), [(1, 2), (1, 2)]),
            GriddedPerm((1, 0), [(1, 2), (1, 2)]),
            GriddedPerm((0, 1), [(2, 1), (2, 1)]),
            GriddedPerm((1, 0), [(2, 1), (2, 1)]),
        ],
        requirements=[
            [
                GriddedPerm((1, 2, 0), [(0, 0), (0, 1), (1, 0)]),
                GriddedPerm((0, 1), [(0, 0), (1, 0)]),
            ],
            [GriddedPerm((0,), [(1, 2)])],
            [GriddedPerm((0,), [(2, 1)])],
            [GriddedPerm((0,), [(2, 2)])],
        ],
    )
    assert (
        christian_til.rotate90().rotate90().rotate90()
        == christian_til.rotate270()
        == rotate270til
    )

    assert christian_til.rotate180().rotate180() == christian_til

    revtil = Tiling(
        obstructions=[
            GriddedPerm((1, 3, 2, 0), [(0, 0), (1, 1), (1, 1), (2, 0)]),
            GriddedPerm((0, 1), [(0, 1), (0, 1)]),
            GriddedPerm((1, 0), [(0, 1), (0, 1)]),
            GriddedPerm((0, 1), [(1, 0), (1, 0)]),
            GriddedPerm((1, 0), [(1, 0), (1, 0)]),
        ],
        requirements=[
            [
                GriddedPerm((1, 2, 0), [(1, 2), (2, 2), (2, 1)]),
                GriddedPerm((0, 1), [(2, 1), (2, 2)]),
            ],
            [GriddedPerm((0,), [(0, 0)])],
            [GriddedPerm((0,), [(0, 1)])],
            [GriddedPerm((0,), [(1, 0)])],
        ],
    )
    assert christian_til.reverse() == revtil
    assert christian_til.reverse().reverse() == christian_til

    assert christian_til.rotate270().reverse() == christian_til.inverse()
    assert christian_til.reverse().rotate270() == christian_til.antidiagonal()
    assert christian_til.inverse() == christian_til.inverse()

    assert christian_til.rotate180().reverse() == christian_til.complement()
    assert christian_til.rotate90().reverse() == christian_til.antidiagonal()


def test_all_symmetries():
    t = Tiling.from_string("123")
    assert len(t.all_symmetries()) == 2
    t = Tiling.from_string("1")
    assert len(t.all_symmetries()) == 1
    t = Tiling.from_string("1243")
    assert len(t.all_symmetries()) == 4
    t = Tiling.from_string("1342")
    assert len(t.all_symmetries()) == 8


# The symmetries, and whether each turns sum components into skew components.
SYMMETRIES = (
    ("reverse", True),
    ("complement", True),
    ("inverse", False),
    ("antidiagonal", False),
    ("rotate90", True),
    ("rotate180", False),
    ("rotate270", True),
)


def component_tilings():
    """Av(321) counting its sum components, and a 2x1 tiling counting the sum
    components of both cells and the points of one."""
    yield Tiling.from_perms([Perm((2, 1, 0))]).add_assumption(
        SumComponentAssumption([GriddedPerm.point_perm((0, 0))])
    )
    yield Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((0, 0), (1, 0))),
            GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (1, 0))),
        ),
        assumptions=(
            SumComponentAssumption(
                [GriddedPerm.point_perm((0, 0)), GriddedPerm.point_perm((1, 0))]
            ),
            TrackingAssumption([GriddedPerm.point_perm((1, 0))]),
        ),
    )


def parameter_distributions(tiling, max_length):
    return [
        Counter(tiling.get_parameters(gp) for gp in tiling.objects_of_size(n))
        for n in range(max_length + 1)
    ]


@pytest.mark.parametrize("symmetry, swaps", SYMMETRIES)
def test_symmetries_of_component_assumptions(symmetry, swaps):
    for t in component_tilings():
        image = getattr(t, symmetry)()
        component_class = SkewComponentAssumption if swaps else SumComponentAssumption
        # a Tiling sorts its assumptions, so the classes are compared as a multiset
        assert Counter(type(ass) for ass in image.assumptions) == Counter(
            component_class if isinstance(ass, SumComponentAssumption) else type(ass)
            for ass in t.assumptions
        )
        assert parameter_distributions(image, 5) == parameter_distributions(t, 5)


def test_all_symmetries_of_component_assumptions():
    for t in component_tilings():
        expected = parameter_distributions(t, 5)
        assert all(
            parameter_distributions(image, 5) == expected
            for image in t.all_symmetries()
        )


def test_symmetries_of_a_skew_assumption_on_a_diagonal():
    # the skew components of two cells in different rows and columns, which a
    # symmetry that swaps them must count as sum components on the image
    tiling = Tiling(
        obstructions=(
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
        ),
        assumptions=(
            SkewComponentAssumption(
                [GriddedPerm.point_perm((0, 0)), GriddedPerm.point_perm((1, 1))]
            ),
        ),
    )
    for symmetry, swaps in SYMMETRIES:
        image = getattr(tiling, symmetry)()
        expected = SumComponentAssumption if swaps else SkewComponentAssumption
        assert [type(ass) for ass in image.assumptions] == [expected]
        assert parameter_distributions(image, 5) == parameter_distributions(tiling, 5)


def test_symmetries_of_an_unsimplified_tiling():
    # _transform maps each gridded perm and does nothing more: it does not
    # simplify (012 is redundant beside 01), derive empty cells (the point in
    # (0, 0) and the two crossing obstructions leave (1, 0) empty) or remove
    # the column that would then be empty
    tiling = Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 0), (0, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 1), ((0, 0), (1, 0))),
            GriddedPerm((1, 0), ((0, 0), (1, 0))),
        ),
        requirements=((GriddedPerm((0,), ((0, 0),)),),),
        remove_empty_rows_and_cols=False,
        derive_empty=False,
        simplify=False,
    )
    for symmetry, inverse in (
        ("reverse", "reverse"),
        ("complement", "complement"),
        ("inverse", "inverse"),
        ("antidiagonal", "antidiagonal"),
        ("rotate90", "rotate270"),
        ("rotate180", "rotate180"),
        ("rotate270", "rotate90"),
    ):
        image = getattr(tiling, symmetry)()
        assert len(image.obstructions) == len(tiling.obstructions)
        assert image.dimensions == (
            tiling.dimensions
            if symmetry in ("reverse", "complement", "rotate180")
            else tiling.dimensions[::-1]
        )
        assert getattr(image, inverse)() == tiling


def test_reverse_with_regions():
    tiling = Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((1, 0), (1, 0))),
        )
    )
    assert tiling.reverse(regions=True) == (
        [tiling.reverse()],
        [{(0, 0): frozenset([(1, 0)]), (1, 0): frozenset([(0, 0)])}],
    )


def test_is_empty(compresstil, empty_tiling, finite_tiling):
    assert not compresstil.is_empty()
    assert not finite_tiling.is_empty()
    assert empty_tiling.is_empty()


@pytest.mark.timeout(1)
@pytest.mark.parametrize(
    "cells",
    [
        [(column, 0) for column in range(12)],
        [(0, row) for row in range(12)],
    ],
    ids=["row", "column"],
)
def test_is_empty_point_requirement_in_each_cell(cells):
    """Twelve cells in a row, or in a column, each with a point requirement.
    MinimalGriddedPerms builds the gridded perms on it shortest first, and so the
    11! orders of the points in the first eleven cells before it has one."""
    tiling = Tiling(requirements=[[GriddedPerm.point_perm(cell)] for cell in cells])
    assert not tiling.is_empty()


@pytest.mark.timeout(1)
def test_is_empty_point_requirement_in_each_cell_of_a_diagonal():
    cells = [(i, i) for i in range(12)]
    tiling = Tiling(requirements=[[GriddedPerm.point_perm(cell)] for cell in cells])
    assert not tiling.is_empty()


@pytest.mark.timeout(1)
@pytest.mark.parametrize(
    "tiling",
    [
        Tiling(
            obstructions=(GriddedPerm((0, 1), ((1, 0), (1, 0))),),
            requirements=(
                (GriddedPerm((1, 2, 0), ((1, 0), (2, 0), (2, 0))),),
                (GriddedPerm((2, 0, 1), ((2, 0), (2, 0), (2, 0))),),
                (GriddedPerm((2, 1, 0), ((0, 0), (0, 0), (1, 0))),),
                (GriddedPerm((0, 2, 1, 3), ((0, 0), (0, 0), (0, 0), (0, 0))),),
            ),
        ),
        Tiling(
            obstructions=(
                GriddedPerm((3, 1, 2, 0), ((0, 0), (0, 0), (2, 0), (2, 0))),
                GriddedPerm((1, 2, 3, 4, 0), ((0, 0), (1, 0), (1, 0), (2, 0), (2, 0))),
            ),
            requirements=(
                (GriddedPerm((0, 2, 1, 3), ((0, 0), (0, 0), (0, 0), (2, 0))),),
                (GriddedPerm((2, 1, 0, 3), ((0, 0), (1, 0), (2, 0), (2, 0))),),
                (GriddedPerm((2, 3, 1, 0), ((0, 0), (1, 0), (1, 0), (2, 0))),),
            ),
        ),
        Tiling(
            requirements=(
                (GriddedPerm((0, 2, 3, 1), ((0, 0), (1, 0), (1, 0), (2, 0))),),
                (GriddedPerm((1, 2, 0, 3), ((0, 0), (1, 0), (1, 0), (2, 0))),),
                (GriddedPerm((1, 3, 0, 2), ((0, 0), (2, 0), (2, 0), (2, 0))),),
            ),
        ),
    ],
)
def test_is_empty_rows_of_three_cells(tiling):
    """A row of three cells with requirements of three and four points, and few
    obstructions or none: a search that builds the longest gridded perms first
    can take seconds on gridded perms that lead to none on the tiling."""
    assert not tiling.is_empty()


@pytest.mark.timeout(1)
@pytest.mark.parametrize("length", [22, 24])
def test_is_empty_long_requirement_in_one_cell(length):
    """Two cells in a row, no obstructions, and three requirement lists: 201 in
    the right cell; n...21 in the left cell, n the length given, or 01 across the
    two; 01...7 in the left cell. A search that tries the subsets of the points of
    n...21 in the left cell tries a number that doubles with each point."""
    left, right = (0, 0), (1, 0)
    tiling = Tiling(
        requirements=(
            (GriddedPerm((2, 0, 1), (right,) * 3),),
            (
                GriddedPerm(tuple(range(length - 1, -1, -1)), (left,) * length),
                GriddedPerm((0, 1), (left, right)),
            ),
            (GriddedPerm(tuple(range(8)), (left,) * 8),),
        )
    )
    assert not tiling.is_empty()


@pytest.mark.timeout(1)
@pytest.mark.parametrize("length", [6, 7])
def test_is_empty_a_choice_no_gridded_perm_takes(length):
    """Three cells in a row, left, middle and right. If the middle cell has a
    point, the left one is monotone: each pattern of three points in the left cell
    that is neither increasing nor decreasing, with a point in the middle cell at
    each of its four values, is an obstruction. The lists: n...21 in the left
    cell, n the length given; 0123 in the left cell, or 0123 in the right one; and
    a point in the middle cell. The gridded perms on the tiling put 0123 in the
    right cell. A search that places n...21, then 0123 in the left cell in every
    way, and only then the point in the middle cell, which none of those leaves
    room for, makes a number of gridded perms that grows about as the square of
    (n + 4 choose 4)."""
    left, middle, right = (0, 0), (1, 0), (2, 0)
    obstructions = tuple(
        GriddedPerm(
            tuple(entry if entry < value else entry + 1 for entry in pattern)
            + (value,),
            (left, left, left, middle),
        )
        for pattern in ((0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1))
        for value in range(4)
    )
    requirements = (
        (GriddedPerm(tuple(range(length - 1, -1, -1)), (left,) * length),),
        (
            GriddedPerm(tuple(range(4)), (left,) * 4),
            GriddedPerm(tuple(range(4)), (right,) * 4),
        ),
        (GriddedPerm.point_perm(middle),),
    )
    tiling = Tiling(obstructions, requirements)
    assert len(tiling.requirements) == 3
    assert not tiling.is_empty()


@pytest.mark.timeout(1)
@pytest.mark.parametrize("cells_above", [5, 6])
def test_is_empty_three_lists_that_cannot_all_hold(cells_above):
    """Three cells in a row, a point required in each, and every order of a point
    in each an obstruction: each pair of the three lists has a gridded perm, and
    the three do not. Beside them, cells in a row above, each needing 01, that
    have nothing to do with the answer. A search that places the lists above first
    and fails at the third point, for each way of placing them, makes a number of
    gridded perms that grows with each cell above."""
    row = [(0, 0), (1, 0), (2, 0)]
    obstructions = tuple(
        GriddedPerm(pattern, row) for pattern in permutations(range(3))
    )
    requirements = tuple((GriddedPerm.point_perm(cell),) for cell in row) + tuple(
        (GriddedPerm((0, 1), ((3 + column, 1),) * 2),) for column in range(cells_above)
    )
    tiling = Tiling(obstructions, requirements)
    assert len(tiling.requirements) == 3 + cells_above
    assert tiling.is_empty()


def test_is_empty_a_list_whose_gridded_perms_start_alike():
    """Two cells in a row. If the right cell has a point, the left one has no 10.
    The lists: a point in the right cell, and 10 or 012 in the left one. The search
    places 10 first, as the shorter, and 10 cannot go with the point in the right
    cell; 012 begins as 10 does."""
    left, right = (0, 0), (1, 0)
    obstructions = tuple(
        GriddedPerm(pattern, (left, left, right))
        for pattern in ((2, 1, 0), (2, 0, 1), (1, 0, 2))
    )
    requirements = (
        (GriddedPerm.point_perm(right),),
        (GriddedPerm((1, 0), (left, left)), GriddedPerm((0, 1, 2), (left,) * 3)),
    )
    tiling = Tiling(obstructions, requirements)
    assert len(tiling.requirements) == 2
    assert not tiling.is_empty()


def hard_lists_with_a_gridded_perm(increasing_length, decreasing_length, cells):
    """Three cells in a row, left, middle and right: n...21 in the left cell, n the
    decreasing length; 12...m in the left cell, or 12...m in the right one, m the
    increasing length; and a point in the middle cell. 12...m in the left cell,
    with a point in the middle cell at each of its m + 1 values, is an obstruction.
    The gridded perms on them put 12...m in the right cell, which a search finds
    after many gridded perms if it places 12...m in the left cell first."""
    left, middle, right = cells
    obstructions = tuple(
        GriddedPerm(
            tuple(
                value if value < low else value + 1
                for value in range(increasing_length)
            )
            + (low,),
            (left,) * increasing_length + (middle,),
        )
        for low in range(increasing_length + 1)
    )
    requirements = (
        (
            GriddedPerm(
                tuple(range(decreasing_length - 1, -1, -1)),
                (left,) * decreasing_length,
            ),
        ),
        (
            GriddedPerm(tuple(range(increasing_length)), (left,) * increasing_length),
            GriddedPerm(tuple(range(increasing_length)), (right,) * increasing_length),
        ),
        (GriddedPerm.point_perm(middle),),
    )
    return obstructions, requirements


@pytest.mark.timeout(1)
@pytest.mark.parametrize("increasing_length, decreasing_length", [(5, 6), (5, 7)])
def test_is_empty_an_empty_group_beside_a_hard_one(
    increasing_length, decreasing_length
):
    """Three cells in a row, a point required in each, and every order of the three
    points an obstruction: no gridded perm. Beside them, in cells of their own, the
    hard lists with a gridded perm. A search that finishes the hard lists before it
    looks at the three point lists makes many gridded perms; the three point lists
    alone are found empty at once."""
    row = [(0, 0), (1, 0), (2, 0)]
    hard_obstructions, hard_requirements = hard_lists_with_a_gridded_perm(
        increasing_length, decreasing_length, [(3, 1), (4, 1), (5, 1)]
    )
    obstructions = (
        tuple(GriddedPerm(pattern, row) for pattern in permutations(range(3)))
        + hard_obstructions
    )
    requirements = (
        tuple((GriddedPerm.point_perm(cell),) for cell in row) + hard_requirements
    )
    tiling = Tiling(obstructions, requirements)
    assert len(tiling.requirements) == 6
    assert tiling.is_empty()


def lists_that_cannot_all_hold(requirement_length):
    """Three lists that cannot all hold, in the first six cells of a row: 12...L, for
    L the requirement_length, in one of the first two cells, in one of the next two,
    and in one of the last two, with every order of a point in each pair an
    obstruction. Return the three pairs of cells, the obstructions and the lists."""
    pairs = [[(0, 0), (1, 0)], [(2, 0), (3, 0)], [(4, 0), (5, 0)]]
    obstructions = [
        GriddedPerm(pattern, cells)
        for cells in product(*pairs)
        for pattern in permutations(range(3))
    ]
    requirements = [
        tuple(
            GriddedPerm(tuple(range(requirement_length)), (cell,) * requirement_length)
            for cell in pair
        )
        for pair in pairs
    ]
    return pairs, obstructions, requirements


def hard_groups_joined_to(
    cell, copy_count, first_column, increasing_length=5, decreasing_length=6
):
    """Copies of the hard lists with a gridded perm, each in three cells of a row of
    its own above the first, from first_column on, each right of the one before.
    Each is joined to the cell by 021 in it and twice in the copy's right cell,
    which no gridded perm of the search has. The lengths are those of
    hard_lists_with_a_gridded_perm, 12...5 and 6...21 unless given. Return the
    obstructions, the joins and the lists."""
    obstructions, joins, requirements = [], [], []
    for copy in range(copy_count):
        hard_cells = [
            (first_column + 3 * copy + column, 1 + copy) for column in range(3)
        ]
        hard_obstructions, hard_requirements = hard_lists_with_a_gridded_perm(
            increasing_length, decreasing_length, hard_cells
        )
        obstructions += hard_obstructions
        joins.append(GriddedPerm((0, 2, 1), (cell, hard_cells[2], hard_cells[2])))
        requirements += hard_requirements
    return obstructions, joins, requirements


@pytest.mark.timeout(1)
@pytest.mark.parametrize(
    "copy_count, increasing_length, decreasing_length",
    [(1, 5, 6), (1, 5, 7), (3, 5, 6), (4, 5, 6)],
)
def test_is_empty_lists_that_cannot_all_hold_joined_to_hard_groups(
    copy_count, increasing_length, decreasing_length
):
    """Three lists that cannot all hold: a point in one of the first two cells of a
    row of six, in one of the next two, and in one of the last two, with every
    order of a point in each pair an obstruction. Beside them, copies of the hard
    lists with a gridded perm, each in cells of its own, in a row of its own. The
    obstruction 021 in the first cell and twice in each copy's right cell joins
    the parts into one group, and the Tiling keeps it.
    - A search that checks, at each rest, that 12...m can still be placed, and
      places it in the left cell in every way first, makes as many gridded perms as
      a search of the hard lists alone.
    - A search that puts first, after each try, only the lists that failed in it,
      puts the point lists first only once it has put every copy's point in the
      middle cell first, a try for each copy, each taking longer than the one
      before."""
    pairs, obstructions, requirements = lists_that_cannot_all_hold(1)
    hard_obstructions, joins, hard_requirements = hard_groups_joined_to(
        pairs[0][0],
        copy_count,
        first_column=6,
        increasing_length=increasing_length,
        decreasing_length=decreasing_length,
    )
    tiling = Tiling(
        obstructions + hard_obstructions + joins, requirements + hard_requirements
    )
    assert len(tiling.requirements) == 3 + 3 * copy_count
    assert all(join in tiling.obstructions for join in joins)
    assert tiling.is_empty()


@pytest.mark.timeout(1)
def test_is_empty_point_lists_beside_lists_that_cannot_all_hold():
    """Three lists that cannot all hold, each 01 in one of two cells, and 48 point
    cells in their row, each with a point and joined to the three's first cell by 10,
    which no gridded perm of the search has, so that all the lists are one group. No
    list of a point has a dead end, and neither have two of the three, so the rounds
    must not place every point before those two."""
    pairs, obstructions, requirements = lists_that_cannot_all_hold(2)
    joins = []
    for column in range(6, 6 + 48):
        cell = (column, 0)
        obstructions.append(GriddedPerm((0, 1), (cell, cell)))
        obstructions.append(GriddedPerm((1, 0), (cell, cell)))
        joins.append(GriddedPerm((1, 0), (pairs[0][0], cell)))
        requirements.append((GriddedPerm.point_perm(cell),))
    tiling = Tiling(obstructions + joins, requirements)
    assert len(tiling.requirements) == 3 + 48
    assert all(join in tiling.obstructions for join in joins)
    assert tiling.is_empty()


def lists_that_cannot_all_hold_beside_point_lists(
    point_count, copy_count, padding_count=0
):
    """The three lists of lists_that_cannot_all_hold(2), and right of them in the row,
    point_count cells, each with a point required and room for one, and each joined
    to the first cell of each pair by 10. Right of those, copies of the hard lists
    joined to the first cell (hard_groups_joined_to). Above each point cell,
    padding_count cells that no list uses, each joined to it by 01. Return the
    obstructions, the obstructions that join cells, and the lists."""
    pairs, obstructions, requirements = lists_that_cannot_all_hold(2)
    joins = []
    for column in range(6, 6 + point_count):
        cell = (column, 0)
        obstructions.append(GriddedPerm((0, 1), (cell, cell)))
        obstructions.append(GriddedPerm((1, 0), (cell, cell)))
        joins += [GriddedPerm((1, 0), (pair[0], cell)) for pair in pairs]
        joins += [
            GriddedPerm((0, 1), (cell, (column, 1 + copy_count + row)))
            for row in range(padding_count)
        ]
        requirements.append((GriddedPerm.point_perm(cell),))
    hard_obstructions, hard_joins, hard_requirements = hard_groups_joined_to(
        pairs[0][0], copy_count, first_column=6 + point_count
    )
    return (
        obstructions + hard_obstructions,
        joins + hard_joins,
        requirements + hard_requirements,
    )


@pytest.mark.timeout(1)
def test_is_empty_point_lists_joined_to_each_list_that_cannot_all_hold():
    """Twelve point lists joined to each of the three lists that cannot all hold,
    beside six copies of the hard lists, which the first pass places first. The
    rounds' first search places the point lists before the three, and when the
    three meet their dead ends, the point lists are as joined to them as the three
    are to each other: the obstructions on their cells must put the three first."""
    obstructions, joins, requirements = lists_that_cannot_all_hold_beside_point_lists(
        12, copy_count=6
    )
    tiling = Tiling(obstructions + joins, requirements)
    assert len(tiling.requirements) == 3 + 12 + 3 * 6
    assert all(join in tiling.obstructions for join in joins)
    assert tiling.is_empty()


# Two searches, and the gridded perm found checked: twice the limit of the others.
@pytest.mark.timeout(2)
def test_is_empty_point_lists_beside_lists_that_can_all_hold():
    """test_is_empty_point_lists_joined_to_each_list_that_cannot_all_hold with the
    obstruction 012 across the first cells of the three taken out: the three lists
    can hold, with each of their points below the next's, and the search finds a
    gridded perm of the tiling, which is checked here and not by the search."""
    obstructions, joins, requirements = lists_that_cannot_all_hold_beside_point_lists(
        12, copy_count=6
    )
    open_triple = GriddedPerm((0, 1, 2), ((0, 0), (2, 0), (4, 0)))
    assert open_triple in obstructions
    tiling = Tiling(
        [obstruction for obstruction in obstructions if obstruction != open_triple]
        + joins,
        requirements,
    )
    assert len(tiling.requirements) == 3 + 12 + 3 * 6
    found = GriddedPermSearch(tiling.obstructions, tiling.requirements).find()
    assert found is not None
    assert not found.contradictory()
    assert found.avoids(*tiling.obstructions)
    assert all(found.contains(*requirement) for requirement in tiling.requirements)
    assert not tiling.is_empty()


@pytest.mark.timeout(1)
def test_gridded_perm_search_point_lists_padded_beside_lists_that_cannot_all_hold():
    """As test_is_empty_point_lists_joined_to_each_list_that_cannot_all_hold with 28
    point lists, each with 80 padding cells above it: more obstructions use a point
    cell than a cell of the three, but only for the padding cells, where the search
    puts no point. The obstructions and lists go to the search as they are, as a
    Tiling takes most of a second over so many obstructions, and the test is here,
    beside the builder it shares with the tests of is_empty above."""
    obstructions, joins, requirements = lists_that_cannot_all_hold_beside_point_lists(
        28, copy_count=6, padding_count=80
    )
    assert GriddedPermSearch(obstructions + joins, requirements).find() is None


@pytest.mark.timeout(1)
def test_is_empty_01_in_each_cell_of_a_diagonal():
    """24 lists, past the first pass, where the diagonal of twelve point lists
    above is decided by it."""
    tiling = Tiling(
        requirements=[[GriddedPerm((0, 1), ((i, i), (i, i)))] for i in range(24)]
    )
    assert not tiling.is_empty()


def test_is_empty_with_one_list_does_not_search(monkeypatch):
    monkeypatch.setattr(GriddedPermSearch, "find", lambda self: pytest.fail("searched"))
    assert not Tiling(requirements=[[GriddedPerm.point_perm((0, 0))]]).is_empty()


def test_is_finite(compresstil, empty_tiling, finite_tiling):
    assert not compresstil.is_finite()
    assert finite_tiling.is_finite()


def test_merge(compresstil, finite_tiling, empty_tiling):
    assert finite_tiling.merge() == finite_tiling
    print(compresstil)
    print(compresstil.merge().requirements)
    assert compresstil.merge() == Tiling(
        obstructions=compresstil.obstructions,
        requirements=(
            (
                GriddedPerm((1, 0, 2, 3), ((0, 0), (0, 0), (0, 0), (1, 1))),
                GriddedPerm((1, 0, 2, 3), ((0, 0), (0, 0), (0, 0), (2, 0))),
                GriddedPerm((1, 0, 3, 2), ((0, 0), (0, 0), (0, 0), (2, 0))),
                GriddedPerm((2, 0, 3, 1), ((0, 0), (0, 0), (0, 0), (2, 0))),
                GriddedPerm((2, 1, 3, 0), ((0, 0), (0, 0), (0, 0), (2, 0))),
            ),
        ),
    )
    assert empty_tiling.merge() == Tiling([GriddedPerm.empty_perm()])


def test_point_cells(
    compresstil,
    finite_tiling,
    empty_tiling,
    christian_til,
    typical_redundant_obstructions,
    typical_redundant_requirements,
):
    assert Tiling(
        typical_redundant_obstructions, typical_redundant_requirements
    ).point_cells == set([(3, 1)])
    assert compresstil.point_cells == set()
    assert finite_tiling.point_cells == set()
    assert empty_tiling.point_cells == set()
    tiling = compresstil.add_single_cell_requirement(Perm((0,)), (1, 1))
    assert tiling.point_cells == set([(1, 1)])
    tiling = compresstil.add_single_cell_requirement(Perm((0,)), (2, 0))
    assert tiling.point_cells == set([(1, 0)])
    assert christian_til.point_cells == set([(1, 0), (2, 1)])


def test_positive_cells(compresstil, empty_tiling, finite_tiling, christian_til):
    assert compresstil.positive_cells == set([(0, 0)])
    assert finite_tiling.positive_cells == set([(0, 0)])
    assert empty_tiling.positive_cells == set([(0, 0), (0, 1)])
    assert christian_til.positive_cells == set([(1, 0), (0, 2), (0, 1), (2, 0), (2, 1)])


def test_dimensions(compresstil, empty_tiling, finite_tiling, christian_til):
    assert empty_tiling.dimensions == (1, 2)
    assert finite_tiling.dimensions == (1, 2)
    assert compresstil.dimensions == (3, 2)
    assert christian_til.dimensions == (3, 3)


def test_add_obstruction_in_all_ways():
    initial_tiling = Tiling(
        obstructions=(
            GriddedPerm((0,), ((0, 0),)),
            GriddedPerm((0,), ((0, 1),)),
            GriddedPerm((0,), ((0, 3),)),
            GriddedPerm((0,), ((1, 0),)),
            GriddedPerm((0,), ((1, 1),)),
            GriddedPerm((0,), ((1, 2),)),
            GriddedPerm((0,), ((2, 1),)),
            GriddedPerm((0,), ((2, 2),)),
            GriddedPerm((0,), ((2, 3),)),
            GriddedPerm((0,), ((3, 0),)),
            GriddedPerm((0,), ((3, 2),)),
            GriddedPerm((0, 1), ((0, 2), (0, 2))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((1, 0), ((0, 2), (0, 2))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((3, 0, 2, 4, 1), ((1, 3), (1, 3), (1, 3), (1, 3), (1, 3))),
            GriddedPerm((3, 0, 2, 4, 1), ((3, 1), (3, 1), (3, 1), (3, 1), (3, 1))),
            GriddedPerm((3, 0, 2, 4, 1), ((3, 3), (3, 3), (3, 3), (3, 3), (3, 3))),
        ),
        requirements=(
            (GriddedPerm((0,), ((0, 2),)),),
            (GriddedPerm((0,), ((2, 0),)),),
        ),
    )
    final_tiling = Tiling(
        obstructions=(
            GriddedPerm((0,), ((0, 0),)),
            GriddedPerm((0,), ((0, 1),)),
            GriddedPerm((0,), ((0, 3),)),
            GriddedPerm((0,), ((1, 0),)),
            GriddedPerm((0,), ((1, 1),)),
            GriddedPerm((0,), ((1, 2),)),
            GriddedPerm((0,), ((2, 1),)),
            GriddedPerm((0,), ((2, 2),)),
            GriddedPerm((0,), ((2, 3),)),
            GriddedPerm((0,), ((3, 0),)),
            GriddedPerm((0,), ((3, 2),)),
            GriddedPerm((0, 1), ((0, 2), (0, 2))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((1, 0), ((0, 2), (0, 2))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((1, 2, 0), ((3, 1), (3, 3), (3, 1))),
            GriddedPerm((2, 1, 3, 0), ((1, 3), (3, 3), (3, 3), (3, 1))),
            GriddedPerm((2, 1, 3, 0), ((1, 3), (3, 3), (3, 3), (3, 3))),
            GriddedPerm((3, 0, 2, 4, 1), ((1, 3), (1, 3), (1, 3), (1, 3), (1, 3))),
            GriddedPerm((3, 0, 2, 4, 1), ((1, 3), (1, 3), (1, 3), (1, 3), (3, 3))),
            GriddedPerm((3, 0, 2, 4, 1), ((1, 3), (1, 3), (1, 3), (3, 3), (3, 3))),
            GriddedPerm((3, 0, 2, 4, 1), ((3, 1), (3, 1), (3, 1), (3, 1), (3, 1))),
            GriddedPerm((3, 0, 2, 4, 1), ((3, 3), (3, 1), (3, 3), (3, 3), (3, 1))),
            GriddedPerm((3, 0, 2, 4, 1), ((3, 3), (3, 1), (3, 3), (3, 3), (3, 3))),
            GriddedPerm((3, 0, 2, 4, 1), ((3, 3), (3, 3), (3, 3), (3, 3), (3, 3))),
        ),
        requirements=(
            (GriddedPerm((0,), ((0, 2),)),),
            (GriddedPerm((0,), ((2, 0),)),),
        ),
    )
    patt = Perm.to_standard((4, 1, 3, 5, 2))
    assert initial_tiling.add_obstruction_in_all_ways(patt) == final_tiling


def test_sum_decomposition():
    obs = [
        GriddedPerm.single_cell((0, 1), (0, 0)),
        GriddedPerm.single_cell((0, 1), (1, 2)),
        GriddedPerm.single_cell((0, 1), (2, 1)),
        GriddedPerm.single_cell((0, 1), (3, 2)),
        GriddedPerm.single_cell((0, 1), (4, 4)),
        GriddedPerm.single_cell((0, 1), (5, 3)),
    ]
    reqs = []

    t = Tiling(obs, reqs)
    assert t.sum_decomposition() == [
        [(0, 0)],
        [(1, 2), (2, 1), (3, 2)],
        [(4, 4), (5, 3)],
    ]
    assert t.skew_decomposition() == [[(0, 0), (1, 2), (2, 1), (3, 2), (4, 4), (5, 3)]]
    assert len(t.reverse().sum_decomposition()) == 1
    assert len(t.reverse().skew_decomposition()) == 3


def test_is_empty_cell(isolated_tiling):
    assert isolated_tiling.is_empty_cell((0, 1))
    assert not isolated_tiling.is_empty_cell((0, 0))
    assert not isolated_tiling.is_empty_cell((2, 1))


def test_is_monotone_cell(isolated_tiling):
    assert isolated_tiling.is_monotone_cell((0, 0))
    assert isolated_tiling.is_monotone_cell((1, 0))
    assert not isolated_tiling.is_monotone_cell((2, 1))
    t = Tiling.from_string("123")
    assert not t.is_monotone_cell((0, 0))


def test_repr(factorable_tiling, empty_tiling):
    assert factorable_tiling == eval(repr(factorable_tiling))
    assert empty_tiling == eval(repr(empty_tiling))
    assert repr(Tiling()) == "Tiling(obstructions=(), requirements=(), assumptions=())"


def test_initial_conditions(empty_tiling, finite_tiling):
    assert empty_tiling.initial_conditions(4) == [0, 0, 0, 0, 0]
    assert finite_tiling.initial_conditions(6) == [0, 1, 3, 6, 5, 0, 0]
    with_ass = Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((0, 0),) * 2),
            GriddedPerm((0, 1), ((0, 1),) * 2),
        ],
        assumptions=[TrackingAssumption([GriddedPerm((0,), ((0, 1),))])],
    )
    assert with_ass.initial_conditions(5) == [
        1,
        sympy.sympify("1+k_0"),
        sympy.sympify("1+2*k_0+k_0**2"),
        sympy.sympify("k_0**3 + 3*k_0**2 + 3*k_0 + 1"),
        sympy.sympify("k_0**4 + 4*k_0**3 + 6*k_0**2 + 4*k_0 + 1"),
        sympy.sympify("k_0**5 + 5*k_0**4 + 10*k_0**3 + 10*k_0**2 + 5*k_0 + 1"),
    ]


# ------------------------------------------------------------
# Test for algorithms
# ------------------------------------------------------------


def test_fusion():
    t = Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((0, 0), (0, 0))),
            GriddedPerm((0, 1), ((0, 0), (1, 0))),
            GriddedPerm((0, 1), ((1, 0), (1, 0))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
        ]
    )
    with pytest.raises(AssertionError):
        t.fusion()
    with pytest.raises(AssertionError):
        t.fusion(row=0, col=1)
    with pytest.raises(InvalidOperationError):
        t.fusion(row=1)
    with pytest.raises(InvalidOperationError):
        t.fusion(col=3)
    with pytest.raises(InvalidOperationError):
        t.fusion(col=1)
    assert t.fusion(col=0) == Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((0, 0), (0, 0))),
            GriddedPerm((0, 1), ((1, 0), (1, 0))),
        ]
    )

    t2 = Tiling(
        obstructions=[
            GriddedPerm.single_cell(Perm((2, 0, 1)), (0, 2)),
            GriddedPerm.single_cell(Perm((0, 1)), (0, 1)),
            GriddedPerm.single_cell(Perm((0, 1)), (0, 0)),
            GriddedPerm(Perm((0, 1)), [(0, 0), (0, 1)]),
            GriddedPerm(Perm((2, 0, 1)), [(0, 2), (0, 0), (0, 2)]),
            GriddedPerm(Perm((2, 0, 1)), [(0, 2), (0, 1), (0, 2)]),
        ],
        assumptions=[
            TrackingAssumption(
                [
                    GriddedPerm.single_cell((0,), (0, 1)),
                    GriddedPerm.single_cell((0,), (0, 2)),
                ]
            )
        ],
    )
    assert FusionAlg(t2, row_idx=0, tracked=True, isolation_level=None).fusable()
    assert not FusionAlg(
        t2, row_idx=0, tracked=True, isolation_level="isolated"
    ).fusable()


def test_component_fusion():
    t = Tiling(
        obstructions=[
            GriddedPerm((0,), ((1, 0),)),
            GriddedPerm((0,), ((1, 1),)),
            GriddedPerm((0,), ((1, 2),)),
            GriddedPerm((0, 1), ((0, 0), (0, 1))),
            GriddedPerm((0, 1), ((0, 0), (0, 2))),
            GriddedPerm((0, 1), ((0, 0), (1, 3))),
            GriddedPerm((0, 1), ((0, 1), (0, 2))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 3))),
            GriddedPerm((0, 1, 2), ((0, 1), (0, 1), (0, 3))),
            GriddedPerm((0, 1, 2), ((0, 1), (0, 1), (1, 3))),
            GriddedPerm((0, 1, 2), ((0, 2), (0, 2), (0, 3))),
            GriddedPerm((0, 1, 2), ((0, 2), (0, 2), (1, 3))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 2, 1), ((0, 1), (0, 1), (0, 1))),
            GriddedPerm((0, 2, 1), ((0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 2, 1), ((1, 3), (1, 3), (1, 3))),
            GriddedPerm((1, 0, 2), ((1, 3), (1, 3), (1, 3))),
            GriddedPerm((0, 1, 3, 2), ((0, 0), (0, 3), (0, 3), (0, 3))),
            GriddedPerm((0, 1, 3, 2), ((0, 1), (0, 3), (0, 3), (0, 3))),
            GriddedPerm((0, 1, 3, 2), ((0, 1), (0, 3), (0, 3), (1, 3))),
            GriddedPerm((0, 1, 3, 2), ((0, 1), (0, 3), (1, 3), (1, 3))),
            GriddedPerm((0, 1, 3, 2), ((0, 2), (0, 3), (0, 3), (0, 3))),
            GriddedPerm((0, 1, 3, 2), ((0, 2), (0, 3), (0, 3), (1, 3))),
            GriddedPerm((0, 1, 3, 2), ((0, 2), (0, 3), (1, 3), (1, 3))),
            GriddedPerm((0, 1, 3, 2), ((0, 3), (0, 3), (0, 3), (0, 3))),
            GriddedPerm((0, 1, 3, 2), ((0, 3), (0, 3), (0, 3), (1, 3))),
            GriddedPerm((0, 1, 3, 2), ((0, 3), (0, 3), (1, 3), (1, 3))),
            GriddedPerm((0, 2, 1, 3), ((0, 0), (0, 3), (0, 3), (0, 3))),
            GriddedPerm((0, 2, 1, 3), ((0, 1), (0, 3), (0, 3), (0, 3))),
            GriddedPerm((0, 2, 1, 3), ((0, 1), (0, 3), (0, 3), (1, 3))),
            GriddedPerm((0, 2, 1, 3), ((0, 1), (0, 3), (1, 3), (1, 3))),
            GriddedPerm((0, 2, 1, 3), ((0, 2), (0, 3), (0, 3), (0, 3))),
            GriddedPerm((0, 2, 1, 3), ((0, 2), (0, 3), (0, 3), (1, 3))),
            GriddedPerm((0, 2, 1, 3), ((0, 2), (0, 3), (1, 3), (1, 3))),
            GriddedPerm((0, 2, 1, 3), ((0, 3), (0, 3), (0, 3), (0, 3))),
            GriddedPerm((0, 2, 1, 3), ((0, 3), (0, 3), (0, 3), (1, 3))),
            GriddedPerm((0, 2, 1, 3), ((0, 3), (0, 3), (1, 3), (1, 3))),
        ]
    )
    assert t.component_fusion(row=1) == Tiling(
        obstructions=[
            GriddedPerm((0,), ((1, 0),)),
            GriddedPerm((0,), ((1, 1),)),
            GriddedPerm((0, 1), ((0, 0), (0, 1))),
            GriddedPerm((0, 1), ((0, 0), (1, 2))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 2))),
            GriddedPerm((0, 1, 2), ((0, 1), (0, 1), (0, 2))),
            GriddedPerm((0, 1, 2), ((0, 1), (0, 1), (1, 2))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 2, 1), ((0, 1), (0, 1), (0, 1))),
            GriddedPerm((0, 2, 1), ((1, 2), (1, 2), (1, 2))),
            GriddedPerm((1, 0, 2), ((1, 2), (1, 2), (1, 2))),
            GriddedPerm((0, 1, 3, 2), ((0, 0), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 1, 3, 2), ((0, 1), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 1, 3, 2), ((0, 1), (0, 2), (0, 2), (1, 2))),
            GriddedPerm((0, 1, 3, 2), ((0, 1), (0, 2), (1, 2), (1, 2))),
            GriddedPerm((0, 1, 3, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 1, 3, 2), ((0, 2), (0, 2), (0, 2), (1, 2))),
            GriddedPerm((0, 1, 3, 2), ((0, 2), (0, 2), (1, 2), (1, 2))),
            GriddedPerm((0, 2, 1, 3), ((0, 0), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 2, 1, 3), ((0, 1), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 2, 1, 3), ((0, 1), (0, 2), (0, 2), (1, 2))),
            GriddedPerm((0, 2, 1, 3), ((0, 1), (0, 2), (1, 2), (1, 2))),
            GriddedPerm((0, 2, 1, 3), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 2, 1, 3), ((0, 2), (0, 2), (0, 2), (1, 2))),
            GriddedPerm((0, 2, 1, 3), ((0, 2), (0, 2), (1, 2), (1, 2))),
        ]
    )
    with pytest.raises(AssertionError):
        t.fusion()
    with pytest.raises(AssertionError):
        t.fusion(row=0, col=1)
    with pytest.raises(InvalidOperationError):
        t.fusion(row=5)
    with pytest.raises(InvalidOperationError):
        t.fusion(col=3)
    with pytest.raises(InvalidOperationError):
        t.fusion(col=1)


def test_find_factors(compresstil, factorable_tiling):
    factors = compresstil.find_factors()
    assert len(factors) == 1
    assert factors[0] == compresstil

    factors = factorable_tiling.find_factors(interleaving="none")
    actual_factors = [
        Tiling(
            obstructions=[
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
                GriddedPerm((0, 2, 1), ((1, 0), (1, 0), (1, 0))),
                GriddedPerm((2, 1, 0), ((2, 1), (2, 1), (2, 1))),
                GriddedPerm((2, 0, 1), ((2, 2), (2, 2), (2, 2))),
                GriddedPerm((1, 2, 0), ((3, 3), (3, 3), (3, 3))),
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (2, 1))),
                GriddedPerm((0, 1, 2, 3), ((2, 1), (2, 1), (2, 2), (2, 2))),
            ],
            requirements=[
                [
                    GriddedPerm((0, 1), ((0, 0), (0, 0))),
                    GriddedPerm((1, 0), ((3, 3), (3, 3))),
                ]
            ],
        ),
        Tiling(
            obstructions=[
                GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (0, 0))),
                GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (0, 0))),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
                GriddedPerm((1, 0), ((1, 0), (1, 0))),
            ],
            requirements=[[GriddedPerm((0,), ((1, 0),))]],
        ),
        Tiling(obstructions=[GriddedPerm((0, 1), ((0, 0), (0, 0)))]),
    ]
    assert len(factors) == len(actual_factors)
    assert all(f in factors for f in actual_factors)

    mon_int_factors = factorable_tiling.find_factors(interleaving="monotone")
    actual_mon_int_factors = [
        Tiling(
            obstructions=[
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
                GriddedPerm((0, 2, 1), ((1, 0), (1, 0), (1, 0))),
                GriddedPerm((2, 1, 0), ((2, 1), (2, 1), (2, 1))),
                GriddedPerm((2, 0, 1), ((2, 2), (2, 2), (2, 2))),
                GriddedPerm((1, 2, 0), ((3, 3), (3, 3), (3, 3))),
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (2, 1))),
                GriddedPerm((0, 1, 2, 3), ((2, 1), (2, 1), (2, 2), (2, 2))),
            ],
            requirements=[
                [
                    GriddedPerm((0, 1), ((0, 0), (0, 0))),
                    GriddedPerm((1, 0), ((3, 3), (3, 3))),
                ]
            ],
        ),
        Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
                GriddedPerm((1, 0), ((1, 0), (1, 0))),
            ],
            requirements=[[GriddedPerm((0,), ((1, 0),))]],
        ),
        Tiling(
            obstructions=[
                GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (0, 0))),
                GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (0, 0))),
            ]
        ),
        Tiling(obstructions=[GriddedPerm((0, 1), ((0, 0), (0, 0)))]),
    ]
    assert len(mon_int_factors) == len(actual_mon_int_factors)
    assert all(f in mon_int_factors for f in actual_mon_int_factors)

    int_factors = factorable_tiling.find_factors(interleaving="any")
    actual_int_factors = [
        Tiling(
            obstructions=[
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
                GriddedPerm((2, 1, 0), ((1, 1), (1, 1), (1, 1))),
                GriddedPerm((2, 0, 1), ((1, 2), (1, 2), (1, 2))),
                GriddedPerm((1, 2, 0), ((2, 3), (2, 3), (2, 3))),
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (1, 1))),
                GriddedPerm((0, 1, 2, 3), ((1, 1), (1, 1), (1, 2), (1, 2))),
            ],
            requirements=[
                [
                    GriddedPerm((0, 1), ((0, 0), (0, 0))),
                    GriddedPerm((1, 0), ((2, 3), (2, 3))),
                ]
            ],
        ),
        Tiling(obstructions=[GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0)))]),
        Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
                GriddedPerm((1, 0), ((1, 0), (1, 0))),
            ],
            requirements=[[GriddedPerm((0,), ((1, 0),))]],
        ),
        Tiling(
            obstructions=[
                GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (0, 0))),
                GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (0, 0))),
            ]
        ),
        Tiling(obstructions=[GriddedPerm((0, 1), ((0, 0), (0, 0)))]),
    ]
    for f in int_factors:
        print(f)
    print("-" * 50)
    for f in actual_int_factors:
        print(f)
    assert len(int_factors) == len(actual_int_factors)
    assert all(f in int_factors for f in actual_int_factors)

    with pytest.raises(InvalidOperationError):
        factors = compresstil.find_factors(interleaving="magic")


def test_row_and_column_separation():
    separable_t = Tiling(
        obstructions=[
            GriddedPerm((0, 1, 2), ((0, 0),) * 3),
            GriddedPerm((0, 1, 2), ((0, 1),) * 3),
            GriddedPerm((0, 1, 2), ((0, 2),) * 3),
            GriddedPerm((0, 1), ((0, 0), (0, 1))),
            GriddedPerm((0, 1), ((0, 0), (0, 2))),
        ]
    )
    assert separable_t.row_and_column_separation() == Tiling(
        obstructions=[
            GriddedPerm((0, 1, 2), ((1, 0),) * 3),
            GriddedPerm((0, 1, 2), ((0, 1),) * 3),
            GriddedPerm((0, 1, 2), ((0, 2),) * 3),
        ]
    )
    not_sep_t = Tiling(
        obstructions=[
            GriddedPerm((0, 1, 2), ((0, 0),) * 3),
            GriddedPerm((0, 1, 2), ((0, 1),) * 3),
            GriddedPerm((0, 1, 2), ((0, 2),) * 3),
            GriddedPerm((0, 1), ((0, 0), (0, 1))),
            GriddedPerm((0, 1), ((0, 1), (0, 2))),
        ]
    )
    assert not_sep_t.row_and_column_separation() == not_sep_t
    need_two_sep_t = Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((0, 1),) * 2),
            GriddedPerm((1, 0), ((0, 1), (0, 0))),
            GriddedPerm((0, 1, 2), ((0, 0),) * 3),
            GriddedPerm((0, 1, 2), ((1, 0),) * 3),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 1), (1, 0))),
        ],
        requirements=[[GriddedPerm((0,), ((0, 1),))]],
    )
    assert need_two_sep_t.row_and_column_separation() == Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((1, 2),) * 2),
            GriddedPerm((0, 1, 2), ((0, 1),) * 3),
            GriddedPerm((0, 1, 2), ((2, 0),) * 3),
        ],
        requirements=[[GriddedPerm((0,), ((1, 2),))]],
    )


def test_obstruction_transitivity():
    t1 = Tiling(
        obstructions=[
            GriddedPerm((0, 1), [(0, 0), (1, 0)]),
            GriddedPerm((0, 1), [(1, 0), (2, 0)]),
        ],
        requirements=[[GriddedPerm((0,), [(1, 0)])]],
    )
    assert t1.obstruction_transitivity() == Tiling(
        obstructions=[
            GriddedPerm((0, 1), [(0, 0), (1, 0)]),
            GriddedPerm((0, 1), [(1, 0), (2, 0)]),
            GriddedPerm((0, 1), [(0, 0), (2, 0)]),
        ],
        requirements=[[GriddedPerm((0,), [(1, 0)])]],
    )
    # Tiling with no new obstruction
    t2 = Tiling(
        obstructions=[
            GriddedPerm((0, 1), [(0, 0), (0, 1)]),
            GriddedPerm((0, 1), [(0, 1), (0, 2)]),
        ],
    )
    assert t2.obstruction_transitivity() == t2


def test_subobstruction_inferral(obs_inf_til):
    assert obs_inf_til.subobstruction_inferral() == Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((0, 1), (0, 1))),
            GriddedPerm((1, 0), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((0, 1), (0, 1))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 2), (0, 1))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 1), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
        ],
        requirements=[[GriddedPerm((1, 0), ((0, 1), (0, 0)))]],
    )


def test_all_obstruction_inferral(obs_inf_til):
    assert obs_inf_til.all_obstruction_inferral(3) == Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((0, 1), (0, 1))),
            GriddedPerm((1, 0), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((0, 1), (0, 1))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 2), (0, 1))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 1), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
        ],
        requirements=[[GriddedPerm((1, 0), ((0, 1), (0, 0)))]],
    )


def test_empty_cell_inferral():
    t = Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((1, 0), (3, 0))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((0, 1), ((2, 0), (3, 0))),
            GriddedPerm((0, 1), ((3, 0), (3, 0))),
            GriddedPerm((1, 0), ((1, 0), (1, 0))),
            GriddedPerm((1, 0), ((1, 0), (2, 0))),
            GriddedPerm((1, 0), ((1, 0), (3, 0))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((1, 0), ((2, 0), (3, 0))),
            GriddedPerm((1, 0), ((3, 0), (3, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (1, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (2, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (3, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (1, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (2, 0))),
            GriddedPerm((3, 2, 1, 0), ((0, 0), (0, 0), (0, 0), (0, 0))),
            GriddedPerm((3, 2, 1, 0), ((0, 0), (0, 0), (0, 0), (1, 0))),
            GriddedPerm((3, 2, 1, 0), ((0, 0), (0, 0), (0, 0), (2, 0))),
            GriddedPerm((3, 2, 1, 0), ((0, 0), (0, 0), (0, 0), (3, 0))),
        ],
        requirements=[[GriddedPerm((0, 1), ((1, 0), (2, 0)))]],
    )
    assert t.empty_cell_inferral() == Tiling(
        obstructions=[
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((1, 0), ((1, 0), (1, 0))),
            GriddedPerm((1, 0), ((1, 0), (2, 0))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (1, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (2, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (1, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (2, 0))),
            GriddedPerm((3, 2, 1, 0), ((0, 0), (0, 0), (0, 0), (0, 0))),
            GriddedPerm((3, 2, 1, 0), ((0, 0), (0, 0), (0, 0), (1, 0))),
            GriddedPerm((3, 2, 1, 0), ((0, 0), (0, 0), (0, 0), (2, 0))),
        ],
        requirements=[[GriddedPerm((0, 1), ((1, 0), (2, 0)))]],
    )


def place_point_in_cell(obs_inf_til):
    assert obs_inf_til.place_point_in_cell((0, 1), 0) == Tiling(
        obstructions=[
            GriddedPerm((0,), ((0, 1),)),
            GriddedPerm((0,), ((1, 0),)),
            GriddedPerm((0,), ((1, 2),)),
            GriddedPerm((0,), ((2, 1),)),
            GriddedPerm((0, 1), ((1, 1), (1, 1))),
            GriddedPerm((1, 0), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((0, 0), (2, 0))),
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 2), (0, 2))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 2), (2, 0))),
            GriddedPerm((0, 2, 1), ((0, 2), (2, 2), (2, 2))),
            GriddedPerm((0, 2, 1), ((2, 0), (2, 2), (2, 2))),
            GriddedPerm((2, 1, 0), ((2, 2), (2, 2), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (2, 2), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (2, 2), (2, 2), (2, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (2, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 2), (2, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (2, 2))),
            GriddedPerm((1, 0, 3, 2), ((2, 2), (2, 2), (2, 2), (2, 2))),
        ],
        requirements=(
            (GriddedPerm((0,), ((1, 1),)),),
            (GriddedPerm((0,), ((2, 0),)),),
        ),
    )


def test_place_point_of_gridded_permutation(obs_inf_til):
    gp = GriddedPerm((1, 0), ((0, 1), (0, 0)))
    assert obs_inf_til.place_point_of_gridded_permutation(gp, 1, 2) == Tiling(
        obstructions=(
            GriddedPerm((0,), ((0, 1),)),
            GriddedPerm((0,), ((0, 2),)),
            GriddedPerm((0,), ((1, 0),)),
            GriddedPerm((0,), ((1, 2),)),
            GriddedPerm((0,), ((1, 3),)),
            GriddedPerm((0,), ((1, 4),)),
            GriddedPerm((0,), ((2, 0),)),
            GriddedPerm((0,), ((2, 1),)),
            GriddedPerm((0, 1), ((0, 3), (0, 3))),
            GriddedPerm((0, 1), ((0, 3), (2, 3))),
            GriddedPerm((0, 1), ((1, 1), (1, 1))),
            GriddedPerm((0, 1), ((2, 3), (2, 3))),
            GriddedPerm((1, 0), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((0, 3), (0, 0))),
            GriddedPerm((1, 0), ((0, 3), (0, 3))),
            GriddedPerm((1, 0), ((0, 3), (2, 3))),
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
            GriddedPerm((1, 0), ((2, 2), (2, 2))),
            GriddedPerm((1, 0), ((2, 3), (2, 3))),
            GriddedPerm((1, 0), ((2, 4), (2, 4))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 4), (0, 3))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 4), (0, 4))),
            GriddedPerm((2, 1, 0), ((2, 4), (2, 3), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 4), (2, 3), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 4), (2, 4), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 4), (2, 4), (2, 3))),
            GriddedPerm((0, 3, 2, 1), ((0, 3), (0, 4), (0, 4), (0, 4))),
            GriddedPerm((0, 3, 2, 1), ((0, 3), (0, 4), (0, 4), (2, 4))),
            GriddedPerm((0, 3, 2, 1), ((0, 4), (0, 4), (0, 4), (0, 4))),
            GriddedPerm((0, 3, 2, 1), ((0, 4), (0, 4), (0, 4), (2, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 4), (0, 0), (0, 4), (2, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 4), (0, 3), (0, 4), (0, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 4), (0, 3), (0, 4), (2, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 4), (0, 4), (0, 4), (0, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 4), (0, 4), (0, 4), (2, 4))),
        ),
        requirements=(
            (GriddedPerm((0,), ((0, 3),)),),
            (GriddedPerm((0,), ((1, 1),)),),
        ),
    )


def test_place_row(obs_inf_til):
    assert set(obs_inf_til.place_row(2, 1)) == set(
        [
            Tiling(
                obstructions=(
                    GriddedPerm((0,), ((0, 3),)),
                    GriddedPerm((0,), ((1, 0),)),
                    GriddedPerm((0,), ((1, 1),)),
                    GriddedPerm((0,), ((1, 2),)),
                    GriddedPerm((0,), ((2, 3),)),
                    GriddedPerm((0, 1), ((0, 1), (0, 1))),
                    GriddedPerm((0, 1), ((0, 1), (2, 1))),
                    GriddedPerm((0, 1), ((1, 3), (1, 3))),
                    GriddedPerm((0, 1), ((2, 1), (2, 1))),
                    GriddedPerm((1, 0), ((0, 0), (0, 0))),
                    GriddedPerm((1, 0), ((0, 0), (2, 0))),
                    GriddedPerm((1, 0), ((0, 1), (0, 1))),
                    GriddedPerm((1, 0), ((0, 1), (2, 1))),
                    GriddedPerm((1, 0), ((1, 3), (1, 3))),
                    GriddedPerm((1, 0), ((2, 0), (2, 0))),
                    GriddedPerm((1, 0), ((2, 1), (2, 1))),
                    GriddedPerm((0, 2, 1), ((0, 0), (2, 1), (2, 0))),
                    GriddedPerm((0, 2, 1), ((0, 0), (2, 2), (2, 0))),
                    GriddedPerm((0, 2, 1), ((0, 0), (2, 2), (2, 1))),
                    GriddedPerm((0, 2, 1), ((0, 0), (2, 2), (2, 2))),
                    GriddedPerm((0, 2, 1), ((0, 1), (2, 2), (2, 2))),
                    GriddedPerm((0, 2, 1), ((0, 2), (2, 2), (2, 2))),
                    GriddedPerm((1, 0, 2), ((0, 1), (0, 0), (2, 2))),
                    GriddedPerm((1, 0, 2), ((0, 2), (0, 0), (2, 2))),
                    GriddedPerm((1, 0, 2), ((0, 2), (0, 1), (2, 2))),
                    GriddedPerm((1, 0, 2), ((0, 2), (0, 2), (2, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 1), (0, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 1), (2, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 1))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (2, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (2, 1))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (2, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 2), (0, 2), (2, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (2, 2))),
                    GriddedPerm((0, 3, 2, 1), ((2, 0), (2, 2), (2, 1), (2, 0))),
                    GriddedPerm((0, 3, 2, 1), ((2, 0), (2, 2), (2, 2), (2, 0))),
                    GriddedPerm((0, 3, 2, 1), ((2, 0), (2, 2), (2, 2), (2, 1))),
                    GriddedPerm((0, 3, 2, 1), ((2, 0), (2, 2), (2, 2), (2, 2))),
                    GriddedPerm((0, 3, 2, 1), ((2, 1), (2, 2), (2, 2), (2, 2))),
                    GriddedPerm((0, 3, 2, 1), ((2, 2), (2, 2), (2, 2), (2, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 1), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((2, 1), (2, 0), (2, 2), (2, 2))),
                    GriddedPerm((1, 0, 3, 2), ((2, 2), (2, 0), (2, 2), (2, 2))),
                    GriddedPerm((1, 0, 3, 2), ((2, 2), (2, 1), (2, 2), (2, 2))),
                    GriddedPerm((1, 0, 3, 2), ((2, 2), (2, 2), (2, 2), (2, 2))),
                ),
                requirements=(
                    (GriddedPerm((0,), ((1, 3),)),),
                    (
                        GriddedPerm((1, 0), ((0, 1), (0, 0))),
                        GriddedPerm((1, 0), ((0, 1), (2, 0))),
                        GriddedPerm((1, 0), ((2, 1), (2, 0))),
                    ),
                ),
            )
        ]
    )


def test_place_col(obs_inf_til):
    assert set(obs_inf_til.place_col(0, 2)) == set(
        [
            Tiling(
                obstructions=(
                    GriddedPerm((0,), ((0, 0),)),
                    GriddedPerm((0,), ((0, 2),)),
                    GriddedPerm((0,), ((1, 1),)),
                    GriddedPerm((0, 1), ((0, 1), (0, 1))),
                    GriddedPerm((1, 0), ((0, 1), (0, 1))),
                    GriddedPerm((1, 0), ((1, 0), (1, 0))),
                    GriddedPerm((0, 2, 1), ((1, 0), (1, 2), (1, 2))),
                    GriddedPerm((2, 1, 0), ((1, 2), (1, 2), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((1, 2), (1, 2), (1, 2), (1, 2))),
                ),
                requirements=(
                    (GriddedPerm((0,), ((0, 1),)),),
                    (GriddedPerm((0,), ((1, 0),)),),
                ),
            ),
            Tiling(
                obstructions=(
                    GriddedPerm((0,), ((0, 1),)),
                    GriddedPerm((0,), ((0, 2),)),
                    GriddedPerm((0,), ((0, 3),)),
                    GriddedPerm((0,), ((1, 0),)),
                    GriddedPerm((0, 1), ((0, 0), (0, 0))),
                    GriddedPerm((0, 1), ((1, 2), (1, 2))),
                    GriddedPerm((1, 0), ((0, 0), (0, 0))),
                    GriddedPerm((1, 0), ((1, 1), (1, 1))),
                    GriddedPerm((1, 0), ((1, 2), (1, 2))),
                    GriddedPerm((2, 1, 0), ((1, 3), (1, 2), (1, 1))),
                    GriddedPerm((2, 1, 0), ((1, 3), (1, 3), (1, 1))),
                    GriddedPerm((2, 1, 0), ((1, 3), (1, 3), (1, 2))),
                    GriddedPerm((2, 1, 0), ((1, 3), (1, 3), (1, 3))),
                    GriddedPerm((1, 0, 3, 2), ((1, 2), (1, 1), (1, 3), (1, 3))),
                    GriddedPerm((1, 0, 3, 2), ((1, 3), (1, 1), (1, 3), (1, 3))),
                    GriddedPerm((1, 0, 3, 2), ((1, 3), (1, 2), (1, 3), (1, 3))),
                    GriddedPerm((1, 0, 3, 2), ((1, 3), (1, 3), (1, 3), (1, 3))),
                ),
                requirements=(
                    (GriddedPerm((0,), ((0, 0),)),),
                    (GriddedPerm((1, 0), ((1, 2), (1, 1))),),
                ),
            ),
            Tiling(
                obstructions=(
                    GriddedPerm((0,), ((0, 0),)),
                    GriddedPerm((0,), ((0, 1),)),
                    GriddedPerm((0,), ((0, 2),)),
                    GriddedPerm((0,), ((0, 4),)),
                    GriddedPerm((0,), ((1, 3),)),
                    GriddedPerm((0, 1), ((0, 3), (0, 3))),
                    GriddedPerm((0, 1), ((1, 1), (1, 1))),
                    GriddedPerm((1, 0), ((0, 3), (0, 3))),
                    GriddedPerm((1, 0), ((1, 0), (1, 0))),
                    GriddedPerm((1, 0), ((1, 1), (1, 1))),
                    GriddedPerm((0, 2, 1), ((1, 0), (1, 4), (1, 4))),
                    GriddedPerm((0, 2, 1), ((1, 1), (1, 4), (1, 4))),
                    GriddedPerm((0, 2, 1), ((1, 2), (1, 4), (1, 4))),
                    GriddedPerm((2, 1, 0), ((1, 4), (1, 4), (1, 4))),
                    GriddedPerm((0, 3, 2, 1), ((1, 0), (1, 2), (1, 1), (1, 0))),
                    GriddedPerm((0, 3, 2, 1), ((1, 0), (1, 2), (1, 2), (1, 0))),
                    GriddedPerm((0, 3, 2, 1), ((1, 0), (1, 2), (1, 2), (1, 1))),
                    GriddedPerm((0, 3, 2, 1), ((1, 0), (1, 2), (1, 2), (1, 2))),
                    GriddedPerm((0, 3, 2, 1), ((1, 0), (1, 4), (1, 1), (1, 0))),
                    GriddedPerm((0, 3, 2, 1), ((1, 0), (1, 4), (1, 2), (1, 0))),
                    GriddedPerm((0, 3, 2, 1), ((1, 0), (1, 4), (1, 2), (1, 1))),
                    GriddedPerm((0, 3, 2, 1), ((1, 0), (1, 4), (1, 2), (1, 2))),
                    GriddedPerm((0, 3, 2, 1), ((1, 1), (1, 2), (1, 2), (1, 2))),
                    GriddedPerm((0, 3, 2, 1), ((1, 1), (1, 4), (1, 2), (1, 2))),
                    GriddedPerm((0, 3, 2, 1), ((1, 2), (1, 2), (1, 2), (1, 2))),
                    GriddedPerm((0, 3, 2, 1), ((1, 2), (1, 4), (1, 2), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((1, 1), (1, 0), (1, 2), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((1, 1), (1, 0), (1, 4), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((1, 2), (1, 0), (1, 2), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((1, 2), (1, 0), (1, 4), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((1, 2), (1, 1), (1, 2), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((1, 2), (1, 1), (1, 4), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((1, 2), (1, 2), (1, 2), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((1, 2), (1, 2), (1, 4), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((1, 4), (1, 4), (1, 4), (1, 4))),
                ),
                requirements=(
                    (GriddedPerm((0,), ((0, 3),)),),
                    (GriddedPerm((1, 0), ((1, 1), (1, 0))),),
                ),
            ),
        ]
    )


def test_partial_place_point_in_cell(obs_inf_til):
    assert obs_inf_til.partial_place_point_in_cell((0, 0), 0) == Tiling(
        obstructions=(
            GriddedPerm((0,), ((1, 1),)),
            GriddedPerm((0,), ((1, 2),)),
            GriddedPerm((0,), ((2, 0),)),
            GriddedPerm((0, 1), ((0, 1), (0, 1))),
            GriddedPerm((0, 1), ((0, 1), (2, 1))),
            GriddedPerm((0, 1), ((1, 0), (1, 0))),
            GriddedPerm((0, 1), ((2, 1), (2, 1))),
            GriddedPerm((1, 0), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((0, 0), (1, 0))),
            GriddedPerm((1, 0), ((0, 1), (0, 1))),
            GriddedPerm((1, 0), ((0, 1), (2, 1))),
            GriddedPerm((1, 0), ((1, 0), (1, 0))),
            GriddedPerm((1, 0), ((2, 1), (2, 1))),
            GriddedPerm((1, 0), ((2, 2), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 1), (0, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 1), (1, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 1))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (1, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (2, 1))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (2, 2), (2, 1))),
            GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 2), (0, 2), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (2, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 2), (2, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 2), (2, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 1), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 1), (0, 2), (2, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (2, 2))),
        ),
        requirements=(
            (GriddedPerm((0,), ((0, 1),)),),
            (GriddedPerm((0,), ((1, 0),)),),
        ),
    )


def test_partial_place_point_of_gridded_permutation(obs_inf_til):
    gp = GriddedPerm((1, 0), ((0, 1), (0, 0)))
    placed = obs_inf_til.partial_place_point_of_gridded_permutation(gp, 1, 1)
    assert placed == Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 1), (0, 1))),
            GriddedPerm((0, 1), ((0, 3), (0, 3))),
            GriddedPerm((1, 0), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((0, 1), (0, 0))),
            GriddedPerm((1, 0), ((0, 1), (0, 1))),
            GriddedPerm((1, 0), ((0, 2), (0, 0))),
            GriddedPerm((1, 0), ((0, 2), (0, 1))),
            GriddedPerm((1, 0), ((0, 2), (0, 2))),
            GriddedPerm((1, 0), ((0, 3), (0, 2))),
            GriddedPerm((1, 0), ((0, 3), (0, 3))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 4), (0, 3), (0, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 4), (0, 3), (0, 1))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 4), (0, 4), (0, 0))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 4), (0, 4), (0, 1))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 4), (0, 4), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 4), (0, 4), (0, 3))),
            GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 4), (0, 4), (0, 4))),
            GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 4), (0, 4), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 4), (0, 4), (0, 3))),
            GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 4), (0, 4), (0, 4))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 4), (0, 4), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 4), (0, 4), (0, 3))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 4), (0, 4), (0, 4))),
            GriddedPerm((0, 3, 2, 1), ((0, 3), (0, 4), (0, 4), (0, 4))),
            GriddedPerm((0, 3, 2, 1), ((0, 4), (0, 4), (0, 4), (0, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 3), (0, 0), (0, 4), (0, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 3), (0, 1), (0, 4), (0, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 4), (0, 0), (0, 4), (0, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 4), (0, 1), (0, 4), (0, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 4), (0, 2), (0, 4), (0, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 4), (0, 3), (0, 4), (0, 4))),
            GriddedPerm((1, 0, 3, 2), ((0, 4), (0, 4), (0, 4), (0, 4))),
        ),
        requirements=((GriddedPerm((1, 0), ((0, 3), (0, 1))),),),
    )


def test_partial_place_row(obs_inf_til):
    assert set(obs_inf_til.partial_place_row(2, 3)) == set(
        [
            Tiling(
                obstructions=(
                    GriddedPerm((0, 1), ((0, 1), (0, 1))),
                    GriddedPerm((0, 1), ((0, 2), (0, 2))),
                    GriddedPerm((1, 0), ((0, 0), (0, 0))),
                    GriddedPerm((1, 0), ((0, 1), (0, 1))),
                    GriddedPerm((1, 0), ((0, 2), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 1), (0, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 3), (0, 1), (0, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 3), (0, 2), (0, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 3), (0, 2), (0, 1))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 3), (0, 3), (0, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 3), (0, 3), (0, 1))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 3), (0, 3), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 3), (0, 3), (0, 3))),
                    GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 3), (0, 3), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 3), (0, 3), (0, 3))),
                    GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 3), (0, 3), (0, 3))),
                    GriddedPerm((0, 3, 2, 1), ((0, 3), (0, 3), (0, 3), (0, 3))),
                    GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 3), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 3), (0, 3))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 3), (0, 3))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 1), (0, 3), (0, 3))),
                    GriddedPerm((1, 0, 3, 2), ((0, 3), (0, 0), (0, 3), (0, 3))),
                    GriddedPerm((1, 0, 3, 2), ((0, 3), (0, 1), (0, 3), (0, 3))),
                    GriddedPerm((1, 0, 3, 2), ((0, 3), (0, 2), (0, 3), (0, 3))),
                    GriddedPerm((1, 0, 3, 2), ((0, 3), (0, 3), (0, 3), (0, 3))),
                ),
                requirements=(
                    (GriddedPerm((0,), ((0, 2),)),),
                    (GriddedPerm((1, 0), ((0, 1), (0, 0))),),
                ),
            )
        ]
    )


def test_partial_place_col(obs_inf_til):
    assert set(obs_inf_til.partial_place_col(0, 0)) == set(
        [
            Tiling([GriddedPerm(tuple(), tuple())]),
            Tiling(
                obstructions=(
                    GriddedPerm((0,), ((1, 1),)),
                    GriddedPerm((0,), ((1, 2),)),
                    GriddedPerm((0, 1), ((0, 1), (0, 1))),
                    GriddedPerm((0, 1), ((1, 0), (1, 0))),
                    GriddedPerm((1, 0), ((0, 0), (0, 0))),
                    GriddedPerm((1, 0), ((0, 0), (1, 0))),
                    GriddedPerm((1, 0), ((0, 1), (0, 1))),
                    GriddedPerm((1, 0), ((1, 0), (1, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 1), (0, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 1), (1, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 1))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (1, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 1), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
                ),
                requirements=(
                    (GriddedPerm((0,), ((0, 1),)),),
                    (GriddedPerm((0,), ((1, 0),)),),
                ),
            ),
            Tiling(
                obstructions=(
                    GriddedPerm((0,), ((1, 0),)),
                    GriddedPerm((0,), ((1, 1),)),
                    GriddedPerm((0, 1), ((0, 1), (0, 1))),
                    GriddedPerm((0, 1), ((1, 2), (1, 2))),
                    GriddedPerm((1, 0), ((0, 0), (0, 0))),
                    GriddedPerm((1, 0), ((0, 1), (0, 1))),
                    GriddedPerm((1, 0), ((1, 2), (1, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 1), (0, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 0))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 1))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 0), (0, 2), (0, 2), (1, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 1), (0, 2), (0, 2), (1, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 1), (0, 0), (0, 2), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 0), (0, 2), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 1), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 1), (0, 2), (1, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
                    GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (1, 2))),
                ),
                requirements=(
                    (GriddedPerm((0,), ((1, 2),)),),
                    (GriddedPerm((1, 0), ((0, 1), (0, 0))),),
                ),
            ),
        ]
    )


def test_empty_obstruction():
    t = Tiling((GriddedPerm.empty_perm(),))
    assert t.forward_map._row_map == {}
    assert t.forward_map._col_map == {}
    assert t.obstructions == (GriddedPerm.empty_perm(),)


def test_point_obstruction():
    t = Tiling((GriddedPerm((0,), ((0, 0),)),))
    assert t.forward_map._row_map == {}
    assert t.forward_map._col_map == {}
    assert t.obstructions == (GriddedPerm((0,), ((0, 0),)),)


def test_is_atom():
    perm123 = Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 0), (0, 0))),
            GriddedPerm((0, 1), ((1, 1), (1, 1))),
            GriddedPerm((0, 1), ((2, 2), (2, 2))),
            GriddedPerm((1, 0), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
            GriddedPerm((1, 0), ((2, 2), (2, 2))),
        ),
        requirements=(
            (GriddedPerm((0,), ((0, 0),)),),
            (GriddedPerm((0,), ((1, 1),)),),
            (GriddedPerm((0,), ((2, 2),)),),
        ),
        assumptions=(),
    )
    empty_perm = Tiling()
    empty_set = Tiling((GriddedPerm.empty_perm(),))
    assert perm123.is_atom()
    assert empty_perm.is_atom()
    assert not empty_set.is_atom()


class TestGetGenf:
    """
    Group all the test regarding getting the generating function for a tiling.
    """

    def test_empty_tiling(self):
        t = Tiling(
            [GriddedPerm((0, 1), [(0, 0), (0, 0)])],
            [[GriddedPerm((0, 1), [(0, 0), (0, 0)])]],
        )
        assert t.get_genf() == sympy.sympify("0")

    def test_monotone_cell(self):
        t = Tiling([GriddedPerm((0, 1), ((0, 0), (0, 0)))])
        assert sympy.simplify(t.get_genf() - sympy.sympify("1/(1-x)")) == 0

    def test_with_req(self):
        t = Tiling(
            [GriddedPerm((0, 1), ((0, 0), (0, 0)))],
            [[GriddedPerm((0,), ((0, 0),))]],
        )
        assert sympy.simplify(t.get_genf() - sympy.sympify("x/(1-x)")) == 0

    def test_adjacent_monotone(self):
        t = Tiling(
            [
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
            ]
        )
        assert sympy.simplify(t.get_genf() - sympy.sympify("1/(1-2*x)")) == 0

    def test_with_list_req(self):
        t = Tiling(
            [
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((0, 1), ((1, 1), (1, 1))),
            ],
            [
                [GriddedPerm((0,), ((1, 1),))],
                [GriddedPerm((0,), ((0, 0),))],
            ],
        )
        assert sympy.simplify(t.get_genf() - sympy.sympify("(x/(1-x))**2")) == 0

    def test_locally_factorable(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0), (1, 1))),
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((0, 1),) * 2),
                GriddedPerm((0, 1), ((1, 1),) * 2),
            ]
        )
        assert (
            sympy.simplify(t.get_genf() - sympy.sympify("1 / (2*x**2 - 3*x + 1)")) == 0
        )

    def test_not_enumerable(self):
        t = Tiling.from_string("1324")
        with pytest.raises(NotImplementedError):
            t.get_genf()


def test_enmerate_gp_up_to():
    assert Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((1, 2), (1, 2))),
            GriddedPerm((1, 0), ((1, 2), (1, 2))),
            GriddedPerm((0, 2, 1), ((0, 1), (0, 1), (0, 1))),
            GriddedPerm((0, 2, 1), ((2, 0), (2, 0), (2, 0))),
        ),
        requirements=((GriddedPerm((0,), ((1, 2),)),),),
        assumptions=(),
    ).enmerate_gp_up_to(8) == [0, 1, 2, 5, 14, 42, 132, 429, 1430]


def test_column_reverse():
    assert Tiling(
        obstructions=(
            GriddedPerm((0, 3, 1, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 2), (0, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 1), ((1, 1), (1, 1))),
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
        ),
        requirements=(
            (GriddedPerm((0,), ((1, 1),)),),
            (GriddedPerm((1, 0), ((0, 2), (0, 0))),),
        ),
        assumptions=(),
    ).column_reverse(0) == Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((1, 1), (1, 1))),
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
            GriddedPerm((1, 2, 0), ((0, 0), (0, 2), (0, 0))),
            GriddedPerm((2, 1, 0), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((2, 1, 3, 0), ((0, 2), (0, 2), (0, 2), (0, 2))),
        ),
        requirements=(
            (GriddedPerm((0,), ((1, 1),)),),
            (GriddedPerm((0, 1), ((0, 0), (0, 2))),),
        ),
        assumptions=(),
    )
    t = Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 1), (0, 1))),
            GriddedPerm((0, 1), ((1, 2), (1, 2))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((1, 0), ((0, 1), (0, 1))),
            GriddedPerm((1, 0), ((1, 2), (1, 2))),
            GriddedPerm((1, 0), ((1, 2), (2, 0))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((1, 2, 0), ((0, 1), (0, 2), (2, 0))),
            GriddedPerm((1, 2, 0), ((0, 2), (0, 2), (0, 1))),
            GriddedPerm((1, 2, 0), ((0, 2), (0, 2), (0, 2))),
            GriddedPerm((1, 2, 0), ((0, 2), (0, 2), (1, 2))),
            GriddedPerm((1, 2, 0), ((0, 2), (0, 2), (2, 0))),
            GriddedPerm((2, 0, 1), ((0, 2), (0, 1), (0, 2))),
            GriddedPerm((2, 0, 1), ((0, 2), (0, 1), (1, 2))),
            GriddedPerm((2, 0, 1), ((0, 2), (0, 2), (0, 2))),
            GriddedPerm((2, 0, 1), ((0, 2), (0, 2), (1, 2))),
        ),
        requirements=(
            (GriddedPerm((0,), ((0, 1),)),),
            (GriddedPerm((0,), ((1, 2),)), GriddedPerm((0,), ((2, 0),))),
        ),
        assumptions=(),
    )
    assert (
        Counter(len(gp) for gp in t.gridded_perms(7))
        == Counter(len(gp) for gp in t.column_reverse(0).gridded_perms(7))
        == Counter(len(gp) for gp in t.column_reverse(1).gridded_perms(7))
        == Counter(len(gp) for gp in t.column_reverse(2).gridded_perms(7))
    )


def test_row_complement():
    assert Tiling(
        obstructions=(
            GriddedPerm((0, 1, 2), ((0, 0), (0, 1), (1, 1))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 2, 1), ((0, 0), (1, 0), (1, 0))),
            GriddedPerm((2, 1, 0), ((1, 0), (1, 0), (1, 0))),
        ),
        requirements=((GriddedPerm((2, 1, 0), ((1, 1), (1, 0), (1, 0))),),),
        assumptions=(),
    ).row_complement(0) == Tiling(
        obstructions=(
            GriddedPerm((0, 1, 2), ((0, 0), (0, 1), (1, 1))),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((2, 0, 1), ((0, 0), (1, 0), (1, 0))),
            GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (1, 0))),
        ),
        requirements=((GriddedPerm((2, 0, 1), ((1, 1), (1, 0), (1, 0))),),),
        assumptions=(),
    )
    t = Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 1), (0, 1))),
            GriddedPerm((0, 1), ((1, 2), (1, 2))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
            GriddedPerm((1, 0), ((0, 1), (0, 1))),
            GriddedPerm((1, 0), ((1, 2), (1, 2))),
            GriddedPerm((1, 0), ((1, 2), (2, 0))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((1, 2, 0), ((0, 1), (0, 2), (2, 0))),
            GriddedPerm((1, 2, 0), ((0, 2), (0, 2), (0, 1))),
            GriddedPerm((1, 2, 0), ((0, 2), (0, 2), (0, 2))),
            GriddedPerm((1, 2, 0), ((0, 2), (0, 2), (1, 2))),
            GriddedPerm((1, 2, 0), ((0, 2), (0, 2), (2, 0))),
            GriddedPerm((2, 0, 1), ((0, 2), (0, 1), (0, 2))),
            GriddedPerm((2, 0, 1), ((0, 2), (0, 1), (1, 2))),
            GriddedPerm((2, 0, 1), ((0, 2), (0, 2), (0, 2))),
            GriddedPerm((2, 0, 1), ((0, 2), (0, 2), (1, 2))),
        ),
        requirements=(
            (GriddedPerm((0,), ((0, 1),)),),
            (GriddedPerm((0,), ((1, 2),)), GriddedPerm((0,), ((2, 0),))),
        ),
        assumptions=(),
    )
    assert (
        Counter(len(gp) for gp in t.gridded_perms(7))
        == Counter(len(gp) for gp in t.row_complement(0).gridded_perms(7))
        == Counter(len(gp) for gp in t.row_complement(1).gridded_perms(7))
        == Counter(len(gp) for gp in t.row_complement(2).gridded_perms(7))
    )


def test_permute_columns():
    assert Tiling(
        obstructions=(
            GriddedPerm((1, 0), ((1, 1), (2, 0))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 1))),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 1), (0, 1))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((2, 0, 1, 3), ((0, 1), (0, 1), (0, 1), (1, 2))),
        ),
        requirements=((GriddedPerm((1, 0), ((0, 2), (0, 0))),),),
        assumptions=(),
    ).permute_columns((2, 0, 1)) == Tiling(
        obstructions=(
            GriddedPerm((1, 0), ((0, 0), (0, 0))),
            GriddedPerm((0, 1, 2), ((1, 0), (1, 0), (1, 1))),
            GriddedPerm((0, 1, 2), ((1, 0), (1, 1), (1, 1))),
            GriddedPerm((0, 2, 1), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((0, 1), ((0, 0), (2, 1))),
            GriddedPerm((2, 0, 1, 3), ((1, 1), (1, 1), (1, 1), (2, 2))),
        ),
        requirements=((GriddedPerm((1, 0), ((1, 2), (1, 0))),),),
        assumptions=(),
    )


def test_permute_rows():
    assert Tiling(
        obstructions=(
            GriddedPerm((1, 0), ((1, 0), (1, 0))),
            GriddedPerm((2, 0, 1), ((0, 1), (0, 1), (0, 1))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 2, 1), ((0, 0), (0, 2), (1, 1))),
            GriddedPerm((0, 2, 1), ((0, 0), (1, 2), (1, 0))),
            GriddedPerm((0, 2, 1), ((1, 1), (1, 2), (1, 1))),
        ),
        requirements=(),
        assumptions=(),
    ).permute_rows((1, 2, 0)) == Tiling(
        obstructions=(
            GriddedPerm((1, 0), ((1, 2), (1, 2))),
            GriddedPerm((0, 2, 1), ((0, 2), (0, 2), (0, 2))),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((2, 1, 0), ((0, 2), (0, 1), (1, 0))),
            GriddedPerm((1, 0, 2), ((0, 2), (1, 1), (1, 2))),
            GriddedPerm((0, 2, 1), ((1, 0), (1, 1), (1, 0))),
        ),
        requirements=(),
        assumptions=(),
    )


def test_permute_rows_with_more_columns_than_rows():
    # three columns and two rows, which swap
    tiling = Tiling(
        obstructions=(
            GriddedPerm((0,), ((0, 1),)),
            GriddedPerm((0,), ((1, 0),)),
            GriddedPerm((0,), ((2, 1),)),
            GriddedPerm((1, 0), ((0, 0), (0, 0))),
            GriddedPerm((0, 1), ((1, 1), (1, 1))),
            GriddedPerm((1, 0), ((2, 0), (2, 0))),
            GriddedPerm((0, 1), ((0, 0), (1, 1))),
            GriddedPerm((0, 1), ((0, 0), (2, 0))),
        ),
    )
    image = tiling.permute_rows((1, 0))
    assert image == Tiling(
        obstructions=(
            GriddedPerm((0,), ((0, 0),)),
            GriddedPerm((0,), ((1, 1),)),
            GriddedPerm((0,), ((2, 0),)),
            GriddedPerm((1, 0), ((0, 1), (0, 1))),
            GriddedPerm((0, 1), ((1, 0), (1, 0))),
            GriddedPerm((1, 0), ((2, 1), (2, 1))),
            GriddedPerm((1, 0), ((0, 1), (1, 0))),
            GriddedPerm((0, 1), ((0, 1), (2, 1))),
        ),
    )
    # the map is one to one onto the image's gridded perms; permute_rows fails on
    # the empty gridded perm, which it would leave alone
    gps = list(tiling.gridded_perms(5))
    mapped = {gp.permute_rows((1, 0)) if len(gp) > 0 else gp for gp in gps}
    assert len(mapped) == len(gps)
    assert mapped == set(image.gridded_perms(5))


def test_permute_columns_and_rows_of_the_empty_tiling():
    # its one obstruction is the empty gridded perm
    empty = Tiling((GriddedPerm.empty_perm(),))
    assert empty.permute_columns((0,)) == empty
    assert empty.permute_rows((0,)) == empty


def test_apply_perm_map_to_cell():
    assert Tiling(
        obstructions=(
            GriddedPerm((1, 0), ((1, 0), (1, 0))),
            GriddedPerm((1, 0), ((2, 1), (2, 1))),
            GriddedPerm((0, 2, 1), ((0, 2), (2, 2), (2, 2))),
            GriddedPerm((0, 2, 1), ((2, 1), (2, 2), (2, 2))),
            GriddedPerm((2, 1, 0), ((2, 2), (2, 2), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((0, 3, 2, 1), ((0, 2), (0, 2), (0, 2), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((1, 0), (2, 2), (2, 2), (2, 1))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (0, 2))),
            GriddedPerm((1, 0, 3, 2), ((0, 2), (0, 2), (0, 2), (2, 2))),
            GriddedPerm((1, 0, 3, 2), ((2, 2), (2, 2), (2, 2), (2, 2))),
        ),
        requirements=((GriddedPerm((0,), ((2, 1),)),),),
        assumptions=(),
    ).apply_perm_map_to_cell(lambda p: p.complement(), (0, 2)) == Tiling(
        obstructions=(
            GriddedPerm((1, 0), ((1, 0), (1, 0))),
            GriddedPerm((1, 0), ((2, 1), (2, 1))),
            GriddedPerm((0, 2, 1), ((0, 2), (2, 2), (2, 2))),
            GriddedPerm((0, 2, 1), ((2, 1), (2, 2), (2, 2))),
            GriddedPerm((2, 1, 0), ((2, 2), (2, 2), (2, 2))),
            GriddedPerm((0, 3, 2, 1), ((1, 0), (2, 2), (2, 2), (2, 1))),
            GriddedPerm((1, 0, 3, 2), ((2, 2), (2, 2), (2, 2), (2, 2))),
            GriddedPerm((1, 3, 0, 2), ((0, 2), (0, 2), (0, 2), (2, 2))),
            GriddedPerm(
                Perm((0, 3, 2, 1)).complement(), ((0, 2), (0, 2), (0, 2), (0, 2))
            ),
            GriddedPerm(
                Perm((1, 0, 3, 2)).complement(), ((0, 2), (0, 2), (0, 2), (0, 2))
            ),
            GriddedPerm((3, 0, 2, 1), ((0, 2), (0, 2), (0, 2), (2, 2))),
        ),
        requirements=((GriddedPerm((0,), ((2, 1),)),),),
        assumptions=(),
    )


def carries(tiling, image, gp_map, max_length=5):
    """Whether gp_map takes the gridded perms of the tiling one to one to those of
    the image, and keeps the values: each assumption of the tiling is paired with
    the image's assumption on the images of its gridded perms, and gives each
    gridded perm the value its pair gives the image."""
    gps = list(tiling.gridded_perms(max_length))
    # GriddedPerm.permute_columns and permute_rows fail on the empty gridded perm
    mapped = [gp_map(gp) if len(gp) > 0 else gp for gp in gps]
    # an assumption with no image raises, so that carries is never False for
    # want of one
    images = {frozenset(ass.gps): ass for ass in image.assumptions}
    assert len(images) == len(tiling.assumptions)
    pairs = [
        (ass, images[frozenset(map(gp_map, ass.gps))]) for ass in tiling.assumptions
    ]
    return (
        len(set(mapped)) == len(gps)
        and set(mapped) == set(image.gridded_perms(max_length))
        and all(
            assumption.get_value(gp) == image_assumption.get_value(new_gp)
            for assumption, image_assumption in pairs
            for gp, new_gp in zip(gps, mapped)
        )
    )


# Four cells, of which (0, 0) and (1, 1) share a crossing obstruction.
MAPS_TILING = Tiling(
    obstructions=(
        GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
        GriddedPerm((1, 0), ((1, 0), (1, 0))),
        GriddedPerm((2, 1, 0), ((0, 1), (0, 1), (0, 1))),
        GriddedPerm((0, 2, 1), ((1, 1), (1, 1), (1, 1))),
        GriddedPerm((0, 1), ((0, 0), (1, 1))),
    )
)
SWAPPED = {
    SumComponentAssumption: SkewComponentAssumption,
    SkewComponentAssumption: SumComponentAssumption,
}


@pytest.mark.parametrize("component", [SumComponentAssumption, SkewComponentAssumption])
@pytest.mark.parametrize(
    "method, argument, cells, expected",
    [
        ("column_reverse", 0, [(0, 0)], "swap"),
        ("column_reverse", 0, [(0, 0), (0, 1)], "swap"),
        ("column_reverse", 1, [(0, 0), (0, 1)], "keep"),
        ("column_reverse", 0, [(0, 0), (1, 0)], "raise"),
        ("column_reverse", 1, [(0, 0), (1, 1)], "raise"),
        ("row_complement", 0, [(0, 0), (1, 0)], "swap"),
        ("row_complement", 1, [(0, 0), (1, 0)], "keep"),
        ("row_complement", 0, [(0, 0), (0, 1)], "raise"),
        ("row_complement", 1, [(0, 0), (1, 1)], "raise"),
        ("permute_columns", (1, 0), [(0, 0), (0, 1)], "keep"),
        ("permute_columns", (1, 0), [(0, 0), (1, 0)], "raise"),
        ("permute_rows", (1, 0), [(0, 0), (1, 0)], "keep"),
        ("permute_rows", (1, 0), [(0, 0), (0, 1)], "raise"),
    ],
)
def test_column_and_row_maps_of_component_assumptions(
    method, argument, cells, expected, component
):
    tiling = MAPS_TILING.add_assumption(component.from_cells(cells))

    def gp_map(gp):
        return getattr(gp, method)(argument)

    if expected == "raise":
        with pytest.raises(InvalidOperationError):
            getattr(tiling, method)(argument)
        # neither class counts the components on the image
        for new_class in (component, SWAPPED[component]):
            image = tiling._transform(
                None, gp_map, assumption_class=lambda _, new_class=new_class: new_class
            )
            assert not carries(tiling, image, gp_map)
    else:
        image = getattr(tiling, method)(argument)
        expected_class = SWAPPED[component] if expected == "swap" else component
        assert [type(ass) for ass in image.assumptions] == [expected_class]
        assert carries(tiling, image, gp_map)


def test_permute_columns_of_a_component_assumption_by_a_cycle():
    # column perm[i] goes to i, so column x goes to perm.index(x): (1, 2, 0) puts
    # columns 0 and 1 at 2 and 0, and (2, 0, 1) at 1 and 2
    tiling = Tiling(
        obstructions=(
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((1, 0), ((1, 0), (1, 0))),
            GriddedPerm((0, 1), ((2, 0), (2, 0))),
        ),
        assumptions=(SumComponentAssumption.from_cells([(0, 0), (1, 0)]),),
    )
    with pytest.raises(InvalidOperationError):
        tiling.permute_columns((1, 2, 0))
    image = tiling.permute_columns((2, 0, 1))
    assert [type(ass) for ass in image.assumptions] == [SumComponentAssumption]
    assert carries(tiling, image, lambda gp: gp.permute_columns((2, 0, 1)))


@pytest.mark.parametrize(
    "assumption",
    [
        TrackingAssumption.from_cells([(0, 0), (1, 1)]),
        TrackingAssumption([GriddedPerm((0, 1), ((0, 0), (1, 0)))]),
    ],
)
@pytest.mark.parametrize(
    "method, argument",
    [
        ("column_reverse", 0),
        ("column_reverse", 1),
        ("row_complement", 0),
        ("row_complement", 1),
        ("permute_columns", (1, 0)),
        ("permute_rows", (1, 0)),
    ],
)
def test_column_and_row_maps_of_tracking_assumptions(method, argument, assumption):
    tiling = MAPS_TILING.add_assumption(assumption)
    image = getattr(tiling, method)(argument)
    assert [type(ass) for ass in image.assumptions] == [TrackingAssumption]
    assert carries(tiling, image, lambda gp: getattr(gp, method)(argument))


# A row of two cells, and the six maps of a cell that
# generate_known_equinumerous_tilings tries, with whether each turns sum components
# into skew ones.
ROW_TILING = Tiling(
    obstructions=(
        GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0))),
        GriddedPerm((1, 0), ((1, 0), (1, 0))),
    )
)
CELL_MAPS = (
    (lambda perm: perm.rotate(), True),
    (lambda perm: perm.rotate().inverse(), True),
    (lambda perm: perm.rotate(2), False),
    (lambda perm: perm.rotate(2).inverse(), False),
    (lambda perm: perm.rotate(3), True),
    (lambda perm: perm.rotate(3).inverse(), True),
)


@pytest.mark.parametrize("component", [SumComponentAssumption, SkewComponentAssumption])
@pytest.mark.parametrize("mapping, swaps", CELL_MAPS)
def test_cell_maps_of_component_assumptions(mapping, swaps, component):
    def gp_map(gp):
        return gp.apply_perm_map_to_cell(mapping, (0, 0))

    for cells, expected_class in (
        ([(0, 0)], SWAPPED[component] if swaps else component),
        ([(1, 0)], component),
    ):
        tiling = ROW_TILING.add_assumption(component.from_cells(cells))
        image = tiling.apply_perm_map_to_cell(mapping, (0, 0))
        assert [type(ass) for ass in image.assumptions] == [expected_class]
        assert carries(tiling, image, gp_map)
    both = ROW_TILING.add_assumption(component.from_cells([(0, 0), (1, 0)]))
    with pytest.raises(InvalidOperationError):
        both.apply_perm_map_to_cell(mapping, (0, 0))


def test_apply_perm_map_to_cell_asks_about_01_only_for_a_component_assumption():
    # the map is also applied to the obstructions' gridded perms, so the cell
    # avoids 012, whose subperms the map is not asked about
    def tiling_with(assumption):
        return Tiling(
            obstructions=(
                GriddedPerm((0, 1, 2), ((0, 0),) * 3),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
            ),
            assumptions=(assumption,),
        )

    asked = []

    def mapping(perm):
        asked.append(perm)
        return perm

    point = GriddedPerm((0,), ((0, 0),))
    tiling_with(TrackingAssumption([point])).apply_perm_map_to_cell(mapping, (0, 0))
    assert Perm((0, 1)) not in asked
    asked.clear()
    tiling_with(SumComponentAssumption.from_cells([(0, 0)])).apply_perm_map_to_cell(
        mapping, (0, 0)
    )
    assert Perm((0, 1)) in asked


@pytest.mark.parametrize(
    "tiling, method, arguments, cells, expected",
    [
        # the first is swapped and the second kept
        (
            MAPS_TILING,
            "column_reverse",
            (0,),
            ([(0, 0), (0, 1)], [(1, 0), (1, 1)]),
            [SkewComponentAssumption, SumComponentAssumption],
        ),
        (
            MAPS_TILING,
            "row_complement",
            (0,),
            ([(0, 0), (1, 0)], [(0, 1), (1, 1)]),
            [SkewComponentAssumption, SumComponentAssumption],
        ),
        (
            ROW_TILING,
            "apply_perm_map_to_cell",
            (lambda perm: perm.rotate(), (0, 0)),
            ([(0, 0)], [(1, 0)]),
            [SkewComponentAssumption, SumComponentAssumption],
        ),
        # the first is carried and the second cannot be
        (
            MAPS_TILING,
            "column_reverse",
            (0,),
            ([(0, 0), (0, 1)], [(0, 0), (1, 0)]),
            None,
        ),
        (
            MAPS_TILING,
            "row_complement",
            (0,),
            ([(0, 0), (1, 0)], [(0, 0), (0, 1)]),
            None,
        ),
        (
            MAPS_TILING,
            "permute_columns",
            ((1, 0),),
            ([(0, 0), (0, 1)], [(0, 0), (1, 0)]),
            None,
        ),
        (
            MAPS_TILING,
            "permute_rows",
            ((1, 0),),
            ([(0, 0), (1, 0)], [(0, 0), (0, 1)]),
            None,
        ),
        (
            ROW_TILING,
            "apply_perm_map_to_cell",
            (lambda perm: perm.rotate(), (0, 0)),
            ([(0, 0)], [(0, 0), (1, 0)]),
            None,
        ),
        # the same for the permutations, with the other of the two met first
        (
            MAPS_TILING,
            "permute_columns",
            ((1, 0),),
            ([(1, 0), (1, 1)], [(0, 0), (1, 0)]),
            None,
        ),
        (
            MAPS_TILING,
            "permute_rows",
            ((1, 0),),
            ([(0, 0), (1, 0)], [(1, 0), (1, 1)]),
            None,
        ),
    ],
)
def test_maps_of_two_component_assumptions(tiling, method, arguments, cells, expected):
    # each assumption takes its own class on the image, or makes the map raise;
    # both are sum components, so that a class found once for the two is wrong for
    # one of them
    first, second = (SumComponentAssumption.from_cells(c) for c in cells)
    tiling = tiling.add_assumptions((first, second))

    def gp_map(gp):
        return getattr(gp, method)(*arguments)

    if expected is None:
        with pytest.raises(InvalidOperationError):
            getattr(tiling, method)(*arguments)
        return
    image = getattr(tiling, method)(*arguments)
    classes = {frozenset(ass.gps): type(ass) for ass in image.assumptions}
    assert [
        classes[frozenset(map(gp_map, ass.gps))] for ass in (first, second)
    ] == expected
    assert carries(tiling, image, gp_map)


def rotate_cell(cell):
    """The map of a tiling that rotates the points of a cell."""
    return lambda tiling: tiling.apply_perm_map_to_cell(
        lambda perm: perm.rotate(), cell
    )


@pytest.mark.parametrize(
    "assumption, member",
    [
        # the column maps of this tiling are left out, but not those of its
        # rotation, which has the two cells in one column
        (
            SumComponentAssumption.from_cells([(0, 0), (1, 0)]),
            lambda tiling: tiling.rotate90().column_reverse(0),
        ),
        # the maps of cell (0, 0) that turn sum components into skew ones swap it
        (SkewComponentAssumption.from_cells([(0, 0)]), rotate_cell((0, 0))),
        # the maps of cell (0, 0) are left out, but not those of cell (1, 0)
        (
            TrackingAssumption([GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (1, 0)))]),
            rotate_cell((1, 0)),
        ),
        # one point in cell (0, 0) leaves its maps in
        (
            TrackingAssumption([GriddedPerm((0, 1), ((0, 0), (1, 0)))]),
            rotate_cell((0, 0)),
        ),
    ],
)
def test_generate_known_equinumerous_tilings_keeps_the_values(assumption, member):
    tiling = ROW_TILING.add_assumption(assumption)
    family = tiling.generate_known_equinumerous_tilings()
    assert member(tiling) in family
    expected = parameter_distributions(tiling, 5)
    assert all(parameter_distributions(t, 5) == expected for t in family)


def test_generate_known_equinumerous_tilings_keeps_a_gridded_perm_in_a_cell():
    # a tracked gridded perm with all its points in cell (0, 0) occurs as often
    # in the image of a map of the cell, so the family keeps those maps
    tiling = Tiling(
        obstructions=(
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((1, 2, 0), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((1, 0), ((1, 0), (1, 0))),
        ),
        assumptions=(TrackingAssumption([GriddedPerm((0, 1), ((0, 0), (0, 0)))]),),
    )
    family = tiling.generate_known_equinumerous_tilings()
    assert rotate_cell((0, 0))(tiling) in family
    expected = parameter_distributions(tiling, 5)
    assert all(parameter_distributions(t, 5) == expected for t in family)


def test_images_carried_skips_only_the_maps_that_raise():
    tiling = Tiling(
        obstructions=(
            GriddedPerm((0, 1), ((0, 0), (0, 0))),
            GriddedPerm((1, 0), ((1, 0), (1, 0))),
            GriddedPerm((0, 1, 2), ((2, 0), (2, 0), (2, 0))),
        ),
        assumptions=(SumComponentAssumption.from_cells([(0, 0), (1, 0)]),),
    )
    # column_reverse(0) and column_reverse(1) raise; column_reverse(2) does not
    assert list(Tiling._images_carried(tiling.column_reverse, range(3))) == [
        tiling.column_reverse(2)
    ]


def test_contains_all_patterns_locally_for_crossing():
    t = Tiling(obstructions=(), requirements=(), assumptions=())
    assert t.contains_all_patterns_locally_for_crossing((0, 0))
    t = Tiling(
        obstructions=(GriddedPerm((0,), ((0, 0),)),),
        requirements=(),
        assumptions=(),
    )
    assert t.contains_all_patterns_locally_for_crossing((0, 0))
    t = Tiling(
        obstructions=(GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 0))),),
        requirements=(),
        assumptions=(),
    )
    assert all(t.contains_all_patterns_locally_for_crossing((i, 0)) for i in range(3))
    t = Tiling(
        obstructions=(GriddedPerm((0, 1, 2, 3), ((0, 0), (1, 0), (1, 0), (2, 0))),),
        requirements=(),
        assumptions=(),
    )
    assert not t.contains_all_patterns_locally_for_crossing((1, 0))
    assert all(t.contains_all_patterns_locally_for_crossing((i, 0)) for i in (0, 2))
    t = Tiling(
        obstructions=(
            GriddedPerm((0, 1, 2, 3), ((0, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 2, 1, 3), ((0, 0), (1, 0), (1, 0), (2, 0))),
        ),
        requirements=(),
        assumptions=(),
    )
    assert all(t.contains_all_patterns_locally_for_crossing((i, 0)) for i in range(3))
    t = Tiling(
        obstructions=(
            GriddedPerm((0, 1, 2, 4, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 1, 4, 2, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 2, 1, 4, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 2, 4, 1, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 4, 1, 2, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
        ),
        requirements=(),
        assumptions=(),
    )
    assert not t.contains_all_patterns_locally_for_crossing((1, 0))
    assert all(t.contains_all_patterns_locally_for_crossing((i, 0)) for i in (0, 2))
    t = Tiling(
        obstructions=(
            GriddedPerm((0, 1, 2, 4, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 1, 4, 2, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 2, 1, 4, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 2, 4, 1, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 4, 1, 2, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 4, 2, 1, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
        ),
        requirements=(),
        assumptions=(),
    )
    assert all(t.contains_all_patterns_locally_for_crossing((i, 0)) for i in range(3))
    t = Tiling(
        obstructions=(
            GriddedPerm((0, 1, 2, 4, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 1, 4, 2, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 2, 1, 4, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 2, 4, 1, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 4, 1, 2, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 4, 2, 1, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm(
                (0, 1, 2, 3, 4, 5), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0), (2, 0))
            ),
        ),
        requirements=(),
        assumptions=(),
    )
    assert t.contains_all_patterns_locally_for_crossing((0, 0))
    assert not any(t.contains_all_patterns_locally_for_crossing((i, 0)) for i in (1, 2))
    t = Tiling(
        obstructions=(
            GriddedPerm((0, 1, 2, 4, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 1, 4, 2, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 2, 1, 4, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 2, 4, 1, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 4, 1, 2, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((0, 4, 2, 1, 3), ((0, 0), (1, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm(
                (0, 3, 1, 2, 4, 6, 7),
                ((0, 0), (0, 0), (1, 0), (1, 0), (2, 0), (2, 0), (2, 0)),
            ),
            GriddedPerm(
                (0, 3, 2, 1, 4, 6, 7),
                ((0, 0), (0, 0), (1, 0), (1, 0), (2, 0), (2, 0), (2, 0)),
            ),
        ),
        requirements=(),
        assumptions=(),
    )
    assert t.contains_all_patterns_locally_for_crossing((1, 0))
    assert not any(t.contains_all_patterns_locally_for_crossing((i, 0)) for i in (0, 2))
    t = Tiling(
        obstructions=(GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 0))),),
        requirements=((GriddedPerm((0, 2, 1), ((0, 0), (1, 0), (1, 0))),),),
        assumptions=(),
    )
    assert not t.contains_all_patterns_locally_for_crossing((1, 0))
    assert all(t.contains_all_patterns_locally_for_crossing((i, 0)) for i in (0, 2))
    t = Tiling(
        obstructions=(GriddedPerm((0, 2, 1), ((0, 0), (1, 0), (1, 0))),),
        requirements=((GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (2, 0))),),),
        assumptions=(),
    )
    assert not t.contains_all_patterns_locally_for_crossing((1, 0))
    assert all(t.contains_all_patterns_locally_for_crossing((i, 0)) for i in (0, 2))
    t = Tiling(
        obstructions=(GriddedPerm((0, 2, 1), ((0, 0), (1, 0), (2, 0))),),
        requirements=(
            (
                GriddedPerm((0, 1, 2), ((0, 0), (1, 0), (1, 0))),
                GriddedPerm((0, 2, 1), ((0, 0), (1, 0), (1, 0))),
            ),
        ),
        assumptions=(),
    )
    assert all(t.contains_all_patterns_locally_for_crossing((i, 0)) for i in range(3))


def test_contains():
    t = Tiling(
        [GriddedPerm((0, 1), ((0, 0),) * 2), GriddedPerm((0, 1), ((1, 0),) * 2)],
        [[GriddedPerm((0,), ((1, 0),))]],
    )
    assert GriddedPerm((0,), ((0, 0),)) not in t
    assert GriddedPerm((0,), ((1, 0),)) in t
    assert GriddedPerm((0, 1), ((0, 0), (0, 0))) not in t
    assert GriddedPerm((0, 1), ((0, 0), (1, 0))) in t
    assert GriddedPerm((0, 1), ((1, 0), (1, 0))) not in t


@pytest.mark.slow
def test_generate_known_equinumerous_tilings():
    check_up_to = 5
    t = Tiling(
        obstructions=(
            GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((1, 0, 2), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((2, 1, 0), ((2, 0), (2, 0), (2, 0))),
            GriddedPerm((2, 1, 0), ((0, 0), (0, 0), (1, 0))),
            GriddedPerm((2, 1, 0, 3), ((0, 0), (1, 0), (1, 0), (2, 0))),
            GriddedPerm((2, 0, 1, 3), ((0, 0), (1, 0), (1, 0), (2, 0))),
        ),
        requirements=(),
    )
    expected = t.enmerate_gp_up_to(check_up_to)
    assert all(
        til.enmerate_gp_up_to(check_up_to) == expected
        for til in t.generate_known_equinumerous_tilings()
    )


def test_generate_known_equinumerous_tilings_cell_below():
    # The cell (1, 1) has the nonempty cell (1, 0) right below it, so it is not
    # alone in its column, and its cell symmetries are not equinumerous.
    t = Tiling(
        obstructions=(
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
            GriddedPerm((1, 0, 2), ((0, 1), (1, 0), (1, 1))),
        )
    )
    expected = t.enmerate_gp_up_to(5)
    assert expected == [1, 3, 10, 38, 166, 842]
    assert all(
        til.enmerate_gp_up_to(5) == expected
        for til in t.generate_known_equinumerous_tilings()
    )


def test_generate_known_equinumerous_tilings_cell_alone_in_its_column():
    # The cell (1, 1) is alone in its column, and the crossing obstruction has one
    # of its points, so one step of the method applies the cell's symmetries: it
    # gives the tilings with the cell (1, 1) rotated.
    t = Tiling(
        obstructions=(
            GriddedPerm((0,), ((1, 0),)),
            GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 0))),
            GriddedPerm((1, 0), ((0, 1), (0, 1))),
            GriddedPerm((0, 2, 1), ((1, 1), (1, 1), (1, 1))),
            GriddedPerm((0, 1), ((0, 0), (1, 1))),
        )
    )
    step = set(Tiling._equinumerous_transpositions(t))
    for turns in (1, 2, 3):
        rotated = t.apply_perm_map_to_cell(
            lambda perm, turns=turns: perm.rotate(turns), (1, 1)
        )
        assert rotated in step
    expected = t.enmerate_gp_up_to(5)
    assert all(
        til.enmerate_gp_up_to(5) == expected
        for til in t.generate_known_equinumerous_tilings()
    )


def test_generate_known_equinumerous_tilings_three_rows():
    # The cell (1, 1) has the nonempty cell (1, 0) below it and the empty cell
    # (1, 2) above it, so it is not alone in its column, though one other row of
    # its column is empty.
    t = Tiling(
        obstructions=(
            GriddedPerm((1, 0), ((1, 1), (1, 1))),
            GriddedPerm((1, 0, 2), ((0, 1), (1, 0), (1, 1))),
            GriddedPerm((0, 1), ((0, 2), (0, 2))),
            GriddedPerm((0,), ((1, 2),)),
        )
    )
    assert t.dimensions == (2, 3)
    expected = t.enmerate_gp_up_to(4)
    assert expected == [1, 4, 15, 61, 279]
    assert all(
        til.enmerate_gp_up_to(4) == expected
        for til in Tiling._equinumerous_transpositions(t)
    )


@pytest.mark.parametrize("cells", [1, 2, 3])
def test_is_increasing_and_is_decreasing_on_chains(cells):
    # The cells on the diagonal of a square tiling, each a point or a class avoiding
    # 10, form an increasing chain, and the tiling's reverse a decreasing one. Each
    # method must agree with the gridded perms to size 4.
    for kinds in product(("point", "increasing"), repeat=cells):
        obstructions, requirements = [], []
        for index, kind in enumerate(kinds):
            cell = (index, index)
            obstructions.append(GriddedPerm((1, 0), (cell, cell)))
            if kind == "point":
                obstructions.append(GriddedPerm((0, 1), (cell, cell)))
                requirements.append([GriddedPerm((0,), (cell,))])
        increasing = Tiling(obstructions, requirements)
        decreasing = increasing.reverse()
        assert increasing.is_increasing()
        assert decreasing.is_decreasing()
        for tiling in (increasing, decreasing):
            gps = list(tiling.gridded_perms(maxlen=4))
            assert tiling.is_increasing() == all(gp.patt.is_increasing() for gp in gps)
            assert tiling.is_decreasing() == all(gp.patt.is_decreasing() for gp in gps)


CELL_KINDS = {
    "point": ((0, 1), (1, 0)),
    "increasing": ((1, 0),),
    "decreasing": ((0, 1),),
    "neither": ((0, 1, 2),),
}


def tiling_of_kinds(cells, kinds, across=()):
    """Each cell a point, an increasing class, a decreasing class or a class that is
    neither, with the obstructions across cells given."""
    obstructions = [
        GriddedPerm(patt, (cell,) * len(patt))
        for cell, kind in zip(cells, kinds)
        for patt in CELL_KINDS[kind]
    ]
    requirements = [
        [GriddedPerm((0,), (cell,))]
        for cell, kind in zip(cells, kinds)
        if kind == "point"
    ]
    return Tiling(obstructions + list(across), requirements)


def assert_monotone_answers_match(tiling):
    gps = list(tiling.gridded_perms(maxlen=4))
    assert tiling.is_increasing() == all(gp.patt.is_increasing() for gp in gps)
    assert tiling.is_decreasing() == all(gp.patt.is_decreasing() for gp in gps)


@pytest.mark.parametrize(
    "rows",
    [(0, 1), (1, 0), (0, 1, 2), (0, 2, 1), (1, 0, 2), (1, 2, 0), (2, 0, 1), (2, 1, 0)],
)
def test_is_increasing_and_is_decreasing_on_cells_in_distinct_rows(rows):
    # The cell in column i is in row rows[i], each a point, an increasing class, a
    # decreasing class or a class that is neither. Two cells or more are monotone
    # only if each cell is and they form a chain in that direction: not a chain with
    # one cell that is not monotone, nor a component of two cells beside one of one.
    for kinds in product(CELL_KINDS, repeat=len(rows)):
        assert_monotone_answers_match(tiling_of_kinds(list(enumerate(rows)), kinds))


@pytest.mark.parametrize(
    "cells, across",
    [
        (((0, 0), (1, 0)), GriddedPerm((0, 1), ((0, 0), (1, 0)))),
        (((0, 0), (1, 0)), GriddedPerm((1, 0), ((0, 0), (1, 0)))),
        (((0, 0), (0, 1)), GriddedPerm((0, 1), ((0, 0), (0, 1)))),
        (((0, 0), (0, 1)), GriddedPerm((1, 0), ((0, 1), (0, 0)))),
    ],
)
def test_is_increasing_and_is_decreasing_after_separation(cells, across):
    # Two cells in one row or one column, with an obstruction across them that puts
    # one cell's points all above, or all to the left of, the other's: separating the
    # rows and columns makes them a chain.
    for kinds in product(CELL_KINDS, repeat=2):
        assert_monotone_answers_match(tiling_of_kinds(cells, kinds, [across]))
