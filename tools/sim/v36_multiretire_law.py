#!/usr/bin/env python3
"""V-36 LAW REPLICA (pure arithmetic, no bitmaps; ms01 stage-1 pattern).

Replicates activateSpecies retirement: trigger artBudgetBytes=40 MiB,
target artRetireTargetBytes=37 MiB, floor 4 live. On an activation that
leaves fish art over trigger, retire the oldest until art <= target or the
roster sits at the floor. Set sizes are the ram_budget_audit KiB ledger.

Asserted acceptance:
  1. a day-peak roster summing over trigger retires MULTIPLE sets in one
     activation and lands <= 37 MiB with live > 4;
  2. a roster at/below trigger retires nothing;
  3. floor: a 4-set roster over trigger retires nothing;
  4. the soak-witnessed 54,793 KiB peak sweeps to <= target.
"""
TRIGGER_KIB = 40 * 1024
TARGET_KIB = 37 * 1024


def activation(sets_kib):
    """sets_kib: loaded set sizes (KiB), oldest first. Returns (n_retired, final_kib, live)."""
    total = sum(sets_kib)
    retired = 0
    if total > TRIGGER_KIB:
        while total > TARGET_KIB and len(sets_kib) - retired > 4:
            total -= sets_kib[retired]
            retired += 1
    return retired, total, len(sets_kib) - retired


# ram_budget_audit 2026-11-29 loaded-KiB (MiB x 1024): 12-set day roster,
# ordered oldest-first. The top-10 transient alone (35.4 MiB) never crosses the
# trigger; the soak shows the day roster at 8-10 sets climbing toward 53 MiB.
DAY_PEAK = [2734, 2806, 2826, 2847, 3338, 3338, 3482, 3482, 3502, 3676, 4086, 6379]
SMALL = [4086, 2560, 2048, 1536]                       # 9.99 MiB, under trigger
FLOOR_OVER = [11264, 10752, 10240, 10138]             # 41.0 MiB but only 4 live
SOAK_PEAK = [4566] * 12                                # 54,792 KiB total (witness 54,793)

n, fin, live = activation(list(DAY_PEAK))
assert sum(DAY_PEAK) > TRIGGER_KIB, "fixture must start over trigger"
assert n >= 2, f"multi-retire failed: retired {n}"
assert fin <= TARGET_KIB, f"post-sweep {fin} KiB above target"
assert live > 4, f"floor over-swept: live {live}"
print(f"PASS  day-peak {sum(DAY_PEAK)}KiB -> retired {n} -> {fin}KiB, live {live}")

n, fin, _ = activation(list(SMALL))
assert n == 0, f"under-trigger retired {n}"
print(f"PASS  under-trigger {sum(SMALL)}KiB retires=0")

n, fin, _ = activation(list(FLOOR_OVER))
assert n == 0, f"floor breached: retired {n} at live=4"
print(f"PASS  floor-4 hold: retires=0 at {sum(FLOOR_OVER)}KiB/4 live")

n, fin, live = activation(list(SOAK_PEAK))
assert n >= 1 and fin <= TARGET_KIB
print(f"PASS  soak peak {sum(SOAK_PEAK)}KiB -> retired {n} -> {fin}KiB, live {live}")
print(f"ALL PASS  target={TARGET_KIB}KiB trigger={TRIGGER_KIB}KiB")
