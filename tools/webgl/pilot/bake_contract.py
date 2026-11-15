"""bake_contract.py - the STALE-REPORT cell law (v0.25.25 round, stage 3d).

A film/bake round consumes per-species capture rows from pilot/REPORT.json (union
bbox, sheet cell) for turn-continuity. Measured 2026-11-14 (PART A repro): the tree
carried STALE tang rows - turn cell 68/74 px vs the production sheets' 71/79 - left
by a diagnostic fleet-capture pass that overwrote the promotion-round rows. A turn
bake consuming them silently regenerated the STALE cell: an art change without an
art decision. Law: the cell a bake is about to produce must equal the cell of the
species' PROMOTED swim sheet (width//24, height - the 24-frame contract), or the
bake dies loudly. A pre-promotion candidate bake MAY legitimately diverge (new cell
is the point of the round) - that must be an explicit, provenance-recorded
--allow-cell-divergence, never a silent stale row.
"""


def expected_cell(swim_width, swim_height, frames=24):
    """The promoted-geometry cell: the swim sheet IS the contract (24f; older 12f
    sheets divide by 12)."""
    n = frames if swim_width % frames == 0 else 12
    return swim_width // n, swim_height


def check_row(stem, row_cell, expected, allowed_divergence=None):
    """Fail the bake (SystemExit with the STALE REPORT ROW message; non-zero exit)
    when a REPORT row's cell disagrees with the promoted sheet geometry, unless the
    caller declared a deliberate divergence. Returns the (possibly recorded)
    divergence note (None when rows agree)."""
    if tuple(row_cell) == tuple(expected):
        return None
    if allowed_divergence:
        return ('CELL DIVERGENCE DECLARED for %s: row cell %sx%s vs promoted %sx%s - %s'
                % (stem, row_cell[0], row_cell[1], expected[0], expected[1],
                   allowed_divergence))
    raise SystemExit(
        'STALE REPORT ROW for %s: the capture row says cell %sx%s but the PROMOTED '
        'sheet geometry is %sx%s. Stale rows are regenerated diagnostic captures, not '
        'art decisions: re-run pilot_bake for THIS film round (its REPORT row is the '
        'contract) - or, for a genuine pre-promotion candidate cell change, pass '
        '--allow-cell-divergence "<reason>" (recorded in provenance).'
        % (stem, row_cell[0], row_cell[1], expected[0], expected[1]))
