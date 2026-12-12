import hashlib
import importlib.util
import json
from pathlib import Path
import struct
import tempfile
import unittest

MODULE = Path(__file__).resolve().parents[1] / 'materials/bake_street_light_field.py'
spec = importlib.util.spec_from_file_location('light_field', MODULE)
light_field = importlib.util.module_from_spec(spec)
spec.loader.exec_module(light_field)


class LightFieldTest(unittest.TestCase):
    def test_exact_card_transform_and_dark_display(self):
        doc = {'meshes':[{'name':'display_glazing','primitives':[{'attributes':{'POSITION':0}}]},
                         {'name':'sign_face','primitives':[{'attributes':{'POSITION':1}}]}],
               'accessors':[{'min':[-1,1,-.1],'max':[1,3,.1]}, {'min':[-.5,4,0],'max':[.5,4.4,.1]}]}
        raw = json.dumps(doc).encode()
        raw += b' ' * (-len(raw)%4)
        blob = struct.pack('<4sIIII',b'glTF',2,20+len(raw),len(raw),0x4e4f534a)+raw
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); path=root/'fixture.glb'; path.write_bytes(blob)
            row={'asset':'fixture','position':[10,0,-12],'quarter_turns':0,'lighting':'warm'}
            layout={'factory':{'resources':{'fixture':{'glb_sha256':hashlib.sha256(blob).hexdigest()}},'instances':[row]}}
            cards=light_field.prepared_cards(layout,root)
            self.assertEqual(len(cards),2)
            self.assertEqual(cards[0],('display_glazing',[9,1,-12.1],[11,3,-11.9]))
            row.update(position=[-10,0,12],quarter_turns=2,lighting='off')
            cards=light_field.prepared_cards(layout,root)
            self.assertEqual(len(cards),1)
            self.assertEqual(cards[0],('sign_face',[-10.5,4,11.9],[-9.5,4.4,12]))
            row['quarter_turns']=1
            self.assertEqual(light_field.prepared_cards(layout,root),[])
            path.write_bytes(blob+b'corrupt')
            with self.assertRaisesRegex(ValueError,'stale light-card GLB'):
                light_field.prepared_cards(layout,root)

    def test_packed_road_mask_is_spatial_and_deterministic(self):
        import numpy as np
        from PIL import Image
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); path=root/'layout.json'
            path.write_text(json.dumps({'length_m':80,'road_width_m':12,'sidewalk_width_m':3,
                'factory':{'resources':{},'instances':[]}}))
            a=light_field.bake(path,root/'a'); b=light_field.bake(path,root/'b')
            self.assertEqual(a,b)
            mask=np.asarray(Image.open(root/'a/wet-mask.png'))
            self.assertEqual(mask.shape,(128,1024,3))
            self.assertGreater(mask[63:65,:,1].max(),60)
            self.assertEqual(mask[:48,:,1].max(),0)
            self.assertEqual(mask[80:,:,1].max(),0)
            self.assertGreater(mask[:,:,2].max(),40)
            self.assertGreater(np.std(mask[:,:,0]),8)
            z=np.linspace(-12,12,128)
            # Fixture plane is 9 m; road half-width 6 m, matching the bake.
            gutter=mask[np.abs(np.abs(z)-6)<.4,:,0]
            track=mask[np.abs(np.abs(z)-6*.73)<.25,:,0]
            self.assertGreater(gutter.mean(),track.mean()+35)

    def test_asphalt_maps_are_reproducible_and_nonmetallic(self):
        import numpy as np
        from PIL import Image
        module_spec=importlib.util.spec_from_file_location('surfaces', MODULE.parent/'bake_urban_surfaces.py')
        surfaces=importlib.util.module_from_spec(module_spec); module_spec.loader.exec_module(surfaces)
        a=surfaces.asphalt_maps(np.random.default_rng(42),128,np.array([80,90,100]))
        b=surfaces.asphalt_maps(np.random.default_rng(42),128,np.array([80,90,100]))
        for x,y in zip(a,b):
            np.testing.assert_array_equal(x,y)
            self.assertEqual(x.shape,(128,128,3))
        self.assertEqual(a[2][:,:,2].max(),0)
        self.assertGreater(a[2][:,:,1].std(),1)
        self.assertGreater(a[1][:,:,2].min(),220)

    def test_blade_art_preserves_physical_aspect_and_declares_two_faces(self):
        from PIL import Image
        module_spec=importlib.util.spec_from_file_location('surfaces', MODULE.parent/'bake_urban_surfaces.py')
        surfaces=importlib.util.module_from_spec(module_spec); module_spec.loader.exec_module(surfaces)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); path=root/'recipe.json'
            path.write_text(json.dumps({'seed':2,'tiles':{},'font':'DejaVuSans-Bold.ttf','subfont':'DejaVuSans.ttf',
                'signs':{'blade':{'format':'blade','title':'TEST','subtitle':'SHOP','width_cm':80,'height_cm':160,'background':'#243C3B','foreground':'#E7C58A'},
                'fascia':{'title':'TEST','subtitle':'SHOP','width_cm':328,'height_cm':64,'background':'#243C3B','foreground':'#E7C58A'}}}))
            m=surfaces.bake(path,root/'out','/usr/share/fonts/truetype/dejavu')
            self.assertTrue(m['signs']['blade']['double_sided'])
            self.assertNotIn('double_sided',m['signs']['fascia'])
            self.assertEqual(Image.open(root/'out/sign-blade.png').size,(256,512))
            self.assertEqual(Image.open(root/'out/sign-fascia.png').size,(768,192))

if __name__=='__main__': unittest.main()
