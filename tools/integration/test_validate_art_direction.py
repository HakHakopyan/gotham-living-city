import copy
import json
import unittest
from verify_components import ROOT
from validate_art_direction import validate

class ConceptLockTest(unittest.TestCase):
    def setUp(self):
        self.concept=json.loads((ROOT/"docs/examples/concept-lock-v1.json").read_text())
        self.registry=json.loads((ROOT/"docs/examples/asset-art-passports.json").read_text())
    def test_existing_candidates(self):
        report=validate(ROOT,self.concept,self.registry)
        self.assertEqual(report["accepted"],0)
    def test_reject_out_of_scope(self):
        self.registry["assets"][0]["placement"]="new_district"
        with self.assertRaises(ValueError): validate(ROOT,self.concept,self.registry)
    def test_reject_reference_role_drift(self):
        self.registry["assets"][0]["references"][0]={"id":"R3","role":"architecture"}
        with self.assertRaises(ValueError): validate(ROOT,self.concept,self.registry)
    def test_reject_stale_pin(self):
        self.registry["assets"][0]["definition"]["git_blob"]="0"*40
        with self.assertRaises(ValueError): validate(ROOT,self.concept,self.registry)
    def test_no_automatic_acceptance(self):
        self.registry["assets"][0]["status"]="ACCEPTED"
        with self.assertRaises(ValueError): validate(ROOT,self.concept,self.registry)
    def test_reject_missing_reuse_reason(self):
        self.registry["assets"][0]["reuse"]["reason"]=""
        with self.assertRaises(ValueError): validate(ROOT,self.concept,self.registry)
