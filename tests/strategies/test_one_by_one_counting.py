"""
What one by one verification counts, against the gridded permutations on the tiling.
The tests answer in PermPAL's place, so that they do not depend on the site.
"""

import json
from collections import Counter
from types import SimpleNamespace

import pytest
import requests
import sympy

from comb_spec_searcher import CombinatorialSpecification
from comb_spec_searcher.exception import StrategyDoesNotApply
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
    InsertionEncodingVerificationStrategy,
    MonotoneTreeVerificationStrategy,
    OneByOneVerificationStrategy,
)
from tilings.strategies.obstruction_inferral import ObstructionInferralStrategy
from tilings.strategies.requirement_insertion import RequirementInsertionStrategy
from tilings.tilescope import TileScope, TileScopePack

# Two classes that no pack of one by one verification suits. The second has the
# increasing permutations and those of Av(012).
SCHRODER = "0231_2031"
INCREASING_OR_AV_012 = "0132_0213_0231_0312_1023_1203_1230_2013_3012"


def increasing_or_av_012():
    """
    Return a specification of INCREASING_OR_AV_012: a permutation of the class is
    increasing, or it has a descent and avoids 012.

    It is written out, since a search can also find others that are as small. When a
    slow moment lets it go on for longer, their tilings can be of classes for which
    `permpal` has no answer.
    """
    tiling = Tiling.from_string(INCREASING_OR_AV_012)
    insertion = RequirementInsertionStrategy([GriddedPerm.single_cell((1, 0), (0, 0))])
    increasing, others = insertion(tiling).children
    inferral = ObstructionInferralStrategy([GriddedPerm.single_cell((0, 1, 2), (0, 0))])
    rules = [
        insertion(tiling),
        InsertionEncodingVerificationStrategy()(increasing),
        inferral(others),
        OneByOneVerificationStrategy()(inferral(others).children[0]),
    ]
    return CombinatorialSpecification(tiling, rules)


@pytest.fixture(scope="module")
def permpal_answers():
    """
    What stands in for PermPAL's answer, as JSON, for each class that `permpal` has.

    The polynomials and the generating functions are PermPAL's, but for that of
    01_210, a finite class that PermPAL has no page for. The specifications are made
    here. PermPAL's own for INCREASING_OR_AV_012 has catalytic variables, so it gives
    no generating function.
    """
    schroder = TileScope(SCHRODER, TileScopePack.point_placements()).auto_search()
    rows = TileScopePack.row_and_col_placements(row_only=True)
    av_012 = TileScope("012", rows.make_fusion(tracked=True)).auto_search()
    catalan = "(1 - sqrt(1 - 4*x))/(2*x)"
    answers = {
        SCHRODER: {
            "specs_and_eqs": [{"spec_json": schroder.to_jsonable()}],
            "min_poly_maple": "F(x)^2+(x-3)*F(x)+2 = 0",
            "generating_function_sympy": "(3 - x - sqrt(x**2 - 6*x + 1))/2",
        },
        INCREASING_OR_AV_012: {
            "specs_and_eqs": [{"spec_json": increasing_or_av_012().to_jsonable()}],
            "generating_function_sympy": f"{catalan} + x**3/(1 - x)",
        },
        "012": {
            "specs_and_eqs": [{"spec_json": av_012.to_jsonable()}],
            "min_poly_maple": "x*F(x)^2-F(x)+1 = 0",
            "generating_function_sympy": catalan,
        },
        "012_021": {"min_poly_maple": "(2*x-1)*F(x)+1-x = 0"},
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
                [GriddedPerm.single_cell(pattern, (0, 0)) for pattern in requirement]
                for requirement in self.REQUIREMENTS[requirements]
            ],
            [assumption.from_cells([(0, 0)])] if assumption else [],
        )

    def coefficients(self, tiling):
        """The coefficient of each power of x, counted from the gridded permutations."""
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
        return Counter(
            (gridded_perm, values)
            for values, gridded_perms in objects.items()
            for gridded_perm in gridded_perms
        )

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
    @pytest.mark.parametrize("basis", [SCHRODER, "012_021"])
    def test_equation(self, basis, requirements, assumption):
        tiling = self.one_by_one(basis, requirements, assumption)
        function = tiling.get_function(lambda _: 0)
        rule = OneByOneVerificationStrategy()(tiling)
        equation = rule.get_equation(lambda _: function)
        x = sympy.Symbol("x")
        counts = enumerate(self.coefficients(tiling))
        polynomial = sum(coefficient * x**n for n, coefficient in counts)
        difference = (equation.lhs - equation.rhs).subs(function, polynomial)
        for coefficient in taylor_expand(difference, self.SIZE):
            assert sympy.expand(coefficient) == 0

    @pytest.mark.parametrize("basis", [SCHRODER, "012_021"])
    def test_form_of_the_equation(self, basis):
        """
        The equation is PermPAL's polynomial, solved for the function if it is rational.
        """
        x = sympy.Symbol("x")
        tiling = self.one_by_one(basis)
        function = tiling.get_function(lambda _: 0)
        expected = {
            SCHRODER: function**2 + (x - 2) * function + 2,
            "012_021": (1 - x) / (1 - 2 * x),
        }
        rule = OneByOneVerificationStrategy()(tiling)
        equation = rule.get_equation(lambda _: function)
        assert equation.lhs == function
        assert sympy.cancel(equation.rhs - expected[basis]) == 0

    @pytest.mark.parametrize(
        "assumptions",
        [
            [SumComponentAssumption.from_cells([(0, 0)])],
            [SkewComponentAssumption.from_cells([(0, 0)])],
            [
                TrackingAssumption.from_cells([(0, 0)]),
                TrackingAssumption([GriddedPerm.single_cell((0, 1), (0, 0))]),
            ],
            [TrackingAssumption([GriddedPerm.single_cell((0, 1), (0, 0))])],
            [
                SumComponentAssumption.from_cells([(0, 0)]),
                TrackingAssumption.from_cells([(0, 0)]),
            ],
        ],
        ids=[
            "sum components",
            "skew components",
            "points and 01s",
            "01s",
            "sum components and points",
        ],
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

    def test_known_functions(self):
        """A function given for a tiling is used for it, also for the complement."""
        x, k_0 = sympy.symbols("x k_0")
        F = sympy.Function("F")
        strategy = OneByOneVerificationStrategy()
        known = {self.one_by_one("012"): F(x)}
        tracked = self.one_by_one("012", "none", TrackingAssumption)
        assert strategy.get_genf(tracked, known) == F(k_0 * x)
        whole = strategy.get_genf(self.one_by_one(INCREASING_OR_AV_012))
        required = self.one_by_one(INCREASING_OR_AV_012, "012")
        assert sympy.simplify(strategy.get_genf(required, known) - whole + F(x)) == 0

    @pytest.mark.parametrize("basis", ["021", SCHRODER])
    def test_no_objects_of_another_value(self, basis):
        """A value that no object has gives an empty list, not an error."""
        strategy = OneByOneVerificationStrategy()
        tracked = self.one_by_one(basis, "01", TrackingAssumption)
        assert strategy.get_objects(tracked, 3)[(2,)] == []
        assert strategy.get_objects(tracked.remove_assumptions(), 3)[(3,)] == []

    @pytest.mark.parametrize("basis", ["021", SCHRODER])
    def test_random_sample(self, basis):
        """Of the two permutations of size 2, only 01 is on the tiling."""
        strategy = OneByOneVerificationStrategy()
        tiling = self.one_by_one(basis, "01")
        tracked = self.one_by_one(basis, "01", TrackingAssumption)
        for _ in range(10):
            sample = strategy.random_sample_object_of_size(tiling, 2)
            assert sample == GriddedPerm.single_cell((0, 1), (0, 0))
            assert strategy.random_sample_object_of_size(tracked, 2, k_0=2) == sample
        with pytest.raises(AssertionError):
            strategy.random_sample_object_of_size(tracked, 2, k_0=1)

    @pytest.mark.parametrize("assumption", [TrackingAssumption, SumComponentAssumption])
    def test_not_verified(self, assumption):
        tiling = self.one_by_one("021", "none", assumption)
        strategy = OneByOneVerificationStrategy(basis=[Perm((0, 2, 1))])
        for compute in (
            lambda: strategy.get_terms(tiling, 3),
            lambda: strategy.get_objects(tiling, 3),
            lambda: strategy.get_genf(tiling),
        ):
            with pytest.raises(StrategyDoesNotApply, match="not 1x1 verified"):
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
