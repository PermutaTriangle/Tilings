import itertools

import pytest

from comb_spec_searcher.class_db import ClassDB
from permuta import Perm
from tilings.assumptions import SkewComponentAssumption, TrackingAssumption
from tilings.griddedperm import GriddedPerm
from tilings.tilescope import TrackedClassDB
from tilings.tiling import Tiling


def test_tracked_classdb():
    tiling = Tiling(
        obstructions=(
            GriddedPerm((1, 0, 2), ((1, 0), (1, 0), (1, 0))),
            GriddedPerm((0, 2, 1, 3), ((0, 0), (0, 0), (0, 0), (0, 0))),
            GriddedPerm((0, 2, 1, 3), ((0, 0), (0, 0), (0, 0), (1, 0))),
            GriddedPerm((0, 2, 1, 3), ((0, 0), (0, 0), (1, 0), (1, 0))),
        ),
        requirements=(),
        assumptions=(
            SkewComponentAssumption((GriddedPerm((0,), ((1, 0),)),)),
            TrackingAssumption((GriddedPerm((0,), ((1, 0),)),)),
        ),
    )
    tracked_classdb = TrackedClassDB()
    tracked_classdb.add(tiling)
    new_tiling = tracked_classdb.get_class(0)
    assert tiling == new_tiling


@pytest.fixture
def not_empty():
    return Tiling.from_string("132")


@pytest.fixture
def empty():
    """No permutation of length at most two contains both 01 and 10."""
    tiling = Tiling.from_string("123_132_213_231_312_321")
    for patt in ((0, 1), (1, 0)):
        tiling = tiling.add_requirement(patt, ((0, 0), (0, 0)))
    return tiling


def tracked(tiling):
    return tiling.add_assumption(TrackingAssumption.from_cells([(0, 0)]))


def test_is_empty(empty, not_empty):
    tilings = [not_empty, tracked(not_empty), tracked(empty), empty]
    classdb = TrackedClassDB()
    # the labels of the tilings are not those of the tilings without assumptions
    assert [classdb.get_label(tiling) for tiling in tilings] == [0, 1, 2, 3]
    for tiling, label in zip(tilings, range(4)):
        assert classdb.is_empty(tiling, label) == tiling.is_empty()
        assert classdb.is_empty(tiling) == tiling.is_empty()


def test_is_empty_after_set_empty(not_empty):
    classdb = TrackedClassDB()
    label = classdb.get_label(tracked(not_empty))
    # the searcher sets this for what it knows without a check
    classdb.set_empty(label)
    assert classdb.is_empty(tracked(not_empty), label)
    assert classdb.is_empty(not_empty)


def test_is_empty_does_not_look_up_a_labelled_tiling(empty, not_empty, monkeypatch):
    classdb = TrackedClassDB()
    tilings = [tracked(not_empty), tracked(empty)]
    labels = [classdb.get_label(tiling) for tiling in tilings]

    def look_up(*_):
        raise AssertionError("the tiling was looked up")

    monkeypatch.setattr(ClassDB, "_compress", look_up)
    assert [
        classdb.is_empty(tiling, label) for tiling, label in zip(tilings, labels)
    ] == [False, True]
    with pytest.raises(AssertionError):
        classdb.is_empty(not_empty)


def test_is_empty_from_label_256_on():
    """The label of a tiling without assumptions is kept in bytes, two from 256 on."""
    patts = itertools.islice(Perm.of_length(6), 300)
    tilings = [Tiling([GriddedPerm.single_cell(patt, (0, 0))]) for patt in patts]
    classdb = TrackedClassDB()
    assert [classdb.get_label(tiling) for tiling in tilings] == list(range(300))
    for label, tiling in enumerate(tilings):
        classdb.set_empty(tiling, label > 255)
    for label, tiling in enumerate(tilings):
        assert classdb.is_empty(tiling, label) == (label > 255)


def test_is_empty_asks_a_tiling_once(empty, monkeypatch):
    classdb = TrackedClassDB()
    label = classdb.get_label(tracked(empty))
    assert classdb.is_empty(tracked(empty), label)
    # from here on, asking the tiling itself is an error
    monkeypatch.setattr(Tiling, "is_empty", None)
    assert classdb.is_empty(tracked(empty), label)
    assert classdb.is_empty(empty)
    classdb.set_empty(label, False)
    assert not classdb.is_empty(tracked(empty), label)
