"""Check the reference workbench profile against its recorded Godot samples."""
import json
import sys
from pathlib import Path


class ReportError(ValueError):
    """An invalid or incomplete character review."""


def require(condition, message):
    if not condition:
        raise ReportError(message)


def check_stow(checks):
    interaction = checks["stow"]
    variants = [value for label, value in interaction.items() if label.endswith("_m")]
    require(len(variants) == 2, "stow must work at two table heights")
    for variant in variants:
        contact = variant["contact"]
        require(contact["attached"] and contact["hand_to_target_m"] <= .028, "contact[\"attached\"] and contact[\"hand_to_target_m\"] <= .028")
        require(variant["open"]["flap_degrees"] >= 90.0, "variant[\"open\"][\"flap_degrees\"] >= 90.0")
        require(variant["open"]["free_hand_error_m"] <= .028, "variant[\"open\"][\"free_hand_error_m\"] <= .028")
        before = variant["before_release"]
        require(before["attached"] and before["stow_alignment_error_m"] <= .028, "before[\"attached\"] and before[\"stow_alignment_error_m\"] <= .028")
        require(variant["insert"]["stowed"] and not variant["insert"]["attached"], "variant[\"insert\"][\"stowed\"] and not variant[\"insert\"][\"attached\"]")
        require(variant["closed"]["stowed"] and variant["closed"]["flap_degrees"] == 0.0, "variant[\"closed\"][\"stowed\"] and variant[\"closed\"][\"flap_degrees\"] == 0.0")
        require(variant["closed"]["item_in_satchel_m"][1] < -.052, "variant[\"closed\"][\"item_in_satchel_m\"][1] < -.052")
        require(variant["repeat_equal"] and not variant["satchel_touches_table"], "variant[\"repeat_equal\"] and not variant[\"satchel_touches_table\"]")
    for refusal, reason in (("too_wide", "does_not_fit"), ("unreachable", "unreachable")):
        result = interaction[refusal]
        require(result["stage"] == reason and not result["stowed"] and result["flap_degrees"] == 0.0, "result[\"stage\"] == reason and not result[\"stowed\"] and result[\"flap_degrees\"] == 0.0")
    for name in ("walk", "crouch"):
        require(max(row["satchel_swing_m"] for row in checks[name]) > .01, "max(row[\"satchel_swing_m\"] for row in checks[name]) > .01" + f" ({name})")


def validate_report(report, require_stow=False):
    require(isinstance(report, dict) and report.get("schema") == 1, "unsupported report schema")
    checks = report["checks"]
    require(isinstance(checks, dict), "checks must be an object")
    require(not require_stow or "stow" in checks, "required stow samples missing")
    for name in ("envelope", "parcel", "cup"):
        sample = checks[name]
        require(not sample["before"]["attached"], "not sample[\"before\"][\"attached\"]" + f" ({name})")
        require(sample["contact"]["attached"] and sample["contact"]["reachable"], "sample[\"contact\"][\"attached\"] and sample[\"contact\"][\"reachable\"]" + f" ({name})")
        require(sample["contact"]["hand_to_target_m"] <= .028, "sample[\"contact\"][\"hand_to_target_m\"] <= .028" + f" ({name})")
        require(sample["contact"]["clearance_m"] >= -.004, "sample[\"contact\"][\"clearance_m\"] >= -.004" + f" ({name})")
        require(sample["lift"]["prop_position_m"][1] > sample["before"]["prop_position_m"][1] + .04, "sample[\"lift\"][\"prop_position_m\"][1] > sample[\"before\"][\"prop_position_m\"][1] + .04" + f" ({name})")
        require(sample["depart"]["attached"] and sample["repeat_equal"], "sample[\"depart\"][\"attached\"] and sample[\"repeat_equal\"]" + f" ({name})")
    require(min(frame["clearance_m"] for frame in checks["table"]) >= -.004, "min(frame[\"clearance_m\"] for frame in checks[\"table\"]) >= -.004")
    floor = checks["floor"]
    require(floor[0]["attached"] is False and floor[-1]["attached"] is True, "floor[0][\"attached\"] is False and floor[-1][\"attached\"] is True")
    require(floor[-1]["prop_position_m"][1] > floor[0]["prop_position_m"][1] + .10, "floor[-1][\"prop_position_m\"][1] > floor[0][\"prop_position_m\"][1] + .10")
    require(max(p["hip_y_m"] for p in checks["crouch"]) - min(p["hip_y_m"] for p in checks["crouch"]) > .20, "max(p[\"hip_y_m\"] for p in checks[\"crouch\"]) - min(p[\"hip_y_m\"] for p in checks[\"crouch\"]) > .20")
    require(max(p["foot_y_m"] for p in checks["jump"]) - min(p["foot_y_m"] for p in checks["jump"]) > .22, "max(p[\"foot_y_m\"] for p in checks[\"jump\"]) - min(p[\"foot_y_m\"] for p in checks[\"jump\"]) > .22")
    require(checks["sit"][-1]["hip_y_m"] - min(p["hip_y_m"] for p in checks["sit"]) > .20, "checks[\"sit\"][-1][\"hip_y_m\"] - min(p[\"hip_y_m\"] for p in checks[\"sit\"]) > .20")
    require(checks["walk"][0]["hand_position_m"] != checks["walk"][-1]["hand_position_m"], "checks[\"walk\"][0][\"hand_position_m\"] != checks[\"walk\"][-1][\"hand_position_m\"]")
    fit = checks["fit_variants"]
    require(len([point for point in fit if point.endswith("_m") and fit[point]["attached"]]) >= 1, "len([point for point in fit if point.endswith(\"_m\") and fit[point][\"attached\"]]) >= 1")
    require(fit["pause"]["stage"] == "pause" and not fit["pause"]["attached"], "fit[\"pause\"][\"stage\"] == \"pause\" and not fit[\"pause\"][\"attached\"]")
    require(not fit["out_of_reach"]["reachable"] and not fit["out_of_reach"]["attached"], "not fit[\"out_of_reach\"][\"reachable\"] and not fit[\"out_of_reach\"][\"attached\"]")
    if "stow" in checks:
        check_stow(checks)


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--require-stow", action="store_true")
    args = parser.parse_args()
    try:
        report = json.loads(args.report.read_text(encoding="utf-8"), parse_constant=lambda value: (_ for _ in ()).throw(ReportError(f"non-finite number: {value}")))
        validate_report(report, args.require_stow)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        print(f"CHARACTER_STUDIO_CHECKS_FAIL: {exc}", file=sys.stderr)
        return 1
    print("CHARACTER_STUDIO_CHECKS_PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
