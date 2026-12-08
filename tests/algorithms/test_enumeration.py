import abc

import pytest
import sympy

from comb_spec_searcher.utils import taylor_expand
from tilings import GriddedPerm, Tiling
from tilings.algorithms import LocalEnumeration, MonotoneTreeEnumeration
from tilings.assumptions import SumComponentAssumption, TrackingAssumption
from tilings.exception import InvalidOperationError


class CommonTest(abc.ABC):
    @abc.abstractmethod
    @pytest.fixture
    def enum_verified(self):
        raise NotImplementedError

    @abc.abstractmethod
    @pytest.fixture
    def enum_not_verified(self):
        raise NotImplementedError

    def test_verified(self, enum_verified, enum_not_verified):
        assert enum_verified.verified()
        assert not enum_not_verified.verified()

    @abc.abstractmethod
    def test_get_genf(self, enum_verified):
        raise NotImplementedError

    def test_get_genf_not_verified(self, enum_not_verified):
        with pytest.raises(InvalidOperationError):
            enum_not_verified.get_genf()


class TestLocalEnumeration(CommonTest):
    @pytest.fixture
    def enum_verified(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1, 2), ((0, 0),) * 3),
                GriddedPerm((0, 2, 1), ((1, 0),) * 3),
                GriddedPerm((0, 1, 2), ((1, 0),) * 3),
                GriddedPerm((0, 1), ((1, 1),) * 2),
            ],
            requirements=[
                [
                    GriddedPerm((0, 1), ((0, 0),) * 2),
                    GriddedPerm((1, 0), ((0, 0),) * 2),
                ],
                [GriddedPerm((0,), ((1, 0),))],
            ],
        )
        return LocalEnumeration(t)

    @pytest.fixture
    def enum_not_verified(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1, 2), ((0, 0),) * 3),
                GriddedPerm((0, 2, 1), ((1, 0),) * 3),
                GriddedPerm((0, 1, 2), ((1, 0),) * 3),
                GriddedPerm((0, 1), ((1, 1),) * 2),
                GriddedPerm((0, 1), ((0, 0), (1, 1))),
            ],
            requirements=[
                [
                    GriddedPerm((0, 1), ((0, 0),) * 2),
                    GriddedPerm((0, 1), ((1, 0),) * 2),
                ]
            ],
        )
        return LocalEnumeration(t)

    @pytest.fixture
    def onebyone_enum(self):
        return LocalEnumeration(Tiling.from_string("123"))

    @pytest.fixture
    def enum_no_req(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1, 2), ((0, 0),) * 3),
                GriddedPerm((0, 2, 1), ((1, 0),) * 3),
                GriddedPerm((0, 1, 2), ((1, 0),) * 3),
                GriddedPerm((0, 1), ((1, 1),) * 2),
            ],
            requirements=[
                [
                    GriddedPerm((0, 1), ((0, 0),) * 2),
                    GriddedPerm((0, 1), ((1, 0),) * 2),
                ]
            ],
        )
        return LocalEnumeration(t, no_req=True)

    def test_req_is_single_cell(self):
        assert LocalEnumeration._req_is_single_cell([GriddedPerm((0,), ((0, 1),))])
        assert LocalEnumeration._req_is_single_cell(
            [GriddedPerm((0, 1), ((0, 1), (0, 1)))]
        )
        assert not LocalEnumeration._req_is_single_cell(
            [GriddedPerm((0, 1), ((0, 0), (0, 1)))]
        )
        assert not LocalEnumeration._req_is_single_cell(
            [GriddedPerm((0,), ((0, 1),)), GriddedPerm((0,), ((1, 0),))]
        )
        assert LocalEnumeration._req_is_single_cell(
            [
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((1, 0), ((0, 0),) * 2),
            ]
        )
        assert not LocalEnumeration._req_is_single_cell(
            [
                GriddedPerm((0, 1), ((1, 0),) * 2),
                GriddedPerm((1, 0), ((0, 0),) * 2),
            ]
        )

    def test_verified(self, enum_verified, enum_not_verified):
        assert enum_verified.verified()
        assert not enum_not_verified.verified()

    def test_crossing_req_list(self):
        """
        This tiling is not local verified because of the requirement list in multiple
        cells.
        """
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 2, 1), ((0, 1),) * 3),
                GriddedPerm((0, 2, 1), ((1, 0),) * 3),
            ],
            requirements=[
                [
                    GriddedPerm((0,), ((0, 1),)),
                    GriddedPerm((2, 0, 1), ((1, 0),) * 3),
                ],
                [GriddedPerm((0,), ((1, 0),))],
            ],
        )
        assert not LocalEnumeration(t).verified()

    def test_get_genf(self, enum_verified):
        with pytest.raises(NotImplementedError):
            enum_verified.get_genf()

    def test_get_genf_not_verified(self, enum_not_verified):
        with pytest.raises(InvalidOperationError):
            enum_not_verified.get_genf()

    def test_1x1_verified(self, onebyone_enum):
        assert onebyone_enum.verified()

    def test_no_req_option(self, enum_no_req):
        assert not enum_no_req.verified()


class TestMonotoneTreeEnumeration(CommonTest):
    @pytest.fixture
    def enum_verified(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((0, 1),) * 2),
                GriddedPerm((0, 1), ((0, 2),) * 2),
                GriddedPerm((0, 1), ((2, 0),) * 2),
                GriddedPerm((0, 1, 2), ((1, 1),) * 3),
            ]
        )
        return MonotoneTreeEnumeration(t)

    @pytest.fixture
    def enum_not_verified(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((0, 1),) * 2),
                GriddedPerm((0, 1), ((0, 2),) * 2),
                GriddedPerm((0, 1), ((2, 0),) * 2),
                GriddedPerm((0, 1), ((2, 2),) * 2),
                GriddedPerm((0, 1, 2), ((1, 1),) * 3),
            ]
        )
        return MonotoneTreeEnumeration(t)

    @pytest.fixture
    def enum_with_list_req(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
            ],
            requirements=[
                [
                    GriddedPerm((0,), ((0, 0),)),
                    GriddedPerm((0,), ((1, 0),)),
                ]
            ],
        )
        return MonotoneTreeEnumeration(t)

    @pytest.fixture
    def onebyone_enum(self):
        return MonotoneTreeEnumeration(Tiling.from_string("123"))

    @pytest.fixture
    def enum_with_crossing(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((0, 1),) * 2),
                GriddedPerm((0, 1), ((0, 2),) * 2),
                GriddedPerm((0, 1), ((2, 0),) * 2),
                GriddedPerm((0, 1), ((0, 0), (0, 1))),
                GriddedPerm((0, 1, 2), ((1, 1),) * 3),
            ]
        )
        return MonotoneTreeEnumeration(t)

    def test_visited_cells_aligned(self, enum_verified):
        visited = {(1, 1), (0, 1)}
        assert sorted(enum_verified._visted_cells_aligned((0, 2), visited)) == [(0, 1)]

    def test_cell_tree_traversal(self, enum_verified):
        order = list(enum_verified._cell_tree_traversal((1, 1)))
        assert len(order) == 4
        assert (1, 1) not in order
        assert order[0] == (0, 1)
        assert order[3] == (2, 0)
        assert set(order[1:3]) == {(0, 0), (0, 2)}

    def test_not_verified(self, enum_with_list_req, onebyone_enum, enum_with_crossing):
        assert not enum_with_crossing.verified()
        assert not enum_with_list_req.verified()
        assert not onebyone_enum.verified()
        forest_tiling = Tiling(
            obstructions=[
                GriddedPerm((0,), ((0, 0),)),
                GriddedPerm((0,), ((1, 1),)),
                GriddedPerm((0,), ((2, 1),)),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
                GriddedPerm((0, 1), ((2, 0), (2, 0))),
                GriddedPerm((0, 1, 2), ((0, 1), (0, 1), (0, 1))),
            ],
            requirements=[[GriddedPerm((0,), ((0, 1),))]],
        )
        assert not MonotoneTreeEnumeration(forest_tiling).verified()

    def test_get_genf(self, enum_verified):
        x = sympy.Symbol("x")
        expected_gf = -(
            sympy.sqrt(-(4 * x**3 - 14 * x**2 + 8 * x - 1) / (2 * x**2 - 4 * x + 1)) - 1
        ) / (2 * x * (x**2 - 3 * x + 1))
        assert sympy.simplify(enum_verified.get_genf() - expected_gf) == 0
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((1, 0),) * 2),
            ]
        )
        enum_no_start = MonotoneTreeEnumeration(t)
        expected_gf = -1 / ((x - 1) * (x / (x - 1) + 1))
        assert sympy.simplify(enum_no_start.get_genf() - expected_gf) == 0

    def test_get_genf_simple(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((1, 0), ((1, 0),) * 2),
            ]
        )
        enum = MonotoneTreeEnumeration(t)
        print(t)
        assert enum.verified()
        assert sympy.simplify(enum.get_genf() - sympy.sympify("1/(1-2*x)")) == 0

    def test_with_finite_monotone_cell(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((1, 0), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((1, 0),) * 2),
                GriddedPerm((1, 0), ((1, 0),) * 2),
            ]
        )
        enum = MonotoneTreeEnumeration(t)
        print(t)
        assert enum.verified()
        assert enum.get_genf().expand() == sympy.sympify("1+2*x+2*x**2")

    def test_with_finite_monotone_cell2(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((1, 0), ((0, 1),) * 2),
                GriddedPerm((0, 1), ((0, 1),) * 2),
                GriddedPerm((1, 0), ((1, 1),) * 2),
            ]
        )
        enum = MonotoneTreeEnumeration(t)
        print(t)
        assert enum.verified()
        assert (
            sympy.sympify("x/(1-x)**4 + 1/(1-x)**2") - enum.get_genf()
        ).simplify() == 0

    def test_interleave_fixed_length(self, enum_verified):
        track_var = MonotoneTreeEnumeration._tracking_var
        cell_var = enum_verified._cell_variable((1, 0))
        dummy_var = enum_verified._cell_variable((0, 0))
        x = sympy.var("x")
        F = x**8 * track_var**3 * dummy_var**3
        assert (
            enum_verified._interleave_fixed_length(F, (1, 0), 1)
            == 4 * x**9 * dummy_var**3 * cell_var**1
        )
        assert (
            enum_verified._interleave_fixed_length(F, (1, 0), 3)
            == 20 * x**11 * dummy_var**3 * cell_var**3
        )
        assert (
            enum_verified._interleave_fixed_length(F, (1, 0), 0) == x**8 * dummy_var**3
        )

    def test_interleave_fixed_lengths(self, enum_verified):
        track_var = MonotoneTreeEnumeration._tracking_var
        cell_var = enum_verified._cell_variable((1, 0))
        dummy_var = enum_verified._cell_variable((0, 0))
        x = sympy.var("x")
        F = x**8 * track_var**3 * dummy_var**3
        assert (
            enum_verified._interleave_fixed_lengths(F, (1, 0), 1, 1)
            == 4 * x**9 * dummy_var**3 * cell_var**1
        )
        assert (
            enum_verified._interleave_fixed_lengths(F, (1, 0), 3, 3)
            == 20 * x**11 * dummy_var**3 * cell_var**3
        )
        assert (
            enum_verified._interleave_fixed_lengths(F, (1, 0), 0, 0)
            == x**8 * dummy_var**3
        )
        assert (
            enum_verified._interleave_fixed_lengths(F, (1, 0), 0, 2)
            == x**8 * dummy_var**3
            + 4 * x**9 * dummy_var**3 * cell_var**1
            + 10 * x**10 * dummy_var**3 * cell_var**2
        )
        assert (
            enum_verified._interleave_fixed_lengths(F, (1, 0), 1, 3)
            == 4 * x**9 * dummy_var**3 * cell_var**1
            + 10 * x**10 * dummy_var**3 * cell_var**2
            + 20 * x**11 * dummy_var**3 * cell_var**3
        )

    def test_genf_with_req(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((1, 0),) * 2),
            ],
            requirements=[
                [GriddedPerm((1, 0), ((0, 0),) * 2)],
                [GriddedPerm((0,), ((1, 0),))],
            ],
        )
        enum = MonotoneTreeEnumeration(t)
        print(t)
        assert enum.verified()
        genf = enum.get_genf().expand()
        terms = [0, 0, 0, 3, 10, 25, 56, 119, 246, 501, 1012]
        assert taylor_expand(genf) == terms

    def test_genf_with_big_finite_cell(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((1, 0),) * 2),
                GriddedPerm((3, 2, 1, 0), ((0, 0),) * 4),
                GriddedPerm((3, 2, 1, 0), ((1, 0),) * 4),
            ]
        )
        enum = MonotoneTreeEnumeration(t)
        print(t)
        assert enum.verified()
        genf = enum.get_genf().expand()
        x = sympy.var("x")
        assert (
            genf == 1 + 2 * x + 4 * x**2 + 8 * x**3 + 14 * x**4 + 20 * x**5 + 20 * x**6
        )

    def test_with_two_reqs(self):
        t = Tiling(
            obstructions=(
                GriddedPerm((0,), ((1, 1),)),
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((0, 1), ((0, 1), (0, 1))),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
                GriddedPerm((1, 0), ((0, 1), (0, 1))),
            ),
            requirements=(
                (GriddedPerm((0,), ((0, 0),)),),
                (GriddedPerm((0,), ((0, 1),)),),
            ),
        )
        enum = MonotoneTreeEnumeration(t)
        expected_enum = [0, 0, 2, 7, 19, 47, 111, 255, 575, 1279, 2815]
        assert enum.verified()
        assert taylor_expand(enum.get_genf()) == expected_enum

    def test_corner(self):
        t = Tiling(
            obstructions=(
                GriddedPerm((0,), ((1, 1),)),
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((0, 1), ((0, 1), (0, 1))),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
            ),
            requirements=((GriddedPerm((0,), ((0, 0),)),),),
        )
        enum = MonotoneTreeEnumeration(t)
        expected_enum = [0, 1, 5, 17, 50, 138, 370, 979, 2575, 6755, 17700]
        assert enum.verified()
        assert taylor_expand(enum.get_genf()) == expected_enum

    @pytest.mark.parametrize("mark_bottom_row", [False, True])
    def test_marked_corner(self, mark_bottom_row):
        left = TrackingAssumption.from_cells([(0, 0)])
        bottom = TrackingAssumption.from_cells([(0, 0), (1, 0)])
        tiling = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0,), (0, 1)),
                GriddedPerm.single_cell((1, 0), (0, 0)),
                GriddedPerm.single_cell((1, 0), (1, 0)),
                GriddedPerm.single_cell((1, 0), (1, 1)),
            ],
            requirements=[[GriddedPerm.single_cell((0,), (0, 0))]],
            assumptions=[left, bottom] if mark_bottom_row else [left],
        )
        x = sympy.Symbol("x")
        k = sympy.Symbol(tiling.get_assumption_parameter(left))
        b = (
            sympy.Symbol(tiling.get_assumption_parameter(bottom))
            if mark_bottom_row
            else 1
        )
        expected = 1 / ((1 - x * k * b) * (1 - x) - x * b) - 1 / (1 - x - x * b)
        assert sympy.cancel(MonotoneTreeEnumeration(tiling).get_genf() - expected) == 0

    def test_marked_tree_keeps_simple_fractions(self, monkeypatch):
        cell = GriddedPerm.single_cell
        cells = [(0, 0), (1, 0), (2, 0)]
        marker = TrackingAssumption.from_cells(cells[:1])
        tiling = Tiling(
            obstructions=[cell((0, 1), c) for c in cells[:2]]
            + [cell(p, cells[2]) for p in ((0, 2, 1), (1, 2, 0), (2, 1, 0))],
            requirements=[[cell((0,), c)] for c in cells],
        ).add_assumption(marker)
        x = sympy.Symbol("x")
        k = sympy.Symbol(tiling.get_assumption_parameter(marker))
        monkeypatch.setattr(Tiling, "get_genf", lambda seed: x / (x - 1) ** 2)
        gf = MonotoneTreeEnumeration(tiling).get_genf()
        # The four inclusion-exclusion terms are individually cheap to expand.
        expected = (
            x / (k * x + 2 * x - 1) ** 2
            - x / (k * x + x - 1) ** 2
            - x / (2 * x - 1) ** 2
            + x / (x - 1) ** 2
        )
        assert gf.is_Add and len(gf.args) == 4
        assert sympy.cancel(gf - expected) == 0

    def test_marked_catalan_tree(self, monkeypatch):
        cell = GriddedPerm.single_cell
        marker = TrackingAssumption.from_cells([(1, 0), (1, 1)])
        tiling = Tiling(
            obstructions=[
                cell((0,), (0, 0)),
                cell((0, 1), (1, 0)),
                cell((1, 0), (1, 1)),
                cell((0, 2, 1), (0, 1)),
            ],
            requirements=[[cell((0, 1), (1, 1))], [cell((1, 0), (1, 0))]],
        ).add_assumption(marker)
        x = sympy.Symbol("x")
        k = sympy.Symbol(tiling.get_assumption_parameter(marker))

        def catalan(start):
            assert start == Tiling.from_string("021")
            return (1 - sympy.sqrt(1 - 4 * x)) / (2 * x)

        monkeypatch.setattr(Tiling, "get_genf", catalan)
        gf = MonotoneTreeEnumeration(tiling).get_genf()
        # The size-seven distribution counts points in both marked cells.
        size_seven = gf.series(x, 0, 8).removeO().expand().coeff(x, 7)
        assert size_seven == 112 * k**7 + 200 * k**6 + 320 * k**5 + 300 * k**4

    @pytest.mark.parametrize(
        "assumption",
        [
            SumComponentAssumption.from_cells([(0, 0)]),
            TrackingAssumption([GriddedPerm.single_cell((1, 0), (0, 0))]),
        ],
    )
    def test_unsupported_markings(self, enum_verified, assumption):
        tiling = enum_verified.tiling.add_assumption(assumption)
        with pytest.raises(NotImplementedError):
            MonotoneTreeEnumeration(tiling).get_genf()
