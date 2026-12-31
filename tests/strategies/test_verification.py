import abc

import pytest
import sympy

from comb_spec_searcher import CombinatorialSpecification, StrategyPack
from comb_spec_searcher.exception import InvalidOperationError, StrategyDoesNotApply
from comb_spec_searcher.strategies import VerificationRule
from comb_spec_searcher.utils import taylor_expand
from permuta import Perm
from tilings import GriddedPerm, Tiling
from tilings.assumptions import (
    SkewComponentAssumption,
    SumComponentAssumption,
    TrackingAssumption,
)
from tilings.strategies import (
    BasicVerificationStrategy,
    ElementaryVerificationStrategy,
    FactorFactory,
    InsertionEncodingVerificationStrategy,
    LocallyFactorableVerificationStrategy,
    LocalVerificationStrategy,
    MonotoneTreeVerificationStrategy,
    NoRootCellVerificationStrategy,
    OneByOneVerificationStrategy,
    ShortObstructionVerificationStrategy,
)
from tilings.strategies.detect_components import DetectComponentsStrategy
from tilings.strategies.experimental_verification import SubclassVerificationStrategy
from tilings.tilescope import TileScopePack


class CommonTest(abc.ABC):
    @abc.abstractmethod
    @pytest.fixture
    def strategy(self):
        raise NotImplementedError

    @abc.abstractmethod
    @pytest.fixture
    def formal_step(self):
        pass

    @abc.abstractmethod
    @pytest.fixture
    def enum_verified(self):
        raise NotImplementedError

    @abc.abstractmethod
    @pytest.fixture
    def enum_not_verified(self):
        raise NotImplementedError

    def test_verified(self, strategy, enum_verified, enum_not_verified):
        for tiling in enum_verified:
            print(tiling)
            assert strategy.verified(tiling)
        for tiling in enum_not_verified:
            print(tiling)
            assert not strategy.verified(tiling)

    def test_formal_step(self, strategy, formal_step, enum_verified):
        for tiling in enum_verified:
            assert strategy(tiling).formal_step == formal_step

    def test_verification_rule(self, strategy, enum_verified, enum_not_verified):
        for tiling in enum_not_verified:
            with pytest.raises(StrategyDoesNotApply):
                strategy(tiling).children
        for tiling in enum_verified:
            rule = strategy(tiling)
            assert rule.children == tuple()
            assert isinstance(rule, VerificationRule)
            assert rule.formal_step == strategy.formal_step()

    def test_pack(self, strategy, enum_verified):
        for tiling in enum_verified:
            with pytest.raises(InvalidOperationError):
                strategy.pack(tiling)

    def test_get_specification(self, strategy, enum_verified):
        for tiling in enum_verified:
            with pytest.raises(InvalidOperationError):
                strategy.get_specification(tiling)

    @abc.abstractmethod
    def test_get_genf(self, strategy, enum_verified):
        raise NotImplementedError

    def test_get_genf_not_verified(self, strategy, enum_not_verified):
        for tiling in enum_not_verified:
            with pytest.raises(StrategyDoesNotApply):
                strategy.get_genf(tiling)

    def test_get_spec_not_verified(self, strategy, enum_not_verified):
        for tiling in enum_not_verified:
            with pytest.raises(StrategyDoesNotApply):
                strategy.get_specification(tiling)


class TestBasicVerificationStrategy(CommonTest):
    @pytest.fixture
    def strategy(self):
        return BasicVerificationStrategy()

    @pytest.fixture
    def formal_step(self):
        return "is atom"

    @pytest.fixture
    def empty_enum(self):
        return Tiling.from_string("1")

    @pytest.fixture
    def point_enum(self):
        t = Tiling.from_string("12_21")
        return t.insert_cell((0, 0))

    @pytest.fixture
    def enum_verified(self, empty_enum, point_enum):
        return [empty_enum, point_enum]

    @pytest.fixture
    def enum_not_verified(self):
        return [Tiling.from_string("123")]

    def test_get_genf(self, strategy, enum_verified):
        # atoms
        assert strategy.get_genf(enum_verified[0]) == sympy.sympify("1")
        assert strategy.get_genf(enum_verified[1]) == sympy.sympify("x")


class TestLocallyFactorableVerificationStrategy(CommonTest):
    @pytest.fixture
    def strategy(self):
        return LocallyFactorableVerificationStrategy()

    @pytest.fixture
    def formal_step(self):
        return "tiling is locally factorable"

    @pytest.fixture
    def onebyone_enum(self):
        return Tiling.from_string("123")

    @pytest.fixture
    def enum_not_verified(self, onebyone_enum):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0), (0, 1))),
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((0, 1), ((0, 1), (0, 1))),
            ]
        )
        return [t, onebyone_enum]

    @pytest.fixture
    def enum_verified(self):
        t1 = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0), (1, 1))),
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((0, 1),) * 2),
                GriddedPerm((0, 1), ((1, 1),) * 2),
            ]
        )
        t2 = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 1),) * 2),
                GriddedPerm((1, 0), ((0, 1),) * 2),
                GriddedPerm((0, 1), ((1, 0),) * 2),
                GriddedPerm((0, 1), ((2, 0),) * 2),
            ],
            requirements=[[GriddedPerm((0,), ((0, 1),))]],
            assumptions=[
                TrackingAssumption(
                    [GriddedPerm((0,), ((0, 1),)), GriddedPerm((0,), ((1, 0),))]
                ),
                TrackingAssumption([GriddedPerm((0,), ((1, 0),))]),
            ],
        )
        return [t1, t2]

    def test_pack(self, strategy, enum_verified):
        for tiling in enum_verified:
            pack = strategy.pack(tiling)
            assert isinstance(pack, StrategyPack)
            assert pack.name == "LocallyFactorable"

    @pytest.mark.timeout(5)
    def test_get_specification(self, strategy, enum_verified):
        for tiling in enum_verified:
            spec = strategy.get_specification(tiling)
            assert isinstance(spec, CombinatorialSpecification)

    def test_get_genf(self, strategy, enum_verified):
        x = sympy.var("x")
        assert (
            sympy.simplify(
                strategy.get_genf(enum_verified[0]) - 1 / (2 * x**2 - 3 * x + 1)
            )
            == 0
        )

    def test_locally_factorable_requirements(
        self, strategy, enum_verified, enum_not_verified
    ):
        assert strategy._locally_factorable_requirements(enum_not_verified[0])
        assert strategy._locally_factorable_requirements(enum_verified[0])
        t1 = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((1, 0),) * 2),
            ],
            requirements=[
                [GriddedPerm((0, 1), ((0, 0), (1, 0)))],
                [GriddedPerm((1, 0), ((0, 0), (0, 0)))],
            ],
        )
        assert not (strategy._locally_factorable_requirements(t1))
        t2 = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((1, 0),) * 2),
            ],
            requirements=[
                [GriddedPerm((1, 0), ((1, 0), (1, 0)))],
                [GriddedPerm((1, 0), ((0, 0), (0, 0)))],
            ],
        )
        assert strategy._locally_factorable_requirements(t2)

    def test_locally_factorable_obstructions(
        self, strategy, enum_not_verified, enum_verified
    ):
        assert not strategy._locally_factorable_obstructions(enum_not_verified[0])
        assert strategy._locally_factorable_obstructions(enum_verified[0])

    def test_children(self):
        t1 = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 1, 3, 2), ((0, 0))),
                GriddedPerm.single_cell((0, 2, 1), ((1, 1))),
            ]
        )
        t2 = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 1, 3, 2), ((0, 0))),
                GriddedPerm.single_cell((0, 2, 1), ((1, 1))),
                GriddedPerm((0, 2, 1), ((0, 0), (1, 1), (1, 1))),
            ]
        )
        t3 = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 2, 1), ((0, 0))),
                GriddedPerm.single_cell((0, 2, 1), ((1, 1))),
            ]
        )
        t4 = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 1, 3, 2), ((0, 0))),
                GriddedPerm.single_cell((0, 2, 1), ((0, 1))),
                GriddedPerm((0, 2, 1), ((0, 0), (0, 1), (0, 1))),
            ]
        )
        strat = LocallyFactorableVerificationStrategy(basis=[Perm((0, 1, 3, 2))])
        assert strat(t1).children == (Tiling.from_string("0132"),)
        assert strat(t2).children == (Tiling.from_string("0132"),)
        assert strat(t3).children == tuple()
        with pytest.raises(StrategyDoesNotApply):
            strat(t4).children
        assert strat.decomposition_function(t4) is None
        assert strat(t1.add_single_cell_requirement(Perm((0,)), (0, 0))).children == (
            Tiling.from_string("0132"),
        )

        strat_with_sym = LocallyFactorableVerificationStrategy(
            basis=[Perm((0, 1, 3, 2))], symmetry=True
        )
        assert strat_with_sym(t1).children == (Tiling.from_string("0132"),)
        assert strat_with_sym(t1.rotate90()).children == (Tiling.from_string("0132"),)

    def test_shifts(self):
        t1 = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 1, 3, 2), ((0, 0))),
                GriddedPerm.single_cell((0, 2, 1), ((1, 1))),
            ]
        )
        t2 = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 1, 3, 2), ((0, 0))),
                GriddedPerm.single_cell((0, 2, 1), ((1, 1))),
                GriddedPerm((0, 2, 1), ((0, 0), (1, 1), (1, 1))),
            ],
            requirements=[
                [
                    GriddedPerm.single_cell((0, 1), ((1, 1))),
                ]
            ],
        )
        t3 = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 2, 1), ((0, 0))),
                GriddedPerm.single_cell((0, 2, 1), ((1, 1))),
            ]
        )
        strat = LocallyFactorableVerificationStrategy(basis=[Perm((0, 1, 3, 2))])
        assert strat(t1).shifts() == (0,)
        assert strat(t2).shifts() == (2,)
        assert strat(t3).shifts() == ()

    def test_obs_inf(self):
        """
        A tiling that have a 1234 cell that dispear with sub obs inferal.

        The rule shouldn't have any child.
        """
        t = Tiling(
            obstructions=(
                GriddedPerm((0, 1), ((0, 2), (0, 2))),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
                GriddedPerm((1, 0), ((0, 2), (0, 2))),
                GriddedPerm((1, 0), ((0, 2), (1, 0))),
                GriddedPerm((1, 0), ((0, 2), (2, 1))),
                GriddedPerm((1, 0), ((1, 0), (1, 0))),
                GriddedPerm((0, 1, 2), ((1, 0), (2, 1), (2, 1))),
                GriddedPerm((0, 1, 2), ((2, 1), (2, 1), (2, 1))),
                GriddedPerm((0, 1, 2, 3), ((0, 2), (3, 3), (3, 3), (3, 3))),
                GriddedPerm((0, 1, 2, 3), ((1, 0), (2, 1), (3, 3), (3, 3))),
                GriddedPerm((0, 1, 2, 3), ((1, 0), (3, 3), (3, 3), (3, 3))),
                GriddedPerm((0, 1, 2, 3), ((2, 1), (2, 1), (3, 3), (3, 3))),
                GriddedPerm((0, 1, 2, 3), ((2, 1), (3, 3), (3, 3), (3, 3))),
                GriddedPerm((0, 1, 2, 3), ((3, 3), (3, 3), (3, 3), (3, 3))),
            ),
            requirements=(
                (GriddedPerm((0,), ((0, 2),)), GriddedPerm((0,), ((1, 0),))),
                (
                    GriddedPerm((1, 0), ((2, 1), (2, 1))),
                    GriddedPerm((1, 0), ((3, 3), (3, 3))),
                ),
            ),
        )
        rule = LocallyFactorableVerificationStrategy([Perm((0, 1, 2, 3))])(t)
        assert not rule.children
        assert rule.shifts() == ()

    def test_expand_with_remove_req(self):
        tiling = Tiling(
            obstructions=(
                GriddedPerm(
                    (3, 5, 4, 0, 2, 1), ((0, 1), (0, 1), (0, 1), (0, 1), (0, 1), (0, 1))
                ),
                GriddedPerm(
                    (3, 5, 4, 0, 2, 1), ((0, 1), (0, 1), (0, 1), (1, 0), (1, 0), (1, 0))
                ),
                GriddedPerm(
                    (3, 5, 4, 0, 2, 1), ((1, 0), (1, 0), (1, 0), (1, 0), (1, 0), (1, 0))
                ),
            ),
            requirements=(
                (GriddedPerm((0,), ((0, 1),)),),
                (GriddedPerm((0,), ((1, 0),)),),
            ),
        )
        basis = [Perm((3, 5, 4, 0, 2, 1))]
        rule = LocallyFactorableVerificationStrategy(basis=basis)(tiling)
        rule2 = OneByOneVerificationStrategy()(Tiling.from_perms(basis))
        spec = CombinatorialSpecification(tiling, [rule, rule2])
        assert isinstance(spec.expand_verified(), CombinatorialSpecification)


class TestLocalVerificationStrategy(CommonTest):
    @pytest.fixture
    def strategy(self):
        return LocalVerificationStrategy()

    @pytest.fixture
    def formal_step(self):
        return "tiling is locally enumerable"

    @pytest.fixture
    def enum_verified(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1, 2), ((0, 0),) * 3),
                GriddedPerm((1, 0, 2), ((0, 0),) * 3),
                GriddedPerm((2, 0, 1), ((0, 0),) * 3),
                GriddedPerm((0, 2, 1), ((1, 0),) * 3),
                GriddedPerm((0, 1, 2), ((1, 0),) * 3),
                GriddedPerm((1, 0, 2), ((1, 0),) * 3),
                GriddedPerm((2, 0, 1), ((1, 0),) * 3),
            ],
            requirements=[
                [GriddedPerm((0,), ((0, 0),))],
                [GriddedPerm((0,), ((1, 0),))],
            ],
        )
        t1 = Tiling(
            obstructions=[
                GriddedPerm((0, 1), [(0, 0), (0, 0)]),
                GriddedPerm((0, 1), [(1, 1), (1, 1)]),
                GriddedPerm((0, 1), [(2, 0), (2, 0)]),
                GriddedPerm((1, 0), [(1, 1), (1, 1)]),
            ],
            requirements=[
                [GriddedPerm((1, 0), ((0, 0), (0, 0)))],
                [GriddedPerm.point_perm((1, 1))],
                [GriddedPerm.point_perm((2, 0))],
            ],
            assumptions=[
                TrackingAssumption([GriddedPerm.point_perm((0, 0))]),
                TrackingAssumption([GriddedPerm.point_perm((1, 1))]),
                TrackingAssumption([GriddedPerm.point_perm((2, 0))]),
                TrackingAssumption(
                    [GriddedPerm.point_perm((0, 0)), GriddedPerm.point_perm((2, 0))]
                ),
            ],
        )
        t2 = Tiling(
            obstructions=(
                GriddedPerm((0,), ((0, 0),)),
                GriddedPerm((0,), ((1, 1),)),
                GriddedPerm((0,), ((2, 0),)),
                GriddedPerm((0, 1), ((0, 1), (0, 1))),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
                GriddedPerm((0, 1), ((2, 1), (2, 1))),
                GriddedPerm((1, 0), ((1, 0), (1, 0))),
            ),
            requirements=(
                (GriddedPerm((0,), ((1, 0),)),),
                (GriddedPerm((1, 0), ((2, 1), (2, 1))),),
            ),
            assumptions=(
                TrackingAssumption(
                    (GriddedPerm((0,), ((0, 1),)), GriddedPerm((0,), ((1, 0),)))
                ),
                TrackingAssumption(
                    (
                        GriddedPerm((0,), ((0, 1),)),
                        GriddedPerm((0,), ((1, 0),)),
                        GriddedPerm((0,), ((2, 1),)),
                    )
                ),
                TrackingAssumption((GriddedPerm((0,), ((2, 1),)),)),
            ),
        )
        return [t, t1, t2]

    @pytest.fixture
    def onebyone_enum(self):
        return Tiling.from_string("123")

    @pytest.fixture
    def enum_not_verified(self, onebyone_enum):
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
        return [t, onebyone_enum]

    def test_pack(self, strategy, enum_verified):
        assert strategy.pack(
            enum_verified[0]
        ) == TileScopePack.regular_insertion_encoding(3).add_initial(
            DetectComponentsStrategy()
        )
        assert strategy.pack(enum_verified[1]).name == "factor pack"
        assert strategy.pack(enum_verified[2]).name == "factor pack"

    @pytest.mark.timeout(10)
    def test_get_specification(self, strategy, enum_verified):
        for tiling in enum_verified:
            spec = strategy.get_specification(tiling)
            assert isinstance(spec, CombinatorialSpecification)

    @pytest.mark.timeout(60)
    def test_get_genf(self, strategy, enum_verified):
        assert (
            sympy.simplify(
                strategy.get_genf(enum_verified[0])
                - sympy.simplify("2*x**2*(x**2 + x - 1)/((x - 1)**3*(2*x - 1)**2)")
            )
            == 0
        )
        # can't the other tilings due to assumptions.

    @pytest.fixture
    def enum_crossing_req(self):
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
        return t

    def test_no_crossing_req_option(self, enum_crossing_req):
        assert not LocalVerificationStrategy(no_factors=True).verified(
            enum_crossing_req
        )


class TestInsertionEncodingVerificationStrategy(CommonTest):
    @pytest.fixture
    def strategy(self):
        return InsertionEncodingVerificationStrategy()

    @pytest.fixture
    def formal_step(self):
        return "tiling has a regular insertion encoding"

    @pytest.fixture
    def enum_verified(self):
        return [
            Tiling(
                obstructions=(
                    GriddedPerm((0, 1), ((0, 0), (0, 0))),
                    GriddedPerm((0, 1), ((0, 0), (1, 0))),
                    GriddedPerm((0, 1), ((1, 0), (1, 0))),
                    GriddedPerm((0, 1), ((2, 0), (2, 0))),
                ),
                requirements=(),
                assumptions=(),
            )
        ]

    @pytest.fixture
    def enum_not_verified(self):
        return [
            Tiling(
                obstructions=(
                    GriddedPerm((0, 1), ((0, 0), (0, 0))),
                    GriddedPerm((0, 1), ((0, 0), (1, 0))),
                    GriddedPerm((0, 1), ((1, 0), (1, 0))),
                    GriddedPerm((0, 1), ((2, 0), (2, 0))),
                    GriddedPerm((0, 1, 2), ((3, 0), (3, 0), (3, 0))),
                ),
                requirements=(),
                assumptions=(),
            )
        ]

    def test_pack(self, strategy, enum_verified):
        for tiling in enum_verified:
            strategy.pack(tiling) == TileScopePack.regular_insertion_encoding(3)

    @pytest.mark.timeout(60)
    def test_get_specification(self, strategy, enum_verified):
        for tiling in enum_verified:
            assert isinstance(
                strategy.get_specification(tiling), CombinatorialSpecification
            )

    def test_get_genf(self, strategy, enum_verified):
        x = sympy.Symbol("x")
        expected_gf = (1 - x) / (4 * x**2 - 4 * x + 1)
        assert sympy.simplify(strategy.get_genf(enum_verified[0]) - expected_gf) == 0

    @pytest.fixture
    def one_row(self):
        return Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 1, 2), (0, 0)),
                GriddedPerm.single_cell((0, 2, 1), (0, 0)),
                GriddedPerm.single_cell((0, 1), (1, 0)),
                GriddedPerm((1, 0), ((0, 0), (1, 0))),
            ]
        )

    @pytest.fixture
    def one_column(self):
        return Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 1), (0, 0)),
                GriddedPerm.single_cell((1, 0), (0, 1)),
                GriddedPerm((0, 1, 2), ((0, 0), (0, 1), (0, 1))),
            ],
            requirements=[
                [
                    GriddedPerm.single_cell((0,), (0, 0)),
                    GriddedPerm.single_cell((0, 1), (0, 1)),
                ]
            ],
        )

    def test_get_terms(self, strategy, enum_verified, one_row, one_column):
        for tiling in [*enum_verified, one_row, one_column]:
            for size in range(6):
                assert strategy.get_terms(tiling, size) == tiling.get_terms(size)

    def test_get_terms_tracked(self, strategy, one_row, one_column):
        for tiling in [
            one_row.add_assumption(TrackingAssumption.from_cells([(1, 0)])),
            one_column.add_assumptions(
                [
                    TrackingAssumption.from_cells([(0, 0)]),
                    TrackingAssumption.from_cells([(0, 0), (0, 1)]),
                ]
            ),
        ]:
            for size in range(6):
                assert strategy.get_terms(tiling, size) == tiling.get_terms(size)

    def test_same_tiling_with_other_assumptions(self, strategy, one_row):
        # in a search one strategy can verify a tiling several times, with other cells
        # tracked each time
        first = TrackingAssumption.from_cells([(0, 0)])
        second = TrackingAssumption.from_cells([(1, 0)])
        both = TrackingAssumption.from_cells([(0, 0), (1, 0)])
        for assumptions in [[], [first], [second], [both], [first, second]]:
            tiling = one_row.add_assumptions(assumptions)
            assert strategy.get_terms(tiling, 4) == tiling.get_terms(4)

    def test_random_sample(self, strategy, one_row, one_column):
        for tiling in (one_row, one_column):
            # each of the at most 8 gridded permutations is missed with a
            # probability below 10^-17
            sampled = {
                strategy.random_sample_object_of_size(tiling, 3) for _ in range(300)
            }
            assert sampled == set(tiling.gridded_perms_of_length(3))

    def test_random_sample_tracked(self, strategy):
        point = Tiling.from_string("12_21").insert_cell((0, 0))
        tracked = point.add_assumption(TrackingAssumption.from_cells([(0, 0)]))
        assert strategy.random_sample_object_of_size(
            tracked, 1, k_0=1
        ) == GriddedPerm.single_cell((0,), (0, 0))

    def test_specification_is_kept(self, strategy, one_row):
        specification = strategy.get_specification(one_row)
        assert strategy.get_specification(one_row) is specification

    def test_equality_after_counting(self, strategy, one_row):
        class Subclass(InsertionEncodingVerificationStrategy):
            pass

        strategy.get_terms(one_row, 3)
        assert strategy == InsertionEncodingVerificationStrategy()
        assert strategy != InsertionEncodingVerificationStrategy(ignore_parent=True)
        assert strategy != Subclass()
        assert strategy != MonotoneTreeVerificationStrategy(ignore_parent=False)

    @pytest.mark.timeout(60)
    @pytest.mark.parametrize(
        "kinds",
        [
            [SumComponentAssumption],
            [SkewComponentAssumption],
            [SumComponentAssumption, TrackingAssumption],
            [SkewComponentAssumption, TrackingAssumption],
        ],
    )
    def test_component_assumption_refused(self, strategy, kinds):
        # the search for a specification of such a tiling may never end
        tiling = Tiling.from_string("132_312_321").add_assumptions(
            kind.from_cells([(0, 0)]) for kind in kinds
        )
        assert strategy.verified(tiling)
        with pytest.raises(NotImplementedError):
            strategy.get_terms(tiling, 3)
        with pytest.raises(NotImplementedError):
            strategy.random_sample_object_of_size(tiling, 3)

    def test_leaves_of_a_specification(self, strategy):
        root = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 1, 2), (0, 0)),
                GriddedPerm.single_cell((0, 2, 1), (0, 0)),
                GriddedPerm.single_cell((0, 1), (1, 1)),
            ]
        )
        factor_rule = next(FactorFactory()(root))(root)
        specification = CombinatorialSpecification(
            root, [factor_rule, *map(strategy, factor_rule.children)]
        )
        copied = CombinatorialSpecification.from_dict(specification.to_jsonable())
        assert [specification.count_objects_of_size(size) for size in range(7)] == [
            sum(1 for _ in root.gridded_perms_of_length(size)) for size in range(7)
        ]
        assert specification.sanity_check(4)
        sample = specification.random_sample_object_of_size(5)
        assert len(sample) == 5 and sample in root
        assert specification == copied


class TestMonotoneTreeVerificationStrategy(CommonTest):
    @pytest.fixture
    def strategy(self):
        return MonotoneTreeVerificationStrategy()

    @pytest.fixture
    def formal_step(self):
        return "tiling is a monotone tree"

    @pytest.fixture
    def enum_verified(self):
        t1 = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((0, 1),) * 2),
                GriddedPerm((0, 1), ((0, 2),) * 2),
                GriddedPerm((0, 1), ((2, 0),) * 2),
                GriddedPerm((0, 1, 2), ((1, 1),) * 3),
            ]
        )
        t2 = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((1, 0),) * 2),
            ]
        )
        return [t1, t2]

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
        return t

    @pytest.fixture
    def enum_with_list_req(self):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
            ],
            requirements=[[GriddedPerm((0,), ((0, 0),)), GriddedPerm((0,), ((1, 0),))]],
        )
        return t

    @pytest.fixture
    def onebyone_enum(self):
        return Tiling.from_string("123")

    @pytest.fixture
    def enum_not_verified(self, enum_with_crossing, enum_with_list_req, onebyone_enum):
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
        return [t, enum_with_crossing, enum_with_list_req, onebyone_enum, forest_tiling]

    def test_pack(self, strategy, enum_verified):
        with pytest.raises(InvalidOperationError):
            strategy.pack(enum_verified[0])
        assert strategy.pack(
            enum_verified[1]
        ) == TileScopePack.regular_insertion_encoding(3).add_initial(
            DetectComponentsStrategy()
        )

    @pytest.mark.timeout(30)
    def test_get_specification(self, strategy, enum_verified):
        with pytest.raises(InvalidOperationError):
            isinstance(
                strategy.get_specification(enum_verified[0]), CombinatorialSpecification
            )
        assert isinstance(
            strategy.get_specification(enum_verified[1]), CombinatorialSpecification
        )

    def test_get_genf(self, strategy, enum_verified):
        x = sympy.Symbol("x")
        expected_gf = -(
            sympy.sqrt(-(4 * x**3 - 14 * x**2 + 8 * x - 1) / (2 * x**2 - 4 * x + 1)) - 1
        ) / (2 * x * (x**2 - 3 * x + 1))
        assert sympy.simplify(strategy.get_genf(enum_verified[0]) - expected_gf) == 0

        expected_gf = -1 / ((x - 1) * (x / (x - 1) + 1))
        assert sympy.simplify(strategy.get_genf(enum_verified[1]) - expected_gf) == 0

    def test_get_genf_simple(self, strategy):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((1, 0), ((1, 0),) * 2),
            ]
        )

        print(t)
        assert strategy.verified(t)
        assert sympy.simplify(strategy.get_genf(t) - sympy.sympify("1/(1-2*x)")) == 0

    def test_with_finite_monotone_cell(self, strategy):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((1, 0), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((1, 0),) * 2),
                GriddedPerm((1, 0), ((1, 0),) * 2),
            ]
        )
        print(t)
        assert strategy.verified(t)
        assert sympy.simplify(strategy.get_genf(t) - sympy.sympify("1+2*x+2*x**2")) == 0

    def test_with_finite_monotone_cell2(self, strategy):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((1, 0), ((0, 1),) * 2),
                GriddedPerm((0, 1), ((0, 1),) * 2),
                GriddedPerm((1, 0), ((1, 1),) * 2),
            ]
        )
        print(t)
        assert strategy.verified(t)
        assert (
            sympy.sympify("x/(1-x)**4 + 1/(1-x)**2") - strategy.get_genf(t)
        ).simplify() == 0

    def test_genf_with_req(self, strategy):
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
        print(t)
        assert strategy.verified(t)
        genf = strategy.get_genf(t).expand()
        terms = [0, 0, 0, 3, 10, 25, 56, 119, 246, 501, 1012]
        assert taylor_expand(genf) == terms

    def test_genf_with_big_finite_cell(self, strategy):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((0, 1), ((1, 0),) * 2),
                GriddedPerm((3, 2, 1, 0), ((0, 0),) * 4),
                GriddedPerm((3, 2, 1, 0), ((1, 0),) * 4),
            ]
        )
        print(t)
        assert strategy.verified(t)
        genf = strategy.get_genf(t).expand()
        x = sympy.var("x")
        assert (
            genf == 1 + 2 * x + 4 * x**2 + 8 * x**3 + 14 * x**4 + 20 * x**5 + 20 * x**6
        )

    def test_with_two_reqs(self, strategy):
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
        expected_enum = [0, 0, 2, 7, 19, 47, 111, 255, 575, 1279, 2815]
        assert strategy.verified(t)
        assert (
            sympy.simplify(
                strategy.get_genf(t)
                - sympy.sympify("x**2*(3*x - 2)/(4*x**3 - 8*x**2 + 5*x - 1)")
            )
            == 0
        )
        assert taylor_expand(strategy.get_genf(t)) == expected_enum

    def test_corner(self, strategy):
        t = Tiling(
            obstructions=(
                GriddedPerm((0,), ((1, 1),)),
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((0, 1), ((0, 1), (0, 1))),
                GriddedPerm((0, 1), ((1, 0), (1, 0))),
            ),
            requirements=((GriddedPerm((0,), ((0, 0),)),),),
        )
        expected_enum = [0, 1, 5, 17, 50, 138, 370, 979, 2575, 6755, 17700]
        assert strategy.verified(t)
        assert taylor_expand(strategy.get_genf(t)) == expected_enum


class TestElementaryVerificationStrategy(CommonTest):
    @pytest.fixture
    def strategy(self):
        return ElementaryVerificationStrategy()

    @pytest.fixture
    def formal_step(self):
        return "tiling is elementary verified"

    @pytest.fixture
    def enum_with_req(self):
        return Tiling(
            obstructions=[
                GriddedPerm((0, 2, 1), ((0, 1),) * 3),
                GriddedPerm((0, 2, 1), ((1, 2),) * 3),
                GriddedPerm((0, 2, 1), ((2, 0),) * 3),
                GriddedPerm((1, 2, 0), ((0, 1), (1, 2), (2, 0))),
            ],
            requirements=[
                [GriddedPerm((0,), ((0, 1),))],
                [GriddedPerm((0, 1), ((0, 1), (1, 2)))],
            ],
        )

    @pytest.fixture
    def enum_verified(self, enum_with_req):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 2, 1), ((0, 1),) * 3),
                GriddedPerm((0, 2, 1), ((1, 2),) * 3),
                GriddedPerm((0, 2, 1), ((2, 0),) * 3),
                GriddedPerm((1, 2, 0), ((0, 1), (1, 2), (2, 0))),
            ]
        )
        return [t, enum_with_req]

    @pytest.fixture
    def enum_onebyone(self):
        return Tiling.from_string("123")

    @pytest.fixture
    def enum_with_interleaving(self):
        return Tiling(
            obstructions=[
                GriddedPerm((0, 1, 2), ((0, 1),) * 3),
                GriddedPerm((0, 1, 2), ((1, 2),) * 3),
                GriddedPerm((0, 1, 2), ((1, 0),) * 3),
            ]
        )

    @pytest.fixture
    def enum_not_verified(self, enum_onebyone, enum_with_interleaving):
        t = Tiling(
            obstructions=[
                GriddedPerm((0, 1, 2), ((0, 1),) * 3),
                GriddedPerm((0, 1, 2), ((1, 2),) * 3),
                GriddedPerm((0, 1, 2), ((1, 0),) * 3),
                GriddedPerm((1, 2, 0), ((0, 1), (1, 2), (1, 0))),
            ]
        )
        return [t, enum_onebyone, enum_with_interleaving]

    def test_change_basis(self, strategy):
        new_strat = strategy.change_basis([Perm((0, 1, 2, 3))], False)
        assert new_strat.basis == (Perm((0, 1, 2, 3)),)
        assert strategy.basis == tuple()

    def test_decompostion_function(self, strategy):
        new_strat = strategy.change_basis([Perm((0, 1, 2, 3))], False)
        t = Tiling(
            obstructions=(
                GriddedPerm((0, 1, 2, 3), ((0, 0),) * 4),
                GriddedPerm((0, 1, 2), ((1, 1),) * 3),
            ),
            requirements=(),
            assumptions=(),
        )
        rule = new_strat(t)
        assert rule.children == (t.from_string("1234"),)

    def test_pack(self, strategy, enum_verified):
        for tiling in enum_verified:
            pack = strategy.pack(tiling)
            assert isinstance(pack, StrategyPack)
            assert pack.name == "LocallyFactorable"

    def test_get_specification(self, strategy, enum_verified):
        for tiling in enum_verified:
            spec = strategy.get_specification(tiling)
            assert isinstance(spec, CombinatorialSpecification)

    def test_get_genf(self, strategy, enum_verified):
        assert (
            sympy.simplify(
                strategy.get_genf(enum_verified[0])
                - sympy.sympify(
                    "(2*x**2 + 3*x*sqrt(1 - 4*x) - 9*x - 3*sqrt(1 - 4*x) + 3)/(2*x**2)"
                )
            )
            == 0
        )
        assert (
            sympy.simplify(
                strategy.get_genf(enum_verified[1])
                - sympy.sympify(
                    "sqrt(1 - 4*x)*(2*x - 1)/(2*x**2) + (2*x**2 - 4*x + 1)/(2*x**2)"
                )
            )
            == 0
        )


class TestOneByOneVerificationStrategy(CommonTest):
    @pytest.fixture
    def strategy(self):
        return OneByOneVerificationStrategy()

    @pytest.fixture
    def formal_step(self):
        return "tiling is a subclass of the original tiling"

    @pytest.fixture
    def enum_verified(self):
        return [
            # any 231 subclass
            Tiling.from_string("132_4321"),
            # any with regular insertion encoding, regardless of reqs
            Tiling.from_string("012_1032"),
            Tiling.from_string("012_1302").add_list_requirement(
                [
                    GriddedPerm.single_cell((1, 0), (0, 0)),
                    GriddedPerm.single_cell((0, 1), (0, 0)),
                ]
            ),
            Tiling.from_string("0231_2103"),
            # subclass of Av(123) avoiding patterns of length <= 4, positive or not
            Tiling.from_string("012_2301").add_requirement(Perm((0,)), [(0, 0)]),
            # uses fusion
            Tiling.from_string("123").insert_cell((0, 0)),
            # no pack yet
            Tiling.from_string("1324"),
        ]

    @pytest.fixture
    def enum_not_verified(self):
        return [
            Tiling(
                [
                    GriddedPerm((0, 1), ((0, 0), (0, 0))),
                    GriddedPerm((0, 1), ((1, 0), (1, 0))),
                    GriddedPerm((0, 1), ((1, 0), (1, 0))),
                ]
            )
        ]

    def test_change_basis(self, strategy):
        new_s1 = strategy.change_basis([Perm((2, 1, 0))], False)
        new_s2 = new_s1.change_basis([Perm((0, 1, 2))], False)
        assert strategy.basis == tuple()
        assert new_s1.basis == (Perm((2, 1, 0)),)
        assert new_s2.basis == (Perm((0, 1, 2)),)

    def test_pack(self, strategy, enum_verified):
        assert strategy.pack(
            enum_verified[0]
        ) == TileScopePack.point_and_row_and_col_placements().add_verification(
            BasicVerificationStrategy(), replace=True
        )
        assert strategy.pack(enum_verified[1]) in (
            TileScopePack.regular_insertion_encoding(2),
            TileScopePack.regular_insertion_encoding(3),
        )

        assert strategy.pack(
            enum_verified[2]
        ) == TileScopePack.regular_insertion_encoding(3)

        assert strategy.pack(
            enum_verified[3]
        ) == TileScopePack.regular_insertion_encoding(2)
        assert strategy.pack(
            enum_verified[4]
        ) == TileScopePack.row_and_col_placements().add_basis(
            [Perm((0, 1, 2)), Perm((2, 3, 0, 1))]
        )

        # assert strategy.pack(
        #     enum_verified[5]
        # ) == TileScopePack.row_and_col_placements(row_only=True).make_fusion(
        #     tracked=True
        # ).add_basis(
        #     [Perm((0, 1, 2))]
        # )
        with pytest.raises(InvalidOperationError):
            strategy.pack(enum_verified[6])

    @pytest.mark.timeout(120)
    def test_get_specification(self, strategy, enum_verified):
        for tiling in enum_verified[:-2]:
            spec = strategy.get_specification(tiling)
            assert isinstance(spec, CombinatorialSpecification)
        with pytest.raises(InvalidOperationError):
            spec = strategy.get_specification(enum_verified[-1])
            assert isinstance(spec, CombinatorialSpecification)

    @pytest.mark.timeout(300)
    def test_get_genf(self, strategy, enum_verified):
        # any 231 subclass
        assert (
            sympy.simplify(
                strategy.get_genf(enum_verified[0])
                - sympy.sympify("-(3*x**4 - 5*x**3 + 7*x**2 - 4*x + 1)/(x - 1)**5")
            )
            == 0
        )
        # any with regular insertion encoding
        assert (
            sympy.simplify(
                strategy.get_genf(enum_verified[1])
                - sympy.sympify("-(2*x - 1)/(x**2 - 3*x + 1)")
            )
            == 0
        )
        assert (
            sympy.simplify(
                strategy.get_genf(enum_verified[2])
                - sympy.sympify("-x**2*(x - 2)/(x**2 - 3*x + 1)")
            )
            == 0
        )
        # This test takes too long!
        # assert (
        #     sympy.simplify(
        #         strategy.get_genf(enum_verified[3])
        #         - sympy.sympify(
        #             "-(x - 1)*(3*x - 1)*(x**2 - 3*x + 1)/(2*x**5 -"
        #             " 10*x**4 + 25*x**3 - 22*x**2 + 8*x - 1)"
        #         )
        #     )
        #     == 0
        # )
        # subclass of Av(123) avoiding patterns of length <= 4
        assert (
            sympy.simplify(
                strategy.get_genf(enum_verified[4])
                - sympy.sympify(
                    "-x*(2*x**4 - 5*x**3 + 7*x**2 - 4*x + 1)/((x - 1)**4*(2*x - 1))"
                )
            )
            == 0
        )

        # uses fusion, gives error because not implemented,
        #  so can't test enum_verified[5]

        # no method for Av(1324) yet
        with pytest.raises(InvalidOperationError):
            strategy.pack(enum_verified[6])

    def test_132_with_two_points(self, strategy):
        t = Tiling(
            obstructions=[GriddedPerm((0, 2, 1), ((0, 0),) * 3)],
            requirements=[
                [
                    GriddedPerm((0, 1), ((0, 0),) * 2),
                    GriddedPerm((1, 0), ((0, 0),) * 2),
                ]
            ],
        )
        assert strategy.verified(t)
        assert strategy.get_specification(t) is not None
        assert (
            sympy.simplify(
                strategy.get_genf(t) - sympy.sympify("(1 - sqrt(1 - 4*x)) / (2*x)")
            )
            == -sympy.var("x") - 1
        )

    def test_with_123_subclass_12req(self, strategy):
        t2 = Tiling(
            obstructions=[
                GriddedPerm((2, 1, 0), ((0, 0),) * 3),
                GriddedPerm((1, 0, 3, 2), ((0, 0),) * 4),
            ],
            requirements=[[GriddedPerm((1, 0), ((0, 0),) * 2)]],
        )
        assert strategy.verified(t2)
        genf = strategy.get_genf(t2)
        assert taylor_expand(genf, 16) == [
            0,
            0,
            1,
            4,
            12,
            32,
            79,
            184,
            410,
            884,
            1861,
            3852,
            7880,
            15992,
            32283,
            64944,
            130358,
        ]

    def test_get_terms_with_insertion_encoding_leaf(self, strategy):
        # the smallest specification has the leaf Av(12), verified by the insertion
        # encoding
        tiling = Tiling.from_string("123_3412")
        assert [strategy.get_terms(tiling, size)[()] for size in range(7)] == [
            1,
            1,
            2,
            5,
            13,
            33,
            80,
        ]

    def test_subclass(self, strategy):
        """
        Check that if the strategy as a basis in only verify strict subclasses.
        """
        strategy = strategy.change_basis([Perm([0, 2, 1])], False)
        assert not strategy.verified(Tiling.from_string("123"))
        assert not strategy.verified(Tiling.from_string("1324"))
        assert not strategy.verified(Tiling.from_string("132"))
        assert strategy.verified(Tiling.from_string("132_1234"))


class TestNoRootCellVerificationStrategy(CommonTest):
    @pytest.fixture
    def strategy(self):
        return NoRootCellVerificationStrategy(basis=[Perm((0, 1, 3, 2))])

    @pytest.fixture
    def formal_step(self):
        return "tiling has no Av(0132) cell"

    @pytest.fixture
    def enum_verified(self):
        # +-+-+-+-+
        # |2| | | |
        # +-+-+-+-+
        # | | |●| |
        # +-+-+-+-+
        # |\| | | |
        # +-+-+-+-+
        # | |●| | |
        # +-+-+-+-+
        # |1| | |3|
        # +-+-+-+-+
        # 1: Av+(120, 0132)
        # 2: Av(012)
        # 3: Av(0132, 0231, 1203)
        # \: Av(01)
        # ●: point
        # Crossing obstructions:
        # 01: (0, 0), (3, 0)
        # 012: (0, 0), (0, 0), (0, 2)
        # 012: (0, 0), (0, 0), (0, 4)
        # 012: (0, 0), (0, 2), (0, 4)
        # 012: (0, 0), (0, 4), (0, 4)
        # 012: (0, 2), (0, 4), (0, 4)
        # 120: (0, 0), (0, 2), (0, 0)
        # Requirement 0:
        # 0: (0, 0)
        # Requirement 1:
        # 0: (1, 1)
        # Requirement 2:
        # 0: (2, 3)
        return [
            Tiling(
                obstructions=(
                    GriddedPerm((0, 1), ((0, 0), (3, 0))),
                    GriddedPerm((0, 1), ((0, 2), (0, 2))),
                    GriddedPerm((0, 1), ((1, 1), (1, 1))),
                    GriddedPerm((0, 1), ((2, 3), (2, 3))),
                    GriddedPerm((1, 0), ((1, 1), (1, 1))),
                    GriddedPerm((1, 0), ((2, 3), (2, 3))),
                    GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 2))),
                    GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 4))),
                    GriddedPerm((0, 1, 2), ((0, 0), (0, 2), (0, 4))),
                    GriddedPerm((0, 1, 2), ((0, 0), (0, 4), (0, 4))),
                    GriddedPerm((0, 1, 2), ((0, 2), (0, 4), (0, 4))),
                    GriddedPerm((0, 1, 2), ((0, 4), (0, 4), (0, 4))),
                    GriddedPerm((1, 2, 0), ((0, 0), (0, 0), (0, 0))),
                    GriddedPerm((1, 2, 0), ((0, 0), (0, 2), (0, 0))),
                    GriddedPerm((0, 1, 3, 2), ((0, 0), (0, 0), (0, 0), (0, 0))),
                    GriddedPerm((0, 1, 3, 2), ((3, 0), (3, 0), (3, 0), (3, 0))),
                    GriddedPerm((0, 2, 3, 1), ((3, 0), (3, 0), (3, 0), (3, 0))),
                    GriddedPerm((1, 2, 0, 3), ((3, 0), (3, 0), (3, 0), (3, 0))),
                ),
                requirements=(
                    (GriddedPerm((0,), ((0, 0),)),),
                    (GriddedPerm((0,), ((1, 1),)),),
                    (GriddedPerm((0,), ((2, 3),)),),
                ),
                assumptions=(),
            )
        ]

    @pytest.fixture
    def enum_not_verified(self):
        return [
            Tiling.from_string("0132"),
            Tiling(
                obstructions=[
                    GriddedPerm.single_cell((0, 1, 3, 2), ((0, 0))),
                    GriddedPerm.single_cell((0, 2, 1), ((0, 1))),
                    GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 1))),
                ]
            ),
        ]

    def test_get_genf(self, strategy, enum_verified):
        pass

    def test_children(self):
        t2 = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 2, 1), ((0, 0))),
                GriddedPerm.single_cell((0, 2, 1), ((0, 1))),
                GriddedPerm((0, 1, 3, 2), ((0, 0), (0, 0), (0, 1), (0, 1))),
            ]
        )
        strategy = NoRootCellVerificationStrategy(basis=[Perm((0, 1, 3, 2))])
        assert strategy(t2).children == ()

    def test_change_basis(self):
        strategy = NoRootCellVerificationStrategy()
        strategy1 = strategy.change_basis([Perm((0, 1, 2))], False)
        strategy2 = strategy1.change_basis([Perm((0, 1, 3, 2))], False)
        assert strategy1.basis == (Perm((0, 1, 2)),)
        assert strategy2.basis == (Perm((0, 1, 3, 2)),)


class TestShortObstructionVerificationStrategy(CommonTest):
    @pytest.fixture
    def strategy(self):
        return ShortObstructionVerificationStrategy()

    @pytest.fixture
    def formal_step(self):
        return "tiling has short (length <= 3) crossing obstructions"

    @pytest.fixture
    def enum_verified(self):
        # +-+-+-+-+
        # |2| | | |
        # +-+-+-+-+
        # | | |●| |
        # +-+-+-+-+
        # |\| | | |
        # +-+-+-+-+
        # | |●| | |
        # +-+-+-+-+
        # |1| | |3|
        # +-+-+-+-+
        # 1: Av+(120, 0132)
        # 2: Av(012)
        # 3: Av(0132, 0231, 1203)
        # \: Av(01)
        # ●: point
        # Crossing obstructions:
        # 01: (0, 0), (3, 0)
        # 012: (0, 0), (0, 0), (0, 2)
        # 012: (0, 0), (0, 0), (0, 4)
        # 012: (0, 0), (0, 2), (0, 4)
        # 012: (0, 0), (0, 4), (0, 4)
        # 012: (0, 2), (0, 4), (0, 4)
        # 120: (0, 0), (0, 2), (0, 0)
        # Requirement 0:
        # 0: (0, 0)
        # Requirement 1:
        # 0: (1, 1)
        # Requirement 2:
        # 0: (2, 3)
        return [
            Tiling(
                obstructions=(
                    GriddedPerm((0, 1), ((0, 0), (3, 0))),
                    GriddedPerm((0, 1), ((0, 2), (0, 2))),
                    GriddedPerm((0, 1), ((1, 1), (1, 1))),
                    GriddedPerm((0, 1), ((2, 3), (2, 3))),
                    GriddedPerm((1, 0), ((1, 1), (1, 1))),
                    GriddedPerm((1, 0), ((2, 3), (2, 3))),
                    GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 2))),
                    GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 4))),
                    GriddedPerm((0, 1, 2), ((0, 0), (0, 2), (0, 4))),
                    GriddedPerm((0, 1, 2), ((0, 0), (0, 4), (0, 4))),
                    GriddedPerm((0, 1, 2), ((0, 2), (0, 4), (0, 4))),
                    GriddedPerm((0, 1, 2), ((0, 4), (0, 4), (0, 4))),
                    GriddedPerm((1, 2, 0), ((0, 0), (0, 0), (0, 0))),
                    GriddedPerm((1, 2, 0), ((0, 0), (0, 2), (0, 0))),
                    GriddedPerm((0, 1, 3, 2), ((0, 0), (0, 0), (0, 0), (0, 0))),
                    GriddedPerm((0, 1, 3, 2), ((3, 0), (3, 0), (3, 0), (3, 0))),
                    GriddedPerm((0, 2, 3, 1), ((3, 0), (3, 0), (3, 0), (3, 0))),
                    GriddedPerm((1, 2, 0, 3), ((3, 0), (3, 0), (3, 0), (3, 0))),
                ),
                requirements=(
                    (GriddedPerm((0,), ((0, 0),)),),
                    (GriddedPerm((0,), ((1, 1),)),),
                    (GriddedPerm((0,), ((2, 3),)),),
                ),
                assumptions=(),
            )
        ]

    @pytest.fixture
    def enum_not_verified(self):
        return [
            Tiling.from_string("12"),
            Tiling.from_string("123"),
            Tiling.from_string("1234"),
        ]

    def test_get_genf(self, strategy, enum_verified):
        pass

    def test_children(self):
        t1 = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 1, 3, 2), ((0, 0))),
                GriddedPerm.single_cell((0, 2, 1), ((0, 1))),
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 1))),
            ]
        )
        t2 = Tiling(
            obstructions=[
                GriddedPerm.single_cell((0, 2, 1), ((0, 0))),
                GriddedPerm.single_cell((0, 2, 1), ((0, 1))),
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (0, 1))),
            ]
        )
        strategy = ShortObstructionVerificationStrategy(basis=[Perm((0, 1, 3, 2))])
        assert strategy(t1).children == (Tiling.from_string("0132"),)
        assert strategy(t2).children == ()

    def test_change_basis(self):
        strategy1 = ShortObstructionVerificationStrategy(short_length=7)
        strategy2 = ShortObstructionVerificationStrategy(short_length=3)
        basis = [Perm((0, 1, 2, 3))]
        assert strategy1.change_basis(basis, False).short_length == 7
        assert strategy2.change_basis(basis, False).short_length == 3


class TestSubclassVerificationStrategy(CommonTest):
    @pytest.fixture
    def strategy(self):
        return SubclassVerificationStrategy([Perm((0, 1, 2))])

    @pytest.fixture
    def formal_step(self):
        return "tiling is contained in the subclass Av(012)"

    @pytest.fixture
    def enum_verified(self):
        # +-+-+-+
        # | |\| |
        # +-+-+-+
        # |\| |\|
        # +-+-+-+
        # | |\|1|
        # +-+-+-+
        # 1: Av(012)
        # \: Av(01)
        # Crossing obstructions:
        # 012: (1, 0), (2, 0), (2, 0)
        # 012: (1, 0), (2, 0), (2, 1)
        # 012: (2, 0), (2, 0), (2, 1)
        return [
            Tiling(
                obstructions=(
                    GriddedPerm((0, 1), ((0, 1), (0, 1))),
                    GriddedPerm((0, 1), ((1, 0), (1, 0))),
                    GriddedPerm((0, 1), ((1, 2), (1, 2))),
                    GriddedPerm((0, 1), ((2, 1), (2, 1))),
                    GriddedPerm((0, 1, 2), ((1, 0), (2, 0), (2, 0))),
                    GriddedPerm((0, 1, 2), ((1, 0), (2, 0), (2, 1))),
                    GriddedPerm((0, 1, 2), ((2, 0), (2, 0), (2, 0))),
                    GriddedPerm((0, 1, 2), ((2, 0), (2, 0), (2, 1))),
                ),
                requirements=(),
                assumptions=(),
            ),
            Tiling.from_string("123"),
        ]

    @pytest.fixture
    def enum_not_verified(self):
        return [
            Tiling.from_string("1234"),
        ]

    def test_get_genf(self, strategy, enum_verified):
        pass
