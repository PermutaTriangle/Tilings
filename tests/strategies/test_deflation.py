import pytest
import sympy

from comb_spec_searcher import CombinatorialSpecification
from comb_spec_searcher.exception import StrategyDoesNotApply
from permuta import Perm
from tilings import GriddedPerm, Tiling
from tilings.assumptions import SumComponentAssumption, TrackingAssumption
from tilings.strategies.deflation import (
    DeflationConstructor,
    DeflationFactory,
    DeflationStrategy,
)
from tilings.strategies.substitution import SubstitutionConstructor
from tilings.tilescope import TileScope, TileScopePack

# The length 3 patterns, as (pattern, sum_deflate), where the class avoiding the
# pattern is closed under the sum (sum_deflate) or under the skew sum (not).
CLOSED = [
    ((1, 2, 0), True),
    ((2, 0, 1), True),
    ((2, 1, 0), True),
    ((0, 1, 2), False),
    ((0, 2, 1), False),
    ((1, 0, 2), False),
]
NOT_CLOSED = [
    ((1, 2, 0), False),
    ((2, 0, 1), False),
    ((2, 1, 0), False),
    ((0, 1, 2), True),
    ((0, 2, 1), True),
    ((1, 0, 2), True),
]


def beside(patt, sum_deflate):
    """The cell (0, 0) avoiding patt, with an increasing cell to its right whose
    points may lie between its components in value, but within none."""
    between = (2, 0, 1) if sum_deflate else (0, 2, 1)
    return Tiling(
        obstructions=(
            GriddedPerm(patt, ((0, 0),) * 3),
            GriddedPerm((1, 0), ((1, 0),) * 2),
            GriddedPerm(between, ((0, 0), (0, 0), (1, 0))),
        )
    )


def in_column(patt, sum_deflate, below):
    """The cell avoiding patt, with an increasing cell above it, or below it, whose
    points may lie between its components in position, but within none."""
    cell, other = ((0, 1), (0, 0)) if below else ((0, 0), (0, 1))
    first, second = (1, 0) if sum_deflate else (0, 1)
    between = (first + 1, 0, second + 1) if below else (first, 2, second)
    return Tiling(
        obstructions=(
            GriddedPerm(patt, (cell,) * 3),
            GriddedPerm((1, 0), (other,) * 2),
            GriddedPerm(between, (cell, other, cell)),
        )
    )


def offered(tiling, tracked=True):
    return [repr(strategy) for strategy in DeflationFactory(tracked)(tiling)]


@pytest.mark.parametrize("patt, sum_deflate", CLOSED)
def test_closed_cell_is_offered_and_counts(patt, sum_deflate):
    tiling = beside(patt, sum_deflate)
    strategy = DeflationStrategy((0, 0), sum_deflate)
    assert DeflationFactory.closed(tiling, (0, 0), sum_deflate)
    assert repr(strategy) in offered(tiling)
    rule = strategy(tiling)
    assert isinstance(rule.constructor, DeflationConstructor)
    for n in range(8):
        assert rule.sanity_check(n)


@pytest.mark.parametrize("patt, sum_deflate", NOT_CLOSED)
def test_cell_not_closed_is_offered_but_not_counted(patt, sum_deflate):
    # still a decomposition, reinflated case by case on how the basis splits into
    # components, which the constructor does not count yet
    tiling = beside(patt, sum_deflate)
    strategy = DeflationStrategy((0, 0), sum_deflate)
    assert DeflationFactory.can_deflate(tiling, (0, 0), sum_deflate)
    assert not DeflationFactory.closed(tiling, (0, 0), sum_deflate)
    assert repr(strategy) in offered(tiling)
    assert repr(DeflationStrategy((0, 0), sum_deflate, False)) in offered(tiling, False)
    operation = "sum" if sum_deflate else "skew sum"
    with pytest.raises(NotImplementedError, match=f"not closed under the {operation}$"):
        strategy.constructor(tiling)
    # counted as if the class were closed, the deflation goes wrong
    deflated, block = strategy.decomposition_function(tiling)
    constructor = DeflationConstructor(tiling, deflated, "k_0", {})
    subterms = (deflated.get_terms, block.get_terms)
    assert any(
        constructor.get_terms(tiling.get_terms, subterms, n) != tiling.get_terms(n)
        for n in range(7)
    )


def test_increasing_cell_is_skew_deflated_but_not_counted():
    # the increasing cell, all of whose points lie below the Av(231) cell's, skew
    # deflated to at most one point, the one skew component it holds
    tiling = Tiling(
        obstructions=(
            GriddedPerm((1, 2, 0), ((0, 0),) * 3),
            GriddedPerm((1, 0), ((1, 0),) * 2),
            GriddedPerm((0, 1), ((0, 0), (1, 0))),
        )
    )
    assert sorted(offered(tiling)) == sorted(
        [
            repr(DeflationStrategy((0, 0), True)),
            repr(DeflationStrategy((0, 0), False)),
            repr(DeflationStrategy((1, 0), False)),
        ]
    )
    assert counts_as_the_tiling_does(tiling, (0, 0), True)
    for cell in ((0, 0), (1, 0)):
        with pytest.raises(NotImplementedError, match="not closed under the skew"):
            DeflationStrategy(cell, False).constructor(tiling)


@pytest.mark.parametrize(
    "patt, sum_deflate, below",
    [
        ((1, 2, 0), True, False),
        ((1, 2, 0), True, True),
        ((0, 2, 1), False, False),
        ((0, 2, 1), False, True),
    ],
)
def test_column_counts(patt, sum_deflate, below):
    tiling = in_column(patt, sum_deflate, below)
    cell = (0, 1) if below else (0, 0)
    assert repr(DeflationStrategy(cell, sum_deflate)) in offered(tiling)
    assert counts_as_the_tiling_does(tiling, cell, sum_deflate, 7)


def test_positive_cell_counts():
    tiling = beside((1, 2, 0), True).add_single_cell_requirement(Perm((0,)), (0, 0))
    strategy = DeflationStrategy((0, 0), True)
    assert repr(strategy) in offered(tiling)
    rule = strategy(tiling)
    assert rule.constructor.positive
    for n in range(8):
        assert rule.sanity_check(n)


def test_parameters_pass_through():
    tiling = beside((1, 2, 0), True).add_assumption(
        TrackingAssumption.from_cells([(1, 0)])
    )
    strategy = DeflationStrategy((0, 0), True)
    rule = strategy(tiling)
    deflated = rule.children[0]
    assert rule.strategy.extra_parameters(tiling, rule.children) == (
        {
            "k_0": deflated.get_assumption_parameter(
                TrackingAssumption.from_cells([(1, 0)])
            )
        },
        {},
    )
    for n in range(8):
        assert rule.sanity_check(n)


def test_cell_with_its_own_requirement_is_offered_but_not_counted():
    tiling = beside((1, 2, 0), True).add_single_cell_requirement(Perm((0, 1)), (0, 0))
    assert offered(tiling) == [repr(DeflationStrategy((0, 0), True))]
    with pytest.raises(NotImplementedError, match="a requirement of its own"):
        DeflationStrategy((0, 0), True).constructor(tiling)


def test_counted_cell_is_offered_but_not_counted():
    tiling = beside((1, 2, 0), True).add_assumption(
        TrackingAssumption.from_cells([(0, 0)])
    )
    assert offered(tiling) == [repr(DeflationStrategy((0, 0), True))]
    assert offered(tiling, False) == [repr(DeflationStrategy((0, 0), True, False))]
    with pytest.raises(NotImplementedError, match="a gridded permutation in the cell"):
        DeflationStrategy((0, 0), True).constructor(tiling)
    # the assumption would pass to the deflated child, whose cell's points are not
    # the parent's
    with pytest.raises(NotImplementedError, match="a gridded permutation in the cell"):
        DeflationStrategy((0, 0), True).extra_parameters(tiling)


def test_an_assumption_on_patterns_in_the_cell_is_not_counted():
    # counting the occurrences of 10 in the cell, not only its points
    tiling = beside((1, 2, 0), True).add_assumption(
        TrackingAssumption([GriddedPerm((1, 0), ((0, 0), (0, 0)))])
    )
    assert offered(tiling) == [repr(DeflationStrategy((0, 0), True))]
    with pytest.raises(NotImplementedError, match="a gridded permutation in the cell"):
        DeflationStrategy((0, 0), True).constructor(tiling)


def test_untracked_deflation_does_not_count():
    with pytest.raises(NotImplementedError):
        DeflationStrategy((0, 0), True, False).constructor(beside((1, 2, 0), True))


def test_equation():
    x = sympy.var("x")
    for tiling, positive in (
        (beside((1, 2, 0), True), False),
        (
            beside((1, 2, 0), True).add_single_cell_requirement(Perm((0,)), (0, 0)),
            True,
        ),
    ):
        rule = DeflationStrategy((0, 0), True)(tiling)
        deflated, block = rule.children
        parameter = deflated.extra_parameters[0]
        functions = {
            tiling: sympy.Function("F")(x),
            deflated: sympy.Function("G")(x, sympy.var(parameter)),
            block: sympy.Function("D")(x),
        }
        whole = functions[block] + 1 if positive else functions[block]
        expected = sympy.Function("G")(x, (1 - 1 / whole) / x)
        if positive:
            expected -= sympy.Function("G")(x, 0)
        assert rule.get_equation(functions.__getitem__) == sympy.Eq(
            functions[tiling], expected
        )


def test_series_is_the_indecomposables():
    rule = DeflationStrategy((0, 0), True)(beside((1, 2, 0), True))
    # Av(231): the sum indecomposables are counted by the Catalan numbers, shifted
    series = rule.constructor.series_coefficients
    assert series([1, 1, 2, 5, 14, 42, 132]) == [1, 1, 2, 5, 14, 42]
    # the empty class's only element is empty, and it has no indecomposable
    assert series([1, 0, 0]) == [0, 0]
    # a positive cell's class is given without its empty permutation
    assert series([0, 1, 2, 5]) == [1, 1, 2]
    assert series([1]) == []


def test_equiv_needs_the_maps():
    # the maps raise, so no bijection may pass through a substitution
    first = DeflationStrategy((0, 0), True)(beside((1, 2, 0), True)).constructor
    second = DeflationStrategy((0, 0), True)(beside((2, 1, 0), True)).constructor
    assert isinstance(first, SubstitutionConstructor)
    with pytest.raises(NotImplementedError, match="Required for bijections"):
        first.equiv(second)


def test_tracked_parameter_may_not_be_a_parents_image():
    tiling = beside((1, 2, 0), True)
    deflated = DeflationStrategy((0, 0), True).decomposition_function(tiling)[0]
    with pytest.raises(ValueError):
        DeflationConstructor(tiling, deflated, "k_0", {"k_0": "k_0"})


def test_specification_with_deflation_counts():
    # The deflation at the root, and the specifications that a search finds for
    # its two children. A search from the root may find one without a deflation.
    base = TileScopePack.point_placements().make_fusion(tracked=True)
    pack = TileScopePack(
        initial_strats=base.initial_strats,
        inferral_strats=base.inferral_strats,
        expansion_strats=base.expansion_strats,
        # verifications whose counting is implemented for these tilings
        ver_strats=[
            strategy
            for strategy in base.ver_strats
            if str(strategy) in ("verify atoms", "one by one verification")
        ],
        name="point placements, tracked fusion",
    )
    tiling = beside((1, 2, 0), True)
    rule = DeflationStrategy((0, 0), True)(tiling)
    rules = [rule]
    for child in rule.children:
        rules.extend(TileScope(child, pack).auto_search().rules_dict.values())
    spec = CombinatorialSpecification(tiling, rules)
    assert isinstance(spec.rules_dict[tiling].strategy, DeflationStrategy)
    assert [spec.count_objects_of_size(n) for n in range(9)] == [
        sum(tiling.get_terms(n).values()) for n in range(9)
    ]


def counts_as_the_tiling_does(tiling, cell, sum_deflate, largest=6):
    # the rule's own counts against the tiling's: Rule.sanity_check returns True where
    # counting raises NotImplementedError, as develop's stub constructor's does
    rule = DeflationStrategy(cell, sum_deflate)(tiling)
    deflated, block = rule.children
    subterms = (deflated.get_terms, block.get_terms)
    return all(
        rule.constructor.get_terms(tiling.get_terms, subterms, n) == tiling.get_terms(n)
        for n in range(largest + 1)
    )


OUTSIDE_THE_FACTORYS_CONDITIONS = [
    # the increasing cell's points may lie within the Av(231) cell's sum components
    Tiling(
        obstructions=(
            GriddedPerm((1, 2, 0), ((0, 0),) * 3),
            GriddedPerm((1, 0), ((1, 0),) * 2),
        )
    ),
    # a requirement crossing the cell with two points in it, which one component may
    # hold
    beside((1, 2, 0), True).add_requirement(Perm((0, 1, 2)), ((0, 0), (0, 0), (1, 0))),
    # the same in a list with a point of a third cell
    Tiling(
        obstructions=(
            GriddedPerm((1, 2, 0), ((0, 0),) * 3),
            GriddedPerm((1, 0), ((1, 0),) * 2),
            GriddedPerm((1, 0), ((2, 0),) * 2),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (1, 0))),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (2, 0))),
        ),
        requirements=(
            (
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (1, 0))),
                GriddedPerm((0,), ((2, 0),)),
            ),
        ),
    ),
]


@pytest.mark.parametrize("tiling", OUTSIDE_THE_FACTORYS_CONDITIONS)
def test_the_factory_offers_no_deflation_outside_its_conditions(tiling):
    assert offered(tiling) == []


@pytest.mark.parametrize("tiling", OUTSIDE_THE_FACTORYS_CONDITIONS)
def test_a_deflation_outside_the_factorys_conditions_is_refused(tiling):
    # counted, each of these goes wrong by size 4
    with pytest.raises((NotImplementedError, StrategyDoesNotApply)):
        DeflationStrategy((0, 0), True).constructor(tiling)


def test_a_class_with_one_decomposable_obstruction_among_others_is_not_closed():
    # Av(123, 231): 123 is sum decomposable, and 231 is not
    tiling = Tiling(
        obstructions=(
            GriddedPerm((1, 2, 0), ((0, 0),) * 3),
            GriddedPerm((0, 1, 2), ((0, 0),) * 3),
            GriddedPerm((1, 0), ((1, 0),) * 2),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (1, 0))),
        )
    )
    assert not DeflationFactory.closed(tiling, (0, 0), True)
    # a decomposition, so offered, but not counted
    assert offered(tiling) == [repr(DeflationStrategy((0, 0), True))]
    with pytest.raises(NotImplementedError, match="not closed under the sum"):
        DeflationStrategy((0, 0), True).constructor(tiling)


def test_the_constructor_leaves_out_nothing_by_default():
    tiling = beside((1, 2, 0), True)
    deflated, block = DeflationStrategy((0, 0), True).decomposition_function(tiling)
    parameter = deflated.get_assumption_parameter(
        TrackingAssumption.from_cells([(0, 0)])
    )
    constructor = DeflationConstructor(tiling, deflated, parameter, {})
    assert not constructor.positive
    subterms = (deflated.get_terms, block.get_terms)
    for n in range(6):
        assert constructor.get_terms(tiling.get_terms, subterms, n) == tiling.get_terms(
            n
        )


@pytest.mark.parametrize("positive", [False, True])
def test_equation_with_a_parameter_passed_through(positive):
    x, k_0 = sympy.var("x k_0")
    other_cell = TrackingAssumption.from_cells([(1, 0)])
    tiling = beside((1, 2, 0), True).add_assumption(other_cell)
    if positive:
        tiling = tiling.add_single_cell_requirement(Perm((0,)), (0, 0))
    rule = DeflationStrategy((0, 0), True)(tiling)
    deflated, block = rule.children
    # the parent's k_0 is the deflated child's k_1, and the child's k_0 is tracked
    assert tiling.get_assumption_parameter(other_cell) == "k_0"
    assert deflated.get_assumption_parameter(other_cell) == "k_1"
    assert rule.constructor.parameter == "k_0"
    child, block_function = sympy.Function("G"), sympy.Function("D")(x)
    functions = {
        tiling: sympy.Function("F")(x, k_0),
        deflated: child(x, *map(sympy.var, deflated.extra_parameters)),
        block: block_function,
    }
    whole = block_function + 1 if positive else block_function
    expected = child(x, (1 - 1 / whole) / x, k_0)
    if positive:
        expected -= child(x, 0, k_0)
    assert rule.get_equation(functions.__getitem__) == sympy.Eq(
        functions[tiling], expected
    )


@pytest.mark.parametrize("refused_by", ["its requirement", "can_deflate"])
def test_cells_after_a_refused_one_are_offered(refused_by, monkeypatch):
    # two Av(231) cells with an increasing cell between them, none of whose points
    # lies within a sum component of the other two; the middle cell is refused, by
    # the requirements' check or by can_deflate, and the factory meets it first, so
    # a factory that stopped at a refusal would offer none
    tiling = Tiling(
        obstructions=(
            GriddedPerm((1, 2, 0), ((0, 0),) * 3),
            GriddedPerm((1, 0), ((1, 0),) * 2),
            GriddedPerm((1, 2, 0), ((2, 0),) * 3),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (1, 0))),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (2, 0))),
            GriddedPerm((1, 2, 0), ((1, 0), (2, 0), (2, 0))),
            GriddedPerm((1, 2, 0), ((0, 0), (2, 0), (2, 0))),
        )
    )
    if refused_by == "its requirement":
        # two points in the middle cell and one beside it, which one component of a
        # deflated middle cell could hold
        tiling = tiling.add_requirement(Perm((0, 1, 2)), ((1, 0), (1, 0), (2, 0)))
        assert not DeflationFactory._can_deflate_requirements_and_assumptions(
            tiling, (1, 0)
        )
    else:
        assert DeflationFactory._can_deflate_requirements_and_assumptions(
            tiling, (1, 0)
        )
    # the active cells are a frozenset, whose order is no promise, so the factory is
    # given them as a tuple that puts the refused cell first
    cells = ((1, 0),) + tuple(sorted(tiling.active_cells - {(1, 0)}))
    with monkeypatch.context() as patched:
        patched.setattr(Tiling, "active_cells", property(lambda _: cells))
        offers = offered(tiling)
    assert sorted(offers) == [
        repr(DeflationStrategy((0, 0), True)),
        repr(DeflationStrategy((2, 0), True)),
    ]
    assert counts_as_the_tiling_does(tiling, (0, 0), True, 5)
    assert counts_as_the_tiling_does(tiling, (2, 0), True, 5)


def test_a_tiling_with_an_empty_cell():
    tiling = Tiling(
        obstructions=(
            GriddedPerm((1, 2, 0), ((0, 0),) * 3),
            GriddedPerm((1, 0), ((1, 0),) * 2),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (1, 0))),
            GriddedPerm((0,), ((0, 1),)),
            GriddedPerm((1, 0), ((1, 1),) * 2),
        )
    )
    assert GriddedPerm((0,), ((0, 1),)) in tiling.obstructions
    assert offered(tiling) == [repr(DeflationStrategy((0, 0), True))]


@pytest.mark.parametrize(
    "requirement",
    [
        [GriddedPerm((0,), ((1, 0),))],
        [GriddedPerm((0, 1), ((0, 0), (1, 0)))],
        # a list with a point of the cell's own and a point of the other cell
        [GriddedPerm((0,), ((0, 0),)), GriddedPerm((0,), ((1, 0),))],
    ],
)
def test_a_requirement_with_at_most_one_point_in_the_cell(requirement):
    tiling = beside((1, 2, 0), True).add_list_requirement(requirement)
    assert offered(tiling) == [repr(DeflationStrategy((0, 0), True))]
    assert counts_as_the_tiling_does(tiling, (0, 0), True)


def test_extra_parameters_without_children():
    tiling = beside((1, 2, 0), True).add_assumption(
        TrackingAssumption.from_cells([(1, 0)])
    )
    strategy = DeflationStrategy((0, 0), True)
    assert strategy.extra_parameters(tiling) == strategy.extra_parameters(
        tiling, strategy.decomposition_function(tiling)
    )


# Tilings outside the factory's conditions, each where one branch of `can_deflate` or of
# the requirements' check decides: a fault in that branch that the tests above let
# through offers the deflation, and but for the first, counts it wrongly.
OUTSIDE_IN_EACH_BRANCH = [
    # a cell alone in its row and column, which develop's factory does not deflate
    (
        (0, 0),
        Tiling(
            obstructions=(
                GriddedPerm((1, 2, 0), ((0, 0),) * 3),
                GriddedPerm((1, 0), ((1, 1),) * 2),
            )
        ),
    ),
    # the same, with 012 of two points in the cell and one in the cell on its diagonal:
    # an ascent within one component is no ascent of the deflated cell
    (
        (0, 0),
        Tiling(
            obstructions=(
                GriddedPerm((1, 2, 0), ((0, 0),) * 3),
                GriddedPerm((1, 0), ((1, 1),) * 2),
                GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (1, 1))),
            )
        ),
    ),
    # the same with 102, whose two points in the cell form a descent
    (
        (0, 0),
        Tiling(
            obstructions=(
                GriddedPerm((1, 2, 0), ((0, 0),) * 3),
                GriddedPerm((1, 0), ((1, 1),) * 2),
                GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (1, 1))),
            )
        ),
    ),
    # 0123 of three points in the cell and one in the cell beside it
    (
        (0, 0),
        beside((1, 2, 0), True).add_obstruction(
            Perm((0, 1, 2, 3)), ((0, 0), (0, 0), (0, 0), (1, 0))
        ),
    ),
    # the cell at (1, 0), kept apart from the cell to its left, not from the cell above
    # it in its column
    (
        (1, 0),
        Tiling(
            obstructions=(
                GriddedPerm((1, 2, 0), ((1, 0),) * 3),
                GriddedPerm((1, 0), ((0, 0),) * 2),
                GriddedPerm((1, 0), ((1, 1),) * 2),
                GriddedPerm((1, 2, 0), ((0, 0), (1, 0), (1, 0))),
            )
        ),
    ),
    # a requirement list of 01 in the cell, or 102 with two points in the cell, which
    # form a descent, so that neither implies the other
    (
        (0, 0),
        beside((1, 2, 0), True).add_list_requirement(
            [
                GriddedPerm((0, 1), ((0, 0),) * 2),
                GriddedPerm((1, 0, 2), ((0, 0), (0, 0), (1, 0))),
            ]
        ),
    ),
    # a descent of two points in the cell and a point of the cell beside it below both,
    # not between them, so that it keeps nothing apart
    (
        (0, 0),
        Tiling(
            obstructions=(
                GriddedPerm((1, 2, 0), ((0, 0),) * 3),
                GriddedPerm((1, 0), ((1, 0),) * 2),
                GriddedPerm((2, 1, 0), ((0, 0), (0, 0), (1, 0))),
            )
        ),
    ),
    # the cell at (1, 1), with a descent of two points in it and a point of the cell to
    # its left below both, not between them, and a cell in row 0
    (
        (1, 1),
        Tiling(
            obstructions=(
                GriddedPerm((1, 2, 0), ((1, 1),) * 3),
                GriddedPerm((1, 0), ((0, 1),) * 2),
                GriddedPerm((1, 0), ((2, 0),) * 2),
                GriddedPerm((0, 2, 1), ((0, 1), (1, 1), (1, 1))),
            )
        ),
    ),
]


@pytest.mark.parametrize("cell, tiling", OUTSIDE_IN_EACH_BRANCH)
def test_each_branch_of_the_factorys_conditions_refuses(cell, tiling):
    assert repr(DeflationStrategy(cell, True)) not in offered(tiling)
    with pytest.raises((NotImplementedError, StrategyDoesNotApply)):
        DeflationStrategy(cell, True).constructor(tiling)


def test_a_tiling_with_an_empty_cell_counts():
    # the constructor asks `closed`, which reads every obstruction of the tiling, the
    # empty cell's point among them
    tiling = Tiling(
        obstructions=(
            GriddedPerm((1, 2, 0), ((0, 0),) * 3),
            GriddedPerm((1, 0), ((1, 0),) * 2),
            GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (1, 0))),
            GriddedPerm((0,), ((0, 1),)),
            GriddedPerm((1, 0), ((1, 1),) * 2),
        )
    )
    assert counts_as_the_tiling_does(tiling, (0, 0), True)


def test_a_component_assumption_on_another_cell_counts():
    # the deflated child keeps the assumption, as extra_parameters maps it
    tiling = beside((1, 2, 0), True).add_assumption(
        SumComponentAssumption.from_cells([(1, 0)])
    )
    assert counts_as_the_tiling_does(tiling, (0, 0), True)
