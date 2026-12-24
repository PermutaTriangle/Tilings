"""
The specifications that one by one verification reads from PermPAL. The tests give
PermPAL's answers themselves, so that they do not depend on the site.
"""

import json
from functools import lru_cache
from types import SimpleNamespace

import pytest
import requests

from comb_spec_searcher import CombinatorialSpecification
from comb_spec_searcher.exception import InvalidOperationError, StrategyDoesNotApply
from comb_spec_searcher.strategies.rule import EquivalencePathRule
from comb_spec_searcher.utils import taylor_expand
from tilings import GriddedPerm, Tiling, TrackingAssumption
from tilings.algorithms.row_col_separation import _RowColSeparationSingleApplication
from tilings.strategies import (
    BasicVerificationStrategy,
    InsertionEncodingVerificationStrategy,
    OneByOneVerificationStrategy,
)
from tilings.strategies.obstruction_inferral import ObstructionInferralStrategy
from tilings.strategies.rearrange_assumption import RearrangeAssumptionStrategy
from tilings.strategies.row_and_col_separation import RowColumnSeparationStrategy
from tilings.strategies.symmetry import TilingComplement, TilingInverse, TilingReverse
from tilings.tilescope import TileScope, TileScopePack

PACKS = {
    "012_1032": TileScopePack.point_placements(),
    "0231_0321_2031_2301": TileScopePack.insertion_point_placements(),
    "0231_2031": TileScopePack.point_placements(),
    "0321_2301": TileScopePack.insertion_point_placements(),
}


@lru_cache(maxsize=None)
def found_specification(basis):
    """
    Return a smallest specification from the first level of the search that has one.

    An `auto_search` returns the smallest of those that it has the time to look at,
    so a slow machine can find another one.
    """
    pack = PACKS[basis].add_verification(BasicVerificationStrategy(), replace=True)
    searcher = TileScope(Tiling.from_string(basis), pack)
    while not searcher.has_specification():
        searcher.do_level()
    spec = searcher.get_specification(minimization_time_limit=0, smallest=True)
    return json.dumps(spec.to_jsonable())


def saved_specification(basis):
    """
    Return the class's tiling and a specification of it, as it is saved.
    """
    return Tiling.from_string(basis), json.loads(found_specification(basis))


def older_form(saved):
    """
    Return the saved specification without the obstructions that a new tiling
    infers from a requirement list of several gridded permutations.
    """
    if isinstance(saved, list):
        return [older_form(item) for item in saved]
    if not isinstance(saved, dict):
        return saved
    if saved.get("comb_class") != "Tiling":
        return {key: older_form(value) for key, value in saved.items()}
    tiling = Tiling.from_dict(saved)
    obstructions = list(tiling.obstructions)
    if any(len(requirement) > 1 for requirement in tiling.requirements):
        for ob in tiling.obstructions:
            others = [other for other in obstructions if other != ob]
            if len(ob) > 1 and Tiling(others, tiling.requirements) == tiling:
                obstructions = others
    return dict(saved, obstructions=[ob.to_jsonable() for ob in obstructions])


def with_empty_row(saved, is_cells=False):
    """
    Return the saved rule with an empty row above the lowest row of its tilings.
    """
    if isinstance(saved, dict):
        return {
            key: with_empty_row(value, key in ("pos", "partition"))
            for key, value in saved.items()
        }
    if not isinstance(saved, list):
        return saved
    if is_cells and saved and isinstance(saved[0], int):
        column, row = saved
        return [column, row + 1 if row else 0]
    return [with_empty_row(item, is_cells) for item in saved]


def two_step_path(saved, point=(1, 2)):
    """
    Return the two rules of the saved specification's path of two whose second tiling
    has its point in the given cell. The specifications used here have one such path,
    but the order of their rules can differ.
    """
    (path,) = (
        rule["rules"]
        for rule in saved["rules"]
        if len(rule.get("rules", [])) == 2
        and point in Tiling.from_dict(rule["rules"][1]["comb_class"]).point_cells
    )
    return path


def without_a_rule(saved):
    return dict(saved, rules=saved["rules"][1:])


def saved_with(tiling, rules):
    """
    Return a saved specification of the tiling that has the rules in the given order.
    """
    rules = [rule.to_jsonable() for rule in rules]
    return {"root": tiling.to_jsonable(), "rules": rules}


def load_simplified(tiling, saved):
    # pylint: disable-next=protected-access
    return OneByOneVerificationStrategy._load_simplified_spec(saved, tiling)


def loaded_specification(tiling):
    """
    Return the specification that PermPAL's answer gives for the tiling, as it would be
    saved.
    """
    spec = OneByOneVerificationStrategy().get_specification(tiling)
    return json.dumps(spec.to_jsonable())


def assert_counts(tiling):
    strategy = OneByOneVerificationStrategy()
    for size in range(6):
        expected = sum(1 for _ in tiling.objects_of_size(size))
        assert strategy.get_terms(tiling, size)[()] == expected


def assert_objects(tiling):
    strategy = OneByOneVerificationStrategy()
    for size in range(5):
        listed = strategy.get_objects(tiling, size)[()]
        assert sorted(listed) == sorted(tiling.objects_of_size(size))


@pytest.fixture(name="permpal")
def permpal_fixture(monkeypatch):
    """
    Return a function that sets the specifications in PermPAL's answers, and what
    else they hold.
    """

    def set_answer(*specifications, **others):
        entries = [{"spec_json": spec} for spec in specifications]
        answer = json.dumps({"specs_and_eqs": entries, **others})
        response = SimpleNamespace(status_code=200, json=lambda: json.loads(answer))
        monkeypatch.setattr(requests, "get", lambda uri, timeout: response)

    return set_answer


@pytest.fixture(name="schroder")
def schroder_fixture():
    """
    Return the tiling and a saved specification of a class that no pack suits.
    """
    return saved_specification("0231_2031")


@pytest.mark.parametrize(
    "basis, error",
    [("0321_2301", StrategyDoesNotApply), ("0231_0321_2031_2301", AssertionError)],
)
def test_older_form(permpal, basis, error):
    tiling, saved = saved_specification(basis)
    older = older_form(saved)
    permpal(older)
    with pytest.raises(error):
        CombinatorialSpecification.from_dict(older)
    assert_counts(tiling)
    assert_counts(tiling.reverse())


def test_path_whose_rules_no_longer_meet(permpal):
    """
    An older version can have separated two columns one after the other. Once
    simplified, the first tiling here separates both at once, and the next rule starts
    from a tiling with a column less.
    """
    tiling, saved = saved_specification("0231_0321_2031_2301")
    older = older_form(saved)
    path = two_step_path(older, (2, 1))
    whole = Tiling.from_dict(path[1]["comb_class"])
    half = _RowColSeparationSingleApplication(whole).separated_tiling()
    path.append(dict(path[1], comb_class=half.to_jsonable()))
    permpal(older, saved)
    assert_objects(tiling)
    permpal(older)
    with pytest.raises(InvalidOperationError) as raised:
        OneByOneVerificationStrategy().get_specification(tiling)
    assert "rules of a path do not meet" in str(raised.value.__cause__)


def test_symmetric_class_as_it_is_saved(permpal):
    """
    For a symmetric class, the rules of a specification that loads as it is saved are
    grouped into paths again, which leaves out the last rule of the path here, as it
    does not follow on from the others.
    """
    tiling, saved = saved_specification("0231_0321_2031_2301")
    path = two_step_path(saved, (2, 1))
    whole = Tiling.from_dict(older_form(path[1]["comb_class"]))
    half = _RowColSeparationSingleApplication(whole).separated_tiling()
    path.append(dict(path[1], comb_class=half.to_jsonable()))
    permpal(saved)
    assert_objects(tiling.reverse())


def test_path_through_another_class():
    """
    The two tilings that meet in the path have the same cell, but another class in it.
    """
    tiling, other = Tiling.from_string("0231_2031"), Tiling.from_string("01")
    reverse = TilingReverse()
    path = EquivalencePathRule([reverse(tiling), reverse(other.reverse())])
    leaf = InsertionEncodingVerificationStrategy()(other)
    with pytest.raises(StrategyDoesNotApply, match="rules of a path do not meet"):
        load_simplified(tiling, saved_with(tiling, [path, leaf]))


@pytest.mark.parametrize("broken_first", [False, True])
def test_break_before_the_last_rule_of_a_path(broken_first):
    """
    In one of the two paths here, the second rule does not follow on from the first,
    but the third does from the second. The other path is sound.
    """
    tiling, other = Tiling.from_string("0231_2031"), Tiling.from_string("01")
    reverse = TilingReverse()
    broken = EquivalencePathRule(
        [reverse(tiling), reverse(other.reverse()), reverse(other)]
    )
    sound = EquivalencePathRule([reverse(other)])
    paths = [broken, sound] if broken_first else [sound, broken]
    leaf = InsertionEncodingVerificationStrategy()(other.reverse())
    with pytest.raises(StrategyDoesNotApply, match="rules of a path do not meet"):
        load_simplified(tiling, saved_with(tiling, paths + [leaf]))


def test_chain_of_paths():
    """
    Each path leads to the tiling of the next one, and only the last path leads to a
    rule that is not a path.
    """
    tiling = Tiling.from_string("0231")
    rules = [TilingReverse()(tiling)]
    for symmetry in (TilingComplement(), TilingInverse()):
        rules.append(symmetry(rules[-1].children[0]))
    paths = [EquivalencePathRule([rule]) for rule in rules]
    leaf = OneByOneVerificationStrategy()(rules[-1].children[0])
    spec = load_simplified(tiling, saved_with(tiling, paths + [leaf]))
    assert spec.root == tiling
    assert spec.number_of_rules() == 4


def test_path_to_the_only_other_rule():
    tiling = Tiling.from_string("01")
    path = EquivalencePathRule([TilingReverse()(tiling)])
    leaf = InsertionEncodingVerificationStrategy()(tiling.reverse())
    spec = load_simplified(tiling, saved_with(tiling, [path, leaf]))
    assert spec.root == tiling
    assert spec.number_of_rules() == 2


def test_path_through_a_tiling_written_differently(permpal):
    """
    The second rule of the path here starts from a tiling with an obstruction more
    than the first one reaches, 021 in the cell (0, 1), which is implied though a new
    tiling does not infer it. The third rule leaves it out again.
    """
    tiling, saved = saved_specification("0321_2301")
    older = older_form(saved)
    whole = Tiling.from_dict(two_step_path(saved)[1]["comb_class"])
    longer = whole.add_obstruction((0, 2, 1), ((0, 1),) * 3)
    assert longer != whole
    separation = RowColumnSeparationStrategy()(longer)
    end, (longer_end,) = whole.row_and_column_separation(), separation.children
    implied = set(longer_end.obstructions) - set(end.obstructions)
    inferral = ObstructionInferralStrategy(implied)(end, (longer_end,))
    two_step_path(older)[1:] = [
        separation.to_jsonable(),
        inferral.to_reverse_rule(0).to_jsonable(),
    ]
    permpal(older)
    for symmetric_tiling in (tiling, tiling.reverse()):
        assert_counts(symmetric_tiling)
        assert_objects(symmetric_tiling)


@pytest.mark.parametrize("ends_a_path", [True, False])
def test_rule_from_a_tiling_to_itself(permpal, ends_a_path):
    """
    An older version can have a rule that infers an obstruction that a new tiling has
    from the start. It must not take the place of the tiling's own rule.
    """
    tiling, saved = saved_specification("0321_2301")
    older = older_form(saved)
    path = two_step_path(older)
    whole = Tiling.from_dict(two_step_path(saved)[1]["comb_class"])
    new = whole.row_and_column_separation()
    old = Tiling.from_dict(older_form(new.to_jsonable()))
    inferred = set(new.obstructions) - set(old.obstructions)
    assert inferred
    rule = ObstructionInferralStrategy(inferred)(old, (new,))
    if ends_a_path:
        path.append(rule.to_jsonable())
    else:
        older["rules"].append(EquivalencePathRule([rule]).to_jsonable())
    permpal(older)
    for symmetric_tiling in (tiling, tiling.reverse()):
        spec = OneByOneVerificationStrategy().get_specification(symmetric_tiling)
        assert all(rule.comb_class not in rule.children for rule in spec)
        assert_counts(symmetric_tiling)


@pytest.mark.parametrize("through_reverse", [False, True])
@pytest.mark.parametrize("leads_back_last", [False, True])
def test_paths_that_lead_back(permpal, through_reverse, leads_back_last):
    """
    A path can lead to a tiling that has a path of its own. An older version can have
    one from a tiling to the same with an obstruction inferred, and another on from
    that. Today the two tilings are one, and the path that leads back to it, or that
    leads to one that does, must not be taken.
    """
    tiling, saved = saved_specification("0321_2301")
    whole = Tiling.from_dict(two_step_path(saved)[1]["comb_class"])
    older = older_form(saved)
    path = two_step_path(older)
    old = Tiling.from_dict(path.pop()["comb_class"])
    inferred = set(whole.obstructions) - set(old.obstructions)
    assert inferred
    onwards = [RowColumnSeparationStrategy()(whole)]
    if through_reverse:
        back = [TilingReverse()(old), TilingReverse()(whole.reverse())]
    else:
        back = [ObstructionInferralStrategy(inferred)(old, (whole,))]
    for rule in onwards + back if leads_back_last else back + onwards:
        older["rules"].append(EquivalencePathRule([rule]).to_jsonable())
    permpal(older)
    for symmetric_tiling in (tiling, tiling.reverse()):
        assert_counts(symmetric_tiling)
        assert_objects(symmetric_tiling)


def test_first_that_loads_is_taken(permpal, schroder):
    """
    The first specification that loads as it is saved is not simplified, here with an
    obstruction that a new tiling would leave out.
    """
    tiling, saved = schroder
    first = json.loads(json.dumps(saved))
    implied = GriddedPerm.single_cell((1, 2, 0, 3, 4), (2, 1))
    second_rule = two_step_path(first)[1]
    second_rule["comb_class"]["obstructions"].append(implied.to_jsonable())
    permpal(first, saved)
    assert loaded_specification(tiling) == json.dumps(first)


def test_simplified_before_the_next_as_it_is_saved(permpal):
    """
    The first specification loads only once it is simplified, and is still taken before
    the second, which loads as it is saved.
    """
    tiling, saved = saved_specification("0231_0321_2031_2301")
    second = json.loads(json.dumps(saved))
    middle = two_step_path(second, (2, 1))[1]["comb_class"]
    longest = max(Tiling.from_dict(middle).obstructions, key=len)
    implied = GriddedPerm.single_cell((*longest.patt, len(longest)), longest.pos[0])
    middle["obstructions"].append(implied.to_jsonable())
    permpal(second)
    assert loaded_specification(tiling) == json.dumps(second)
    permpal(older_form(saved), second)
    assert loaded_specification(tiling) != json.dumps(second)


def test_path_through_an_empty_row(permpal, schroder):
    """
    The specification loads as it is saved, and is refused once its tilings are
    simplified.
    """
    tiling, saved = schroder
    path = two_step_path(saved)
    path[1] = with_empty_row(path[1])
    permpal(saved)
    assert_counts(tiling)
    with pytest.raises(StrategyDoesNotApply, match="loses a row or a column"):
        load_simplified(tiling, saved)


def test_empty_row_is_not_removed(permpal, schroder):
    """
    A saved strategy names cells by their place in the saved tiling. With the row
    removed, the two factors here would be the empty permutation and the class.
    """
    tiling, saved = schroder
    index = next(
        index
        for index, rule in enumerate(saved["rules"])
        if len(rule.get("strategy", {}).get("partition", [])) == 2
    )
    saved["rules"][index] = with_empty_row(saved["rules"][index])
    permpal(saved)
    with pytest.raises(InvalidOperationError) as raised:
        OneByOneVerificationStrategy().get_specification(tiling)
    assert "loses a row or a column" in str(raised.value.__cause__)


def without_anything(_):
    return {}


def that_is_missing(_):
    return None


def with_a_strategy_that_is_gone(saved):
    return json.loads(
        json.dumps(saved).replace("RequirementPlacementStrategy", "GoneStrategy")
    )


def of_another_class(_):
    return saved_specification("012_1032")[1]


def with_a_lost_assumption(saved):
    """
    Return the specification with a rule for a tiling whose cell (0, 0) is empty, but
    was not known to be. Simplified, the assumption that the rule takes apart is gone.
    """
    cells = [(0, 0), (0, 3), (1, 1), (2, 2), (3, 0)]
    whole = TrackingAssumption.from_cells([(0, 0), (0, 3)])
    part = TrackingAssumption.from_cells([(0, 3)])
    older = Tiling(
        [
            GriddedPerm.single_cell(patt, cell)
            for cell in cells
            for patt in ((0, 1), (1, 0))
        ]
        + [GriddedPerm((0, 1), ((0, 0), cell)) for cell in ((1, 1), (2, 2))],
        [[GriddedPerm((0,), (cell,)) for cell in ((1, 1), (2, 2))]],
        [whole, part],
        simplify=False,
    )
    rule = RearrangeAssumptionStrategy(whole, part)(older)
    return dict(saved, rules=saved["rules"] + [rule.to_jsonable()])


@pytest.mark.parametrize(
    "spoil",
    [
        without_a_rule,
        without_anything,
        that_is_missing,
        with_a_strategy_that_is_gone,
        of_another_class,
        with_a_lost_assumption,
    ],
)
def test_next_specification(permpal, schroder, spoil):
    tiling, saved = schroder
    permpal(spoil(saved))
    with pytest.raises(InvalidOperationError, match="No spec of Av.0231_2031."):
        OneByOneVerificationStrategy().get_specification(tiling)
    permpal(spoil(saved), saved)
    assert_counts(tiling)


def test_third_specification_simplified(permpal):
    tiling, saved = saved_specification("0231_0321_2031_2301")
    permpal(without_a_rule(saved), without_a_rule(saved), older_form(saved))
    assert_counts(tiling)


@pytest.mark.parametrize("number", range(3))
def test_no_specification_loads(permpal, schroder, number):
    tiling, saved = schroder
    permpal(*[without_a_rule(saved)] * number)
    with pytest.raises(
        InvalidOperationError, match="No spec of Av.0231_2031."
    ) as raised:
        OneByOneVerificationStrategy().get_specification(tiling)
    assert (raised.value.__cause__ is None) == (number == 0)


def test_generating_function_without_a_specification(permpal, schroder):
    """
    The generating function is PermPAL's if none of its specifications loads.
    """
    tiling, saved = schroder
    permpal(
        without_a_rule(saved),
        generating_function_sympy="(3 - x - sqrt(x**2 - 6*x + 1))/2",
    )
    genf = OneByOneVerificationStrategy().get_genf(tiling)
    assert taylor_expand(genf, 5) == [1, 1, 2, 6, 22, 90]


class TestSimplifySavedTilings:
    @staticmethod
    def simplify(saved):
        # pylint: disable-next=protected-access
        return OneByOneVerificationStrategy._simplify_saved_tilings(saved)

    def test_every_part_is_kept(self):
        tiling = Tiling(
            [
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((1, 0), ((1, 0), (1, 0))),
            ],
            [[GriddedPerm((0,), ((0, 0),)), GriddedPerm((0,), ((1, 0),))]],
            [TrackingAssumption.from_cells([(1, 0)])],
        )
        assert Tiling.from_dict(self.simplify(tiling.to_jsonable())) == tiling

    def test_two_assumptions_are_kept(self):
        tiling = Tiling(
            [
                GriddedPerm((0, 1), ((0, 0), (0, 0))),
                GriddedPerm((1, 0), ((1, 0), (1, 0))),
            ],
            [],
            [TrackingAssumption.from_cells([cell]) for cell in ((0, 0), (1, 0))],
        )
        assert Tiling.from_dict(self.simplify(tiling.to_jsonable())) == tiling

    @pytest.mark.parametrize("cells", [[(0, 0), (0, 2)], [(0, 0), (2, 0)]])
    def test_empty_row_or_column(self, cells):
        tiling = Tiling(
            [GriddedPerm.single_cell((0, 1), cell) for cell in cells],
            remove_empty_rows_and_cols=False,
        )
        with pytest.raises(StrategyDoesNotApply, match="loses a row or a column"):
            self.simplify(tiling.to_jsonable())


class TestSameGriddedPerms:
    """
    The tiling is of the decreasing permutations with at least three points.
    """

    tiling = Tiling.from_string("01").add_requirement((2, 1, 0), ((0, 0),) * 3)
    written_differently = Tiling(
        Tiling.from_string("021_102_120_201").obstructions,
        [
            [GriddedPerm.single_cell(patt, (0, 0)) for patt in patts]
            for patts in ([(1, 0)], [(0, 1), (2, 1, 0)])
        ],
    )

    @staticmethod
    def same_gridded_perms(tiling, other):
        strategy = OneByOneVerificationStrategy
        # pylint: disable-next=protected-access
        same = strategy._same_gridded_perms(tiling, other)
        # pylint: disable-next=protected-access
        assert strategy._same_gridded_perms(other, tiling) == same
        return same

    def test_written_differently(self):
        other = self.written_differently
        assert not set(self.tiling.obstructions) & set(other.obstructions)
        assert not set(self.tiling.requirements) & set(other.requirements)
        assert self.same_gridded_perms(self.tiling, other)

    def test_one_more_obstruction_or_requirement(self):
        longer = (4, 3, 2, 1, 0), ((0, 0),) * 5
        for other in (self.tiling, self.written_differently):
            avoiding = other.add_obstruction(*longer)
            containing = other.add_requirement(*longer)
            assert not self.same_gridded_perms(self.tiling, avoiding)
            assert not self.same_gridded_perms(self.tiling, containing)

    @pytest.mark.parametrize("cell", [(1, 0), (0, 1)])
    def test_one_more_column_or_row(self, cell):
        """
        The first cell has no 01, so that the crossing obstruction says nothing, and
        the second cell can have any points.
        """
        crossing = (0, 1, 2), ((0, 0), (0, 0), cell)
        larger = self.written_differently.add_obstruction(*crossing)
        assert larger.active_cells == {(0, 0), cell}
        assert not self.same_gridded_perms(self.tiling, larger)

    def test_assumptions(self):
        assumption = TrackingAssumption.from_cells([(0, 0)])
        tracked = self.tiling.add_assumption(assumption)
        other = self.written_differently.add_assumption(assumption)
        assert self.same_gridded_perms(tracked, other)
        assert not self.same_gridded_perms(self.tiling, other)

    def test_other_assumption(self):
        """
        Each side tracks one thing, or the points and one more thing.
        """
        points, inversions, longer = (
            self.tiling.add_assumption(
                TrackingAssumption([GriddedPerm.single_cell(patt, (0, 0))])
            )
            for patt in ((0,), (1, 0), (2, 1, 0))
        )
        assert not self.same_gridded_perms(points, inversions)
        both = [
            points.add_assumptions(other.assumptions) for other in (inversions, longer)
        ]
        assert all(len(tiling.assumptions) == 2 for tiling in both)
        assert not self.same_gridded_perms(*both)
