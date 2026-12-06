"""The deflation strategy."""

from typing import Dict, Iterator, List, Optional, Tuple, cast

import sympy

from comb_spec_searcher import Constructor, Strategy, StrategyFactory
from comb_spec_searcher.exception import StrategyDoesNotApply
from permuta import Perm
from tilings import GriddedPerm, Tiling
from tilings.assumptions import ComponentAssumption, TrackingAssumption
from tilings.strategies.substitution import SubstitutionConstructor

Cell = Tuple[int, int]


class DeflationConstructor(SubstitutionConstructor):
    """Count a deflation, each point of the deflated cell standing for a component.

    The deflated cell is monotone, and each of its points stands for one sum (or
    skew) component of the parent cell's content: an indecomposable element of the
    cell's class D. The cell's class is closed under the sum (or skew sum), so
    its elements are the sums of such components, which 1 - 1/D(x) counts, and
    each point is set to A(x) = (1 - 1/D(x))/x. The second child is the cell's
    class, or its nonempty elements when the parent's cell must be nonempty
    (``positive``), and then D(x) is one more than its generating function.

    Examples:
        The sum indecomposable elements of Av(231) of each size from 1 to 5, from
        its counts of sizes 0 to 5, for the deflation of the Av(231) cell of a
        tiling whose other cell's points may lie between its components:

        >>> tiling = Tiling(obstructions=(
        ...     GriddedPerm((1, 2, 0), ((0, 0),) * 3),
        ...     GriddedPerm((1, 0), ((1, 0),) * 2),
        ...     GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (1, 0))),
        ... ))
        >>> rule = DeflationStrategy((0, 0), True)(tiling)
        >>> rule.constructor.series_coefficients([1, 1, 2, 5, 14, 42])
        [1, 1, 2, 5, 14]
    """

    def series_coefficients(self, terms: List[int]) -> List[int]:
        # The terms are the block's. D(x)'s constant term is 1, whether or not the
        # block holds the empty permutation, and the recursion for 1/D(x) reads only
        # D(x)'s other terms, which are the block's.
        inverse = [1] + [0] * (len(terms) - 1)
        for degree in range(1, len(terms)):
            inverse[degree] = -sum(
                terms[low] * inverse[degree - low] for low in range(1, degree + 1)
            )
        return [-coefficient for coefficient in inverse[1:]]

    def series_expression(self, function: sympy.Expr) -> sympy.Expr:
        whole = function + 1 if self.positive else function
        return (1 - 1 / whole) / sympy.var("x")


class DeflationStrategy(Strategy[Tiling, GriddedPerm]):
    def __init__(
        self,
        cell: Cell,
        sum_deflate: bool,
        tracked: bool = True,
    ):
        self.cell = cell
        self.tracked = tracked
        self.sum_deflate = sum_deflate
        super().__init__()

    def can_be_equivalent(self) -> bool:
        return False

    def is_two_way(self, comb_class: Tiling) -> bool:
        return False

    def is_reversible(self, comb_class: Tiling) -> bool:
        return False

    def shifts(
        self, comb_class: Tiling, children: Optional[Tuple[Tiling, ...]] = None
    ) -> Tuple[int, ...]:
        return (0, 0)

    def decomposition_function(self, comb_class: Tiling) -> Tuple[Tiling, Tiling]:
        deflated_tiling = self.deflated_tiling(comb_class)
        local_basis = comb_class.sub_tiling([self.cell])
        if self.tracked:
            return (
                deflated_tiling.add_assumption(
                    TrackingAssumption.from_cells([self.cell])
                ),
                local_basis,
            )
        return deflated_tiling, local_basis

    def deflated_tiling(self, tiling: Tiling) -> Tiling:
        if self.sum_deflate:
            extra = Perm((1, 0))
        else:
            extra = Perm((0, 1))
        reduced_reqs = tuple(
            req
            for req in tiling.requirements
            if not all(gp.pos[0] == self.cell and gp.is_single_cell() for gp in req)
        )
        reduced_ass = sorted(
            ass
            for ass in tiling.assumptions
            if not isinstance(ass, ComponentAssumption)
            or GriddedPerm.point_perm(self.cell) not in ass.gps
        )
        return Tiling(
            tiling.obstructions,
            reduced_reqs,
            reduced_ass,
            remove_empty_rows_and_cols=False,
            derive_empty=False,
            simplify=False,
            sorted_input=True,
        ).add_obstruction(extra, (self.cell, self.cell))

    def constructor(
        self, comb_class: Tiling, children: Optional[Tuple[Tiling, ...]] = None
    ) -> DeflationConstructor:
        """Return the constructor that counts the deflation.

        It counts a tracked deflation that ``DeflationFactory.refusal`` accepts, as
        the factory offers only those. Any other deflation raises
        NotImplementedError, with the refusal's reason.

        Examples:
            >>> tiling = Tiling(obstructions=(
            ...     GriddedPerm((0, 1, 2), ((0, 0),) * 3),
            ...     GriddedPerm((1, 0), ((1, 0),) * 2),
            ...     GriddedPerm((0, 2, 1), ((0, 0), (0, 0), (1, 0))),
            ... ))
            >>> DeflationStrategy((0, 0), False)(tiling).sanity_check(4)
            True
            >>> DeflationStrategy((0, 0), True).constructor(tiling)
            Traceback (most recent call last):
            ...
            NotImplementedError: the cell's class is not closed under the sum
        """
        if not self.tracked:
            raise NotImplementedError("The deflation strategy was not tracked")
        if children is None:
            children = self.decomposition_function(comb_class)
            if children is None:
                raise StrategyDoesNotApply("Can't deflate the cell")
        refusal = DeflationFactory.refusal(comb_class, self.cell, self.sum_deflate)
        if refusal is not None:
            raise NotImplementedError(refusal)
        deflated, block = children
        return DeflationConstructor(
            comb_class,
            deflated,
            deflated.get_assumption_parameter(
                TrackingAssumption.from_cells([self.cell])
            ),
            self.extra_parameters(comb_class, children)[0],
            positive=bool(block.requirements),
        )

    def reverse_constructor(
        self,
        idx: int,
        comb_class: Tiling,
        children: Optional[Tuple[Tiling, ...]] = None,
    ) -> Constructor:
        if children is None:
            children = self.decomposition_function(comb_class)
            if children is None:
                raise StrategyDoesNotApply("Can't deflate the cell")
        raise NotImplementedError

    def extra_parameters(
        self, comb_class: Tiling, children: Optional[Tuple[Tiling, ...]] = None
    ) -> Tuple[Dict[str, str], ...]:
        if children is None:
            children = self.decomposition_function(comb_class)
            if children is None:
                raise StrategyDoesNotApply("Strategy does not apply")
        if DeflationFactory.counted_by_an_assumption(comb_class, self.cell):
            raise NotImplementedError("an assumption counts the cell's points")
        deflated = children[0]
        return (
            {
                comb_class.get_assumption_parameter(
                    assumption
                ): deflated.get_assumption_parameter(assumption)
                for assumption in comb_class.assumptions
            },
            {},
        )

    def formal_step(self) -> str:
        return f"deflating cell {self.cell}"

    def backward_map(
        self,
        comb_class: Tiling,
        objs: Tuple[Optional[GriddedPerm], ...],
        children: Optional[Tuple[Tiling, ...]] = None,
    ) -> Iterator[GriddedPerm]:
        if children is None:
            children = self.decomposition_function(comb_class)
        raise NotImplementedError

    def forward_map(
        self,
        comb_class: Tiling,
        obj: GriddedPerm,
        children: Optional[Tuple[Tiling, ...]] = None,
    ) -> Tuple[Optional[GriddedPerm], ...]:
        if children is None:
            children = self.decomposition_function(comb_class)
        raise NotImplementedError

    def to_jsonable(self) -> dict:
        d: dict = super().to_jsonable()
        d.pop("ignore_parent")
        d.pop("inferrable")
        d.pop("possibly_empty")
        d.pop("workable")
        d["cell"] = self.cell
        d["tracked"] = self.tracked
        d["sum_deflate"] = self.sum_deflate
        return d

    def __repr__(self) -> str:
        args = ", ".join(
            [
                f"cell={self.cell!r}",
                f"sum_deflate={self.sum_deflate!r}",
                f"tracked={self.tracked!r}",
            ]
        )
        return f"{self.__class__.__name__}({args})"

    @classmethod
    def from_dict(cls, d: dict) -> "DeflationStrategy":
        cell = cast(Tuple[int, int], tuple(d.pop("cell")))
        tracked = d.pop("tracked")
        sum_deflate = d.pop("sum_deflate")
        assert not d
        return cls(cell, sum_deflate, tracked)

    @staticmethod
    def get_eq_symbol() -> str:
        return "↣"


class DeflationFactory(StrategyFactory[Tiling]):
    """Offer each deflation of a tiling's cells that ``refusal`` accepts.

    A tracked deflation's constructor counts it. An untracked one's raises, so a
    specification with an untracked deflation cannot be counted.
    """

    def __init__(self, tracked: bool):
        self.tracked = tracked
        super().__init__()

    def __call__(self, comb_class: Tiling) -> Iterator[DeflationStrategy]:
        for cell in comb_class.active_cells:
            if self._cell_refusal(comb_class, cell) is not None:
                continue
            for sum_deflate in (True, False):
                if self._operation_refusal(comb_class, cell, sum_deflate) is None:
                    yield DeflationStrategy(cell, sum_deflate, self.tracked)

    @staticmethod
    def refusal(tiling: Tiling, cell: Cell, sum_deflate: bool) -> Optional[str]:
        """Return why a deflation of the cell would not count, or None if it counts.

        It counts, when tracked, if no assumption has a gridded permutation in the
        cell, no requirement has two points in it, its own requirements ask at most
        that it be nonempty, its class is closed under the sum (or skew sum), and no
        point of another cell may lie within one of its components.

        Examples:
            >>> tiling = Tiling(obstructions=(
            ...     GriddedPerm((1, 2, 0), ((0, 0),) * 3),
            ...     GriddedPerm((1, 0), ((1, 0),) * 2),
            ... ))
            >>> DeflationFactory.refusal(tiling, (0, 0), True)
            "a point of another cell may lie within one of the cell's components"
            >>> tiling = tiling.add_obstruction(
            ...     Perm((2, 0, 1)), ((0, 0), (0, 0), (1, 0))
            ... )
            >>> DeflationFactory.refusal(tiling, (0, 0), True) is None
            True
            >>> DeflationFactory.refusal(tiling, (0, 0), False)
            "the cell's class is not closed under the skew sum"
        """
        return DeflationFactory._cell_refusal(
            tiling, cell
        ) or DeflationFactory._operation_refusal(tiling, cell, sum_deflate)

    @staticmethod
    def _cell_refusal(tiling: Tiling, cell: Cell) -> Optional[str]:
        """The part of the refusal that does not depend on the operation."""
        if DeflationFactory.counted_by_an_assumption(tiling, cell):
            return "an assumption counts the cell's points"
        if not DeflationFactory._can_deflate_requirements_and_assumptions(tiling, cell):
            return (
                "a requirement has two points in the cell, or one of its own other "
                "than a point"
            )
        return None

    @staticmethod
    def _operation_refusal(
        tiling: Tiling, cell: Cell, sum_deflate: bool
    ) -> Optional[str]:
        """The part of the refusal that depends on the operation."""
        if not DeflationFactory.closed(tiling, cell, sum_deflate):
            return "the cell's class is not closed under the " + (
                "sum" if sum_deflate else "skew sum"
            )
        if not DeflationFactory.can_deflate(tiling, cell, sum_deflate):
            return "a point of another cell may lie within one of the cell's components"
        return None

    @staticmethod
    def counted_by_an_assumption(tiling: Tiling, cell: Cell) -> bool:
        """Return True if a gridded permutation of an assumption occupies the cell.

        Examples:
            >>> tiling = Tiling.from_string("012").add_assumption(
            ...     TrackingAssumption.from_cells([(0, 0)])
            ... )
            >>> DeflationFactory.counted_by_an_assumption(tiling, (0, 0))
            True
        """
        return any(
            gridded_perm.occupies(cell)
            for assumption in tiling.assumptions
            for gridded_perm in assumption.gps
        )

    @staticmethod
    def closed(tiling: Tiling, cell: Cell, sum_deflate: bool) -> bool:
        """Return True if the cell's class is closed under the sum (or skew sum).

        It is when none of the cell's own obstructions is a sum (or skew sum) of
        smaller permutations. Only then are the class's elements the sums of its
        indecomposable elements in any number, as a deflation counts them.

        Examples:
            >>> tiling = Tiling.from_string("012")
            >>> DeflationFactory.closed(tiling, (0, 0), True)
            False
            >>> DeflationFactory.closed(tiling, (0, 0), False)
            True
        """
        return not any(
            (
                obstruction.patt.is_sum_decomposable()
                if sum_deflate
                else obstruction.patt.is_skew_decomposable()
            )
            for obstruction in tiling.obstructions
            if obstruction.is_single_cell() and obstruction.pos[0] == cell
        )

    @staticmethod
    def _can_deflate_requirements_and_assumptions(tiling: Tiling, cell: Cell) -> bool:
        def can_deflate_req_list(req: Tuple[GriddedPerm, ...]) -> bool:
            if all(gp.pos[0] == cell and gp.is_single_cell() for gp in req):
                # a requirement of the cell's own may only ask it to be nonempty
                return req == (GriddedPerm.point_perm(cell),)
            return all(len(list(gp.points_in_cell(cell))) < 2 for gp in req)

        return all(can_deflate_req_list(req) for req in tiling.requirements) and all(
            not isinstance(ass, ComponentAssumption)
            or GriddedPerm.point_perm(cell) not in ass.gps
            or len(ass.gps) == 1
            for ass in tiling.assumptions
        )

    @staticmethod
    def can_deflate(tiling: Tiling, cell: Cell, sum_deflate: bool) -> bool:
        alone_in_row = tiling.only_cell_in_row(cell)
        alone_in_col = tiling.only_cell_in_col(cell)

        if alone_in_row and alone_in_col:
            return False

        deflate_patt = GriddedPerm.single_cell(
            Perm((1, 0)) if sum_deflate else Perm((0, 1)), cell
        )

        # we must be sure that no cell in a row or column can interleave
        # with any reinflated components, so collect cells that do not.
        cells_not_interleaving = set([cell])

        for ob in tiling.obstructions:
            if ob == deflate_patt:
                break  # False
            if ob.is_single_cell() or not ob.occupies(cell):
                continue
            number_points_in_cell = sum(1 for c in ob.pos if c == cell)
            if number_points_in_cell == 1:
                if len(ob) == 2:
                    # not interleaving with cell as separating if
                    # in same row or column
                    other_cell = [c for c in ob.pos if c != cell][0]
                    cells_not_interleaving.add(other_cell)
            elif number_points_in_cell == 2:
                if len(ob) != 3:
                    break  # False
                patt_in_cell = ob.get_gridded_perm_in_cells((cell,))
                if patt_in_cell != deflate_patt:
                    # you can interleave with components
                    break  # False
                # we need the other cell to be in between the intended deflate
                # patt in either the row or column
                other_cell = [c for c in ob.pos if c != cell][0]
                if (  # in a row or column
                    cell[0] == other_cell[0] or cell[1] == other_cell[1]
                ) and DeflationFactory.point_in_between(ob, cell, other_cell):
                    # this cell does not interleave with inflated components
                    cells_not_interleaving.add(other_cell)
                    continue
                break  # False
            elif number_points_in_cell >= 3:
                # you can interleave with components
                break  # False
        else:
            # check that do not interleave with any cells in row or column.
            return cells_not_interleaving >= tiling.cells_in_row(
                cell[1]
            ) and cells_not_interleaving >= tiling.cells_in_col(cell[0])
        return False

    @staticmethod
    def point_in_between(ob: GriddedPerm, cell: Cell, other_cell: Cell) -> bool:
        """Return true if point in other cell is in between point in cell.
        Assumes a length 3 pattern, and it is in a row or column."""
        row = cell[1] == other_cell[1]
        patt = cast(Tuple[int, int, int], ob.patt)
        if row:
            left = other_cell[0] < cell[0]
            if left:
                return bool(patt[0] == 1)
            return bool(patt[2] == 1)
        assert cell[0] == other_cell[0]
        below = other_cell[1] < cell[1]
        if below:
            return bool(patt[1] == 0)
        return bool(patt[1] == 2)

    def __repr__(self) -> str:
        return self.__class__.__name__ + f"({self.tracked})"

    def __str__(self) -> str:
        return ("tracked " if self.tracked else "") + "deflation factory"

    def to_jsonable(self) -> dict:
        d: dict = super().to_jsonable()
        d["tracked"] = self.tracked
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "DeflationFactory":
        return cls(d["tracked"])
