"""Synthetic calibration contracts: no product catalogue or policy on import."""
import copy
import unittest
from fit_lighting import FACTORS, CHANNELS, linear, srgb, error, fit, predict, check_profile, candidate_state, choose_candidate, guard_violations, validate_policy

def fixture_policy(prefix="sample"):
    return {"schema":1,"policy_id":"fixture-v1","metric":"mean_absolute_srgb_equivalent_of_linear_roi_means",
            "fit_min_improvement":.15,"holdout_max_regression_rgb":2,"material_max_regression_rgb":2,
            "emissive_max_regression_rgb":2,"emissive_max_clip_growth":.02,"clip_threshold_rgb":250,
            "search_factors":list(FACTORS),"balance_penalty":.25,
            "sample_roles":{"fit":[prefix+"_a",prefix+"_b"],"holdout":[prefix+"_c"],"emissive":[prefix+"_d"]}}

def responses_for(policy, special=False):
    ids=sum(policy["sample_roles"].values(),[])
    hold=policy["sample_roles"]["holdout"][0]
    base={mid:[.01]*3 for mid in ids}
    slopes={"ambient":.15,"key":.35,"fill":.20}
    responses={}
    for ch in CHANNELS:
        responses[ch]={}
        for f in FACTORS:
            row={}
            for mid in ids:
                slope=sum(slopes.values()) if ch=="combined" else slopes[ch]
                if special and mid==hold:
                    slope=.6 if ch in ("ambient","combined") else 0
                row[mid]=[.01+slope*f]*3
            responses[ch][f]=row
    return base,responses

class LightingTests(unittest.TestCase):
    def test_profile_identity(self):
        meta={"schema":2,"profile":"night","profile_settings":{"key_energy":.75},"spec":{"profiles":{"night":{"key_energy":.75}}}}
        self.assertEqual(check_profile(meta,"night"),{"key_energy":.75})
        with self.assertRaises(AssertionError): check_profile(meta,"warm")
        meta["profile_settings"]={"key_energy":1.0}
        with self.assertRaises(AssertionError): check_profile(meta,"night")

    def test_emission_guards(self):
        p=fixture_policy()
        self.assertEqual(candidate_state(40,5,20,10,[(3,4),(2,3)],[.01],p),"CANDIDATE")
        self.assertEqual(candidate_state(40,5,20,10,[(3,6),(2,3)],[.01],p),"REWORK")
        self.assertEqual(candidate_state(40,5,20,10,[(3,4),(2,3)],[.03],p),"REWORK")
        self.assertEqual(candidate_state(40,5,20,23,[(3,4),(2,3)],[.01],p),"REWORK")

    def test_every_material_has_guard(self):
        p=fixture_policy()
        mid=p["sample_roles"]["fit"][0]
        self.assertIn("material:"+mid,guard_violations(40,5,20,10,{mid:{"before":1,"after":4}},[],p))
        self.assertEqual(guard_violations(40,5,20,10,{mid:{"before":1,"after":3}},[],p),[])

    def test_interchangeable_roles_and_holdout(self):
        for prefix in ("sample","alternate"):
            p=fixture_policy(prefix)
            base,responses=responses_for(p,True)
            target={mid:[.16]*3 for mid in base}
            target[p["sample_roles"]["holdout"][0]]=[.61]*3
            choice=choose_candidate(target,base,responses,p)
            self.assertGreater(choice["feasible_candidates"],0)
            self.assertEqual(choice["factors"],(1.0,0.0,0.0))
            self.assertEqual(choice["violations"],[])
            wrong=copy.deepcopy(target);wrong.pop(next(iter(wrong)))
            with self.assertRaises(AssertionError): choose_candidate(wrong,base,responses,p)

    def test_invalid_policy(self):
        p=fixture_policy()
        with self.assertRaises(AssertionError): validate_policy(dict(p,search_factors=[0,1]))
        p["sample_roles"]["holdout"]=p["sample_roles"]["fit"]
        with self.assertRaises(AssertionError): validate_policy(p)

    def test_srgb_roundtrip(self):
        for v in range(256):
            self.assertAlmostEqual(srgb(linear(v)),v,places=8)

    def test_fit_reduces_reflected_error(self):
        p=fixture_policy()
        p["sample_roles"]["emissive"]=[]
        base,responses=responses_for(p)
        target=predict(base,responses,(.35,.35,.35))
        _,factors,score,heldout=fit(target,base,responses,p)
        self.assertEqual(factors,(.35,.35,.35))
        self.assertLess(score,1e-8)
        self.assertLess(heldout,1e-8)
        self.assertGreater(error(target,responses["combined"][1.0],p["sample_roles"]["fit"]),10)

    def test_zero_response_does_not_invent_improvement(self):
        p=fixture_policy()
        base={mid:[.05]*3 for mid in sum(p["sample_roles"].values(),[])}
        responses={ch:{f:base for f in FACTORS} for ch in CHANNELS}
        target={mid:[.2]*3 for mid in base}
        _,_,score,_=fit(target,base,responses,p)
        self.assertAlmostEqual(score,error(target,base,p["sample_roles"]["fit"]))
