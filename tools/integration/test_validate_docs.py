import hashlib
import json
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
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.scope = "world-definition/sample_world/"
        self.tracked = set()
        self.contract = {
            "schema": 1, "revision": 1, "world_id": "sample",
            "direction": {"art_direction": "sample_visual", "camera_contract": "view_independent", "legacy_asset": "retired"},
            "allowed_tasks": ["A01", "A02"],
            "files": {}, "approvals": {},
            "content_only_terms": ["sample_visual", "example-reference.webp"],
        }
        for role in ("references", "visual_rules", "architecture"):
            path = self.scope + role + ".md"
            self.contract["files"][role] = {"path": path, "git_blob": self.write(path, b"example")}
            self.contract["approvals"][role] = {"status": "APPROVED", "role": "owner", "authority": "owner", "date": "2026-01-01", "decision_ref": "decision 1"}
        self.docs = {"AGENTS.md": "docs/PRODUCT_DIRECTION.md docs/CURRENT_STATE.md docs/WORLD_AUTHORING.md docs/ARCHITECTURE_MAP.md"}
        self.pin()

    def write(self, path, raw):
        f = self.root / path
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(raw)
        self.tracked.add(path)
        return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()

    def pin(self):
        path = self.scope + "world-contract.md"
        body = "<!-- world-contract:start -->\n\x60\x60\x60json\n" + json.dumps(self.contract) + "\n\x60\x60\x60\n<!-- world-contract:end -->"
        blob = self.write(path, body.encode())
        fields = dict(self.contract["direction"], active_task="A01", world_contract=path, world_contract_git_blob=blob)
        self.docs["docs/CURRENT_STATE.md"] = "<!-- active-direction:start -->\n" + "\n".join(f"{k}: {v}" for k, v in fields.items()) + "\n<!-- active-direction:end -->"

    def check(self):
        return check_direction(self.docs, self.root, self.tracked)

    def test_selected_world_and_allowed_task(self):
        self.assertEqual(self.check(), [])
        self.docs["docs/CURRENT_STATE.md"] = self.docs["docs/CURRENT_STATE.md"].replace("active_task: A01", "active_task: A02")
        self.assertEqual(self.check(), [])
        self.contract["direction"]["art_direction"] = "different_world_direction"
        self.pin()
        self.assertEqual(self.check(), [])

    def test_reject_direction_task_and_invariant_drift(self):
        original = self.docs["docs/CURRENT_STATE.md"]
        for before, after in (("sample_visual", "different"), ("view_independent", "fixed_camera"), ("retired", "active_art"), ("A01", "unknown"), ("active_task: A01", "active_task: A01\nactive_task: A02")):
            with self.subTest(after=after):
                self.docs["docs/CURRENT_STATE.md"] = original.replace(before, after)
                self.assertTrue(self.check())
        self.pin()
        self.contract["direction"]["camera_contract"] = "fixed_camera"
        self.pin()
        self.assertTrue(self.check())

    def test_pinned_sources_and_contract(self):
        p = self.contract["files"]["references"]["path"]
        self.write(p, b"substitute")
        self.assertTrue(self.check())
        self.write(p, b"example")
        self.assertEqual(self.check(), [])
        self.tracked.remove(p)
        self.assertTrue(self.check())
        self.tracked.add(p)
        self.write(self.scope + "world-contract.md", b"unapproved")
        self.assertTrue(self.check())

    def test_human_approval_and_delegation(self):
        a = self.contract["approvals"]["references"]
        a["status"] = "PENDING"
        self.pin()
        self.assertTrue(self.check())
        a["status"] = "APPROVED"
        a["role"] = "agent"
        self.pin()
        self.assertTrue(self.check())
        a["role"] = "delegated_reviewer"
        self.pin()
        self.assertTrue(self.check())
        a["delegation_ref"] = "owner decision 2"
        self.pin()
        self.assertEqual(self.check(), [])
        self.contract["approvals"]["architecture"]["status"] = "APPROVED_EXISTING_SCOPE"
        self.pin()
        self.assertEqual(self.check(), [])

    def test_general_docs_are_world_independent(self):
        self.docs["docs/PRODUCT_DIRECTION.md"] = "sample-visual"
        self.assertTrue(self.check())
        self.docs["docs/PRODUCT_DIRECTION.md"] = "generic rules"
        self.docs["docs/ARCHITECTURE_MAP.md"] = "example-reference.webp"
        self.assertTrue(self.check())
        self.docs["docs/ARCHITECTURE_MAP.md"] = "generic map"
        self.docs["docs/DEVELOPMENT_LOG.md"] = "sample_visual historical record"
        self.assertEqual(self.check(), [])

    def test_required_agent_links(self):
        self.docs["AGENTS.md"] = "# Agent instructions"
        self.assertTrue(self.check())

    def test_nested_rule_pins_and_required_hierarchy(self):
        rule = "category/RULES.md"
        rule_path = self.scope + rule
        digest = self.write(rule_path, b"local rule")
        # A tracked rule cannot bypass validation by omitting the hierarchy role.
        self.assertTrue(any("require a pinned reference hierarchy" in e for e in self.check()))
        hierarchy = self.scope + "reference-hierarchy.md"
        body = (
            "```text\ncategory/\n  leaf\n```\n\n"
            "| Node document | Git blob |\n|---|---|\n"
            f"| [{rule}]({rule}) | `{digest}` |\n"
        )
        self.contract["files"]["reference_hierarchy"] = {
            "path": hierarchy, "git_blob": self.write(hierarchy, body.encode())
        }
        self.pin()
        self.assertEqual(self.check(), [])
        # Keep the outer contract and hierarchy bytes unchanged.
        self.write(rule_path, b"modified local rule")
        self.assertTrue(any("world file identity mismatch: " + rule_path in e for e in self.check()))
        self.write(rule_path, b"local rule")
        self.assertEqual(self.check(), [])
        self.write(self.scope + "category/leaf/RULES.md", b"unregistered child")
        self.assertTrue(any("unregistered" in e for e in self.check()))

class CurrentStateTests(unittest.TestCase):
    def test_requires_linked_archive_and_concise_state(self):
        from validate_docs import check_current_state
        state = "docs/CURRENT_STATE.md"
        archive = "docs/archive/status.md"
        docs = {state: "[History](archive/status.md)", archive: "# History"}
        self.assertEqual(check_current_state(docs), [])
        self.assertTrue(check_current_state({state: docs[state]}))
        docs[state] += "\n" * 121
        self.assertTrue(check_current_state(docs))
