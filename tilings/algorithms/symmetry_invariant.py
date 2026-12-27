from functools import lru_cache
from typing import TYPE_CHECKING, Dict, Tuple, Type

from ..assumptions import (
    SkewComponentAssumption,
    SumComponentAssumption,
    TrackingAssumption,
)
from ..griddedperm import GriddedPerm

if TYPE_CHECKING:
    from tilings import Tiling

# One number for each symmetric image of a tiling. Image 0 is the tiling itself, and
# reversing and inverting it in turn gives the other seven.
ImageNumbers = Tuple[int, ...]

# A tiling consists of sets of gridded permutations. These say what kind of set one is
# in each image. The kind only changes for a component assumption: reversing makes a
# sum component assumption a skew component assumption, and inverting does not.
OBSTRUCTIONS: ImageNumbers = (0,) * 8
REQUIREMENT_LIST: ImageNumbers = (1,) * 8
ASSUMPTION: ImageNumbers = (2,) * 8
COMPONENT_ASSUMPTION: Dict[Type[TrackingAssumption], ImageNumbers] = {
    SumComponentAssumption: (3, 4, 4, 3, 3, 4, 4, 3),
    SkewComponentAssumption: (4, 3, 3, 4, 4, 3, 3, 4),
}


def symmetry_invariant(tiling: "Tiling") -> int:
    """Return a number that a tiling shares with all its symmetric images.

    It is the smallest of the hashes of the eight images. An image of the tiling has
    the same eight images, in another order, and so the same number.

    No image is made: its hash is put together from the hashes of the images of the
    gridded permutations, which `image_hashes` remembers from one tiling to the next.

    Examples:
        >>> from tilings import Tiling
        >>> tiling = Tiling.from_string("0132").insert_cell((0, 0))
        >>> symmetry_invariant(tiling) == symmetry_invariant(tiling.rotate90())
        True
        >>> symmetry_invariant(tiling) == symmetry_invariant(tiling.empty_cell((0, 0)))
        False
    """
    # The dimensions come first: asking for them can add obstructions for empty cells.
    dimensions = tiling.dimensions
    kinds_and_sets = [(OBSTRUCTIONS, tiling.obstructions)]
    for requirement_list in tiling.requirements:
        kinds_and_sets.append((REQUIREMENT_LIST, requirement_list))
    for assumption in tiling.assumptions:
        kind = COMPONENT_ASSUMPTION.get(type(assumption), ASSUMPTION)
        kinds_and_sets.append((kind, assumption.gps))

    kinds_and_hashes = [
        (kind, [image_hashes(griddedperm, dimensions) for griddedperm in griddedperms])
        for kind, griddedperms in kinds_and_sets
    ]
    return min(
        hash(
            frozenset(
                (kind[image], frozenset([hashes[image] for hashes in all_hashes]))
                for kind, all_hashes in kinds_and_hashes
            )
        )
        for image in range(8)
    )


@lru_cache(maxsize=2**16)
def image_hashes(griddedperm: GriddedPerm, dimensions: Tuple[int, int]) -> ImageNumbers:
    """Return the hashes of the eight images of a gridded permutation on a grid.

    Examples:
        >>> point = GriddedPerm.point_perm((0, 0))
        >>> len(set(image_hashes(point, (1, 1))))
        1
        >>> len(set(image_hashes(point, (2, 2))))
        4
    """
    columns, rows = dimensions
    patt, pos = tuple(griddedperm.patt), griddedperm.pos
    hashes = []
    for _ in range(4):
        hashes.append(hash((patt, pos)))
        patt = patt[::-1]
        pos = tuple((columns - 1 - x, y) for x, y in reversed(pos))
        hashes.append(hash((patt, pos)))
        indices_by_value = sorted(range(len(patt)), key=patt.__getitem__)
        patt = tuple(indices_by_value)
        pos = tuple((pos[index][1], pos[index][0]) for index in indices_by_value)
        columns, rows = rows, columns
    return tuple(hashes)
