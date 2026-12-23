"""
The specifications that one by one verification reads from PermPAL. The tests give
PermPAL's answers themselves, so that they do not depend on the site.
"""

import json
from types import SimpleNamespace

import pytest
import requests

from comb_spec_searcher import CombinatorialSpecification
from comb_spec_searcher.exception import InvalidOperationError, StrategyDoesNotApply
from comb_spec_searcher.utils import taylor_expand
from tilings import GriddedPerm, Tiling, TrackingAssumption
from tilings.strategies import BasicVerificationStrategy, OneByOneVerificationStrategy
from tilings.tilescope import TileScope, TileScopePack


def saved_specification(basis, pack):
    """
    Return the class's tiling and a specification of it, as it is saved.
    """
    tiling = Tiling.from_string(basis)
    pack = pack.add_verification(BasicVerificationStrategy(), replace=True)
    return tiling, TileScope(tiling, pack).auto_search().to_jsonable()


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
    if not isinstance(saved, (list, tuple)):
        return saved
    if is_cells and saved and isinstance(saved[0], int):
        column, row = saved
        return [column, row + 1 if row else 0]
    return [with_empty_row(item, is_cells) for item in saved]


def two_step_path(saved):
    """
    Return the two rules of the saved specification's first path of two.
    """
    paths = (rule.get("rules", []) for rule in saved["rules"])
    return next(rules for rules in paths if len(rules) == 2)


def assert_counts(tiling):
    strategy = OneByOneVerificationStrategy()
    for size in range(6):
        expected = sum(1 for _ in tiling.objects_of_size(size))
        assert strategy.get_terms(tiling, size)[()] == expected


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
    return saved_specification("0231_2031", TileScopePack.point_placements())


@pytest.mark.parametrize(
    "basis, pack, error",
    [
        (
            "0321_2301",
            TileScopePack.insertion_point_placements(),
            StrategyDoesNotApply,
        ),
        (
            "0231_1032_2130",
            TileScopePack.insertion_row_and_col_placements(),
            AssertionError,
        ),
    ],
)
def test_older_form(permpal, basis, pack, error):
    tiling, saved = saved_specification(basis, pack)
    older = older_form(saved)
    permpal(older)
    with pytest.raises(error):
        CombinatorialSpecification.from_dict(older)
    assert_counts(tiling)
    assert_counts(tiling.reverse())


def test_saved_form_comes_first(permpal, schroder):
    """
    A specification that loads as it is saved is not simplified, here with an
    obstruction that a new tiling would leave out.
    """
    tiling, saved = schroder
    implied = GriddedPerm.single_cell((1, 2, 0, 3, 4), (2, 1))
    second_rule = two_step_path(saved)[1]
    second_rule["comb_class"]["obstructions"].append(implied.to_jsonable())
    permpal(saved)
    spec = OneByOneVerificationStrategy().get_specification(tiling)
    assert json.dumps(spec.to_jsonable()) == json.dumps(saved)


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
    with pytest.raises(InvalidOperationError):
        OneByOneVerificationStrategy().get_specification(tiling)


def test_next_specification(permpal, schroder):
    tiling, saved = schroder
    permpal(dict(saved, rules=saved["rules"][1:]), saved)
    assert_counts(tiling)


@pytest.mark.parametrize("number", range(3))
def test_no_specification_loads(permpal, schroder, number):
    tiling, saved = schroder
    permpal(*[dict(saved, rules=saved["rules"][1:])] * number)
    with pytest.raises(InvalidOperationError, match="No spec of Av.0231_2031."):
        OneByOneVerificationStrategy().get_specification(tiling)


def test_generating_function_without_a_specification(permpal, schroder):
    """
    The generating function is PermPAL's if none of its specifications loads.
    """
    tiling, saved = schroder
    permpal(
        dict(saved, rules=saved["rules"][1:]),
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

    @pytest.mark.parametrize("cells", [[(0, 0), (0, 2)], [(0, 0), (2, 0)]])
    def test_empty_row_or_column(self, cells):
        tiling = Tiling(
            [GriddedPerm.single_cell((0, 1), cell) for cell in cells],
            remove_empty_rows_and_cols=False,
        )
        with pytest.raises(StrategyDoesNotApply, match="loses a row or a column"):
            self.simplify(tiling.to_jsonable())
