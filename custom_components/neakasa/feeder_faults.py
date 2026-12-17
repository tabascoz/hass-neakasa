"""The fault codes the feeder product names, and what they are called here."""

from __future__ import annotations

# The codes come from the gateway's own definition of the feeder product, inside
# its `ModuleErr` event. The machine carries the same number in `deviceState.param`
# for as long as it holds the fault: measured on 2026-11-28T23:58:17Z, a jammed
# grinder moved that pair to `state 3, param 13` and posted
# `ModuleErr {module: grinder, error: FdStuck, errCode: 13}` 97 ms earlier, and
# `param` was back to 0 while the unit prepared its next meal. Only 13 has been
# answered by a unit here; the other twenty-six names are what the definition
# says the codes mean, not observations of this machine.
#
# These codes belong to the feeder alone. The litter box posts an `Error` event
# whose `ErrorCode` enum is a different list: seven of its twelve numbers appear
# here too and each means something else there, where 13 is a jammed grinder on
# the feeder and a full bin hung upside down on the box. Nothing may share this
# table, and the entity that reads it is registered for the feeder only.
FEEDER_FAULT_CODES: dict[int, str] = {
    0: "tipped_over",
    1: "freshness_manager",
    7: "region_locked",
    10: "grinder_missing",
    11: "grinder_stalled",
    12: "cover_missing",
    13: "food_jam",
    14: "bowl_button",
    15: "cat_interference_food",
    20: "food_bowl_missing",
    21: "bowl_return_timeout",
    22: "bowl_delivery_timeout",
    30: "battery_not_fitted",
    31: "power_lost",
    32: "battery_low",
    33: "battery_critical",
    40: "low_water",
    41: "water_empty",
    50: "low_food",
    51: "food_empty",
    60: "over_weight",
    61: "scale_chip_fault",
    62: "scale_sensor_fault",
    63: "cat_interference_weighing",
    70: "spray_clogged",
    71: "pump_open_circuit",
    72: "cat_interference_water",
}

# The number the machine states when it holds no fault: measured on 2026-11-29,
# `param` was 0 both while the unit idled and while it prepared a meal.
NO_FAULT = 0

# What the feeder's fault entities can answer: the no-fault name and every code
# the definition spells, which is what the label files carry state maps for.
FEEDER_FAULT_OPTIONS: list[str] = ["no_error", *FEEDER_FAULT_CODES.values()]


def feeder_fault_slug(code: int | None) -> str | int | None:
    """
    Return the name the definition gives *code*, or the code itself if it does not.

    Nothing here invents a name: a number the definition never spelled is
    published as that number, and a machine that stated no `param` at all states
    nothing.
    """
    if code is None:
        return None
    if code == NO_FAULT:
        return "no_error"
    return FEEDER_FAULT_CODES.get(code, code)


def feeder_fault_present(code: int | None) -> bool:
    """Return whether *code* is a fault the machine says it is holding."""
    return code is not None and code != NO_FAULT
