# pylint: disable=too-many-lines
from collections import Counter, defaultdict
from copy import deepcopy
from functools import reduce
from itertools import chain
from operator import mul
from typing import (
    Any,
    Callable,
    Dict,
    Iterable,
    Iterator,
    List,
    Optional,
    Sequence,
    Set,
    Tuple,
    cast,
)

import requests
from logzero import logger
from sympy import Dummy, Eq, Expr, Function, collect, degree, solve, sympify, var
from sympy.core.function import UndefinedFunction

from comb_spec_searcher import (
    AtomStrategy,
    CombinatorialClass,
    CombinatorialSpecification,
    StrategyPack,
    VerificationStrategy,
)
from comb_spec_searcher.exception import (
    ExceededMaxtimeError,
    InvalidOperationError,
    SpecificationNotFound,
    StrategyDoesNotApply,
)
from comb_spec_searcher.strategies import VerificationRule
from comb_spec_searcher.strategies.rule import AbstractRule, EquivalencePathRule
from comb_spec_searcher.typing import Objects, Terms
from permuta import Av, Perm
from permuta.enumeration_strategies import InsertionEncodingStrategy, find_strategies
from permuta.enumeration_strategies.abstract_strategy import EnumerationStrategy
from permuta.permutils import (
    is_insertion_encodable_maximum,
    is_insertion_encodable_rightmost,
    lex_min,
)
from tilings import GriddedPerm, Tiling
from tilings.algorithms import locally_factorable_shift
from tilings.algorithms.enumeration import (
    LocalEnumeration,
    MonotoneTreeEnumeration,
    check_points_are_tracked,
    track_points,
)
from tilings.assumptions import ComponentAssumption
from tilings.strategies import (
    DetectComponentsStrategy,
    FactorFactory,
    FactorInsertionFactory,
    RemoveRequirementFactory,
    RequirementCorroborationFactory,
    SymmetriesFactory,
)

from .abstract import BasisAwareVerificationStrategy

x = var("x")

__all__ = [
    "BasicVerificationStrategy",
    "OneByOneVerificationStrategy",
    "LocallyFactorableVerificationStrategy",
    "ElementaryVerificationStrategy",
    "LocalVerificationStrategy",
    "MonotoneTreeVerificationStrategy",
]


TileScopeVerificationStrategy = VerificationStrategy[Tiling, GriddedPerm]


class BasicVerificationStrategy(AtomStrategy):
    """
    TODO: can this be moved to the CSS atom strategy?
    """

    def get_terms(self, comb_class: CombinatorialClass, n: int) -> Terms:
        if not isinstance(comb_class, Tiling):
            raise NotImplementedError
        gp = next(comb_class.minimal_gridded_perms())
        if n == len(gp):
            parameters = tuple(
                assumption.get_value(gp) for assumption in comb_class.assumptions
            )
            return Counter([parameters])
        return Counter()

    def get_objects(self, comb_class: CombinatorialClass, n: int) -> Objects:
        if not isinstance(comb_class, Tiling):
            raise NotImplementedError
        res: Objects = defaultdict(list)
        gp = next(comb_class.minimal_gridded_perms())
        if n == len(gp):
            parameters = tuple(
                assumption.get_value(gp) for assumption in comb_class.assumptions
            )
            res[parameters].append(gp)
        return res

    @staticmethod
    def generate_objects_of_size(
        comb_class: CombinatorialClass, n: int, **parameters: int
    ) -> Iterator[GriddedPerm]:
        """
        Verification strategies must contain a method to generate the objects.
        """
        yield from comb_class.objects_of_size(n, **parameters)

    def random_sample_object_of_size(
        self, comb_class: CombinatorialClass, n: int, **parameters: int
    ) -> GriddedPerm:
        """
        Verification strategies must contain a method to sample the objects.
        """
        key = tuple(y for _, y in sorted(parameters.items()))
        if BasicVerificationStrategy().get_terms(comb_class, n).get(key):
            return cast(GriddedPerm, next(comb_class.objects_of_size(n, **parameters)))
        raise (
            NotImplementedError(
                "Verification strategy did not contain a method to sample the objects"
            )
        )

    def get_genf(
        self,
        comb_class: CombinatorialClass,
        funcs: Optional[Dict[CombinatorialClass, Function]] = None,
    ) -> Any:
        if not self.verified(comb_class):
            raise StrategyDoesNotApply("Can't find generating functon for non-atom.")
        if not isinstance(comb_class, Tiling):
            raise NotImplementedError
        cast(Tiling, comb_class)
        gp = next(comb_class.minimal_gridded_perms())
        expected = {"x": len(gp)}
        for assumption in comb_class.assumptions:
            expected[comb_class.get_assumption_parameter(assumption)] = (
                assumption.get_value(gp)
            )
        return reduce(mul, [var(k) ** n for k, n in expected.items()], 1)

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}()"


class OneByOneVerificationRule(VerificationRule[Tiling, GriddedPerm]):
    def get_equation(
        self,
        get_function: Callable[[Tiling], Function],
        funcs: Optional[Dict[Tiling, Function]] = None,
    ) -> Eq:
        if self.comb_class.assumptions:
            check_points_are_tracked(self.comb_class)
        # Find the minimal polynomial for the underlying class
        basis = [ob.patt for ob in self.comb_class.obstructions]
        basis_str = "_".join(map(str, lex_min(basis)))
        uri = f"https://permpal.com/perms/raw_data_json/basis/{basis_str}"
        request = requests.get(uri, timeout=10)
        if request.status_code == 404:
            return super().get_equation(get_function, funcs)
        min_poly = request.json()["min_poly_maple"]
        if min_poly is None:
            return Eq(
                get_function(self.comb_class),
                self.tiling_to_symbol_eq(self.comb_class),
            )
        min_poly = min_poly.replace("^", "**").replace("F(x)", "F")
        relation = sympify(min_poly.split("=", 1)[0])
        required = Dummy("required")
        eq = Eq(self.without_req_genf(self.comb_class), required)
        relation = relation.subs(solve(eq, var("F"), dict=True)[0])
        if self.comb_class.assumptions:
            relation = relation.subs(x, x * var("k_0"))
        lhs = get_function(self.comb_class)
        res = relation.subs(required, lhs).as_numer_denom()[0]
        # Pick the unique factor that contains F
        for factor in res.as_ordered_factors():
            if factor.atoms(Function):
                res = factor
        if degree(res, lhs) == 1:
            # solve for rational gf
            rhs = solve([Eq(res, 0)], lhs, dict=True)[0][lhs]
        else:
            # or add F to both sides
            rhs = collect(res + lhs, lhs)
        return Eq(lhs, rhs)

    def tiling_to_symbol_eq(self, tiling: Tiling) -> Any:
        """
        Find the equation for the tiling in terms of F_C's, where C are
        permutation classes.
        """
        if tiling.requirements:
            reqs = tiling.requirements[0]
            avoided = tiling.__class__(
                tiling.obstructions + reqs,
                tiling.requirements[1:],
                tiling.assumptions,
            )
            without = tiling.__class__(
                tiling.obstructions,
                tiling.requirements[1:],
                tiling.assumptions,
            )
            return self.tiling_to_symbol_eq(without) - self.tiling_to_symbol_eq(avoided)
        params = self.comb_class.extra_parameters
        x_var = x
        if params:
            assert len(params) == 1
            x_var *= var(params[0])
        basis = [ob.patt for ob in tiling.obstructions]
        one_based_basis = ",".join(("".join(str(i + 1) for i in b) for b in basis))
        return UndefinedFunction(f"F_Av({one_based_basis})")(x_var)

    @property
    def no_req_tiling(self) -> Tiling:
        return self.comb_class.__class__(
            self.comb_class.obstructions, tuple(), self.comb_class.assumptions
        )

    def without_req_genf(self, tiling: Tiling):
        """Use F for the unmarked series of the class without requirements."""
        base = self.no_req_tiling
        if tiling == base:
            return var("F")
        return LocalEnumeration(tiling.remove_assumptions()).get_genf(
            funcs={base.remove_assumptions(): var("F")}
        )


class OneByOneVerificationStrategy(BasisAwareVerificationStrategy):
    # How long get_specification searches with point placements and the hints, for a
    # class that no pack suits and that PermPAL cannot give.
    HINT_SEARCH_SECONDS = 60
    # Permuta's check for finitely many simple permutations builds an automaton from
    # the pin words of each pattern, and its cost grows fast with their length: about
    # a second at most where no pattern has more than four points, but 6 seconds for
    # Av(123456, 654321) and 36 for Av(1234567, 7654321). The known enumerations
    # ask for it only where no pattern is longer than this.
    _LONGEST_PATTERN_FOR_SIMPLES = 4

    def __init__(
        self,
        basis: Optional[Iterable[Perm]] = None,
        symmetry: bool = False,
        ignore_parent: bool = False,
    ):
        super().__init__(basis, symmetry, ignore_parent)
        self._spec: Dict[Tiling, CombinatorialSpecification] = {}
        # the tilings for which _spec_where_permpal_fails has logged the known
        # enumerations and tried the hints
        self._hints_tried: Set[Tiling] = set()

    @classmethod
    def _spec_from_permpal(cls, tiling: Tiling) -> CombinatorialSpecification:
        """
        Return the first of PermPAL's specifications of the tiling's class that
        loads, as it is saved or once its tilings are simplified.

        An `InvalidOperationError` is raised if PermPAL has none that does.
        """
        basis = [ob.patt for ob in tiling.obstructions]
        basis_str = "_".join(map(str, lex_min(basis)))
        uri = f"https://permpal.com/perms/raw_data_json/basis/{basis_str}"
        request = requests.get(uri, timeout=10)
        if request.status_code == 404:
            raise InvalidOperationError("Can't find spec for one by one verified rule.")
        failure = None
        for entry in request.json()["specs_and_eqs"]:
            for load in (cls._load_spec, cls._load_simplified_spec):
                try:
                    # Loading can empty the saved form, so each try has a copy
                    return load(deepcopy(entry["spec_json"]), tiling)
                # An older file can fail in many ways, as when a strategy is gone
                except Exception as error:  # pylint: disable=broad-exception-caught
                    failure = error
        raise InvalidOperationError(
            f"No spec of Av({basis_str}) from PermPAL loads."
        ) from failure

    @classmethod
    def _simplify_saved_tilings(cls, saved: Any) -> Any:
        """
        Return a copy of a saved specification with each of its tilings simplified.

        An older version may have saved a tiling without an obstruction that a new
        tiling infers from its requirements. The rules built today then have children
        that are not in the saved specification.

        A `StrategyDoesNotApply` is raised if a tiling loses a row or a column, as
        the saved strategies would then name the wrong cells.

        Examples:
            >>> tiling = Tiling(
            ...     [GriddedPerm((0, 1, 2), ((0, 0), (0, 0), (1, 1)))],
            ...     [[GriddedPerm((0,), ((1, 1),))]],
            ...     simplify=False,
            ... )
            >>> saved = {"root": tiling.to_jsonable(), "rules": []}
            >>> simplify = OneByOneVerificationStrategy._simplify_saved_tilings
            >>> [str(ob) for ob in tiling.obstructions if len(ob) > 1]
            ['012: (0, 0), (0, 0), (1, 1)']
            >>> root = Tiling.from_dict(simplify(saved)["root"])
            >>> [str(ob) for ob in root.obstructions if len(ob) > 1]
            ['01: (0, 0), (0, 0)']
        """
        if isinstance(saved, list):
            return [cls._simplify_saved_tilings(item) for item in saved]
        if not isinstance(saved, dict):
            return saved
        if saved.get("comb_class") != "Tiling":
            return {
                key: cls._simplify_saved_tilings(value) for key, value in saved.items()
            }
        tiling = Tiling.from_dict(saved)
        simplified = Tiling(
            tiling.obstructions, tiling.requirements, tiling.assumptions
        )
        if simplified.dimensions != tiling.dimensions:
            raise StrategyDoesNotApply("a saved tiling loses a row or a column")
        return simplified.to_jsonable()

    @classmethod
    def _load_simplified_spec(
        cls, spec_json: dict, tiling: Tiling
    ) -> CombinatorialSpecification:
        """
        Return the saved specification with its tilings simplified, and with the
        tiling's class as its root.

        A `StrategyDoesNotApply` is raised if the rules of a path no longer follow on
        from each other. They may not, as a tiling can separate further, for example,
        with an obstruction that it was saved without.
        """
        simplified = cls._simplify_saved_tilings(spec_json)
        paths, kept = [], {}
        for rule in map(AbstractRule.from_dict, simplified["rules"]):
            if isinstance(rule, EquivalencePathRule):
                paths.append(rule)
            else:
                kept[rule.comb_class] = rule
        for path in paths:
            for reached, rule in path.eqv_path_rules():
                if not cls._same_gridded_perms(reached, rule.comb_class):
                    raise StrategyDoesNotApply("the rules of a path do not meet")
        # Two saved tilings can become one, which then has the rules of both. A path is
        # kept if it leads to a tiling with a rule that is kept, so none leads back.
        size = 0
        while size < len(kept):
            size = len(kept)
            for path in paths:
                if path.children[0] in kept:
                    kept.setdefault(path.comb_class, path)
        root = Tiling.from_dict(simplified["root"])
        spec = CombinatorialSpecification(root, kept.values(), group_equiv=False)
        # Not grouped again, as its paths need not go through equal tilings
        return cls._lead_to_spec(tiling, spec, group_equiv=False)

    @staticmethod
    def _same_gridded_perms(tiling: Tiling, other: Tiling) -> bool:
        """
        Return True if the tilings have the same gridded permutations and assumptions,
        though their obstructions and requirements may differ.
        """
        obs = set(tiling.obstructions).symmetric_difference(other.obstructions)
        reqs = set(tiling.requirements).symmetric_difference(other.requirements)
        return (
            tiling.dimensions == other.dimensions
            and tiling.assumptions == other.assumptions
            and all(
                tiling.add_requirement(ob.patt, ob.pos).is_empty()
                and other.add_requirement(ob.patt, ob.pos).is_empty()
                for ob in obs
            )
            and all(
                tiling.add_obstructions(req_list).is_empty()
                and other.add_obstructions(req_list).is_empty()
                for req_list in reqs
            )
        )

    @classmethod
    def _load_spec(cls, spec_json: dict, tiling: Tiling) -> CombinatorialSpecification:
        """
        Return the saved specification, with the tiling's class as its root.
        """
        spec = cast(
            CombinatorialSpecification, CombinatorialSpecification.from_dict(spec_json)
        )
        return cls._lead_to_spec(tiling, spec)

    @staticmethod
    def _lead_to_spec(
        tiling: Tiling, spec: CombinatorialSpecification, group_equiv: bool = True
    ) -> CombinatorialSpecification:
        """
        Return the specification with the tiling's class as its root.

        If that takes one more rule, from the class to a symmetric one, the rules are
        grouped into paths again, unless `group_equiv` is False.
        """
        actual_class = Tiling(tiling.obstructions)
        if spec.root != actual_class:
            for strategy in SymmetriesFactory()(actual_class):
                rule = strategy(actual_class)
                if rule.children[0] == spec.root:
                    break
            else:
                raise InvalidOperationError("Error fixing sym in 1x1")
            rules = [rule] + list(spec.rules_dict.values())
            spec = CombinatorialSpecification(rule.comb_class, rules, group_equiv)
        assert spec.root == Tiling(tiling.obstructions)
        return spec

    def _spec_from_hints(
        self, comb_class: Tiling, basis: Sequence[Perm]
    ) -> Optional[CombinatorialSpecification[Tiling, GriddedPerm]]:
        """Return a specification of the 1x1 tiling, whose obstructions' patterns are
        the basis, from point placements and the strategies of the hints for its
        class (tilings.hints).

        Return None if the tiling has an assumption or requires more than a point, if
        no hint applies to its class, or if the search finds no specification within
        HINT_SEARCH_SECONDS.

        Examples:
            >>> strategy = OneByOneVerificationStrategy()
            >>> tiling = Tiling.from_string("0123_1230_2301_3012")
            >>> basis = [obstruction.patt for obstruction in tiling.obstructions]
            >>> specification = strategy._spec_from_hints(tiling, basis)
            >>> any(type(rule.strategy).__name__ == "RotationalCutStrategy"
            ...     for rule in specification.rules_dict.values())
            True
            >>> strategy._spec_from_hints(
            ...     tiling.add_single_cell_requirement(Perm((0, 1)), (0, 0)), basis
            ... ) is None
            True
            >>> strategy._spec_from_hints(
            ...     Tiling.from_string("0213"), [Perm((0, 2, 1, 3))]) is None
            True
        """
        # imported here, as in pack: both modules import tilings.strategies, and with
        # it this module
        # pylint: disable=import-outside-toplevel
        from tilings.hints import follow_hints, hints_for
        from tilings.tilescope import TileScope, TileScopePack

        # The hints are for the class of the obstructions, and the search is of the
        # tiling: they help the class and the positive class. The rotational cut takes
        # no assumption, and with a larger requirement the search runs out of time.
        point = GriddedPerm.point_perm((0, 0))
        if (
            comb_class.assumptions
            or comb_class.requirements not in ((), ((point,),))
            or not hints_for(basis)
        ):
            return None
        searcher = TileScope(
            comb_class, follow_hints(TileScopePack.point_placements(), basis)
        )
        try:
            return searcher.auto_search(max_expansion_time=self.HINT_SEARCH_SECONDS)
        except (ExceededMaxtimeError, SpecificationNotFound):
            return None

    @classmethod
    def _known_enumerations(cls, basis: Sequence[Perm]) -> List[EnumerationStrategy]:
        """Return the enumeration strategies of Permuta that apply to the class with
        the basis, except the insertion encoding, which pack follows.

        Such a class's enumeration is known, with a reference. Finitely many simple
        permutations are looked for only where no pattern of the basis has more than
        _LONGEST_PATTERN_FOR_SIMPLES points. A basis that is empty, or holds a
        pattern of fewer than two points, gets none: Permuta raises on it.

        Examples:
            >>> [type(strategy).__name__ for strategy in (
            ...     OneByOneVerificationStrategy._known_enumerations(
            ...         [Perm((1, 3, 0, 2)), Perm((2, 0, 3, 1))]))]
            ['RdCdCoreStrategy', 'FinitelyManySimplesStrategy']
            >>> OneByOneVerificationStrategy._known_enumerations([])
            []
        """
        if not basis or min(map(len, basis)) < 2:
            return []
        look_for_simples = max(map(len, basis)) <= cls._LONGEST_PATTERN_FOR_SIMPLES
        # look_for_simples goes by position: Permuta's keyword is spelled long_runnning
        strategies = find_strategies(basis, look_for_simples)
        return [
            strategy
            for strategy in strategies
            if not isinstance(strategy, InsertionEncodingStrategy)
        ]

    def _spec_where_permpal_fails(
        self, comb_class: Tiling
    ) -> Optional[CombinatorialSpecification[Tiling, GriddedPerm]]:
        """Return a specification of the 1x1 tiling, whose class no pack suits and
        PermPAL cannot give, from the hints for its class, or None.

        The first time it is asked for a tiling, it logs the enumeration strategies of
        Permuta that apply to the class, and then searches with the hints
        (_spec_from_hints). Asked again for the tiling, it returns None at once:
        get_specification keeps a specification it finds.

        Examples:
            >>> strategy = OneByOneVerificationStrategy()
            >>> tiling = Tiling.from_string("0123_1230_2301_3012")
            >>> strategy._spec_where_permpal_fails(tiling) is None
            False
            >>> strategy._spec_where_permpal_fails(tiling) is None
            True
        """
        if comb_class in self._hints_tried:
            return None
        self._hints_tried.add(comb_class)
        basis = [obstruction.patt for obstruction in comb_class.obstructions]
        for strategy in self._known_enumerations(basis):
            logger.info(
                "%s applies to %s, which no pack suits and PermPAL cannot give: %s",
                type(strategy).__name__,
                Av(basis),
                strategy.reference(),
            )
        return self._spec_from_hints(comb_class, basis)

    def get_specification(
        self, comb_class: Tiling
    ) -> CombinatorialSpecification[Tiling, GriddedPerm]:
        """Return a specification of the 1x1 tiling, from a search with its pack.

        If no pack suits its class, PermPAL is asked. If PermPAL has no specification
        of the class, or cannot be reached, get_specification logs the enumeration
        strategies of Permuta that apply to the class, and searches with point
        placements and the hints for the class (tilings.hints), for at most
        HINT_SEARCH_SECONDS. It logs and searches once for a tiling: if the search
        finds nothing, a later call raises PermPAL's error as soon as PermPAL fails
        again.

        Examples:
            >>> strategy = OneByOneVerificationStrategy()
            >>> tiling = Tiling.from_string("132_4321")
            >>> specification = strategy.get_specification(tiling)
            >>> [specification.count_objects_of_size(n) for n in range(7)]
            [1, 1, 2, 5, 13, 31, 66]
        """
        if comb_class not in self._spec:
            try:
                self._spec[comb_class] = super().get_specification(comb_class)
            except InvalidOperationError as e:
                if len(comb_class.requirements) > 1 or comb_class.dimensions != (1, 1):
                    raise e
                try:
                    self._spec[comb_class] = self._spec_from_permpal(comb_class)
                except (InvalidOperationError, requests.RequestException):
                    specification = self._spec_where_permpal_fails(comb_class)
                    if specification is None:
                        raise
                    self._spec[comb_class] = specification
        return self._spec[comb_class]

    @staticmethod
    def _complement(tiling: Tiling) -> Tiling:
        """
        Return the tiling that avoids the requirement of the given tiling.

        Examples:
            >>> tiling = Tiling.from_perms([Perm((0, 2, 1))], [[Perm((0, 1))]])
            >>> complement = OneByOneVerificationStrategy._complement(tiling)
            >>> complement == Tiling.from_string("01")
            True
        """
        assert len(tiling.requirements) == 1
        requirement = tiling.requirements[0]
        return tiling.remove_requirement(requirement).add_obstructions(requirement)

    def get_complement_spec(self, tiling: Tiling) -> CombinatorialSpecification:
        """
        Return the specification of the tiling that avoids the requirement of the
        given tiling.

        Examples:
            >>> tiling = Tiling.from_perms([Perm((0, 2, 1))], [[Perm((0, 1))]])
            >>> spec = OneByOneVerificationStrategy().get_complement_spec(tiling)
            >>> spec.root == Tiling.from_string("01")
            True
        """
        return self.get_specification(self._complement(tiling))

    def _spec_ignores_requirement(self, comb_class: Tiling) -> bool:
        """
        Return True if the specification leaves out the tiling's requirement, as
        those from PermPAL do. It then counts the tiling's complement as well.

        Examples:
            >>> tiling = Tiling.from_perms([Perm((0, 2, 1))], [[Perm((0, 1))]])
            >>> OneByOneVerificationStrategy()._spec_ignores_requirement(tiling)
            False
        """
        return (
            bool(comb_class.requirements)
            and self.get_specification(comb_class).root != comb_class
        )

    def _untracked(self, comb_class: Tiling) -> Tiling:
        """
        Return the tiling without its assumption, which must track its points.
        Raise a `StrategyDoesNotApply` if the tiling is not verified.

        Examples:
            >>> from tilings import TrackingAssumption
            >>> tiling = Tiling.from_string("021")
            >>> tracked = tiling.add_assumption(
            ...     TrackingAssumption.from_cells([(0, 0)])
            ... )
            >>> OneByOneVerificationStrategy()._untracked(tracked) == tiling
            True
        """
        if not self.verified(comb_class):
            raise StrategyDoesNotApply("tiling not 1x1 verified")
        check_points_are_tracked(comb_class)
        return comb_class.remove_assumptions()

    def pack(self, comb_class: Tiling) -> StrategyPack:
        if any(isinstance(ass, ComponentAssumption) for ass in comb_class.assumptions):
            return ComponentVerificationStrategy().pack(comb_class)
        # pylint: disable=import-outside-toplevel
        from tilings.tilescope import TileScopePack

        assert comb_class.dimensions == (1, 1)
        basis, _ = comb_class.cell_basis()[(0, 0)]
        if any(
            any(p.contains(patt) for patt in basis)
            for p in [
                Perm((0, 2, 1)),
                Perm((1, 2, 0)),
                Perm((1, 0, 2)),
                Perm((2, 0, 1)),
            ]
        ):
            # subclass of Av(231) or a symmetry, use point placements!
            return TileScopePack.point_and_row_and_col_placements().add_verification(
                BasicVerificationStrategy(), replace=True
            )
        if is_insertion_encodable_maximum(basis):
            return TileScopePack.regular_insertion_encoding(3)
        if is_insertion_encodable_rightmost(basis):
            return TileScopePack.regular_insertion_encoding(2)
        # if it is the class or positive class
        if not comb_class.requirements or (
            len(comb_class.requirements) == 1
            and len(comb_class.requirements[0]) == 1
            and len(comb_class.requirements[0][0]) <= 2
        ):
            if (
                (Perm((0, 1, 2)) in basis or Perm((2, 1, 0)) in basis)
                and all(len(p) <= 4 for p in basis)
                and len(basis) > 1
            ):
                # is a subclass of Av(123) avoiding patterns of length <= 4
                # experimentally showed that such clsses always terminates
                return TileScopePack.row_and_col_placements().add_basis(basis)
        raise InvalidOperationError(
            "Cannot get a specification for one by one verification for "
            f"subclass Av({basis})"
        )

    def __call__(
        self,
        comb_class: Tiling,
        children: Optional[Tuple[Tiling, ...]] = None,
    ) -> OneByOneVerificationRule:
        if children is None:
            children = self.decomposition_function(comb_class)
            if children is None:
                raise StrategyDoesNotApply("The combinatorial class is not verified")
        return OneByOneVerificationRule(self, comb_class, children)

    def verified(self, comb_class: Tiling) -> bool:
        if not comb_class.dimensions == (1, 1):
            return False
        if not self.basis:
            return True
        tiling_class = Av([ob.patt for ob in comb_class.obstructions])
        sym_classes = (Av(sym) for sym in self.symmetries)
        is_strict_subclass = any(
            tiling_class.is_subclass(cls) and cls != tiling_class for cls in sym_classes
        )
        return is_strict_subclass

    def get_genf(
        self, comb_class: Tiling, funcs: Optional[Dict[Tiling, Function]] = None
    ) -> Any:
        """
        Return the generating function of the tiling. If its points are tracked,
        `k_0` counts them. Of the functions in `funcs`, only those of tilings
        without assumptions are used.

        Examples:
            >>> from tilings import TrackingAssumption
            >>> tiling = Tiling.from_string("01").add_assumption(
            ...     TrackingAssumption.from_cells([(0, 0)])
            ... )
            >>> OneByOneVerificationStrategy().get_genf(tiling)
            -1/(k_0*x - 1)
        """
        if not self.verified(comb_class):
            raise StrategyDoesNotApply("tiling not 1x1 verified")
        if comb_class.assumptions:
            return track_points(self.get_genf(self._untracked(comb_class), funcs))
        if len(comb_class.obstructions) == 1 and comb_class.obstructions[0] in (
            GriddedPerm.single_cell((0, 1, 2), (0, 0)),
            GriddedPerm.single_cell((2, 1, 0), (0, 0)),
        ):
            return LocalEnumeration(comb_class).get_genf(funcs=funcs)
        try:
            genf = super().get_genf(comb_class, funcs)
        except InvalidOperationError:
            return LocalEnumeration(comb_class).get_genf(funcs=funcs)
        if self._spec_ignores_requirement(comb_class):
            genf -= self.get_genf(self._complement(comb_class), funcs)
        return genf

    def formal_step(self) -> str:
        return "tiling is a subclass of the original tiling"

    def get_terms(self, comb_class: Tiling, n: int) -> Terms:
        """
        Return the number of gridded permutations of size n on the tiling, under
        `()`, or under `(n,)` if its points are tracked.

        Examples:
            >>> from tilings import TrackingAssumption
            >>> tiling = Tiling.from_string("021").add_assumption(
            ...     TrackingAssumption.from_cells([(0, 0)])
            ... )
            >>> OneByOneVerificationStrategy().get_terms(tiling, 3)
            Counter({(3,): 5})
        """
        if comb_class.assumptions:
            terms = self.get_terms(self._untracked(comb_class), n)
            return Counter({(n,): terms[()]})
        terms = super().get_terms(comb_class, n)
        if self._spec_ignores_requirement(comb_class):
            complement_terms = self.get_complement_spec(comb_class).get_terms(n)
            terms = Counter({(): terms[()] - complement_terms[()]})
        return terms

    def get_objects(self, comb_class: Tiling, n: int) -> Objects:
        """
        Return the gridded permutations of size n on the tiling, under `()`, or
        under `(n,)` if its points are tracked.

        Examples:
            >>> from tilings import TrackingAssumption
            >>> tiling = Tiling.from_string("01").add_assumption(
            ...     TrackingAssumption.from_cells([(0, 0)])
            ... )
            >>> dict(OneByOneVerificationStrategy().get_objects(tiling, 2))
            {(2,): [GriddedPerm((1, 0), ((0, 0), (0, 0)))]}
        """
        if comb_class.assumptions:
            objects = self.get_objects(self._untracked(comb_class), n)
            return defaultdict(list, {(n,): objects[()]})
        objects = super().get_objects(comb_class, n)
        if self._spec_ignores_requirement(comb_class):
            complement_objects = self.get_complement_spec(comb_class).get_objects(n)
            avoiding = set(complement_objects[()])
            containing = [
                gridded_perm
                for gridded_perm in objects[()]
                if gridded_perm not in avoiding
            ]
            objects = defaultdict(list, {(): containing})
        return objects

    def random_sample_object_of_size(
        self, comb_class: Tiling, n: int, **parameters: int
    ) -> GriddedPerm:
        if comb_class.assumptions:
            check_points_are_tracked(comb_class)
            assert (
                len(comb_class.assumptions) == 1
                and parameters[
                    comb_class.get_assumption_parameter(comb_class.assumptions[0])
                ]
                == n
            )
        while True:
            # Rejection sampling
            gp = super().random_sample_object_of_size(
                Tiling(comb_class.obstructions), n
            )
            if gp in comb_class:
                return gp

    def __str__(self) -> str:
        if not self.basis:
            return "one by one verification"
        return f"One by one subclass of {Av(self.basis)}"


class ComponentVerificationStrategy(TileScopeVerificationStrategy):
    """Enumeration strategy for verifying 1x1s with component assumptions."""

    def pack(self, comb_class: Tiling) -> StrategyPack:
        raise InvalidOperationError("No pack for removing component assumption")

    def verified(self, comb_class: Tiling) -> bool:
        return comb_class.dimensions == (1, 1) and any(
            isinstance(ass, ComponentAssumption) for ass in comb_class.assumptions
        )

    def decomposition_function(
        self, comb_class: Tiling
    ) -> Optional[Tuple[Tiling, ...]]:
        """
        The rule as the root as children if one of the cell of the tiling is the root.
        """
        if self.verified(comb_class):
            return (comb_class.remove_assumptions(),)
        return None

    def shifts(
        self, comb_class: Tiling, children: Optional[Tuple[Tiling, ...]] = None
    ) -> Tuple[int, ...]:
        return (0,)

    def formal_step(self) -> str:
        return "component verified"

    def get_genf(
        self, comb_class: Tiling, funcs: Optional[Dict[Tiling, Function]] = None
    ) -> Expr:
        raise NotImplementedError(
            "Not implemented method to count objects for component verified"
        )

    def get_terms(self, comb_class: Tiling, n: int) -> Terms:
        raise NotImplementedError(
            "Not implemented method to count objects for component verified"
        )

    def generate_objects_of_size(
        self, comb_class: Tiling, n: int, **parameters: int
    ) -> Iterator[GriddedPerm]:
        raise NotImplementedError(
            "Not implemented method to generate objects for component verified tilings"
        )

    def random_sample_object_of_size(
        self, comb_class: Tiling, n: int, **parameters: int
    ) -> GriddedPerm:
        raise NotImplementedError(
            "Not implemented random sample for component verified tilings"
        )

    def __str__(self) -> str:
        return "component verification"

    @classmethod
    def from_dict(cls, d: dict) -> "ComponentVerificationStrategy":
        return cls(**d)


class LocallyFactorableVerificationStrategy(BasisAwareVerificationStrategy):
    """
    Verification strategy for a locally factorable tiling.

    A tiling is locally factorable if all its obstructions and requirements are
    locally factorable, i.e. each obstruction or requirement use at most one
    cell on each row and column. To be locally factorable, a tiling
    should not be equivalent to a 1x1 tiling.

    A locally factorable tiling can be describe with a specification with only subset
    verified tiling.
    """

    def pack(self, comb_class: Tiling) -> StrategyPack:
        return StrategyPack(
            name="LocallyFactorable",
            initial_strats=[
                FactorFactory(),
                RequirementCorroborationFactory(),
                DetectComponentsStrategy(),
            ],
            inferral_strats=[],
            expansion_strats=[[FactorInsertionFactory()], [RemoveRequirementFactory()]],
            ver_strats=[
                BasicVerificationStrategy(),
                OneByOneVerificationStrategy(
                    basis=self._basis, symmetry=self._symmetry
                ),
                ComponentVerificationStrategy(),
                InsertionEncodingVerificationStrategy(),
                MonotoneTreeVerificationStrategy(no_factors=True),
                LocalVerificationStrategy(no_factors=True),
            ],
        )

    @staticmethod
    def _pack_for_shift(comb_class: Tiling) -> StrategyPack:
        return StrategyPack(
            name="LocallyFactorable",
            initial_strats=[
                FactorFactory(),
                RequirementCorroborationFactory(),
                DetectComponentsStrategy(),
            ],
            inferral_strats=[],
            expansion_strats=[[FactorInsertionFactory()]],
            ver_strats=[
                BasicVerificationStrategy(),
                OneByOneVerificationStrategy(),
                ComponentVerificationStrategy(),
                InsertionEncodingVerificationStrategy(),
                MonotoneTreeVerificationStrategy(no_factors=True),
                LocalVerificationStrategy(no_factors=True),
            ],
        )

    @staticmethod
    def _locally_factorable_obstructions(tiling: Tiling):
        """
        Check if all the obstructions of the tiling are locally factorable.
        """
        return all(not ob.is_interleaving() for ob in tiling.obstructions)

    @staticmethod
    def _locally_factorable_requirements(tiling: Tiling):
        """
        Check if all the requirements of the tiling are locally factorable.
        """
        reqs = chain.from_iterable(tiling.requirements)
        return all(not r.is_interleaving() for r in reqs)

    def verified(self, comb_class: Tiling):
        return (
            not comb_class.dimensions == (1, 1)
            and self._locally_factorable_obstructions(comb_class)
            and self._locally_factorable_requirements(comb_class)
            and all(
                not isinstance(ass, ComponentAssumption)
                or (
                    len(ass.gps) == 1
                    and comb_class.only_cell_in_row_and_col(list(ass.cells)[0])
                )
                for ass in comb_class.assumptions
            )
        )

    def decomposition_function(
        self, comb_class: Tiling
    ) -> Optional[Tuple[Tiling, ...]]:
        """
        The rule as the root as children if one of the cell of the tiling is the root.
        """
        if self.verified(comb_class):
            if not self.basis:
                return ()
            pack = self._pack_for_shift(comb_class)
            sfs = locally_factorable_shift.shift_from_spec(
                comb_class, pack, self.symmetries
            )
            if sfs is not None:
                return (Tiling.from_perms(self.basis),)
            return ()
        return None

    def shifts(
        self, comb_class: Tiling, children: Optional[Tuple[Tiling, ...]] = None
    ) -> Tuple[int, ...]:
        if children is None:
            children = self.decomposition_function(comb_class)
            if children is None:
                raise StrategyDoesNotApply
        if not children:
            return ()
        pack = self._pack_for_shift(comb_class)
        shift = locally_factorable_shift.shift_from_spec(
            comb_class, pack, self.symmetries
        )
        assert shift is not None
        return (shift,)

    def formal_step(self) -> str:
        return "tiling is locally factorable"

    def __str__(self) -> str:
        return "locally factorable verification"


class ElementaryVerificationStrategy(LocallyFactorableVerificationStrategy):
    """
    Verification strategy for elementary tilings.

    A tiling is elementary if each active cell is on its own row and column.
    To be elementary, a tiling should not be equivalent to a 1x1
    tiling.

    By definition an elementary tiling is locally factorable.

    A elementary tiling can be describe with a specification with only one by one
    verified tiling.
    """

    def verified(self, comb_class: Tiling):
        return (
            comb_class.fully_isolated()
            and not comb_class.dimensions == (1, 1)
            and all(
                len(ass.gps) == 1
                for ass in comb_class.assumptions
                if isinstance(ass, ComponentAssumption)
            )
        )

    def formal_step(self) -> str:
        return "tiling is elementary verified"

    @classmethod
    def from_dict(cls, d: dict) -> "ElementaryVerificationStrategy":
        return cls(**d)

    def __str__(self) -> str:
        return "elementary verification"


class LocalVerificationStrategy(BasisAwareVerificationStrategy):
    """
    The local verified strategy.

    A tiling is local verified if every obstruction and every requirement is
    localized, i.e. in a single cell and the tiling is not 1x1.
    """

    def __init__(
        self,
        basis: Optional[Iterable[Perm]] = None,
        symmetry: bool = False,
        ignore_parent: bool = False,
        no_factors: bool = False,
    ):
        self.no_factors = no_factors
        super().__init__(basis, symmetry, ignore_parent)

    def pack(self, comb_class: Tiling) -> StrategyPack:
        try:
            return InsertionEncodingVerificationStrategy().pack(comb_class)
        except StrategyDoesNotApply:
            pass
        if self.no_factors:
            raise InvalidOperationError(
                f"Cannot get a simpler specification for\n{comb_class}"
            )
        return StrategyPack(
            initial_strats=[FactorFactory(), DetectComponentsStrategy()],
            inferral_strats=[],
            expansion_strats=[],
            ver_strats=[
                BasicVerificationStrategy(),
                OneByOneVerificationStrategy(self.basis, self._symmetry),
                ComponentVerificationStrategy(),
                InsertionEncodingVerificationStrategy(),
                MonotoneTreeVerificationStrategy(no_factors=True),
                LocalVerificationStrategy(self.basis, self._symmetry, no_factors=True),
            ],
            name="factor pack",
        )

    def verified(self, comb_class: Tiling) -> bool:
        return (
            comb_class.dimensions != (1, 1)
            and (not self.no_factors or len(comb_class.find_factors()) == 1)
            and LocalEnumeration(comb_class).verified()
            and all(
                not isinstance(ass, ComponentAssumption)
                or (
                    len(ass.gps) == 1
                    and comb_class.only_cell_in_row_and_col(list(ass.cells)[0])
                )
                for ass in comb_class.assumptions
            )
        )

    def formal_step(self) -> str:
        return "tiling is locally enumerable"

    @classmethod
    def from_dict(cls, d: dict) -> "LocalVerificationStrategy":
        return cls(**d)

    def get_genf(
        self, comb_class: Tiling, funcs: Optional[Dict[Tiling, Function]] = None
    ) -> Any:
        if not self.verified(comb_class):
            raise StrategyDoesNotApply("tiling not locally verified")
        if len(comb_class.obstructions) == 1 and comb_class.obstructions[0] in (
            GriddedPerm.single_cell((0, 1, 2), (0, 0)),
            GriddedPerm.single_cell((2, 1, 0), (0, 0)),
        ):
            return LocalEnumeration(comb_class).get_genf(funcs=funcs)
        try:
            return super().get_genf(comb_class, funcs)
        except InvalidOperationError:
            return LocalEnumeration(comb_class).get_genf(funcs=funcs)

    def get_terms(self, comb_class: Tiling, n: int) -> Terms:
        raise NotImplementedError(
            "Not implemented method to count objects for locally verified tilings"
        )

    def generate_objects_of_size(
        self, comb_class: Tiling, n: int, **parameters: int
    ) -> Iterator[GriddedPerm]:
        raise NotImplementedError(
            "Not implemented method to generate objects for locally verified tilings"
        )

    def random_sample_object_of_size(
        self, comb_class: Tiling, n: int, **parameters: int
    ) -> GriddedPerm:
        raise NotImplementedError(
            "Not implemented random sample for locally verified tilings"
        )

    def __str__(self) -> str:
        return "local verification"


class InsertionEncodingVerificationStrategy(TileScopeVerificationStrategy):
    """
    Verify all n x 1 and 1 x n tilings that have a regular insertion encoding.

    A verified tiling is counted, and sampled from, with the specification that
    the pack finds for it.

    Examples:
        >>> strategy = InsertionEncodingVerificationStrategy()
        >>> tiling = Tiling.from_string("132_312")
        >>> [strategy.get_terms(tiling, size)[()] for size in range(6)]
        [1, 1, 2, 4, 8, 16]
    """

    def __init__(self, ignore_parent: bool = False):
        super().__init__(ignore_parent=ignore_parent)
        self._specifications: Dict[Tiling, CombinatorialSpecification] = {}

    def __eq__(self, other: object) -> bool:
        # The specifications found so far do not tell two strategies apart.
        if not isinstance(other, InsertionEncodingVerificationStrategy):
            return NotImplemented
        return (
            self.__class__ == other.__class__
            and self.ignore_parent == other.ignore_parent
        )

    def pack(self, comb_class: Tiling) -> StrategyPack:
        # pylint: disable=import-outside-toplevel
        from tilings.strategy_pack import TileScopePack

        if self.has_rightmost_insertion_encoding(comb_class):
            pack = TileScopePack.regular_insertion_encoding(2)
        elif self.has_topmost_insertion_encoding(comb_class):
            pack = TileScopePack.regular_insertion_encoding(3)
        else:
            raise StrategyDoesNotApply(
                "tiling does not has a regular insertion encoding"
            )
        return pack.add_initial(DetectComponentsStrategy())

    def get_specification(
        self, comb_class: Tiling
    ) -> CombinatorialSpecification[Tiling, GriddedPerm]:
        """
        Return the specification that the pack finds for the tiling.

        It is kept, since counting asks for it again at every size.

        Examples:
            >>> strategy = InsertionEncodingVerificationStrategy()
            >>> tiling = Tiling.from_string("132_312")
            >>> specification = strategy.get_specification(tiling)
            >>> strategy.get_specification(tiling) is specification
            True
        """
        if comb_class not in self._specifications:
            self._specifications[comb_class] = super().get_specification(comb_class)
        return self._specifications[comb_class]

    @staticmethod
    def has_rightmost_insertion_encoding(tiling: Tiling) -> bool:
        return tiling.dimensions[0] == 1 and all(
            is_insertion_encodable_rightmost(basis)
            for basis, _ in tiling.cell_basis().values()
        )

    @staticmethod
    def has_topmost_insertion_encoding(tiling: Tiling) -> bool:
        return tiling.dimensions[1] == 1 and all(
            is_insertion_encodable_maximum(basis)
            for basis, _ in tiling.cell_basis().values()
        )

    def verified(self, comb_class: Tiling) -> bool:
        return self.has_rightmost_insertion_encoding(
            comb_class
        ) or self.has_topmost_insertion_encoding(comb_class)

    def formal_step(self) -> str:
        return "tiling has a regular insertion encoding"

    @classmethod
    def from_dict(cls, d: dict) -> "InsertionEncodingVerificationStrategy":
        return cls(**d)

    @staticmethod
    def _refuse_component_assumptions(tiling: Tiling) -> None:
        """
        Raise an error if the tiling has a component assumption.

        The search for a specification of such a tiling may never end.
        """
        if any(
            isinstance(assumption, ComponentAssumption)
            for assumption in tiling.assumptions
        ):
            raise NotImplementedError(
                "Not implemented counting or sampling for insertion encoding "
                "verified tilings with component assumptions"
            )

    def get_terms(self, comb_class: Tiling, n: int) -> Terms:
        """
        Return how many gridded permutations of size n the tiling has, by parameters.

        Examples:
            >>> strategy = InsertionEncodingVerificationStrategy()
            >>> strategy.get_terms(Tiling.from_string("132_312"), 4)
            Counter({(): 8})
        """
        self._refuse_component_assumptions(comb_class)
        return super().get_terms(comb_class, n)

    def random_sample_object_of_size(
        self, comb_class: Tiling, n: int, **parameters: int
    ) -> GriddedPerm:
        """
        Return a random gridded permutation of size n on the tiling.

        It is uniform among those with the given values of the parameters.

        Examples:
            >>> strategy = InsertionEncodingVerificationStrategy()
            >>> tiling = Tiling.from_string("132_312")
            >>> strategy.random_sample_object_of_size(tiling, 6) in tiling
            True
        """
        self._refuse_component_assumptions(comb_class)
        return super().random_sample_object_of_size(comb_class, n, **parameters)

    def __str__(self) -> str:
        return "insertion encoding verified"


class MonotoneTreeVerificationStrategy(TileScopeVerificationStrategy):
    """
    Verify all tiling that is a monotone tree.
    """

    def __init__(self, ignore_parent: bool = False, no_factors: bool = True):
        self.no_factors = no_factors
        super().__init__(ignore_parent=ignore_parent)

    def pack(self, comb_class: Tiling) -> StrategyPack:
        try:
            return InsertionEncodingVerificationStrategy().pack(comb_class)
        except StrategyDoesNotApply:
            pass
        if self.no_factors:
            raise InvalidOperationError("Cannot get a simpler specification")
        return StrategyPack(
            initial_strats=[FactorFactory()],
            inferral_strats=[],
            expansion_strats=[],
            ver_strats=[
                BasicVerificationStrategy(),
                OneByOneVerificationStrategy(),
                InsertionEncodingVerificationStrategy(),
                MonotoneTreeVerificationStrategy(no_factors=True),
            ],
            name="factor pack",
        )

    def verified(self, comb_class: Tiling) -> bool:
        return (
            not self.no_factors or len(comb_class.find_factors()) == 1
        ) and MonotoneTreeEnumeration(comb_class).verified()

    def formal_step(self) -> str:
        return "tiling is a monotone tree"

    @classmethod
    def from_dict(cls, d: dict) -> "MonotoneTreeVerificationStrategy":
        return cls(**d)

    def get_genf(
        self, comb_class: Tiling, funcs: Optional[Dict[Tiling, Function]] = None
    ) -> Any:
        if not self.verified(comb_class):
            raise StrategyDoesNotApply("tiling not locally verified")
        try:
            return super().get_genf(comb_class, funcs)
        except InvalidOperationError:
            return MonotoneTreeEnumeration(comb_class).get_genf(funcs=funcs)

    def get_terms(self, comb_class: Tiling, n: int) -> Terms:
        raise NotImplementedError(
            "Not implemented method to count objects for monotone tree "
            "verified tilings"
        )

    def generate_objects_of_size(
        self, comb_class: Tiling, n: int, **parameters: int
    ) -> Iterator[GriddedPerm]:
        raise NotImplementedError(
            "Not implemented method to generate objects for monotone tree "
            "verified tilings"
        )

    def random_sample_object_of_size(
        self, comb_class: Tiling, n: int, **parameters: int
    ) -> GriddedPerm:
        raise NotImplementedError(
            "Not implemented random sample for monotone tree verified tilings"
        )

    def __str__(self) -> str:
        return "monotone tree verification"
