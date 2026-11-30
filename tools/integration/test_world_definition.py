import copy
import json
import unittest
from verify_components import ROOT
from verify_world_definition import validate, run

class WorldDefinitionTests(unittest.TestCase):
    def test_existing_fixture(self):
        self.assertEqual(run()["status"],"DESIGN_FIXTURE_VALIDATED")
    def test_reject_invalid(self):
        d=json.loads((ROOT/"docs/examples/world-definition-s01.json").read_text())
        layout=(ROOT/"city/district_layout.gd").read_text()
        registry=json.loads((ROOT/"sdk/registry.json").read_text())
        for field,value in [("id","car_demo_01"),("street_id","unknown"),("position",[0,0,0]),("dimensions",[1,2,3])]:
            bad=copy.deepcopy(d)
            bad["entities"][0][field]=value
            with self.assertRaises((ValueError,StopIteration)):
                validate(bad,layout,registry)
