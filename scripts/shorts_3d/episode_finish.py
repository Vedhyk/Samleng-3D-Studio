"""Conform speech, encode and verify before exposing a final video and kit."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import build_sound as bs
import episode_audio as audio
from product_speed import encoded_sheets
from platform_safe_zones import wrap_caption_line
from review_dashboard import build_review_dashboard


def _format_highlight_line(tokens, active_idx, highlight_color='00FFFF', base_color='FFFFFF'):
    """Format a word list so the active word pops in highlight_color while others stay base_color."""
    parts = []
    for idx, tok in enumerate(tokens):
        color = highlight_color if idx == active_idx else base_color
        parts.append(fr'{{\c&H{color}&}}{tok}')
    return ' '.join(parts)


def _load_card_words(folder):
    """Map 1-based card id to aligned word timing dicts from speech.json if present."""
    speech_path = folder / 'speech.json'
    if not speech_path.is_file():
        return {}
    mapping = {}
    for take in json.loads(speech_path.read_text()):
        ids = take.get('ids') or []
        spans = take.get('spans') or []
        base = float(take.get('start', 0.0))
        for cid, grp in zip(ids, spans):
            mapping[int(cid)] = [
                {
                    'text': w['text'],
                    'start': float(w['start']) + base,
                    'end': float(w['end']) + base,
                }
                for w in grp
            ]
    return mapping


def captions(data, folder):
    header = r"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Speech,Arial Black,68,&H00FFFFFF,&H00FFFFFF,&H00100905,&H60050000,-1,0,0,0,100,100,0,0,1,6,2,8,30,30,265,1
Style: Note,Arial Black,49,&H00F9FFFF,&H00FFFFFF,&H00271C0D,&H00271C0D,-1,0,0,0,100,100,1,0,3,11,0,5,0,0,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    profile = data['production']
    top = profile.get('caption_y', 265)
    header = header.replace('30,30,265,1', f'30,30,{top},1')
    caption_mode = 'card' if bs.EDGE_VOICE == 'Kokoro-bm_george' else profile.get('caption_mode', 'card')
    highlight_color = profile.get('caption_highlight', '00FFFF')
    card_words = _load_card_words(folder) if caption_mode == 'word_highlight' else {}
    lines, srt = [], []

    def put(a, b, style, text):
        lines.append(f'Dialogue: 0,{bs.timestamp(a - 1)},{bs.timestamp(b)},{style},,0,0,0,,{text}')

    for c in data['cards']:
        a, b, text = c['first'], c['last'], c['text']
        label = c['speaker'] + ': ' if 'speaker' in c else ''
        color = r'{\c&H' + data['cast'][c['speaker']]['color'] + '&}' if label else ''
        srt.append(f"{c['id']}\n{bs.srt_stamp(a - 1)} --> {bs.srt_stamp(b)}\n{label}{text}\n")
        if caption_mode == 'word_highlight':
            slices = bs._split_word_slices(a, b, text.replace('\n', ' '), card_words.get(int(c['id'])))
            for sa, sb, tokens, active_idx in slices:
                put(sa, sb, 'Speech', color + _format_highlight_line(tokens, active_idx, highlight_color))
        else:
            wrapped = wrap_caption_line(text)
            put(a, b, 'Speech', color + wrapped.replace('\n', r'\N'))

    def note(a, b, x, y, label, color='FFFFFF'):
        put(a, b, 'Note', fr'{{\pos({x},{y})\c&H{color}&\fad(65,80)}}{label}')

    if profile.get('overlay') == 'rice':
        from rice_overlay import draw
        draw(data, put, note)
    for a, b, x, y, label, color in profile.get('notes', []):
        note(data['events'][a] if isinstance(a, str) else a, b, x, y, label, color)
    (folder / 'captions.ass').write_text(header + '\n'.join(lines) + '\n')
    (folder / 'captions.srt').write_text('\n'.join(srt))


def inspect(video, frames, fps=30):
    probe = json.loads(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(video)]))
    v, a = probe['streams'][:2]
    expected_rate = f'{int(fps)}/1'
    if (int(v['nb_frames']) != frames or v['avg_frame_rate'] != expected_rate
            or (v['width'], v['height']) != (1080, 1920) or a['sample_rate'] != '48000'
            or any(abs(float(s['duration']) - frames / fps) > .03 for s in (v, a))):
        raise RuntimeError('Stream duration, dimensions or rate mismatch')
    metrics = audio.meter(video)
    if not (abs(metrics['i'] + 13.2) <= .4 and metrics['tp'] <= -1):
        raise RuntimeError(metrics)
    return dict(duration=float(v['duration']), frames=int(v['nb_frames']), **metrics)


def prepare(plan,out):
    from product_contract import validate as validate_edit
    out.mkdir(parents=True,exist_ok=True)
    target=bs.ROOT/'promo-video/export'
    target.mkdir(parents=True,exist_ok=True)
    data=json.loads(plan.read_text())
    validate_edit(data)
    bs.EDGE_VOICE=os.getenv('SAMLENG_3D_VOICE','en-US-BrianNeural')
    bs.EDGE_RATE=os.getenv('SAMLENG_3D_RATE','+4%')
    if 'planned_voice' in data and data['planned_voice'] != dict(voice=bs.EDGE_VOICE, rate=bs.EDGE_RATE):
        raise ValueError('Voice or rate changed. Recompile with --plan-speech before rendering.')
    voice=audio.speech(data,out,data['takes'])
    validate_edit(data)
    from story_pacing import check_speech
    check_speech(data, out)
    fx=audio.effects(data['events'],len(voice),data['production'],reveal_path=out/'reveal.json',voice=voice)
    if fx.ndim==2:
        bs.save(out/'effects.wav',fx)
    bgm=audio.bgm_bed(voice,len(voice),data['production'])
    master=audio.master(voice,fx,out,bgm=bgm)
    data['status']='Conformed to speech boundaries'
    cast=data.get('cast',{})
    data.update(voice={k:v['voice'] for k,v in cast.items()} or bs.EDGE_VOICE,
                rate={k:v['rate'] for k,v in cast.items()} or bs.EDGE_RATE,music=bgm is not None)
    (out/'timings.json').write_text(json.dumps(data,indent=2))
    captions(data,out)
    return data,master,dict(voiceRms=bs.db(voice),fxRms=bs.db(fx),music=bgm is not None)


def finish(slug,plan,frames,preview,prepared=None,motion_proof=None):
    out=frames.parent
    target=bs.ROOT/'promo-video/export'
    data,master,levels=prepared or prepare(plan,out)
    from product_contract import pages
    profile=data['production']
    if profile['slug']!=slug:
        raise ValueError('Wrong export slug')
    fps = int(data.get('fps', 30))
    name=slug+('-preview' if preview else f"-{data['frames']/fps:g}s")
    candidate=out/'encoded.mp4'
    vf=('scale=1080:1920:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709:'
        'flags=lanczos,format=yuv420p,ass=captions.ass')
    subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(fps),'-start_number','1','-i',
                    str(frames/'frame_%04d.jpg'),'-i','master.wav','-vf',vf,'-color_range','tv',
                    '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
                    '-c:v','libx264','-threads','6','-preset','veryfast' if preview else 'fast',
                    '-crf','20' if preview else '16','-c:a','aac','-b:a','192k','-movflags','+faststart',
                    str(candidate)],cwd=out,check=True)
    result=inspect(candidate,data['frames'],fps=fps)
    if profile.get('ambience')=='summit':
        channels = int(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
            '-show_entries','stream=channels','-of','csv=p=0',str(candidate)]))
        if channels!=2:
            raise ValueError('Stereo mix lost during encoding')
        result['channels'] = channels
    from product_audit import decode_check
    result['events']=decode_check(candidate,data,out/'frames.csv',motion_proof=motion_proof)
    from blender_checks import encoded
    checks=encoded(plan,candidate,data,motion_proof,result,out)
    if checks:
        result['sceneChecks']=checks
    result.update(master=master,voice=data['voice'],rate=data['rate'],**levels,peakCPS=max(c['cps'] for c in data['cards']),
                  renderSignature=frames.name)
    kit=target/(slug+('-preview' if preview else '')+'-kit')
    kit.mkdir(exist_ok=True)
    sheets=pages(data)
    encoded_sheets(candidate,kit,sheets,fps)
    for old in kit.glob('check-*.jpg'):
        suffix=old.stem[6:]
        if suffix.isdecimal() and int(suffix)>len(sheets):
            old.replace(out/('previous-'+old.name))
    cover=frames/("frame_%04d.jpg"%profile['cover_frame'])
    (out/'cover.txt').write_text(profile['cover'])
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(cover),'-vf',
                    "scale=1080:1920,drawtext=font='Arial Black':textfile=cover.txt:expansion=none:"
                    f"fontsize=66:x=(w-text_w)/2:y={profile.get('cover_y',280)}:fontcolor=white:borderw=6:bordercolor=black",
                    '-frames:v','1','-q:v','2',str(kit/'thumbnail.jpg')],cwd=out,check=True)
    (out/'audit.json').write_text(json.dumps(result,indent=2))
    for file in ['captions.srt','captions.ass','timings.json','audit.json','frames.csv','speech.json']:
        shutil.copyfile(out/file,kit/file)
    if 'audience' in data:
        from audience_plan import review_notes
        (kit/'audience.md').write_text(review_notes(data['audience']))
    (kit/'post_copy.md').write_text('# '+profile['title']+'\n\n'+profile['description']+'\n')
    for key,report in checks.items():
        (kit/f'{key}.json').write_text(json.dumps(report,indent=2))
    candidate.replace(target/(name+'.mp4'))
    build_review_dashboard(kit,f'../{name}.mp4')
    print(json.dumps(result,indent=2))
