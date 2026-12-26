"""Tests of ContainmentTable, and of the two functions that choose when to use it."""

from random import Random

import pytest

from permuta import Perm
from permuta.misc import DIR_NORTH
from tilings import GriddedPerm, Tiling
from tilings.algorithms import GriddedPermReduction
from tilings.algorithms.containment_table import ContainmentTable

# Values of COMPARISONS_PER_ENTRY that make every set worth a table, and none.
ALWAYS, NEVER = -1, float("inf")
GRIDS = [(1, 1), (2, 1), (1, 3), (3, 3)]


def random_griddedperm(rng, columns, rows, length):
    """Return a random gridded permutation of the given length on a grid."""
    column_of_index = sorted(rng.choices(range(columns), k=length))
    row_of_value = sorted(rng.choices(range(rows), k=length))
    patt = rng.sample(range(length), length)
    return GriddedPerm(
        patt, ((x, row_of_value[value]) for x, value in zip(column_of_index, patt))
    )


def random_griddedperms(rng, grid, number, lengths):
    """Return a list of random gridded permutations, some of them twice."""
    gps = [random_griddedperm(rng, *grid, rng.choice(lengths)) for _ in range(number)]
    return gps + gps[: number // 4]


def increasing(lengths):
    """Return an increasing permutation in one cell for each of the lengths."""
    return [GriddedPerm.single_cell(range(length), (0, 0)) for length in lengths]


def contains_one(gp, others, proper):
    """Return True if a subperm of gp is one of the others, which is the definition."""
    return not set(others).isdisjoint(gp.all_subperms(proper=proper))


@pytest.fixture(params=[ALWAYS, NEVER], ids=["table", "comparisons"])
def either_way(request, monkeypatch):
    """Run the test with a table for every set, and then with none."""
    monkeypatch.setattr(ContainmentTable, "COMPARISONS_PER_ENTRY", request.param)


@pytest.fixture
def table_sizes(monkeypatch):
    """The sizes of the sets that GriddedPermReduction makes tables of, as it does."""
    sizes = []

    class Recorded(ContainmentTable):
        def __init__(self, griddedperms):
            sizes.append(len(griddedperms))
            super().__init__(griddedperms)

    monkeypatch.setattr(
        "tilings.algorithms.gridded_perm_reduction.ContainmentTable", Recorded
    )
    return sizes


@pytest.mark.parametrize("grid", GRIDS)
def test_table_against_the_definition(grid):
    rng = Random(0)
    for number in (0, 1, 2, 5, 10, 20) * 5:
        gps = random_griddedperms(rng, grid, number, lengths=(1, 2, 3, 4))
        table = ContainmentTable(gps)
        for gp in gps + random_griddedperms(rng, grid, 20, lengths=range(7)):
            contained = table.any_contained_in(gp.patt, gp.pos)
            properly = table.any_properly_contained_in(gp.patt, gp.pos)
            assert contained == contains_one(gp, gps, proper=False)
            assert properly == contains_one(gp, gps, proper=True)


def test_table_with_the_empty_griddedperm():
    empty, point = GriddedPerm.empty_perm(), GriddedPerm.point_perm((0, 0))
    table = ContainmentTable([empty])
    assert table.any_contained_in(empty.patt, empty.pos)
    assert table.any_contained_in(point.patt, point.pos)
    assert not table.any_properly_contained_in(empty.patt, empty.pos)
    assert table.any_properly_contained_in(point.patt, point.pos)


def test_table_works_out_each_answer_once():
    lengths = []

    class Recorded(ContainmentTable):
        def any_properly_contained_in(self, patt, pos):
            lengths.append(len(patt))
            return super().any_properly_contained_in(patt, pos)

    table = Recorded([GriddedPerm.single_cell((1, 0), (0, 0))])
    # An increasing permutation has one smaller one of each length.
    for _ in range(2):
        assert not table.any_contained_in(Perm.identity(9), ((0, 0),) * 9)
    assert lengths == [9, 8, 7, 6, 5, 4, 3, 2]


@pytest.mark.parametrize(
    "lengths, number",
    [([2] * 4, 16), ([2] * 10, 10), ([1, 1] + [2] * 10, 11), ([3] * 6, 24)],
)
def test_is_cheaper_at_the_threshold(lengths, number):
    """With this number of points as the others, the two ways cost the same.

    Each one longer than a point is compared with every point. Each point is an
    entry, one of length n adds 2^n, and an entry costs as much as 2 comparisons.
    """
    gps = increasing(lengths)
    points = [GriddedPerm.point_perm((x, 0)) for x in range(number + 1)]
    assert not ContainmentTable.is_cheaper(gps, points[:number])
    assert ContainmentTable.is_cheaper(gps, points)


def test_is_cheaper_counts_the_shorter_ones_alone():
    """A gridded permutation can contain only a shorter one, or one equal to it."""
    gps = increasing([2] * 100)
    assert not ContainmentTable.is_cheaper(gps, increasing([2, 3] * 1000))
    # The 2000 others and 100 * 4 more are 2400 entries, worth 100 * 48 comparisons.
    assert not ContainmentTable.is_cheaper(gps, increasing([2, 3] * 976 + [1] * 48))
    assert ContainmentTable.is_cheaper(gps, increasing([2, 3] * 975 + [1] * 50))
    assert not ContainmentTable.is_cheaper([], gps)
    assert not ContainmentTable.is_cheaper(gps, [])


@pytest.mark.usefixtures("either_way")
@pytest.mark.parametrize("grid", GRIDS)
def test_minimize_against_the_definition(grid):
    rng = Random(1)
    for number in (0, 1, 2, 10, 40) * 4:
        gps = random_griddedperms(rng, grid, number, lengths=(1, 2, 3, 4, 5))
        minimal = GriddedPermReduction._minimize(gps)
        assert len(minimal) == len(set(minimal))
        assert set(minimal) == {
            gp for gp in gps if not contains_one(gp, gps, proper=True)
        }


@pytest.mark.usefixtures("either_way")
def test_minimize_with_the_empty_griddedperm():
    empty, point = GriddedPerm.empty_perm(), GriddedPerm.point_perm((0, 0))
    assert GriddedPermReduction._minimize([point, empty, point]) == (empty,)


@pytest.mark.usefixtures("either_way")
@pytest.mark.parametrize("grid", GRIDS)
def test_remove_avoided_against_the_definition(grid):
    rng = Random(2)
    emptied = kept = 0
    for number in (0, 1, 2, 10, 40) * 8:
        obs = tuple(random_griddedperms(rng, grid, number, lengths=(2, 3, 4)))
        reqs = [
            tuple(random_griddedperms(rng, grid, size, lengths=(1, 2, 3, 4)))
            for size in rng.choices((1, 4, 30), k=2)
        ]
        expected = [
            {
                gp
                for gp in req
                if not contains_one(gp, req, proper=True)
                and not contains_one(gp, obs, proper=False)
            }
            for req in reqs
        ]
        reduction = GriddedPermReduction(obs, (), manual=True)
        result = reduction.remove_avoided(reqs)
        if all(expected):
            assert [set(req) for req in result] == expected
            kept += 1
        else:
            assert result == [()]
            emptied += 1
    assert emptied and kept


def test_same_tilings_either_way(monkeypatch):
    rng = Random(3)
    for _ in range(40):
        grid = rng.choice(GRIDS)
        obs = random_griddedperms(rng, grid, 12, lengths=(2, 3, 4))
        reqs = [random_griddedperms(rng, grid, 2, lengths=(1, 2)) for _ in range(2)]
        tilings = set()
        for value in (ALWAYS, NEVER):
            monkeypatch.setattr(ContainmentTable, "COMPARISONS_PER_ENTRY", value)
            tilings.add(Tiling(obs, reqs))
        assert len(tilings) == 1


def test_tables_are_made_when_cheaper(table_sizes):
    points = tuple(GriddedPerm.point_perm((x, 0)) for x in range(21))
    pairs = tuple(GriddedPerm.single_cell((0, 1), (x, 1)) for x in range(12))
    # 20 * 12 comparisons cost as much as 20 + 12 entries and 20 * 2 + 12 * 4 more.
    for minimal, sizes in ((points[1:] + pairs, []), (points + pairs, [33])):
        assert set(GriddedPermReduction._minimize(minimal)) == set(minimal)
        assert table_sizes == sizes
    # 10 * 10 comparisons cost as much as 10 entries and 10 * 4 more.
    for obstructions, sizes in ((points[:10], [33]), (points[:11], [33, 11])):
        assert GriddedPermReduction._avoiders(pairs[:10], obstructions) == pairs[:10]
        assert table_sizes == sizes


def test_placement_with_tables(table_sizes):
    # The permutations of length at most 4, with the topmost point placed.
    tiling = Tiling.from_perms(Perm.of_length(5))
    assert table_sizes == []
    placed = tiling.place_point_in_cell((0, 0), DIR_NORTH)
    assert table_sizes
    counts = [len(list(placed.objects_of_size(length))) for length in range(7)]
    assert counts == [0, 1, 2, 6, 24, 0, 0]
