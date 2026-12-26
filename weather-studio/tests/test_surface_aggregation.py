import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from surface_aggregation import aggregate

def row(i, zone="roof"):
    return dict(zone_id=zone,element_id=f"block.{i}",node_path="Stone",material_id="stone",snow_retention=.8,water_absorption=.1,drainage_per_second=.2,min_m=[i,0,0],size_m=[1,1,1])

class AggregationTests(unittest.TestCase):
    def test_scale_and_stability(self):
        rows=[row(i) for i in range(1024)]
        zones=aggregate(rows)
        self.assertEqual(zones,aggregate(reversed(rows)))
        self.assertEqual(len(zones),1)
        self.assertEqual(zones[0]["proxy"]["size_m"],[1024,1,1])
        self.assertEqual(zones[0]["id"],"roof")
    def test_reject_incompatible(self):
        for rows in ([row(0),dict(row(1),material_id="metal")],[row(0),row(0)],[row(i,f"z.{i}") for i in range(33)],[dict(row(0),size_m=[0,1,1])]):
            with self.assertRaises(ValueError):
                aggregate(rows)
if __name__=="__main__":
    unittest.main()
