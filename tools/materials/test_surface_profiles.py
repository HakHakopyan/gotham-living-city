"""Schema/compatibility regression tests for reusable optical surface responses."""
import copy
import unittest
from validate_catalog import load, load_surface_profiles, validate_surface_profiles

class SurfaceProfileTests(unittest.TestCase):
    def setUp(self):
        self.catalog,_=load()
        self.profiles=load_surface_profiles()
    def test_registered_ids(self):
        self.assertEqual(validate_surface_profiles(self.catalog,self.profiles),2)
        self.assertIn("bronze_patinated_01",self.profiles["profiles"])
        self.assertIn("limestone_neutral_01",self.profiles["profiles"])
    def test_unknown_id_rejected(self):
        doc=copy.deepcopy(self.profiles)
        doc["profiles"]["car_paint_unregistered"]={"wet_albedo_factor":0.8,"wet_roughness":0.2,"wet_normal_factor":1}
        with self.assertRaisesRegex(ValueError,"unknown response material"):
            validate_surface_profiles(self.catalog,doc)
    def test_invalid_coefficient_rejected(self):
        for value in (-0.1,1.1,float("nan"),"0.3"):
            with self.subTest(value=value):
                doc=copy.deepcopy(self.profiles)
                doc["profiles"]["bronze_patinated_01"]["wet_roughness"]=value
                with self.assertRaisesRegex(ValueError,"invalid response range"):
                    validate_surface_profiles(self.catalog,doc)
    def test_missing_field_rejected(self):
        doc=copy.deepcopy(self.profiles)
        del doc["profiles"]["limestone_neutral_01"]["wet_normal_factor"]
        with self.assertRaisesRegex(ValueError,"invalid response fields"):
            validate_surface_profiles(self.catalog,doc)

if __name__=="__main__":
    unittest.main()
