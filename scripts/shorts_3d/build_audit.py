"""Measurements on final decoded files. No predicted audience scores."""
from pathlib import Path
import csv
import json
import subprocess
import numpy as np

def measure(folder,plan):
    path=folder/'video.mp4'
    def read(*cmd):
        return subprocess.check_output(cmd)
    info=json.loads(read('ffprobe','-v','error','-show_streams','-of','json',path))
    vid=next(s for s in info['streams'] if s['codec_type']=='video')
    audio=next(s for s in info['streams'] if s['codec_type']=='audio')
    if (vid['width'],vid['height'],vid['r_frame_rate'],vid['nb_frames'])!=(1080,1920,'30/1','1200'):
        raise ValueError('Invalid picture format or duration')
    if abs(float(audio['duration'])-40)>.04 or audio['sample_rate']!='48000':
        raise ValueError('Incomplete audio')
    proc=subprocess.run(['ffmpeg','-xerror','-nostats','-i',path,'-vn','-af',
                         'loudnorm=I=-13:TP=-1:LRA=4:print_format=json','-f','null','-'],
                        check=True,stderr=subprocess.PIPE,text=True)
    report=json.loads(proc.stderr[proc.stderr.rindex('{'):proc.stderr.rindex('}')+1])
    sound=json.loads((folder/'sound.json').read_text())
    captions=[[] for _ in range(1200)]
    for a,b,c in sound['events']:
        for i in range(a,b): captions[i].append(c)
    if any(len(c)!=1 for c in captions):
        raise ValueError('Caption overlap or gap')
    mix=np.frombuffer(read('ffmpeg','-xerror','-v','error','-i',path,'-vn','-ac','1',
                             '-ar','48000','-f','f32le','-'),dtype='<f4')[:1920000].reshape(1200,1600)
    frames=np.frombuffer(read('ffmpeg','-xerror','-v','error','-i',path,'-an','-vf',
                               'scale=180:320','-pix_fmt','gray','-f','rawvideo','-'),dtype='uint8')
    frames=frames.reshape(1200,320,180)
    luma=frames.mean(axis=(1,2))
    changes=[]
    with (folder/'frames.csv').open('w',newline='') as file:
        writer=csv.writer(file)
        writer.writerow(['frame','time_s','mean_luma','dark_pct','bright_pct','change_from_previous',
                         'mix_rms_dbfs','caption'])
        for i,f in enumerate(frames):
            delta=np.abs(f.astype('int16')-frames[i-1])
            delta[40:86]=0
            changes.append(round(float(delta.sum()/(274*180)),3))
            writer.writerow([i+1,round(i/30,4),round(luma[i],2),round((f<16).mean()*100,2),
                             round((f>239).mean()*100,2),changes[-1],
                             round(10*np.log10(1e-12+np.mean(mix[i]**2)),2),captions[i][0]])
    summary=dict(title=plan['title'],frames=len(frames),seconds=40,fps=30,width=1080,height=1920,
                 lufs=float(report['input_i']),truePeakDbtp=float(report['input_tp']),lra=float(report['input_lra']),
                 cards=len(sound['events']),overlapFrames=0,blankCaptionFrames=0,
                 wordsPerMinute=1.5*sum(len(c.split()) for a,b,c in sound['events']),
                 foleyCues=len(sound['effects']),meanLuma=round(luma.mean(),2),
                 openingLuma=round(luma[:90].mean(),2),lastTwoSecondsLuma=round(luma[-60:].mean(),2),
                 visualLoopChange=changes[0],medianChange=float(np.median(changes)),
                 maxChange=max(changes),maxChangeFrame=changes.index(max(changes))+1,
                 notes='180x320 luma. Mean absolute change excludes caption rows 40–85. Frame 1 compares with the last frame. Caption timing uses planned phrase boundaries. Viewer retention unmeasured.')
    (folder/'report.json').write_text(json.dumps(summary,indent=2))
    if summary['truePeakDbtp']>-.95 or not -14.5<=summary['lufs']<=-11.8:
        raise ValueError(f"Check mix loudness {summary['lufs']} and peak {summary['truePeakDbtp']}")
    subprocess.run(['ffmpeg','-v','error','-y','-i',path,'-vf',
                    'fps=2/5,scale=270:480,tile=4x4','-frames:v','1',folder/'contact.jpg'],check=True)
