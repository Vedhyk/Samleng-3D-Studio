"""One runner for new mechanical explainers. Use only project-owned scene scripts."""
import argparse
import contextlib
import time
import json
import os
import re
import subprocess
from pathlib import Path
from product_contract import validate, pages
from scene_dependencies import scene_sources
from product_speed import draft_frames, draft_sheet
from shot_render import BLENDER, HERE, ROOT, render, fingerprint
from episode_finish import prepare, finish
from creative_director import validate_creative_brief
from review import critique_episode, record_episode_score

_RUBBER_STAMPS = frozenset({
    'ok', 'okay', 'pass', 'passed', 'good', 'fine', 'lgtm', 'yes',
    'looks good', 'all good', 'done', 'checked', 'none', 'n/a', 'na', 'no issues',
})


def _validate_observation(key, value):
    if isinstance(value, str) and value.strip().startswith('{'):
        try:
            value = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError(f'Invalid JSON observation for {key}') from exc
    if isinstance(value, dict):
        has_frame = isinstance(value.get('frame'), int) and value['frame'] >= 1
        has_frames = isinstance(value.get('frames'), list) and len(value['frames']) > 0 and all(
            isinstance(f, int) and f >= 1 for f in value['frames'])
        if not (has_frame or has_frames):
            raise ValueError(f'Review observation for {key} must cite frame or frames')
        detail_keys = ('subject', 'observation', 'observed_defect', 'measurement', 'verification', 'correction')
        if not any(k in value and value[k] not in (None, '', [], {}) for k in detail_keys):
            raise ValueError(f'Review observation for {key} lacks defect, measurement, or verification evidence')
        return value
    if not isinstance(value, str):
        raise ValueError(f'Review observation for {key} must be text or structured evidence')
    text = value.strip()
    norm = re.sub(r'[.!?\s]+$', '', text.lower())
    if not text or norm in _RUBBER_STAMPS or len(text) < 12 or len(text.split()) < 2 or not re.search(r'\d', text):
        raise ValueError(
            f'Review observation for {key} must cite concrete frame/measurement evidence, not "{text}"'
        )
    return text


def inputs(plan):
    data=json.loads(plan.read_text())
    p=validate(data)
    from audience_plan import validate_opening
    validate_opening(data)
    if 'creative_brief' in data:
        validate_creative_brief(data['creative_brief'])
    if 'story_version' in data or 'creative_brief' in data:
        from audit_script import audit_v5_plan
        report = audit_v5_plan(data)
        if 'story_version' in data and not report['ok']:
            raise ValueError(report['issues'])
        for finding in report['issues'] + report['warnings']:
            print('Script audit:', finding)
    builder=HERE/p['builder']
    # Follow local imports without executing Blender. Keep explicit dynamic inputs.
    declared = [HERE/f for f in p.get('deps', [])]
    sources = scene_sources(HERE, [builder, *(f for f in declared if f.suffix == '.py')])
    deps = sorted((set(sources) | set(declared)) - {builder})
    deps.extend(ROOT/f for f in p.get('assets',[]))
    motion=plan.with_suffix('.motion.json')
    if motion.is_file():
        if 'story_version' in data:
            probes = json.loads(motion.read_text())
            for shot in data['shots']:
                if shot['beat'] == 'proof' and shot['cue'] not in probes:
                    raise ValueError(f"Missing proof motion probe for {shot['cue']}")
        deps.append(motion)
    elif 'creative_brief' in data:
        raise ValueError(f'V5 episode requires motion probe config: {motion.name}')
    audio=[HERE/f for f in p.get('audio_deps',[])]
    for file in [builder,*deps,*audio]:
        if not file.resolve().is_relative_to(ROOT) or not file.is_file():
            raise ValueError(f'Invalid local dependency {file}')
    font=Path('/System/Library/Fonts/Supplemental/Arial Bold.ttf')
    if font.exists():
        deps.append(font)
    return data,builder,deps


def version(plan,builder,deps):
    shared=['run_product','product_contract','episode_audio','episode_finish','speech_spans',
            'product_audit','story_pacing','build_sound','shot_render','audit_script','contact_sheet','motion_probe']
    data=json.loads(plan.read_text())
    from blender_checks import dependencies
    shared.extend(dependencies(data['production']))
    shared.append('product_speed')
    if 'audience' in data:
        shared.append('audience_plan')
    audio=[HERE/f for f in data['production'].get('audio_deps',[])]
    if data['production'].get('overlay')=='rice':
        shared.append('rice_overlay')
    sounds=[ROOT/'promo-video/assets-library/sfx'/f'{name}.mp3'
            for _,name,_ in data['production']['impacts'] if name.startswith('click')]
    return fingerprint([plan,builder,*deps,*audio,*sounds,*(HERE/f'{name}.py' for name in shared)],
                       [os.environ.get(k) for k in ('SAMLENG_3D_VOICE','SAMLENG_3D_RATE')])


def review(preview_dir,stamp,observations=None):
    evidence=preview_dir/'preview.json'
    if not evidence.is_file() or json.loads(evidence.read_text())['version']!=stamp:
        raise ValueError('Preview missing or outdated. Run --preview, then inspect the new movie and sheets.')
    info=json.loads(evidence.read_text())
    if not all(Path(f).is_file() for f in info['files']) or fingerprint(info['files'],stamp)!=info['media']:
        raise ValueError('Preview evidence changed. Regenerate and recheck.')
    path=preview_dir/'review.json'
    if observations:
        if set(observations)!={'hook','mechanism','framing','audio'}:
            raise ValueError('Missing review observation')
        validated = {k: _validate_observation(k, v) for k, v in observations.items()}
        path.write_text(json.dumps(dict(**info,observations=validated),indent=2))
    if not path.is_file() or json.loads(path.read_text()).get('media')!=info['media']:
        raise ValueError('Inspect the preview and record the review before final rendering.')


def run(plan,preview=False,pictures_only=False,observations=None,critic_only=False,draft=False):
    data,builder,deps=inputs(plan)
    slug=data['production']['slug']
    stamp=version(plan,builder,deps)
    preview_dir=ROOT/'tmp'/f'{slug}_preview'
    out=preview_dir if preview else ROOT/'tmp'/f'{slug}_final'
    if draft:
        selected=draft_frames(data)
        folder=render(plan,builder,preview_dir,True,deps,selected=selected)
        result=draft_sheet(folder,selected,data['fps'])
        stats=json.loads((folder/'draft.json').read_text())
        print(f"Draft only: {len(selected)} samples, {stats['rendered']} rendered. {result}")
        return result
    if critic_only:
        review(preview_dir,stamp)
        report=critique_episode(preview_dir,require_review=True)
        print(json.dumps(report,indent=2))
        if report['verdict']!='PASS':
            raise ValueError(f'Critic failed with {report["diagnosis_count"]} diagnosis items')
        return report
    if observations:
        review(preview_dir,stamp,observations)
        print('Review saved for',stamp)
        return
    if not preview and not pictures_only:
        review(preview_dir,stamp)
        report=critique_episode(preview_dir,require_review=True)
        if report['verdict']!='PASS':
            raise ValueError(f'Critic blocked final render: {report["diagnoses"]}')
    if not pictures_only:
        from blender_checks import visibility
        visibility(plan,data,preview)
        prepared=prepare(plan,out)
        if not preview:
            for name in ('master.wav','captions.ass','timings.json','pacing.json'):
                if (preview_dir/name).read_bytes()!=(out/name).read_bytes():
                    raise ValueError(f'{name} changed after preview. Inspect the new preview first.')
    motion_proof=None
    if not pictures_only and plan.with_suffix('.motion.json').is_file():
        proof_path=out/'motion_proof.json'
        subprocess.run([BLENDER,'-b','--factory-startup','-t','4','--python-exit-code','1',
                        '-P',str(HERE/'motion_probe.py'),'--',str(plan),str(proof_path),
                        *(['--preview'] if preview else [])],check=True,cwd=ROOT)
        motion_proof=json.loads(proof_path.read_text())
    frames=render(plan,builder,out,preview,deps)
    if pictures_only:
        return frames
    finish(slug,plan,frames,preview,prepared,motion_proof=motion_proof)
    if preview:
        target=ROOT/'promo-video/export'
        kit=target/f'{slug}-preview-kit'
        files=[str(target/f'{slug}-preview.mp4'),str(kit/'captions.srt'),str(kit/'thumbnail.jpg')]
        files.extend(str(kit/f'check-{i+1}.jpg') for i in range(len(pages(data))))
        files.extend(str(out/f) for f in ('master.wav','captions.ass','timings.json','pacing.json'))
        info=dict(version=stamp,files=files,media=fingerprint(files,stamp))
        (out/'preview.json').write_text(json.dumps(info,indent=2))
        critique_episode(out,require_review=False)
        print('Inspect these before final:',*files,sep='\n')
    else:
        audit_info=json.loads((out/'audit.json').read_text())
        final_critic=critique_episode(preview_dir,require_review=True)
        record_episode_score(slug,data['production'].get('subject',slug),audit_info,final_critic)


def cli(default=None):
    parser=argparse.ArgumentParser(description=__doc__)
    if default is None:
        parser.add_argument('plan',type=Path)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--draft',action='store_true',help='Preview key frames only, no audio or approval')
    mode.add_argument('--plan-speech', type=Path, metavar='NEW_PLAN', help='Compile a story from measured Edge speech')
    mode.add_argument('--preview',action='store_true')
    mode.add_argument('--review',nargs=4,metavar=('MUTED_HOOK','PHYSICS','CAMERA_AND_TEXT','SOUND_AND_END'))
    mode.add_argument('--critic',action='store_true')
    parser.add_argument('--pictures-only',action='store_true')
    parser.add_argument('--brief',action='store_true',help='Save verbose output under tmp and print a summary')
    args=parser.parse_args()
    if args.draft and args.pictures_only:
        parser.error('--draft already renders pictures only')
    notes=dict(zip(('hook','mechanism','framing','audio'),args.review)) if args.review else None
    plan=default or args.plan.resolve()
    if args.plan_speech:
        from audio_first_plan import plan_speech
        return plan_speech(plan, args.plan_speech.resolve())
    options=(plan,args.preview,args.pictures_only,notes,args.critic,args.draft)
    if not args.brief or args.draft or notes:
        return run(*options)
    data,_,_=inputs(plan)
    slug=data['production']['slug']
    stage='preview' if args.preview or args.critic else 'final'
    out=ROOT/'tmp'/f'{slug}_{stage}'
    out.mkdir(exist_ok=True,parents=True)
    log=out/('critic.log' if args.critic else 'production.log')
    start=time.monotonic()
    try:
        with log.open('w') as stream, contextlib.redirect_stdout(stream):
            result=run(*options)
    except Exception:
        print(f'Details: {log}')
        raise
    if args.critic:
        print(f"Critic {result['verdict']} | {out/'critic_report.json'}")
        return result
    stats=json.loads((out/'frames.json').read_text())
    summary=f"{stage} {time.monotonic()-start:.1f}s | rendered {stats['rendered']}/{stats['expected']}"
    if args.pictures_only:
        print(summary,'|',stats['path'])
        return result
    audit=json.loads((out/'audit.json').read_text())
    suffix='preview' if args.preview else f"{data['frames']/data['fps']:g}s"
    print(f"{summary} | {audit['i']} LUFS | {audit['tp']} dBTP | {len(pages(data))} sheets")
    print(ROOT/'promo-video/export'/f'{slug}-{suffix}.mp4')
    return result


if __name__=='__main__':
    cli()
