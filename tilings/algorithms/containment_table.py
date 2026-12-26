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
        >>> table.contained_in(Perm((0, 2, 1)), ((0, 0), (0, 0), (1, 0)))
        True
        >>> table.contained_in(Perm((2, 1, 0)), ((0, 0), (0, 0), (1, 0)))
        False
    """

    # An entry in a table is taken to cost as much as this many comparisons. Timed with
    # PyPy, 6 made the searches for a class with one long pattern slower, and 8 did not.
    COMPARISONS_PER_ENTRY = 8

    def __init__(self, griddedperms: Collection[GriddedPerm]) -> None:
        self._contains_one: Dict[Tuple[Perm, Position], bool] = {
            (gp.patt, gp.pos): True for gp in griddedperms
        }
        self._shortest = min(map(len, griddedperms), default=0)

    @classmethod
    def is_cheaper(
        cls, griddedperms: Collection[GriddedPerm], others: Collection[GriddedPerm]
    ) -> bool:
        """Return True if a table is likely to be faster than comparing every pair.

        Without a table, each gridded permutation is compared with each of the
        others. A table has an entry for each of the others, and a gridded
        permutation of length n adds at most 2^n, one for each subset of its points.
        So a table is for many gridded permutations that are not too long.

        Examples:
            >>> for length in (5, 6):
            ...     perms = Perm.of_length(length)
            ...     gps = [GriddedPerm.single_cell(perm, (0, 0)) for perm in perms]
            ...     print(len(gps), ContainmentTable.is_cheaper(gps, gps))
            120 False
            720 True
        """
        comparisons = len(griddedperms) * len(others)
        entries = len(others) + sum(2 ** len(gp) for gp in griddedperms)
        return comparisons > cls.COMPARISONS_PER_ENTRY * entries

    def contained_in(self, patt: Perm, pos: Position) -> bool:
        """Return True if the gridded permutation contains one of the set.

        Examples:
            >>> table = ContainmentTable([GriddedPerm.point_perm((1, 0))])
            >>> table.contained_in(Perm((0,)), ((1, 0),))
            True
            >>> table.contained_in(Perm((0,)), ((0, 0),))
            False
        """
        contains_one = self._contains_one.get((patt, pos))
        if contains_one is None:
            contains_one = self.properly_contained_in(patt, pos)
            self._contains_one[patt, pos] = contains_one
        return contains_one

    def properly_contained_in(self, patt: Perm, pos: Position) -> bool:
        """Return True if the gridded permutation contains a shorter one of the set.

        Examples:
            >>> table = ContainmentTable([GriddedPerm.point_perm((1, 0))])
            >>> table.properly_contained_in(Perm((0, 1)), ((0, 0), (1, 0)))
            True
            >>> table.properly_contained_in(Perm((0,)), ((1, 0),))
            False
        """
        return len(patt) > self._shortest and any(
            self.contained_in(patt.remove(index), pos[:index] + pos[index + 1 :])
            for index in range(len(patt))
        )
