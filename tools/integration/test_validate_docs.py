import tempfile
import unittest
from pathlib import Path

from validate_docs import (
    ADR_INDEX, PROFILE_START, PROFILE_END, REQUIRED, check_adrs,
    check_links, check_profiles, check_required, check_direction, links, resolve_link,
)


class LinkTests(unittest.TestCase):
    def test_examples_are_not_live_links(self):
        body = "\n".join([
            "[live](page.md#heading)", "![image](<space file.png>)",
            "[ref]: other.md", "    [example](ignored.md)",
            "\x60[example](ignored.md)\x60", "\x60\x60\x60md",
            "[example](ignored.md)", "\x60\x60\x60", "~~~",
            "[example](ignored.md)", "~~~", "<!-- [x](ignored.md) -->",
            "[external](https://example.com/a)", "[same](#section)",
        ])
        self.assertEqual([x[1] for x in links(body)],
                         ["page.md#heading", "space file.png", "other.md",
                          "https://example.com/a", "#section"])

    def test_resolution(self):
        self.assertEqual(resolve_link("docs/a.md", "../space%20file.md?q=1#title"),
                         "space file.md")
        self.assertEqual(resolve_link("docs/a.md", "/README.md"), "README.md")
        self.assertIsNone(resolve_link("a.md", "https://example.org/a"))
        self.assertIsNone(resolve_link("a.md", "#section"))
        with self.assertRaises(ValueError):
            resolve_link("docs/a.md", "../../escape.md")
        with self.assertRaises(ValueError):
            resolve_link("a.md", "%2e%2e/escape.md")

    def test_missing_and_untracked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs").mkdir()
            (root / "docs/live.md").write_text("ok")
            (root / "local.md").write_text("not tracked")
            docs = {"README.md": "[ok](docs/live.md) [dir](docs) [bad](missing.md) [local](local.md)"}
            count, errors = check_links(root, docs, {"README.md", "docs/live.md"})
            self.assertEqual(count, 4)
            self.assertEqual(len(errors), 2)
            self.assertTrue(any("missing.md" in e for e in errors))
            self.assertTrue(any("local.md" in e for e in errors))


class ADRTests(unittest.TestCase):
    def test_index_and_independent_weather_namespace(self):
        docs = {
            "docs/adr/0001-gate.md": "# gate",
            "weather-studio/docs/adr/0001-weather.md": "# weather",
            ADR_INDEX: "| [ADR-0001](0001-gate.md) | Gate | Accepted; binding |",
        }
        self.assertEqual(check_adrs(docs), (1, 2, []))
        docs["docs/adr/0002-new.md"] = "# not indexed"
        self.assertTrue(any("missing or mismatched ADR-0002" in e for e in check_adrs(docs)[2]))
        docs["docs/adr/0001-copy.md"] = "# duplicate"
        self.assertTrue(any("duplicate ADR number" in e for e in check_adrs(docs)[2]))

    def test_bad_index_status_and_reserved_number(self):
        docs = {
            "docs/adr/0010-new.md": "# reserved",
            ADR_INDEX: "| [ADR-0010](0010-new.md) | Gate | Unknown |",
        }
        errors = check_adrs(docs)[2]
        self.assertTrue(any("reserved" in e for e in errors))
        self.assertTrue(any("malformed" in e for e in errors))

    def test_required_inventory(self):
        self.assertTrue(check_required({}))
        docs = {p: "" for p in REQUIRED}
        docs["docs/README.md"] = "\n".join(
            "[doc](/" + p + ")" for p in sorted(REQUIRED - {"docs/README.md"})
        )
        self.assertEqual(check_required(docs), [])


class ProfileTests(unittest.TestCase):
    def setUp(self):
        self.profiles = [{"name": "asset-build", "tools": ["go"]},
                         {"name": "engine-integration", "tools": ["go", "godot"]}]
        self.table = "\n".join([
            PROFILE_START, "| Profile | When to use | Tools |", "| --- | --- | --- |",
            "| Asset Build (\x60asset-build\x60) | Build | \x60go\x60 |",
            "| Engine Integration (\x60engine-integration\x60) | Engine | \x60go\x60, \x60godot\x60 |",
            PROFILE_END,
        ])
        self.workflow = "\n".join([
            "      profile:", "        type: choice",
            "        options: [asset-build, engine-integration]", "      package_apk:", "",
        ])

    def test_agreement(self):
        self.assertEqual(check_profiles(self.table, self.profiles, self.workflow), (2, []))

    def test_tool_drift(self):
        errors = check_profiles(self.table.replace("\x60godot\x60", "\x60blender\x60"),
                                self.profiles, self.workflow)[1]
        self.assertTrue(any("documented tools" in e for e in errors))

    def test_dispatch_drift_and_missing_marker(self):
        errors = check_profiles(self.table, self.profiles,
                                self.workflow.replace("engine-integration]", "full]"))[1]
        self.assertTrue(any("workflow_dispatch" in e for e in errors))
        self.assertTrue(check_profiles(self.table.replace(PROFILE_END, ""),
                                       self.profiles, self.workflow)[1])

    def test_duplicate_row(self):
        line = "| Asset Build (\x60asset-build\x60) | Build | \x60go\x60 |"
        errors = check_profiles(self.table.replace(line, line + "\n" + line),
                                self.profiles, self.workflow)[1]
        self.assertTrue(any("duplicate CI profile" in e for e in errors))


class DirectionTests(unittest.TestCase):
    def setUp(self):
        self.docs = {
            "AGENTS.md": "# Agent instructions\n[Direction](docs/PRODUCT_DIRECTION.md) [Task](docs/CURRENT_STATE.md)\n## Build troubleshooting",
            "docs/CURRENT_STATE.md": "<!-- active-direction:start -->\nart_direction: stylized_noir\ncamera_contract: view_independent\nlegacy_asset: regression_only\nactive_task: AD01\n<!-- active-direction:end -->",
        }

    def test_active_direction(self):
        self.assertEqual(check_direction(self.docs), [])
        self.docs["docs/CURRENT_STATE.md"] = self.docs["docs/CURRENT_STATE.md"].replace("AD01", "AD02")
        self.assertEqual(check_direction(self.docs), [])

    def test_reject_drift(self):
        original = self.docs["docs/CURRENT_STATE.md"]
        for before, after in (("stylized_noir", "photorealism"), ("view_independent", "fixed_camera"),
                              ("regression_only", "active_art"), ("AD01", "old_01"),
                              ("active_task: AD01", "active_task: AD01\nactive_task: AD02")):
            with self.subTest(after=after):
                self.docs["docs/CURRENT_STATE.md"] = original.replace(before, after)
                self.assertTrue(check_direction(self.docs))
        self.docs["docs/CURRENT_STATE.md"] = original
        self.docs["AGENTS.md"] = "# Agent instructions\n## Build troubleshooting\n[Direction](docs/PRODUCT_DIRECTION.md)"
        self.assertTrue(check_direction(self.docs))
