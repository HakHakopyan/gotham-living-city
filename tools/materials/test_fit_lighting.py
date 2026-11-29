"""Test calibration mathematics without Blender, Godot or network."""
import unittest
from fit_lighting import FACTORS, CHANNELS, FIT, HOLDOUT, linear, srgb, error, fit, predict

class LightingTests(unittest.TestCase):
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
