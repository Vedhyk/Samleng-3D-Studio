"""Cross-subject tests. No Blender, voice provider or network invocation."""
import copy
import json
import tempfile
import unittest
from pathlib import Path

import episode_audio
import episode_finish
import product_contract
from run_product import inputs, review, version
from shot_render import HERE, fingerprint


class NextEpisodeTests(unittest.TestCase):
    def setUp(self):
        self.plan=HERE/'gear_demo.json'
        self.data,self.builder,self.deps=inputs(self.plan)
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.out=Path(self.tmp.name)

    def test_no_prior_episode_contamination(self):
        episode_finish.captions(self.data,self.out)
        ass=(self.out/'captions.ass').read_text()
        self.assertIn('HALF TURN',ass)
        self.assertNotIn('WATER',ass)
        self.assertNotIn('SPRING',ass)
        self.assertIn('0:00:09.00',ass)
        fx=episode_audio.effects(self.data['events'],270*1600,self.data['production'])
        self.assertEqual(len(fx),270*1600)
        self.assertLess(abs(fx[30*1600:60*1600]).max(),.03)

    def test_rice_compatibility(self):
        data,_,_=inputs(HERE/'rice_v4.json')
        episode_finish.captions(data,self.out)
        ass=(self.out/'captions.ass').read_text()
        self.assertIn('SPRING UNDER TENSION',ass)
        self.assertNotIn('HALF TURN',ass)
        self.assertEqual(data['frames'],1620)

    def test_unspaced_caption_needs_an_editorial_break(self):
        self.data['cards'][0]['text']='x'*26
        with self.assertRaisesRegex(ValueError,'explicit line break'):
            product_contract.validate(self.data)
        self.data['cards'][0]['text']='x'*13+chr(10)+'x'*13
        product_contract.validate(self.data)
        episode_finish.captions(self.data,self.out)

    def test_bad_label_reference(self):
        self.data['production']['notes'][0][0]='missing'
        with self.assertRaisesRegex(ValueError,'Invalid overlay'):
            product_contract.validate(self.data)

    def test_router_matches_nonadjacent_terms(self):
        import subprocess
        def route(prompt):
            return subprocess.check_output(['sh',str(HERE.parent/'skill_router_hook.sh')],
                input=json.dumps({'lastUserInput':prompt}),text=True)
        for prompt in (
            'Create a 3D mechanical explainer',
            'ធ្វើវីដេអូ 3D អំពីម៉ាស៊ីនកាហ្វេ',
            'ធ្វើវីដេអូ 3D ពន្យល់ពីរបៀបដំណើរការម៉ាស៊ីន',
            'សូមធ្វើចលនា ៣ឌី',
            'ធ្វើវីដេអូបីវិមាត្រអំពីឧបករណ៍',
            'សូមបង្កើតវីដេអូ Blender អំពីកង់ស្ពឺ',
        ):
            self.assertIn('samleng-3d-shorts', route(prompt), prompt)
        for prompt in ('Fix my audio export', 'ធ្វើវីដេអូ 2D អំពី UI'):
            self.assertNotIn('samleng-3d-shorts', route(prompt), prompt)

    def test_physics_and_hold_validation(self):
        for edit in ('order','overlap','boundary','sound','missing'):
            d=copy.deepcopy(self.data)
            if edit=='order':
                d['events']['mesh']=190
            elif edit=='overlap':
                d['holds']=[[20,30],[25,35]]
            elif edit=='boundary':
                d['holds']=[[75,95]]
            elif edit=='sound':
                d['production']['impacts']=[]
            else:
                d['production']['environment']=''
            with self.assertRaises(ValueError):
                product_contract.validate(d)

    def test_all_shots_and_actions_have_evidence(self):
        for name in ('rice_v4.json','gear_demo.json'):
            d,_,_=inputs(HERE/name)
            pages=product_contract.pages(d)
            self.assertTrue(all(0<len(page)<=12 for page in pages))
            frames=[f for page in pages for f in page]
            self.assertEqual(frames,sorted(set(frames)))
            for shot in d['shots']:
                self.assertIn(shot['last'],frames)
                self.assertIn(shot['first'],frames)
            for f in d['events'].values():
                self.assertTrue({f-1,f,f+1}<=set(frames))

    def test_unreviewed_or_changed_preview_rejected(self):
        file=self.out/'frame.jpg'
        file.write_bytes(b'one')
        files=[str(file)]
        proof=dict(version='v1',files=files,media=fingerprint(files,'v1'))
        (self.out/'preview.json').write_text(json.dumps(proof))
        with self.assertRaises(ValueError):
            review(self.out,'v1')
        for bad in (
            dict(hook='OK',mechanism='OK',framing='OK',audio='OK'),
            dict(hook='Looks good',mechanism='Works fine',framing='Clean shot',audio='Nice sound'),
        ):
            with self.assertRaises(ValueError):
                review(self.out,'v1',bad)
        review(self.out,'v1',dict(
            hook='F1-F15 visible marker at 120px',
            mechanism='F122-F136 half turn 45px',
            framing='F1-F270 both hubs inside safe zone',
            audio='F122 stop aligned -13.2 LUFS',
        ))
        review(self.out,'v1')
        structured = dict(
            hook=json.dumps({'frame': 1, 'subject': 'Marker', 'verification': {'visible': True}}),
            mechanism=json.dumps({'frames': [122, 129, 136], 'subject': 'Grip', 'measurement': {'displacement_px': 45}}),
            framing=json.dumps({'frame': 150, 'subject': 'Hubs', 'observation': 'Both hubs unobstructed'}),
            audio=json.dumps({'frame': 122, 'subject': 'Click', 'measurement': {'peak_dbfs': -13.2}}),
        )
        review(self.out,'v1',structured)
        with self.assertRaises(ValueError):
            review(self.out,'v2')
        file.write_bytes(b'two')
        with self.assertRaises(ValueError):
            review(self.out,'v1')

    def test_edit_requires_new_preview(self):
        plan=self.out/'gear_demo.json'
        plan.write_bytes(self.plan.read_bytes())
        stamp=version(plan,self.builder,self.deps)
        self.data['production']['camera']='Follow the lower shaft.'
        plan.write_text(json.dumps(self.data))
        self.assertNotEqual(stamp,version(plan,self.builder,self.deps))

    def test_quality_memory_contracts(self):
        mem_dir = HERE / 'quality_memory'
        failures = json.loads((mem_dir / 'known_failures.json').read_text())
        fixes = json.loads((mem_dir / 'verified_fixes.json').read_text())
        self.assertGreaterEqual(len(failures), 6)
        failure_ids = {item['id'] for item in failures}
        for item in failures:
            self.assertTrue(item['guard'].strip())
            file_part = item['regression_test'].split('::')[0]
            self.assertTrue((HERE / file_part).is_file(), item['regression_test'])
        for fix in fixes:
            self.assertIn(fix['addresses'], failure_ids)


if __name__=='__main__':
    unittest.main()
