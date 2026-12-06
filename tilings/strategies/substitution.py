"""A constructor that sets a child's tracked variable to a power series."""

import abc
from collections import Counter, defaultdict
from functools import reduce
from operator import mul
from typing import Callable, Dict, Iterator, List, Optional, Tuple

import sympy

from comb_spec_searcher import Constructor
from comb_spec_searcher.typing import (
    Parameters,
    RelianceProfile,
    SubObjects,
    SubRecs,
    SubSamplers,
    SubTerms,
    Terms,
)
from tilings import GriddedPerm, Tiling

__all__ = ["SubstitutionConstructor"]


class SubstitutionConstructor(Constructor[Tiling, GriddedPerm], abc.ABC):
    """Count a parent as its first child with a tracked variable set to a series.

    The rule has two children: a tiling whose parameter ``parameter`` counts its
    tracked points, and a class whose generating function D(x) gives a power
    series A(x), by the subclass's ``series`` and ``series_function``. The parent's
    generating function is the first child's with the tracked variable set to
    A(x), F(x) = G(x, A(x)), so that each tracked point stands for a choice that
    A(x) counts. With ``positive``, the first child's objects with no tracked point
    are left out: F(x) = G(x, A(x)) - G(x, 0). The parent's other parameters map
    to the first child's as ``extra_parameters`` says, as in a Cartesian product.
    Counting is implemented, and generation and random sampling are not.

    Examples:
        >>> from tilings.strategies.deflation import DeflationStrategy
        >>> tiling = Tiling(obstructions=(
        ...     GriddedPerm((1, 2, 0), ((0, 0),) * 3),
        ...     GriddedPerm((1, 0), ((1, 0),) * 2),
        ...     GriddedPerm((2, 0, 1), ((0, 0), (0, 0), (1, 0))),
        ... ))
        >>> rule = DeflationStrategy((0, 0), True)(tiling)
        >>> isinstance(rule.constructor, SubstitutionConstructor)
        True
        >>> rule.sanity_check(4)
        True
    """

    def __init__(
        self,
        parent: Tiling,
        child: Tiling,
        parameter: str,
        extra_parameters: Dict[str, str],
        positive: bool = False,
    ):
        if parameter in extra_parameters.values():
            raise ValueError(
                f"the tracked parameter {parameter} is a parent parameter's image"
            )
        self.parameter = parameter
        self.extra_parameters = dict(extra_parameters)
        self.positive = positive
        self.tracked_index = child.extra_parameters.index(parameter)
        # each child parameter, with the parent parameters that map to it
        self.parent_parameters: Dict[str, List[str]] = defaultdict(list)
        for parent_parameter, child_parameter in self.extra_parameters.items():
            self.parent_parameters[child_parameter].append(parent_parameter)
        self.child_parameters = child.extra_parameters
        self.children_param_map = self.build_param_map(
            tuple(
                tuple(
                    map(
                        parent.extra_parameters.index,
                        self.parent_parameters.get(child_parameter, ()),
                    )
                )
                for child_parameter in child.extra_parameters
            ),
            len(parent.extra_parameters),
        )

    @abc.abstractmethod
    def series(self, block_terms: List[int]) -> List[int]:
        """Return the coefficients of A(x) of degree 0 to n - 1.

        ``block_terms`` holds D(x)'s coefficients of degree 0 to n. The parent's
        terms of size n need no more of A(x), since each tracked point is one of
        the first child's points.
        """

    @abc.abstractmethod
    def series_function(self, block: sympy.Expr) -> sympy.Expr:
        """Return A(x) as an expression in D(x), which ``block`` is."""

    def get_equation(
        self, lhs_func: sympy.Function, rhs_funcs: Tuple[sympy.Function, ...]
    ) -> sympy.Eq:
        child, block = rhs_funcs
        renamed = {
            sympy.var(child_parameter): reduce(
                mul,
                map(sympy.var, self.parent_parameters.get(child_parameter, ())),
                sympy.Integer(1),
            )
            for child_parameter in self.child_parameters
            if child_parameter != self.parameter
        }
        tracked = sympy.var(self.parameter)
        rhs = child.subs(
            {**renamed, tracked: self.series_function(block)}, simultaneous=True
        )
        if self.positive:
            rhs -= child.subs({**renamed, tracked: 0}, simultaneous=True)
        return sympy.Eq(lhs_func, rhs)

    def reliance_profile(self, n: int, **parameters: int) -> RelianceProfile:
        raise NotImplementedError("a substitution has no reliance profile")

    def get_terms(
        self, parent_terms: Callable[[int], Terms], subterms: SubTerms, n: int
    ) -> Terms:
        """Return the parent's terms of size n.

        A first child's object of size m with j tracked points adds to the parent's
        terms of size n the coefficient of x^(n - m) in A(x)^j.
        """
        child_terms, block_terms = subterms
        coefficients = self.series(
            [sum(block_terms(size).values()) for size in range(n + 1)]
        )
        powers: List[List[int]] = [[int(degree == 0) for degree in range(n)]]

        def coefficient(tracked: int, degree: int) -> int:
            if tracked == 0:
                return int(degree == 0)
            while len(powers) <= tracked:
                previous = powers[-1]
                powers.append(
                    [
                        sum(
                            previous[low] * coefficients[high - low]
                            for low in range(high + 1)
                        )
                        for high in range(n)
                    ]
                )
            return powers[tracked][degree]

        new_terms: Terms = Counter()
        for size in range(n + 1):
            for param, value in child_terms(size).items():
                tracked = param[self.tracked_index]
                if self.positive and tracked == 0:
                    continue
                factor = coefficient(tracked, n - size)
                if factor:
                    new_terms[self.children_param_map(param)] += value * factor
        return new_terms

    def get_sub_objects(
        self, subobjs: SubObjects, n: int
    ) -> Iterator[Tuple[Parameters, Tuple[List[Optional[GriddedPerm]], ...]]]:
        raise NotImplementedError("a substitution generates no objects yet")

    def random_sample_sub_objects(
        self,
        parent_count: int,
        subsamplers: SubSamplers,
        subrecs: SubRecs,
        n: int,
        **parameters: int,
    ) -> Tuple[Optional[GriddedPerm], ...]:
        raise NotImplementedError("a substitution samples no objects yet")

    def equiv(
        self, other: "Constructor", data: Optional[object] = None
    ) -> Tuple[bool, Optional[object]]:
        return (
            isinstance(other, type(self))
            and self.positive == other.positive
            and self.extra_params_equiv(
                (self.extra_parameters,), (other.extra_parameters,)
            ),
            None,
        )
