"""Check the seven Blender stages without synthesizing speech or replacing an export."""
import argparse
import json
import subprocess
from tempfile import TemporaryDirectory

from blender_checks import encoded, visibility
from opening_review import variants
from run_product import inputs
from shot_render import HERE, ROOT, BLENDER, picture_plan


def read(path):
    return json.loads(path.read_text())


def verify_movie(plan, source):
    from product_audit import decode_check
    from episode_finish import inspect
    slug = source['production']['slug']
    folder = ROOT/'tmp'/f'{slug}_final'
    path = ROOT/'promo-video/export'/f"{slug}-{source['frames']/source['fps']:g}s.mp4"
    data = read(folder/'timings.json')
    # Old exports can predate an import refactor. The product runner hashes
    # code separately for preview approval. This command only rechecks media.
    def settings(item):
        return {k:v for k,v in item['production'].items() if k!='deps'}
    if settings(data)!=settings(source):
        raise ValueError(f'{slug} production settings changed')
    for field in ('shots','events','frames','fps','cast','lip_sync'):
        if data.get(field)!=source.get(field):
            raise ValueError(f'{slug} export differs from plan in {field}')
    if [c['text'] for c in data['cards']] != [c['text'] for c in source['cards']]:
        raise ValueError(f'{slug} captions changed')
    motion = read(folder/'motion_proof.json')
    audit = inspect(path,data['frames'],data['fps'])
    with TemporaryDirectory(dir=ROOT/'tmp') as work:
        audit['events'] = decode_check(path,data,Path(work)/'frames.csv',motion_proof=motion)
    checks = encoded(plan,path,data,motion,audit,folder)
    print('Verified',path.name,'motion',*checks,flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exports',action='store_true',help='Also decode the five existing final MP4s using local render evidence')
    args = parser.parse_args()
    for phase,name in ((1,'volt'),(4,'race'),(5,'summit'),(6,'duel'),(7,'voices')):
        plan = HERE/f'{name}.json'
        data,builder,_ = inputs(plan)
        picture_plan(data)
        if phase==1:
            print('1  Scene dependencies and speech-first plan',builder.name,flush=True)
            for n,config in [(2,'volt.openings.json'),(3,'volt.realism.json')]:
                clips = list(variants(read(HERE/config)))
                print(n,config,len(clips),'opening choices',flush=True)
            subprocess.run([BLENDER,'-b','--factory-startup','--python-exit-code','1',
                            '-P',str(HERE/'check_volt_realism.py')],check=True)
        else:
            print(phase,builder.name,data['frames'],'frames',flush=True)
            visibility(plan,data,True)
        if args.exports:
            verify_movie(plan,data)
    print('Blender phases 1–7 passed')


if __name__=='__main__':
    main()
