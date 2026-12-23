import abc
import json
from collections import Counter
from types import SimpleNamespace

import pytest
import requests
import sympy

from comb_spec_searcher import CombinatorialSpecification, StrategyPack
from comb_spec_searcher.exception import InvalidOperationError, StrategyDoesNotApply
from comb_spec_searcher.strategies import VerificationRule
from comb_spec_searcher.utils import taylor_expand
from permuta import Perm
from tilings import GriddedPerm, Tiling
from tilings.algorithms import LocalEnumeration
from tilings.assumptions import (
    SkewComponentAssumption,
    SumComponentAssumption,
    TrackingAssumption,
)
from tilings.strategies import (
    BasicVerificationStrategy,
    ElementaryVerificationStrategy,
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

    def test_subclass(self, strategy):
        """
        Check that if the strategy as a basis in only verify strict subclasses.
        """
        strategy = strategy.change_basis([Perm([0, 2, 1])], False)
        assert not strategy.verified(Tiling.from_string("123"))
        assert not strategy.verified(Tiling.from_string("1324"))
        assert not strategy.verified(Tiling.from_string("132"))
        assert strategy.verified(Tiling.from_string("132_1234"))


# Two classes that no pack of one by one verification suits. The second has the
# increasing permutations and those of Av(012).
SCHRODER = "0231_2031"
INCREASING_OR_AV_012 = "0132_0213_0231_0312_1023_1203_1230_2013_3012"


@pytest.fixture(scope="module")
def permpal_answers():
    """PermPAL's answer, as JSON, for each class that `permpal` has."""

    def spec_json(basis, length):
        pack = TileScopePack.point_placements(length)
        return TileScope(Tiling.from_string(basis), pack).auto_search().to_jsonable()

    catalan = "(1 - sqrt(1 - 4*x))/(2*x)"
    answers = {
        SCHRODER: {
            "specs_and_eqs": [{"spec_json": spec_json(SCHRODER, 1)}],
            "min_poly_maple": "F(x)^2+(x-3)*F(x)+2 = 0",
            "generating_function_sympy": "(3 - x - sqrt(x**2 - 6*x + 1))/2",
        },
        INCREASING_OR_AV_012: {
            "specs_and_eqs": [{"spec_json": spec_json(INCREASING_OR_AV_012, 3)}],
            "generating_function_sympy": f"{catalan} + x**3/(1 - x)",
        },
        "012": {
            "min_poly_maple": "x*F(x)^2-F(x)+1 = 0",
            "generating_function_sympy": catalan,
        },
        "01": {"generating_function_sympy": "1/(1 - x)"},
        "01_210": {"generating_function_sympy": "1 + x + x**2"},
    }
    return {basis: json.dumps(answer) for basis, answer in answers.items()}


@pytest.fixture
def permpal(monkeypatch, permpal_answers):
    """Answer in PermPAL's place, so that the test does not ask it."""

    def get(uri, **_):
        basis = uri.rsplit("/", 1)[-1]
        if basis not in permpal_answers:
            return SimpleNamespace(status_code=404)
        return SimpleNamespace(
            status_code=200, json=lambda: json.loads(permpal_answers[basis])
        )

    monkeypatch.setattr(requests, "get", get)


@pytest.mark.usefixtures("permpal")
class TestOneByOneCounting:
    """What one by one verification counts, against the gridded permutations."""

    SIZE = 5
    REQUIREMENTS = {
        "none": [],
        "a point": [[Perm((0,))]],
        "01": [[Perm((0, 1))]],
        "01 or 10": [[Perm((0, 1)), Perm((1, 0))]],
        "01 and 10": [[Perm((0, 1))], [Perm((1, 0))]],
        "012": [[Perm((0, 1, 2))]],
    }

    def one_by_one(self, basis, requirements="none", assumption=None):
        """The one by one tiling, with the assumption on all of its points."""
        return Tiling(
            Tiling.from_string(basis).obstructions,
            [
                [GriddedPerm.single_cell(patt, (0, 0)) for patt in requirement]
                for requirement in self.REQUIREMENTS[requirements]
            ],
            [assumption.from_cells([(0, 0)])] if assumption else [],
        )

    def coefficients(self, tiling):
        """The coefficient of each power of x in the tiling's generating function."""
        k_0 = sympy.Symbol("k_0")
        return [
            sum(
                number * k_0 ** sum(values)
                for values, number in tiling.get_terms(n).items()
            )
            for n in range(self.SIZE + 1)
        ]

    def assert_genf(self, genf, tiling):
        for coefficient, expected in zip(
            taylor_expand(genf, self.SIZE), self.coefficients(tiling), strict=True
        ):
            assert sympy.expand(coefficient - expected) == 0

    @staticmethod
    def with_values(objects):
        """Each gridded permutation with its value, as often as it is there."""
        return Counter((gp, values) for values, gps in objects.items() for gp in gps)

    def assert_counts(self, tiling):
        strategy = OneByOneVerificationStrategy()
        for n in range(self.SIZE + 1):
            assert strategy.get_terms(tiling, n) == tiling.get_terms(n)
            assert self.with_values(
                strategy.get_objects(tiling, n)
            ) == self.with_values(tiling.get_objects(n))
        self.assert_genf(strategy.get_genf(tiling), tiling)

    @pytest.mark.parametrize("assumption", [None, TrackingAssumption])
    @pytest.mark.parametrize("requirements", REQUIREMENTS)
    def test_class_with_a_pack(self, requirements, assumption):
        self.assert_counts(self.one_by_one("021", requirements, assumption))

    @pytest.mark.parametrize("assumption", [None, TrackingAssumption])
    @pytest.mark.parametrize("requirements", ["none", "a point", "01", "01 or 10"])
    @pytest.mark.parametrize("basis", [SCHRODER, "1302_1320"])
    def test_class_from_permpal(self, basis, requirements, assumption):
        """The second class is the reverse of the one that PermPAL has."""
        self.assert_counts(self.one_by_one(basis, requirements, assumption))

    @pytest.mark.parametrize("assumption", [None, TrackingAssumption])
    @pytest.mark.parametrize(
        "basis, requirements",
        [
            ("012", "none"),
            ("012", "a point"),
            ("210", "a point"),
            ("012", "01"),
            (SCHRODER, "01 and 10"),
            (INCREASING_OR_AV_012, "012"),
        ],
    )
    def test_generating_function_from_permpal(self, basis, requirements, assumption):
        tiling = self.one_by_one(basis, requirements, assumption)
        self.assert_genf(OneByOneVerificationStrategy().get_genf(tiling), tiling)
        self.assert_genf(LocalEnumeration(tiling).get_genf(), tiling)

    @pytest.mark.parametrize("assumption", [None, TrackingAssumption])
    @pytest.mark.parametrize("requirements", ["none", "a point", "01", "01 or 10"])
    def test_equation(self, requirements, assumption):
        tiling = self.one_by_one(SCHRODER, requirements, assumption)
        function = tiling.get_function(lambda _: 0)
        rule = OneByOneVerificationStrategy()(tiling)
        equation = rule.get_equation(lambda _: function)
        x = sympy.Symbol("x")
        counts = enumerate(self.coefficients(tiling))
        polynomial = sum(coefficient * x**n for n, coefficient in counts)
        difference = (equation.lhs - equation.rhs).subs(function, polynomial)
        for n in range(self.SIZE + 1):
            assert sympy.expand(difference).coeff(x, n) == 0

    @pytest.mark.parametrize(
        "assumptions",
        [
            [SumComponentAssumption.from_cells([(0, 0)])],
            [SkewComponentAssumption.from_cells([(0, 0)])],
            [
                TrackingAssumption.from_cells([(0, 0)]),
                TrackingAssumption([GriddedPerm.single_cell((0, 1), (0, 0))]),
            ],
        ],
        ids=["sum components", "skew components", "points and 01s"],
    )
    @pytest.mark.parametrize("basis", ["021", SCHRODER, "012"])
    def test_only_points_are_counted(self, basis, assumptions):
        tiling = self.one_by_one(basis, "a point").add_assumptions(assumptions)
        strategy = OneByOneVerificationStrategy()
        for compute in (
            lambda: strategy.get_terms(tiling, 3),
            lambda: strategy.get_objects(tiling, 3),
            lambda: strategy.random_sample_object_of_size(tiling, 3, k_0=3),
            lambda: strategy.get_genf(tiling),
            lambda: strategy(tiling).get_equation(None),
            lambda: LocalEnumeration(tiling).get_genf(),
        ):
            with pytest.raises(NotImplementedError, match="Only the points"):
                compute()

    @pytest.mark.parametrize("assumption", [TrackingAssumption, SumComponentAssumption])
    def test_not_verified(self, assumption):
        tiling = self.one_by_one("021", "none", assumption)
        strategy = OneByOneVerificationStrategy(basis=[Perm((0, 2, 1))])
        for compute in (
            lambda: strategy.get_terms(tiling, 3),
            lambda: strategy.get_objects(tiling, 3),
            lambda: strategy.get_genf(tiling),
        ):
            with pytest.raises(StrategyDoesNotApply):
                compute()

    def test_monotone_tree(self):
        """The function of a monotone tree starts from that of one of its cells."""
        tiling = Tiling(
            [
                GriddedPerm.single_cell((0, 2, 3, 1), (0, 0)),
                GriddedPerm.single_cell((2, 0, 3, 1), (0, 0)),
                GriddedPerm.single_cell((1, 0), (1, 0)),
            ],
            [[GriddedPerm.point_perm((0, 0))]],
        )
        self.assert_genf(MonotoneTreeVerificationStrategy().get_genf(tiling), tiling)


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
