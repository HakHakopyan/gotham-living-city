"""Check the reference workbench profile against its recorded Godot samples."""
import json
import sys
from pathlib import Path


def check_stow(checks):
    interaction = checks["stow"]
    variants = [value for label, value in interaction.items() if label.endswith("_m")]
    assert len(variants) == 2, "stow must work at two table heights"
    for variant in variants:
        contact = variant["contact"]
        assert contact["attached"] and contact["hand_to_target_m"] <= .028
        assert variant["open"]["flap_degrees"] >= 90.0
        assert variant["open"]["free_hand_error_m"] <= .028
        before = variant["before_release"]
        assert before["attached"] and before["stow_alignment_error_m"] <= .028
        assert variant["insert"]["stowed"] and not variant["insert"]["attached"]
        assert variant["closed"]["stowed"] and variant["closed"]["flap_degrees"] == 0.0
        assert variant["closed"]["item_in_satchel_m"][1] < -.052
        assert variant["repeat_equal"] and not variant["satchel_touches_table"]
    for refusal, reason in (("too_wide", "does_not_fit"), ("unreachable", "unreachable")):
        result = interaction[refusal]
        assert result["stage"] == reason and not result["stowed"] and result["flap_degrees"] == 0.0
    for name in ("walk", "crouch"):
        assert max(row["satchel_swing_m"] for row in checks[name]) > .01, name


def main():
    report = json.loads(Path(sys.argv[1]).read_text())
    checks = report["checks"]
    for name in ("envelope", "parcel", "cup"):
        sample = checks[name]
        assert not sample["before"]["attached"], name
        assert sample["contact"]["attached"] and sample["contact"]["reachable"], name
        assert sample["contact"]["hand_to_target_m"] <= .028, name
        assert sample["contact"]["clearance_m"] >= -.004, name
        assert sample["lift"]["prop_position_m"][1] > sample["before"]["prop_position_m"][1] + .04, name
        assert sample["depart"]["attached"] and sample["repeat_equal"], name
    assert min(frame["clearance_m"] for frame in checks["table"]) >= -.004
    floor = checks["floor"]
    assert floor[0]["attached"] is False and floor[-1]["attached"] is True
    assert floor[-1]["prop_position_m"][1] > floor[0]["prop_position_m"][1] + .10
    assert max(p["hip_y_m"] for p in checks["crouch"]) - min(p["hip_y_m"] for p in checks["crouch"]) > .20
    assert max(p["foot_y_m"] for p in checks["jump"]) - min(p["foot_y_m"] for p in checks["jump"]) > .22
    assert checks["sit"][-1]["hip_y_m"] - min(p["hip_y_m"] for p in checks["sit"]) > .20
    assert checks["walk"][0]["hand_position_m"] != checks["walk"][-1]["hand_position_m"]
    fit = checks["fit_variants"]
    assert len([point for point in fit if point.endswith("_m") and fit[point]["attached"]]) >= 1
    assert fit["pause"]["stage"] == "pause" and not fit["pause"]["attached"]
    assert not fit["out_of_reach"]["reachable"] and not fit["out_of_reach"]["attached"]
    if "stow" in checks:
        check_stow(checks)
    print("CHARACTER_STUDIO_CHECKS_PASS")


if __name__ == "__main__":
    main()
