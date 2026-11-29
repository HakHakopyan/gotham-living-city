"""Test calibration mathematics without Blender, Godot or network."""
import unittest
from fit_lighting import FACTORS, CHANNELS, FIT, HOLDOUT, linear, srgb, error, fit, predict, check_profile, candidate_state

class LightingTests(unittest.TestCase):
    def test_profile_identity(self):
        meta={"schema":2,"profile":"night","profile_settings":{"key_energy":.75},"spec":{"profiles":{"night":{"key_energy":.75}}}}
        self.assertEqual(check_profile(meta,"night"),{"key_energy":.75})
        with self.assertRaises(AssertionError): check_profile(meta,"warm")
        meta["profile_settings"]={"key_energy":1.0}
        with self.assertRaises(AssertionError): check_profile(meta,"night")
    def test_emission_guards(self):
        self.assertEqual(candidate_state(40,5,20,10,[(3,4),(2,3)],[.01]),"CANDIDATE")
        self.assertEqual(candidate_state(40,5,20,10,[(3,6),(2,3)],[.01]),"REWORK")
        self.assertEqual(candidate_state(40,5,20,10,[(3,4),(2,3)],[.03]),"REWORK")
        self.assertEqual(candidate_state(40,5,20,23,[(3,4),(2,3)],[.01]),"REWORK")
    def test_srgb_roundtrip(self):
        for v in range(256):
            self.assertAlmostEqual(srgb(linear(v)),v,places=8)
    def test_fit_reduces_reflected_error(self):
        ids=FIT+HOLDOUT
        base={mid:[.01]*3 for mid in ids}
        slopes={"ambient":.15,"key":.35,"fill":.20}
        responses={}
        for ch in CHANNELS:
            slope=sum(slopes.values()) if ch=="combined" else slopes[ch]
            responses[ch]={f:{mid:[.01+slope*f]*3 for mid in ids} for f in FACTORS}
        target=predict(base,responses,(.35,.35,.35))
        _,factors,score,heldout=fit(target,base,responses)
        self.assertEqual(factors,(.35,.35,.35))
        self.assertLess(score,1e-8)
        self.assertLess(heldout,1e-8)
        self.assertGreater(error(target,responses["combined"][1.0],FIT),10)
    def test_zero_response_does_not_invent_improvement(self):
        base={mid:[.05]*3 for mid in FIT+HOLDOUT}
        responses={ch:{f:base for f in FACTORS} for ch in CHANNELS}
        target={mid:[.2]*3 for mid in base}
        _,_,score,_=fit(target,base,responses)
        self.assertAlmostEqual(score,error(target,base,FIT))

if __name__=="__main__":
    unittest.main()
