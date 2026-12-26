import copy
import unittest
from verify_world_definition import validate

class WorldDefinitionTests(unittest.TestCase):
    def fixture(self):
        layout='const ROAD_CENTERS: Array[float] = [2.0]\nconst ROAD_WIDTH: float = 6.0\n\t{"id":"fixture_building","x":7.0,"z":9.0,"w":2.0,"d":3.0,"h":4.0},\n'
        registry={"assets":[{"id":"fixture_building","dimensions_m":[2,3,4]}]}
        d={"schema_version":"0.1-draft","status":"design_fixture_not_runtime","units":"m","coordinate_system":"Godot Y-up",
           "city":{"id":"fixture_city"},"district":{"id":"fixture_district","city_id":"fixture_city"},
           "street":{"id":"fixture_street","district_id":"fixture_district","axis":"x","center_z":2,"width":6},
           "entities":[{"id":"fixture_building","kind":"building","street_id":"fixture_street","position":[7,0,9],"dimensions":[2,3,4],"preset":"fixture"},
                       {"id":"fixture_vehicle","kind":"vehicle","street_id":"fixture_street","position":[0,0,2],"preset":"fixture"}]}
        return d,layout,registry

    def test_explicit_and_empty_placement(self):
        d,layout,registry=self.fixture()
        self.assertEqual(validate(d,layout,registry)["status"],"DESIGN_FIXTURE_VALIDATED")
        d["entities"].pop(0)
        self.assertEqual(validate(d,layout,{"assets":[]})["entities"],["fixture_vehicle"])

    def test_reject_invalid(self):
        d,layout,registry=self.fixture()
        for field,value in [("id","fixture_vehicle"),("street_id","unknown"),("position",[0,0,0]),("dimensions",[1,2,3])]:
            bad=copy.deepcopy(d)
            bad["entities"][0][field]=value
            with self.assertRaises(ValueError): validate(bad,layout,registry)
        with self.assertRaises(ValueError): validate(d,layout,{"assets":[]})
