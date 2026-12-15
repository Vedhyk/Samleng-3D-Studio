"""Per-frame decoded product measurements. No estimate of audience response."""
import csv
import subprocess
import numpy as np


def _roi_box(proof_entry):
    if 'roi' in proof_entry:
        x0, y0, x1, y1 = proof_entry['roi']
    else:
        pts = proof_entry.get('startPoints', []) + proof_entry.get('endPoints', [])
        if not pts:
            raise ValueError('Motion proof entry missing ROI points')
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        x0, y0, x1, y1 = min(xs), min(ys), max(xs), max(ys)
    sx, sy = 234.0 / 1080.0, 416.0 / 1920.0
    pad = 4
    rx0 = max(0, int(x0 * sx) - pad)
    ry0 = max(0, int(y0 * sy) - pad)
    rx1 = min(234, max(rx0 + 12, int(x1 * sx) + pad))
    ry1 = min(416, max(ry0 + 12, int(y1 * sy) + pad))
    return rx0, ry0, rx1, ry1


def decode_check(video, data, report, motion_proof=None):
    total=data['frames']
    proc=subprocess.run(['ffmpeg','-v','error','-xerror','-i',str(video),'-vn','-ar','48000',
                         '-ac','1','-f','f32le','-'],capture_output=True,check=True)
    samples=np.frombuffer(proc.stdout,dtype='<f4')[:total*1600].reshape(total,1600)
    captions=['']*total
    for card in data['cards']:
        for f in range(card['first']-1,card['last']):
            if captions[f]:
                raise ValueError('Caption overlap')
            captions[f]=card['text'].replace('\n',' ')
    events={}
    for k,f in data['events'].items():
        events[f]=','.join(filter(None,[events.get(f),k]))
    shots=[s['shot'] for s in data['shots'] for _ in range(s['first'],s['last']+1)]
    needed_frames=set()
    if motion_proof:
        for name in data['production']['checks']:
            if name in motion_proof:
                needed_frames.update((motion_proof[name]['before'],motion_proof[name]['after']))
    saved_planes={}
    deltas=[]
    prev=None
    cmd=['ffmpeg','-v','error','-xerror','-i',str(video),'-an','-vf','scale=234:416',
         '-pix_fmt','gray','-f','rawvideo','-']
    with subprocess.Popen(cmd,stdout=subprocess.PIPE) as stream, report.open('w',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(['frame','seconds','shot','event','core_luma','core_sd','core_change',
                         'audio_rms_dbfs','caption'])
        for i in range(total):
            buf=stream.stdout.read(234*416)
            if len(buf)!=234*416:
                stream.kill()
                raise ValueError(f'Missing decoded frame {i+1}')
            plane=np.frombuffer(buf,dtype=np.uint8).reshape(416,234)
            if (i+1) in needed_frames:
                saved_planes[i+1]=plane.copy()
            core=plane[160:335].astype(np.int16)
            if plane.std()<2:
                stream.kill()
                raise ValueError(f'Blank frame {i+1}')
            delta=0 if prev is None else float(np.mean(np.abs(core-prev)))
            deltas.append(delta)
            writer.writerow([i+1,round(i/30,4),shots[i],events.get(i+1,''),
                round(core.mean(),2),round(core.std(),2),round(delta,3),
                round(float(10*np.log10(1e-12+np.mean(samples[i]**2))),2),captions[i]])
            prev=core
        if stream.stdout.read() or stream.wait()!=0:
            raise ValueError('Unexpected frame count or decode error')
    if data.get('story_version') == 1:
        check_outro_motion(deltas, data['shots'][-1]['first'])
    result={}
    for name in data['production']['checks']:
        i=data['events'][name]-1
        entry=dict(maxPictureDelta=round(max(deltas[max(0,i-1):i+4]),3),
                   audioPeakDbfs=round(float(20*np.log10(1e-9+abs(samples[i]).max())),2))
        if motion_proof and name in motion_proof:
            proof=motion_proof[name]
            rx0,ry0,rx1,ry1=_roi_box(proof)
            a_plane=saved_planes[proof['before']][ry0:ry1,rx0:rx1].astype(np.int16)
            b_plane=saved_planes[proof['after']][ry0:ry1,rx0:rx1].astype(np.int16)
            roi_delta=round(float(np.mean(np.abs(b_plane-a_plane))),3)
            entry['roiDelta']=roi_delta
            entry['roiBox']=[rx0,ry0,rx1,ry1]
            if roi_delta<1.0:
                raise ValueError(f'Static target object for {name}: {entry}')
        if ('roiDelta' not in entry and entry['maxPictureDelta'] < .2) or entry['audioPeakDbfs'] < -35:
            raise ValueError(f'Inspect silent or static event {name}: {entry}')
        result[name]=entry
    return result


def check_outro_motion(deltas, first):
    # Exclude the cut itself. Require sustained movement inside the closing shot.
    if sum(d >= .2 for d in deltas[first:]) < 6:
        raise ValueError('Static outro. Animate the closing shot before the final hold.')
