import abc
from unittest.mock import Mock

import pytest
import requests
import sympy
from logzero import logger

from comb_spec_searcher import CombinatorialSpecification, StrategyPack
from comb_spec_searcher.exception import (
    ExceededMaxtimeError,
    InvalidOperationError,
    SpecificationNotFound,
    StrategyDoesNotApply,
)
from comb_spec_searcher.strategies import VerificationRule
from comb_spec_searcher.utils import taylor_expand
from permuta import Av, Perm
from permuta.enumeration_strategies import (
    FinitelyManySimplesStrategy,
    InsertionEncodingStrategy,
)
from permuta.enumeration_strategies.core_strategies import RdCdCoreStrategy
from permuta.misc import DIR_NORTH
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
from tilings.strategies.requirement_placement import RequirementPlacementStrategy
from tilings.strategies.rotation import RotationalCutStrategy
from tilings.tilescope import TileScope, TileScopePack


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
    def test_named_class_equation(self, strategy, monkeypatch):
        cell = (0, 0)
        tiling = Tiling.from_string("0123_0213")
        marked = tiling.add_assumption(TrackingAssumption.from_cells([cell]))
        monkeypatch.setattr(
            "requests.get",
            lambda *a, **kw: Mock(
                status_code=200, json=lambda: {"min_poly_maple": None}
            ),
        )
        eq = strategy(marked).get_equation(lambda t: t.get_function(lambda _: 0))
        assert eq.rhs.args == (sympy.Symbol("x") * sympy.Symbol("k_0"),)
        assert Tiling.from_genf_name(eq.rhs.func.__name__) == tiling
        assert Tiling.from_genf_name("F_Av(112)") is None
        assert Tiling.from_genf_name("NOTIMPLEMENTED") is None

    @pytest.mark.parametrize(
        ("basis", "required"),
        [("210", "10"), ("0132_0312_0321", "01"), ("0231_1230_2130", "120")],
    )
    @pytest.mark.parametrize("weight", [1, 2, 5])
    def test_marked_requirement_equation(
        self, strategy, monkeypatch, basis, required, weight
    ):
        cell = (0, 0)
        tiling = Tiling.from_string(basis).add_single_cell_requirement(
            Perm.from_string(required), cell
        )
        tiling = tiling.add_assumption(TrackingAssumption.from_cells([cell]))

        # PermPAL supplies ordinary generating functions and minimal polynomials.
        responses = {
            "01": {"generating_function_sympy": "1/(1-x)"},
            "012": {"min_poly_maple": "x*F(x)^2-F(x)+1 = 0"},
            "0132_0231_0321": {"min_poly_maple": "x*(x-2)*F(x)^2+(x+1)*F(x)-1 = 0"},
            "021": {"generating_function_sympy": "(1-sqrt(1-4*x))/(2*x)"},
            "0231_0321_3021": {
                "min_poly_maple": "(x^2+4*x-1)*F(x)^2+(2*x^2-13*x+3)*F(x)+x^2+8*x-2 = 0"
            },
        }

        def permpal_response(url, **kwargs):
            data = responses[url.rsplit("/", 1)[-1]]
            return Mock(status_code=200, json=lambda: data)

        monkeypatch.setattr("requests.get", permpal_response)
        eq = strategy(tiling).get_equation(lambda t: t.get_function(lambda _: 0))

        x, u = sympy.symbols("x k_0")
        # Every point is marked, so each size-n object contributes (weight*x)**n.
        counted = sum(
            sum(1 for _ in tiling.gridded_perms_of_length(n)) * (weight * x) ** n
            for n in range(7)
        )
        residual = (eq.lhs - eq.rhs).subs(eq.lhs, counted).subs(u, weight)
        assert residual.series(x, 0, 7).removeO() == 0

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

    def test_pack_follows_no_hint(self, strategy):
        # Av(012, 120, 201) is closed under rotation, and a subclass of a symmetry
        # of Av(231): its pack gets no rotational cut, which would cost its
        # specification the generating function
        assert strategy.pack(
            Tiling.from_string("012_120_201")
        ) == TileScopePack.point_and_row_and_col_placements().add_verification(
            BasicVerificationStrategy(), replace=True
        )
        assert (
            sympy.simplify(
                strategy.get_genf(Tiling.from_string("01_10")) - sympy.sympify("1 + x")
            )
            == 0
        )

    @pytest.mark.timeout(120)
    @pytest.mark.parametrize(
        "permpal_error",
        [
            InvalidOperationError("Can't find spec for one by one verified rule."),
            requests.ConnectionError("PermPAL cannot be reached"),
        ],
    )
    def test_get_specification_follows_the_hints(
        self, strategy, monkeypatch, permpal_error
    ):
        asked = []

        def no_permpal(tiling):
            asked.append(tiling)
            raise permpal_error

        monkeypatch.setattr(
            OneByOneVerificationStrategy, "_spec_from_permpal", staticmethod(no_permpal)
        )
        # no pack suits the class, which is closed under rotation
        tiling = Tiling.from_string("0123_1230_2301_3012").add_single_cell_requirement(
            Perm((0,)), (0, 0)
        )
        with pytest.raises(InvalidOperationError):
            strategy.pack(tiling)
        specification = strategy.get_specification(tiling)
        assert asked == [tiling]
        assert any(
            isinstance(rule.strategy, RotationalCutStrategy)
            for rule in specification.rules_dict.values()
        )
        expanded = specification.expand_verified()
        assert [expanded.count_objects_of_size(n) for n in range(8)] == [
            0,
            1,
            2,
            6,
            20,
            65,
            198,
            560,
        ]

    @pytest.mark.timeout(120)
    def test_get_specification_follows_the_extension_hint(self, strategy, monkeypatch):
        # every one-point extension of 012, by a new maximum: no pack suits it
        tiling = Tiling.from_string("0123_0132_0312_3012")

        def not_on_permpal(asked):
            assert asked == tiling
            raise InvalidOperationError("Can't find spec for one by one verified rule.")

        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(not_on_permpal),
        )
        with pytest.raises(InvalidOperationError):
            strategy.pack(tiling)
        specification = strategy.get_specification(tiling)
        # the partial placement of the topmost point, in a row of its own
        assert any(
            isinstance(rule.strategy, RequirementPlacementStrategy)
            and rule.strategy.direction == DIR_NORTH
            and rule.strategy.own_row
            and not rule.strategy.own_col
            for rule in specification.rules_dict.values()
        )
        # its monotone trees count nothing by size, but its generating function
        # counts the class
        basis = [obstruction.patt for obstruction in tiling.obstructions]
        assert taylor_expand(specification.get_genf(), 7) == [
            Av(basis).count(n) for n in range(8)
        ]

    def test_get_specification_asks_permpal_before_the_hints(
        self, strategy, monkeypatch
    ):
        def no_search(searcher, **kwargs):
            raise AssertionError("searched with the hints")

        tiling = Tiling.from_string("0123_1230_2301_3012")
        from_permpal = object()
        monkeypatch.setattr(TileScope, "auto_search", no_search)
        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(lambda asked: from_permpal if asked == tiling else None),
        )
        assert strategy.get_specification(tiling) is from_permpal

    def test_get_specification_searches_nothing_for_a_class_without_hints(
        self, strategy, monkeypatch
    ):
        # Av(1324) has no hint, and no pack suits it: PermPAL's error is raised at
        # once, with no search
        def no_search(searcher, **kwargs):
            raise AssertionError("searched for a class without hints")

        def not_on_permpal(tiling):
            raise InvalidOperationError("not on PermPAL")

        monkeypatch.setattr(TileScope, "auto_search", no_search)
        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(not_on_permpal),
        )
        with pytest.raises(InvalidOperationError, match="not on PermPAL"):
            strategy.get_specification(Tiling.from_string("0213"))

    def test_get_specification_searches_nothing_for_a_larger_requirement(
        self, strategy, monkeypatch
    ):
        # the hints are for the class of the obstructions; with 01 required, the
        # search would only run out of time
        def no_search(searcher, **kwargs):
            raise AssertionError("searched for a tiling that requires 01")

        def not_on_permpal(tiling):
            raise InvalidOperationError("not on PermPAL")

        monkeypatch.setattr(TileScope, "auto_search", no_search)
        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(not_on_permpal),
        )
        tiling = Tiling.from_string("0123_1230_2301_3012").add_single_cell_requirement(
            Perm((0, 1)), (0, 0)
        )
        with pytest.raises(InvalidOperationError, match="not on PermPAL"):
            strategy.get_specification(tiling)

    def test_get_specification_asks_nothing_for_two_requirement_lists(
        self, strategy, monkeypatch
    ):
        def no_permpal(tiling):
            raise AssertionError("asked PermPAL")

        monkeypatch.setattr(
            OneByOneVerificationStrategy, "_spec_from_permpal", staticmethod(no_permpal)
        )
        tiling = (
            Tiling.from_string("0123_1230_2301_3012")
            .add_single_cell_requirement(Perm((0, 1)), (0, 0))
            .add_single_cell_requirement(Perm((1, 0)), (0, 0))
        )
        assert len(tiling.requirements) == 2
        with pytest.raises(InvalidOperationError, match="Cannot get a specification"):
            strategy.get_specification(tiling)

    @pytest.mark.parametrize("error", [ExceededMaxtimeError, SpecificationNotFound])
    def test_get_specification_raises_permpals_error_if_the_hints_find_nothing(
        self, strategy, monkeypatch, error
    ):
        searches = []
        asked = []

        def no_specification(searcher, **kwargs):
            searches.append(kwargs)
            raise error("no specification")

        def not_on_permpal(tiling):
            asked.append(tiling)
            raise InvalidOperationError("not on PermPAL")

        monkeypatch.setattr(TileScope, "auto_search", no_specification)
        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(not_on_permpal),
        )
        tiling = Tiling.from_string("0123_1230_2301_3012")
        with pytest.raises(InvalidOperationError, match="not on PermPAL"):
            strategy.get_specification(tiling)
        assert searches == [
            {"max_expansion_time": OneByOneVerificationStrategy.HINT_SEARCH_SECONDS}
        ]
        # a later call asks PermPAL again, as before, but searches no more
        with pytest.raises(InvalidOperationError, match="not on PermPAL"):
            strategy.get_specification(tiling)
        assert asked == [tiling, tiling]
        assert len(searches) == 1

    def test_get_specification_of_av_1(self, strategy):
        # the tiling of Av(1) holds the empty permutation alone, and one-by-one
        # verification takes it
        tiling = Tiling(obstructions=[GriddedPerm.single_cell((0,), (0, 0))])
        assert strategy.verified(tiling)
        specification = strategy.get_specification(tiling)
        assert [specification.count_objects_of_size(n) for n in range(4)] == [
            1,
            0,
            0,
            0,
        ]

    @pytest.mark.timeout(120)
    def test_get_terms_of_a_positive_class_from_permpal(self, strategy, monkeypatch):
        # PermPAL's specification of Av(2413, 3142), which no pack suits, counts
        # the positive class by subtracting its complement, the tiling of Av(1)
        separable = Tiling.from_string("1302_2031")
        with pytest.raises(InvalidOperationError):
            strategy.pack(separable)
        positive = separable.insert_cell((0, 0))
        from_permpal = TileScope(
            separable, TileScopePack.point_placements()
        ).auto_search()
        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(lambda asked: from_permpal if asked == positive else None),
        )
        assert [strategy.get_terms(positive, n)[()] for n in range(6)] == [
            0,
            1,
            2,
            6,
            22,
            90,
        ]

    def test_get_specification_checks_permuta_only_where_permpal_fails(
        self, strategy, monkeypatch
    ):
        def no_check(basis, long_runnning=True):
            raise AssertionError("checked Permuta's enumeration strategies")

        monkeypatch.setattr("tilings.strategies.verification.find_strategies", no_check)
        # a pack suits Av(132, 4321)
        specification = strategy.get_specification(Tiling.from_string("132_4321"))
        assert [specification.count_objects_of_size(n) for n in range(5)] == [
            1,
            1,
            2,
            5,
            13,
        ]
        # PermPAL gives Av(1234, 2341, 3412, 4123)
        tiling = Tiling.from_string("0123_1230_2301_3012")
        from_permpal = object()
        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(lambda asked: from_permpal if asked == tiling else None),
        )
        assert strategy.get_specification(tiling) is from_permpal

    @staticmethod
    def basis_of(tiling):
        return [obstruction.patt for obstruction in tiling.obstructions]

    def test_known_enumerations(self):
        known = OneByOneVerificationStrategy._known_enumerations(
            self.basis_of(Tiling.from_string("1302_2031"))
        )
        assert [type(strategy).__name__ for strategy in known] == [
            "RdCdCoreStrategy",
            "FinitelyManySimplesStrategy",
        ]
        # the insertion encoding is left out, as pack follows it
        basis = self.basis_of(Tiling.from_string("012_1032"))
        assert InsertionEncodingStrategy(basis).applies()
        assert not OneByOneVerificationStrategy._known_enumerations(basis)

    def test_known_enumerations_of_degenerate_bases(self):
        # Permuta raises on these bases: none, the point's, the empty permutation's
        for basis in ([], [Perm((0,))], [Perm(())]):
            assert not OneByOneVerificationStrategy._known_enumerations(basis)
        # a pattern of two points is no longer degenerate
        assert "FinitelyManySimplesStrategy" in [
            type(strategy).__name__
            for strategy in OneByOneVerificationStrategy._known_enumerations(
                [Perm((0, 1))]
            )
        ]

    def test_known_enumerations_look_for_simples_in_short_patterns_only(
        self, monkeypatch
    ):
        asked = []

        def find_none(basis, long_runnning=True):
            asked.append((len(basis), long_runnning))
            return []

        monkeypatch.setattr(
            "tilings.strategies.verification.find_strategies", find_none
        )
        for patterns in ("0123_1230", "01234_1230"):
            OneByOneVerificationStrategy._known_enumerations(
                self.basis_of(Tiling.from_string(patterns))
            )
        assert asked == [(2, True), (2, False)]

    def test_get_specification_tries_the_hints_for_each_tiling(
        self, strategy, monkeypatch
    ):
        # one strategy serves every leaf of a search: the hints failing for one class
        # must not stop them for the next
        searched = []

        def no_specification(searcher, **kwargs):
            searched.append(searcher.start_class)
            raise SpecificationNotFound("no specification")

        def not_on_permpal(tiling):
            raise InvalidOperationError("not on PermPAL")

        monkeypatch.setattr(TileScope, "auto_search", no_specification)
        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(not_on_permpal),
        )
        tilings = [
            Tiling.from_string("0123_1230_2301_3012"),
            Tiling.from_string("0123_0132_0312_3012"),
        ]
        for tiling in tilings:
            with pytest.raises(InvalidOperationError, match="not on PermPAL"):
                strategy.get_specification(tiling)
        assert searched == tilings

    def test_get_specification_searches_nothing_for_a_tracked_tiling(
        self, strategy, monkeypatch
    ):
        # the rotational cut takes no assumption, so the search would be point
        # placements' alone; the base raised PermPAL's error at once
        def no_search(searcher, **kwargs):
            raise AssertionError("searched for a tracked tiling")

        def not_on_permpal(tiling):
            raise InvalidOperationError("not on PermPAL")

        monkeypatch.setattr(TileScope, "auto_search", no_search)
        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(not_on_permpal),
        )
        tiling = Tiling.from_string("0123_1230_2301_3012").add_assumption(
            TrackingAssumption.from_cells([(0, 0)])
        )
        assert strategy.verified(tiling)
        with pytest.raises(InvalidOperationError, match="not on PermPAL"):
            strategy.get_specification(tiling)

    def test_get_specification_logs_the_known_enumerations_when_the_hints_succeed(
        self, strategy, monkeypatch
    ):
        # no class with a hint and a known enumeration lacks a pack, so Permuta's
        # answer is stood in for: the log comes first, whatever the hints find
        logged = []
        from_hints = object()

        def not_on_permpal(tiling):
            raise InvalidOperationError("not on PermPAL")

        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(not_on_permpal),
        )
        monkeypatch.setattr(
            "tilings.strategies.verification.find_strategies",
            lambda basis, long_runnning=True: [FinitelyManySimplesStrategy(basis)],
        )
        monkeypatch.setattr(
            TileScope, "auto_search", lambda searcher, **kwargs: from_hints
        )
        monkeypatch.setattr(
            logger, "info", lambda message, *args: logged.append(message % args)
        )
        tiling = Tiling.from_string("0123_1230_2301_3012")
        assert strategy.get_specification(tiling) is from_hints
        assert [line for line in logged if " applies to " in line] == [
            "FinitelyManySimplesStrategy applies to Av(0123,1230,2301,3012), which no "
            "pack suits and PermPAL cannot give: "
            + FinitelyManySimplesStrategy.reference()
        ]

    def test_get_specification_logs_the_known_enumerations(self, strategy, monkeypatch):
        logged = []

        def no_specification(searcher, **kwargs):
            raise SpecificationNotFound("no specification")

        def not_on_permpal(tiling):
            raise InvalidOperationError("not on PermPAL")

        monkeypatch.setattr(TileScope, "auto_search", no_specification)
        monkeypatch.setattr(
            OneByOneVerificationStrategy,
            "_spec_from_permpal",
            staticmethod(not_on_permpal),
        )
        monkeypatch.setattr(
            logger, "info", lambda message, *args: logged.append(message % args)
        )
        # no pack suits Av(2413, 3142); a later call logs nothing more
        tiling = Tiling.from_string("1302_2031")
        for _ in range(2):
            with pytest.raises(InvalidOperationError, match="not on PermPAL"):
                strategy.get_specification(tiling)
        assert [line for line in logged if " applies to " in line] == [
            f"{known.__name__} applies to Av(1302,2031), which no pack suits and "
            f"PermPAL cannot give: {known.reference()}"
            for known in (RdCdCoreStrategy, FinitelyManySimplesStrategy)
        ]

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
