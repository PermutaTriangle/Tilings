from bisect import bisect_left
from typing import Collection, Dict, Tuple

from permuta import Perm

from ..griddedperm import GriddedPerm

Cell = Tuple[int, int]
Position = Tuple[Cell, ...]


class ContainmentTable:
    """A table to look up whether a gridded permutation contains one of a set.

    A gridded permutation contains one of the set if it is in the set, or if
    removing one of its points leaves a gridded permutation that contains one.
    The table keeps the answer for each gridded permutation it meets, so an
    answer that many larger ones need is worked out once.

    The methods take the pattern and the positions of a gridded permutation, as
    making a GriddedPerm each time a point is removed takes longer.

    Examples:
        >>> table = ContainmentTable([GriddedPerm((0, 1), ((0, 0), (1, 0)))])
        >>> table.any_contained_in(Perm((0, 2, 1)), ((0, 0), (0, 0), (1, 0)))
        True
        >>> table.any_contained_in(Perm((2, 1, 0)), ((0, 0), (0, 0), (1, 0)))
        False
    """

    # An entry in a table is taken to cost as much as this many comparisons. In searches
    # timed with PyPy, 1 made too many tables for classes with a few long patterns, and
    # 3 made too few for classes with many patterns.
    COMPARISONS_PER_ENTRY = 2

    def __init__(self, griddedperms: Collection[GriddedPerm]) -> None:
        self._contains_one: Dict[Tuple[Perm, Position], bool] = {
            (gp.patt, gp.pos): True for gp in griddedperms
        }
        self._shortest = min(map(len, griddedperms), default=0)

    @classmethod
    def is_cheaper(
        cls, griddedperms: Collection[GriddedPerm], others: Collection[GriddedPerm]
    ) -> bool:
        """Return True if a table is likely to be faster than comparisons.

        Without a table, each gridded permutation is compared with the shorter ones
        among the others. A table has an entry for each of the others, and a gridded
        permutation of length n adds at most 2^n, one for each subset of its points.

        Examples:
            >>> for length in (5, 6):
            ...     perms = Perm.up_to_length(length)
            ...     gps = [GriddedPerm.single_cell(perm, (0, 0)) for perm in perms]
            ...     print(len(gps), ContainmentTable.is_cheaper(gps, gps))
            154 False
            874 True
        """
        lengths = sorted(map(len, others))
        comparisons = sum(bisect_left(lengths, len(gp)) for gp in griddedperms)
        entries = len(others) + sum(2 ** len(gp) for gp in griddedperms)
        return comparisons > cls.COMPARISONS_PER_ENTRY * entries

    def any_contained_in(self, patt: Perm, pos: Position) -> bool:
        """Return True if the gridded permutation contains one of the set.

        Examples:
            >>> table = ContainmentTable([GriddedPerm.point_perm((1, 0))])
            >>> table.any_contained_in(Perm((0,)), ((1, 0),))
            True
            >>> table.any_contained_in(Perm((0,)), ((0, 0),))
            False
        """
        contains_one = self._contains_one.get((patt, pos))
        if contains_one is None:
            contains_one = self.any_properly_contained_in(patt, pos)
            self._contains_one[patt, pos] = contains_one
        return contains_one

    def any_properly_contained_in(self, patt: Perm, pos: Position) -> bool:
        """Return True if the gridded permutation contains a shorter one of the set.

        Examples:
            >>> table = ContainmentTable([GriddedPerm.point_perm((1, 0))])
            >>> table.any_properly_contained_in(Perm((0, 1)), ((0, 0), (1, 0)))
            True
            >>> table.any_properly_contained_in(Perm((0,)), ((1, 0),))
            False
        """
        return len(patt) > self._shortest and any(
            self.any_contained_in(patt.remove(index), pos[:index] + pos[index + 1 :])
            for index in range(len(patt))
        )
