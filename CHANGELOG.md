# Changelog
All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](http://keepachangelog.com/en/1.0.0/)
and this project adheres to [Semantic Versioning](http://semver.org/spec/v2.0.0.html).


## [Unreleased]
### Added
- The rotational cut. A class closed under rotation, where a rotation is the
  cyclic shift that moves a permutation's first entry to its end (not
  `Perm.rotate`), or closed under the same shift of its values, has n times as many
  permutations of length n as its cut has of length n - 1. Its min cut is the
  permutations p for which the class has 1 followed by p raised by one, and its max
  cut those for which it has p followed by a new maximum. `RotationalCutFactory`
  and `RotationalCutStrategy` give the rule from the class to each cut, a
  `RotationalCutRule` with the `RotationalCutConstructor`, and
  `tilings.strategies.rotation` has `is_rotationally_stable`, `rotation_kind`,
  `min_cut`, `max_cut` and `max_cut_differs`.
- `TileScopePack.add_rotational_cuts`, which adds `RotationalCutFactory` to a pack,
  and the flag `--rotational-cuts` of `tilescope spec`, which does the same.
- `tilings.hints`: `hints_for(basis)` gives the hints (`Hint`) for a class, a
  property that makes a simpler class, or a change to the pack, likely to help.
  The first is a class closed under rotation, for which it names the class to
  search for instead: the cut, cut again while it is closed under rotation.
  `tilescope spec` tells the user of the hints that the pack it runs does not
  follow.
- The hint `one-point extension`: a class whose basis is every one-point
  extension of a basis B, every way of adding a new maximum, or minimum, leftmost
  or rightmost point, to its patterns, has n times as many permutations of length
  n as Av(B) has of length n - 1. The hint names the class to search for instead,
  Av(B), reduced again while it is such an extension.
- `tilings.hints.one_point_extensions(pattern, direction)`, which makes a
  pattern's one-point extensions; `find_one_point_extension(basis)`, which finds
  the direction and the basis B of which a basis is every one-point extension, as
  a `OnePointExtension(direction, reduced_basis)`;
  `find_one_point_extension_chain(basis)`, which reduces it again while it is
  one, as a list of such steps; and `extension_placement_arguments(chain)`, the
  directions and length that `add_extension_placement` takes for the hint.
- `TileScopePack.add_extension_placement(directions, length)`, which adds a
  partial placement of the point furthest in the directions and obstruction
  inferral to the length, turning such a class into that point and Av(B), and
  the flag `-x`/`--extension-placement` of `tilescope spec`, which adds them for
  the class's chain. The placement places the points of point requirements, so
  the flag warns of a pack that inserts none into the class's tiling, such as
  `row_and_col_placements`.
- `KnuthSlideFactory(max_width=3, *, one_line_only=False, slide_rows=True)` and
  `KnuthSlideStrategy(start, width, of_rows=False)`, the Knuth slide: an
  equivalence that reverses a block of 2 to `max_width` adjacent columns with the
  same rows of active cells, and, unless `slide_rows` is False, a block of
  adjacent rows too; columns always slide. With `one_line_only`, a block of
  columns lies in one row of cells, and a block of rows in one column of cells.
  The points in the block are rearranged so that their values in every window,
  the rows that an obstruction's points in the block span, keep their Knuth
  class, and every run, a stretch of adjacent columns of the block, takes the RSK
  shape of its mirror image. Its rules have forward and backward maps. No
  built-in pack has the slide: it is added with
  `pack = pack.add_initial(KnuthSlideFactory())`, as `add_initial` returns a new
  pack.
- `tilings.algorithms.KnuthSlide`, which finds a tiling's blocks, tells whether
  each slides and why not, and gives the child and the map of gridded
  permutations. A block slides when every obstruction on it depends only on the
  Knuth classes of its windows of values or on the RSK shapes of its runs of
  columns, and every requirement and tracking assumption on it is on whole
  columns or whole rows. Blocks of any width slide, in one row of cells or,
  unless `one_line_only` is set, in several.
- With slides of up to three columns, Av(15432), which Tilings' sliding does not
  reach, has a specification: `row_and_col_placements(row_only=True)` with
  untracked fusion and the slide as an initial strategy finds an untracked one,
  and the GuidedSearcher, with that pack, makes from it a tracked one that counts
  the class.
- `Tiling.symmetry_invariant`, a number that a tiling shares with all its symmetric
  images. A search can use it to notice an image without making all of them.
- Required CI coverage for stable PyPy 3.12 alongside PyPy 3.11.
- `ReductionFactory` and `ReductionStrategy`, the reduction of a set of cells: the
  cells are made increasing or decreasing, and their own tiling is counted beside
  the reduced tiling, which keeps only what the rest of the tiling sees of them
  (a Hadamard product, with object maps and random sampling). The factory's
  `region` is `"cell"`, `"row"`, `"column"`, `"line"`, `"cut"` (the cells on one
  side of a line between two columns or two rows) or `"any"`, the last two with
  `max_cells`. The condition, the plan and the children are in
  `tilings.algorithms.reduction`.
- `GriddedPermSearch`, in `tilings.algorithms`, whose `find` returns a gridded
  permutation, not necessarily minimal, that avoids the obstructions given and
  contains a gridded permutation of each requirement list given, or None if there
  is none.
- `tilings.hints.follow_hints(pack, basis)`, which adds to a pack the strategies of
  each hint for the class: the rotational cuts, and the extension placement where
  the pack can take it.
- `SubstitutionConstructor`, which counts a parent as one child's generating
  function with a tracked variable set to a power series made from another
  child's.
- Deflation rules count: the constructor of `DeflationStrategy`, which raised
  `NotImplementedError`, sets the deflated cell's variable to (1 - 1/D(x))/x,
  where D(x) counts the cell's class, when that class is closed under the sum
  (or skew sum) (`DeflationFactory.closed`, new), the cell's own requirement, if
  any, is to be nonempty, and no assumption has a gridded permutation in the cell
  (`DeflationFactory.counted_by_an_assumption`, new). A deflation of a class that
  is not closed is still offered, as a decomposition, and its counting, a case
  analysis of how the class's basis splits into components, raises
  `NotImplementedError`.

### Fixed

- `tilescope spec` says when it cannot compute the generating function of the
  specification it found, as for one with a rotational cut or with catalytic
  variables, rather than ending with an error.
- Component removal equations now multiply parent markers that share a child
  parameter and preserve swaps between distinct parameters.
- Named one-cell generating functions retain their size argument for substitution and equation checks.
- One-cell verification equations now apply the size marker to the classes
  subtracted when enforcing requirements.
- Install the dependencies of PyPy's bundled cffi and HPy packages in tox so
  dependency checks pass.
- `OneByOneVerificationStrategy` counts a tiling with a requirement or with its
  points tracked in every method, not in `get_terms` alone. Where PermPAL gave
  the specification, `get_genf` was that of the whole class; where a pack gave
  it, `get_objects` had no objects if the points were tracked, and refused two
  requirement lists. An assumption that tracks anything else, such as
  components, now raises a `NotImplementedError`.
- `LocalEnumeration.get_genf` counts the tracked points of a 1x1 tiling. The
  equation of a one by one verified tiling uses it, and was wrong for one with
  its points tracked and a requirement of more than a point.
- A `Tiling` no longer drops two requirement lists that imply each other, such
  as `[12]` and `[12, 123]`: `GriddedPermReduction.remove_redundant` tests each
  list against the lists it kept before it, so one of the two stays.
- `TileScope` sets up subclass verification from a start tiling that is not
  1x1: `TileScopePack.setup_subclass_verification` no longer fails an assertion
  there, and keeps a `SubclassVerificationFactory` whose perms to check are
  given.
- `Tiling.to_bytes` writes the length of each list in as many bytes as it
  needs, where it wrote two and dropped what did not fit: a tiling with 65,536
  or more obstructions, requirement lists or assumptions, or as many gridded
  perms in one of them, now comes back from `Tiling.from_bytes` as itself,
  where it came back as another tiling or raised an error. A length below 128
  takes one byte. Bytes written before this change may come back as another
  tiling, or raise an error, so anything that kept them must make them again.
- `Tiling.reverse`, `complement`, `rotate90` and `rotate270`, and so
  `all_symmetries`, turn a sum component assumption into a skew component
  assumption and a skew one into a sum one, as the symmetry strategies do. They
  kept its class, so its parameter had another distribution on the image.
- `Tiling.generate_known_equinumerous_tilings` returns only tilings with the same
  counts. It applied the symmetries of a cell to a cell with a nonempty cell right
  below it, as its test that the cell is alone in its column skipped that row.
- `MinimalGriddedPerms` finds every minimal gridded perm whatever the order of its
  requirement lists. It skipped a work packet when one with the same gridded
  perm, goal and last cell came before it, whatever its minimum indices and its
  flag, so some orders found nothing. Now such a packet, with the same flag too,
  widens the earlier one's minimum indices, so that it does the work of both.
- `Tiling.column_reverse` and `row_complement` turn a sum component assumption
  with all its cells in the column, or the row, into a skew one, and a skew one
  into a sum one, and `apply_perm_map_to_cell` does so for one on the cell alone
  under a map that takes 01 to 10. They kept the class, so its parameter had
  another distribution on the image.
- `Tiling.column_reverse`, `row_complement`, `permute_columns`, `permute_rows` and
  `apply_perm_map_to_cell` raise `InvalidOperationError` for a component
  assumption with cells both in and out of what they change, or whose columns,
  or rows, they reorder, as in general neither class then counts its components
  on the image.
- `Tiling.generate_known_equinumerous_tilings` keeps the values of the
  assumptions as well as the counts. It leaves out the maps that raise, and the
  maps of a cell, alone in its column, where a tracking assumption has a gridded
  perm with two or more points in the cell and some outside it.
- `GriddedPerm.permute_rows` checks that the permutation has a place for each
  row of the gridded perm, where it checked its columns. It failed an assertion
  on a gridded perm in a column at or past the number of rows, so
  `Tiling.permute_rows` failed on most tilings with more columns than rows, and
  it raised a `KeyError` for a gridded perm in a row the permutation lacks.
- `GriddedPerm.permute_columns` and `permute_rows` take the empty gridded perm
  to itself, where they raised a `ValueError`, as `max()` had no column or row
  to take. So `Tiling.permute_columns` and `permute_rows` work on the empty
  tiling.
- `SlidingFactory` keeps a sum or skew component assumption as one through a
  slide, where it made it a tracking assumption, whose rules miscounted. It
  offers a slide only if each such assumption misses the two columns or is on
  the decreasing column alone, as other slides change what it counts, and a
  `SlidingStrategy` built by hand or decoded does not apply to the others.
- `MonotoneSlidingFactory` offers no slide on a tiling with a sum or skew
  component assumption, as its slides change what many of them count.
- `Tiling.is_decreasing` is True for a decreasing tiling of two or more skew
  components, where it was False, so `RearrangeAssumptionFactory` turns a skew
  component assumption on such cells into a point assumption, as it does a sum
  component assumption on increasing ones.
- `FactorFactory(interleaving="monotone", tracked=True)` builds tracked rules,
  as `"all"` does, where it built untracked ones that could not be counted.
- `OneByOneVerificationStrategy` reads the specifications on PermPAL that were saved
  by an older version, whose tilings can lack obstructions that a new tiling infers.
  A specification that does not load as it is saved is loaded with its tilings
  simplified, unless the rules of an equivalence path then no longer follow on from
  each other. Each specification that PermPAL has of the class is tried, and an
  `InvalidOperationError` is raised if none loads. Only the first was tried, as it
  is saved, and most often ended in an `AssertionError` if it did not load.
- `InsertionEncodingVerificationStrategy` counts the tilings it verifies, and
  samples from them, with the specification that its pack finds. Before, a
  specification with such a leaf could not be counted. Tilings with component
  assumptions are still refused.

### Changed

- Monotone-tree GF generation leaves coefficient checks to specification validation.
- Minimum Python version is now 3.11; CPython and PyPy 3.10 are no longer supported.
- Python 3.15 is the primary version for linting, packaging, and cross-platform
  tests, with compatibility tests for CPython 3.11 through 3.14.
- `TrackedClassDB.is_empty` uses the label it is given, in place of looking the
  tiling up, so searches with a `TrackedSearcher` spend less time on lookups.
- Black targets Python 3.11, the minimum supported version.
- Tilings needs a Permuta release with `permuta.permutils.robinson_schensted`,
  whose RSK, evacuation and Knuth-closure tests the Knuth slide uses.
- The `NotImplementedError` of `FusionConstructor.get_equation` for a fusion whose
  two sides are given the same value, such as one with an untracked parent, says
  so, and that adding to the parent an assumption tracking one side of the region
  first makes the fusion one-sided.
- `CellReductionFactory` and `CellReductionStrategy` are the reduction of single
  cells: they count, generate and sample objects, and the kitchen sink pack uses
  `ReductionFactory(tracked)`. A cell with no obstruction of its own, in a
  component assumption, or in a tracked gridded permutation of two or more
  points, is no longer reduced.
- `CellReductionStrategy.formal_step` names the direction, as in "reducing cell
  (0, 0) to increasing", where it was "reducing cell (0, 0)".
- The cell reduction's reduced tiling is built with `Tiling`'s defaults
  (simplified, empty rows and columns removed), where it was built with
  `simplify=False`, `derive_empty=False` and `remove_empty_rows_and_cols=False`,
  so a specification saved with the old `CellReductionStrategy` may not rebuild
  its children identically. None could have been counted: the old constructor
  raised `NotImplementedError`.
- `CellReductionConstructor` is `ReductionConstructor`, which takes the parent,
  the children, the plan and the map of the parent's parameters to the reduced
  tiling's. The old `CellReductionConstructor(parameter)` counted nothing: each
  of its methods raised `NotImplementedError`.
- `Tiling.is_empty` gives the same answers, and is faster on tilings with many
  requirements: it looks for one gridded permutation on the tiling with
  `GriddedPermSearch`, where it built minimal gridded permutations, the
  shortest first, until it had one.
- `OneByOneVerificationStrategy` follows the hints for the class of a 1x1 tiling
  that no pack suits and that PermPAL cannot give, as it has no specification of
  the class or cannot be reached. It then searches with point placements and the
  hints, for at most `HINT_SEARCH_SECONDS` (60), where it used to raise, if the
  tiling has no assumption and requires at most a point. It first logs the
  enumeration strategies of Permuta that apply to the class, except the insertion
  encoding, which its pack follows, with their references. It logs and searches
  once for a tiling. Where a pack suits the class, or PermPAL gives it, nothing
  changes.
- A `DeflationStrategy` no longer decomposes a tiling whose cell
  `DeflationFactory` would not deflate (`DeflationFactory.deflatable`, new).
- `GriddedPermReduction` is faster on tilings with many obstructions, such as those
  made by placing points in a class with many patterns. For a large set of gridded
  permutations it looks up which ones contain another in a `ContainmentTable`,
  instead of comparing them pair by pair.

### Removed

- `CellReductionFactory.reducible_cells`,
  `CellReductionFactory.can_reduce_cell_with_requirements_and_assumptions` and
  `CellReductionFactory.gp_in_row_and_col`. The condition is
  `tilings.algorithms.reduction.is_reducible`.

## [4.1.0] - 2026-01-15
### Changed
- new GriddedPerm.contains_patt function checks positions first, then pattern
  and as a result can lead to huge 2x - 4x speed improvement in specification
  finding
- Migrated to modern pyproject.toml packaging with hatchling backend
- Minimum Python version is now 3.10 (dropped 3.8, 3.9 support)
- Updated GitHub Actions to use latest action versions (checkout@v4, setup-python@v5)
- Updated Black target version to Python 3.10

### Removed
- Removed legacy setup.py and MANIFEST.in files

## [4.0.0] - 2025-03-13
### Added
- python3.9 are deprecated, python3.10 - python3.13 are supported
- added `TileScopePack.requirement_and_row_and_col_placements`
- `AssumptionAndPointJumpingFactory` which adds rules where requirements and/or
  assumptions are swapped around a fusable row or column.
- `PointJumpingFactory` which adds rules where requirements and assumptions can be
swapped around a fusable row or column.
- `MonotoneSlidingFactory` that creates rules that swaps neighbouring cells if they
  are 'monotone' fusable, i.e., they are a generalized fusion with a monotone local
  extra obstruction.
- `DeflationFactory` which adds rules where cells can be deflated into increasing or
  decreasing cells as obstructions can't occur across the sum/skew components in that
  cell.
- `CellReductionFactory` which changes a cell to monotone if at most one point of
  any crossing gp touches that cell.
- `PositiveCorroborationFactory` that inserts into cells which if positive makes
  another cell empty. Also, the `PointCorroborationFactory`, which does this for
  point or empty cells which is added to most packs.
- `TargetedCellInsertionFactory` which inserts factors of gridded perms if it can
  lead to factoring out a verified sub tiling.
- `BasisPatternInsertionFactory` which inserts permutations which are contained in
  every pattern in the basis
- `ComponentVerificationStrategy` which is added to component fusion packs.
- `ComponentToPointAssumptionStrategy` that changes component assumptions to point
  assumptions. These strategies are yielded in `RearrangeAssumptionFactory`.
- `StrategyPack.kitchen_sinkify` to add many experimental strategies to the pack
- `SubobstructionInsertionFactory` that inserts subobstructions and the pack
  `TileScopePack.subobstruction_placements` which uses it.
- `FactorWithInterleavingStrategy.backward_map` so you can now generate permutation
  from specifications using interleaving factors.
- `DummyStrategy` that gives a quick template for making strategies.
- `PointingStrategy`, `AssumptionPointingFactory` and `RequirementPointingFactory`
  that place points directionless in non-point cells. This are a non-productive
  strategy so should be used with `RuleDBForest`.
- `UnfusionFactory` that unfuses either all the rows or columns. Also non-productive.
- `FusableRowAndColumnPlacementFactory` places fusable rows and columns.
- `TrackedClassDB` used by `TrackedSearcher`
- counting for `GeneralizedSlidingStrategy` of rows (i.e., `rotate=True`)

### Fixed
- `Factor` was not factoring correctly with respect to component assumptions.
- `ComponentAssumption` are flipped when taking symmetries
- `Tiling.get_minimum_value` fixed for component assumptions
- `RearrangeAssumptionFactory` will ignore component assumptions
- `GriddedPermReduction.minimal_reqs` was removing requirements if they 
  were duplicates.
- `RequirementPlacement` algorithm didn't minimise obstructions correctly when
  placing size 2 or higher gridded perms.
- added missing condition in `MonotoneSlidingFactory` for consecutive 
  values. Previous rules failing this condition will now raise 
  `StrategyDoesNotApply` if it fails this condition.
- `LocalVerificationStrategy` needs to be a `BasisAwareVerificationStrategy`
- `PointJumping` maps component assumption to component assumptions.
- `Tiling.all_symmetries` had a premature break statement that was removed
- `shift_from_spec` method would previously fail if any tiling had two or 
  more interleaving cells.

### Changed
- `TileScopePack.make_tracked` will add the appropriate tracking methods for
  interleaving factors and make strategies tracked if it can be.
- The `GriddedPermReduction` limits the size of obstructions it tries to infer in
  the `minimal_obs` method to the size of the largest obstruction already on the
  tiling.
- The `SymmetriesFactory` takes a basis and will not return any symmetries where
  any of the patterns of the obstruction are not subpatterns of some basis element.
  If no basis is given, all symmetries are returned.
- `RequirementPlacement` adds empty cells when placing a point cell. This saves
  some inferral in partial placements.
- Don't reinitialise in the `Tiling.from_dict` method.
- `GuidedSearcher` expands every symmetry
- `TileScopePack.pattern_placements` factors as an initial strategy.
- `is_component` method of assumptions updated to consider cell decomposition
- `AddAssumptionsStrategy.is_reverible` is now True when the assumption covers the
  whole tiling.
- The default behavior for `RequirementInsertion` is to allow insertion of factorable
  requirements
- `OneByOneVerificationStrategy` will look up permpal.com to find the generating
  functions and min polys, and also use permpal specs for counting, sampling and
  generating objects. 
- The `kitchen_sinkify` function on `TileScopePack` now takes a level between 1 and 5
  as input, which is used to determine how crazy the added strategies should be.

### Removed
- `AddInterleavingAssumptionsFactory`. The factor strategy now adds the relevant
  assumptions where necessary directly, lowering the number of CVs needed.


## [3.1.0] - 2022-01-17
### Added
- `Tiling.remove_requirement` method that removes a requirement from a tiling.
- `RemoveRequirementFactory` which adds the rules where we insert a requirement to a
tiling after we first remove that requirement. This is added to
`LocallyFactorableVerificationStrategy.pack`.
- The tiling initialiser will now add factors of obstructions if it is implied by
multiple different obs and one requirement list of size possibly greater than one.
Previously it was only doing the case where a single ob's factor is implied by a
requirement.

### Fixed
- `ForgetTrackedSearcher` was not retroactively applying strategies that had a `basis`.
- Bug with sliding symmetries
- The tiling initialiser was not removing duplicate/redundant requirements.

### Changed
- One by one verification will now only verify subclasses of the given basis.
- Verification strategies no longer ignore parent
- `TrackedSearcher` now uses a `TrackedQueue` and is able to work with all packs
   and new future strategies.

### Deprecated
- Python 3.7 is no longer supported

## [3.0.0] - 2021-06-14
### Added
- Rearrange assumption strategy
- `TrackingAssumption.from_cell` method
- Counting for reverse fusion
- `FusionParallelSpecFinder`, `FusionIsomorphism` and `FusionBijection` subclasses
  to handle bijection involving fusion and assumption strategies.
- a `insertion_point_row_and_col_placements` pack in `TileScopePack`
- `TrackedSearcher` and `ForgetTrackedSearcher` that prioritise expanding classes
  with assumptions when the underlying tiling was expanded
- `TileScopePack.cell_insertions` which only does cell insertion and verification

### Changed
- Updated to use comb_spec_searcher 4.0.0
- Using `strategy_pack.make_fusion` or `strategy_pack.make_tracked` now automatically
  adds `RearrangeAssumptionFactory` with `apply_first=True` if `tracked=True`
- Moved several local function in `RearrangeConstructor` outward to make it pickleable
- Fixed isolated fusion bug
- Fusion is now a one-way strategy.
- Added length to name for `all_the_strategies` pack
- pack for locally factorable now account for the basis.

### Fixed
- Removed a redundant `Tiling.is_empty` check in the fusion algorithm.
- Ensure `is_atom` returns False for the empty tiling

### Deprecated
- Python 3.6 is no longer supported

## [2.5.0] - 2020-11-11
### Added
- Added sliding strategy
- 'GuidedSearcher' class which will search for specification with a specific set of
  underlying tilings. Includes methods 'from_spec' and 'from_uri' which creates a
  'GuidedSearcher' instance.
- Creates a new `LimitedAssumptionTileScope` that allows you to set a maximum number
    of assumptions allowable on any tiling

### Changed
- Updated comb_spec_searcher version for faster counting
- Added a point placement strategy to partial row and col placement packs.
- `TileScopePack.make_tracked` return a new pack with tracked fusion instead of
  only adding the `AddAssumptionFactory` to the pack
- `make_fusion` and `make_interleaving` make the pack name a little more descriptive
- Updated short obstruction verification to take a length argument

## [2.4.1] - 2020-10-28
### Added
- `to_tex` for gridded perms.
- `to_tikz` for gridded perms.
- `to_svg` for gridded perms.
- `to_gui` for tilings.
- Mappings for gridded perms: `column_reverse`, `row_complement`,
   `permute_columns`, `permute_rows` and `apply_perm_map_to_cell`.
- Mappings for tilings: `column_reverse`, `row_complement`,
   `permute_columns`, `permute_rows`, `apply_perm_map_to_cell`.
- `guess_from_gridded_perms` to guess tiling T from gridded perms in Grid(T).
- `enmerate_gp_up_to` counts gridded perms of length 0, 1, 2, ... up to a max length.
- Can sample and generate objects from fusion specifications.

### Fixed
- Anti-diagonal symmetry backward map was fixed.

## [2.3.1] - 2020-09-11
### Fixed
- Dependency issue when installing

## [2.3.0] - 2020-09-10
### Added
- introduced isolation levels to the fusion strategy
- added the `one_cell_only` option to `CellInsertionFactory`
- `remove_components_from_assumptions` method to `Tiling`
- `DetectComponentsStrategy` which removes cells from assumptions
   which are actual components. This replaces the need for the
   `SplittingStrategy` in component fusion packs.
- added equation generators to `FusionStrategy` for the case where one or both
   sides are positive
- added a `to_html_representation` method to `Tiling`
- `SubclassVerificationFactory` and the corresponding strategy
- `is_subclass` method to `Tiling`
- added `point_and_row_and_col_placements` strategy
- `ShortObstructionVerificationStrategy`
- using Github Actions for testing and deployment

### Changed
- insertion packs now use the `one_cell_only` option, and no longer use
  `RequirementCorroborationFactory`
- the `get_eq_symbol` and `get_op_symbol` are moved to `Strategy` rather than
  `Constructor`
- the `GriddedPermsOnTiling` algorithm was changed to build from minimal
  gridded perms in a breadth first manner. This is also include an option to
  limit the number of points placed on the minimal gridded perms.
- new default behavior of `RequirementInsertionFactory` is to only insert requirements
  on tilings that don't already have any
- converted the expansion strategies in several strategy packs to be a single set
- requirement corroboration is only enabled when requirements of length > 1 are placed
- A gridded permutation can now be built from any iterable of integer, not only
  from permutation.

### Fixed
- untracked constructors raise `NotImplementedError`
- forbid fusing a region containing a `TrackingAssumption` and a
  `ComponentAssumption`
- a tiling factors if a `ComponentAssumption` if the components of the region
  split into the factors
- only fuse non-empty regions to avoid creating unintentional rules a -> b
  where a and b are equivalent
- remove duplicate assumptions in the `AddAssumptionsStrategy`
- `Tiling.from_dict` will make a `Tiling` with no assumptions if the
  `assumptions` key is not in the dictionary.
- a factor with interleaving strategy has `inferrable=True`
- a factor with interleaving strategy return a normal factor strategy when
  there's no interleaving going on.
- removed the length argument to the `insertion_point_placements` pack which
  was not implemented, and thus raising an error.
- Bug that occurred when factoring the empty tiling
- fixed that the `partial` flag was ignored in `point_placements`
- isolation levels were not being passed to component fusion
- expanding a symmetry of 132 with both length 2 requirements


## [2.2.0] - 2020-07-08
### Added
- add the `can_be_equivalent` methods to `AddAssumptionsStrategy`,
  `SplittingStrategy`, and `FusionStrategy`.
- added a `get_assumption` method to `Tiling`

### Changed
- the `Factor` algorithm will now factor `TrackingAssumptions` if they span
  multiple factors of the tiling. This means that the `SplittingStrategy` is
  removed from the tracked `StrategyPack`. It does not factor
  `ComponentAssumptions`, so using this strategy still requires the
  `SplittingStrategy`.

### Fixed
- remove empty assumptions when creating extra parameters in `FusionStrategy`
- the method `Tiling.get_genf` returns the Catalan generating function for Av(123).
- correct the generating function equations for `SplittingStrategy`

### Removed
- Removed optional arguments from the `from_bytes` method on `Tiling`

## [2.1.0] - 2020-06-29
### Added
- add a new `AddAssumptionStrategy` which adds an assumption to a tiling.
  In practice, when expanding a class, we actually remove an assumption to
  determine which rules to add.
- the `get_equations` method is now implemented for the strategies
  `AddAssumptionStrategy`, `SplittingStrategy`, and `FusionStrategy`.
- the `extra_paramters` method was implemented for symmetry strategies,
  allowing these to be used when enumerating tracked trees.
- Add the `InsertionEncodingVerificationStrategy` which verifies n x 1 and
  1 x n tilings which have a regular topmost or bottommost insertion encoding.
- Added the `SumComponentAssumption` and `SkewComponentAssumption` giving the
  ability to track specifications using component fusion.
- add partial flag to `insertion_point_placements` and
  `insertion_row_and_col_placements`
- Allow fusing rows and columns which are positive on either or both sides.
- The tracking of interleaving factors is implemented, including the poly time
  algorithm. This includes the new strategy `AddInterleavingAssumptionFactory`
  which adds the assumptions required in order to enumerate when performing
  an interleaving factor strategy.
- The `TileScopePack` has a new method `make_interleaving` which by will change
  any factor strategy in the pack to allow interleaving. The default setting is
  for tracked, and so the assumption strategies are also added. This can be
  turned off with the flag `tracked=False`.
- The `possible_parameters` method on `Tiling` allowing for sanity checking
  specifications with multiple variables.
- `InsertionEncodingVerificationStrategy` was added to verification expansion
  packs.
- `forward_map_assumption` method on `Tiling`.

### Changed
- The definition of a local `TrackingAssumption` in `LocalEnumeration` now says
  it is local if every gp in it is local (before it was they all used the same
  single cell).
- the default in `LocalVerificationStrategy` is now `no_factors=False`.

### Fixed
- untracked fusion packs don't add assumption strategies
- the length parameter for `all_the_strategies` is passed correctly to the
  requirement insertion strategy.
- use fusion on positive `Av(123)` when expanding 1x1 verified classes
- fix bug that prevented applying all eight symmetries
- fix assumption mapping bug in `FusionStrategy`
- fix `__repr__` in `FusionStrategy`

## [2.0.0] - 2020-06-17
### Added
All the necessary strategies for combinatorial exploration.

### Changed
Refactoring and speed up of many algorithm most notably the is empty check.

### Removed
- Support for Python 3.5 and earlier

## [1.0.2] - 2019-03-30
### Changed
- Update dependency versions

## [1.0.1] - 2019-08-26
### Changed
- Update comb_spec_searcher to 0.2.1

## [1.0.0] - 2019-08-26
### Added
- Remove factors from requirements if already implied by other requirement
list.
- Added tiling method `is_empty_cell` and `is_monotone_cell`
### Changed
- The `cell_basis` method of the tilings has an 1 obstruction for empty cell.
  The basis of a cell that is outside of the tiling is no longer defined.
- The requirement list in `cell_basis` method now finds intersections of
  requirement lists
- New `add_list_requirement` method to `Tiling`.
### Fixed
- Infinite recursion issue in get_genf.
- Close mongo when finished.

## [0.0.1] - 2019-06-02
### Added
- This changelog.
