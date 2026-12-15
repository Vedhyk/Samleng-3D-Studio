"""Measure decoded stereo channel balance, mono compatibility and optional timing tones."""
import argparse
import json
from pathlib import Path
import subprocess

import numpy as np
from engine.soundscape import RATE, STEP


def db(x):
    return float(10*np.log10(1.e-12+np.mean(x*x)))


def analyze(samples, tones=()):
    if samples.ndim!=2 or samples.shape[1]!=2 or not len(samples) or not np.isfinite(samples).all():
        raise ValueError('Expected finite stereo sample pairs')
    mono = samples.mean(axis=1)
    side = (samples[:,0]-samples[:,1])*.5
    balance = db(samples[:,0])-db(samples[:,1])
    loss = db(mono)-db(samples)
    if abs(balance)>3 or loss < -3 or db(side)<-75:
        raise ValueError('Inspect channel imbalance, cancellation or duplicated mono')
    result = dict(channelDifferenceDb=round(balance,3),monoChangeDb=round(loss,3),
                  sideRmsDbfs=round(db(side),3),tones=[])
    for frame,hz in tones:
        start = (frame-1)*STEP
        length = 3*STEP
        if start<length or start+length>len(mono):
            raise ValueError('Tone analysis needs 100 ms before and after onset')
        ref = np.exp(-2j*np.pi*hz*np.arange(length)/RATE)
        def strength(x):
            return 20*np.log10(1.e-10+abs(np.dot(x,ref))*2/length)
        increase = strength(mono[start:start+length])-strength(mono[start-length:start])
        # A broadband transient may raise every bin. Also require a local peak.
        bins = np.abs(np.fft.rfft(mono[start:start+length]*np.hanning(length)))
        center = round(hz*length/RATE)
        local = bins[center-8:center+9]
        contrast = 20*np.log10((bins[center]+1.e-10)/(np.median(local)+1.e-10))
        if increase<6 or contrast<10:
            raise ValueError(f'Check {hz} Hz lamp cue near F{frame}')
        result['tones'].append(dict(frame=frame,hz=hz,contrastDb=round(float(contrast),2),increaseDb=round(float(increase),2)))
    return result


def decode(path):
    fmt = subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0',
                                   '-show_entries','stream=channels,sample_rate','-of','json',path])
    info = json.loads(fmt)['streams'][0]
    if info['channels']!=2 or int(info['sample_rate'])!=RATE:
        raise ValueError('Expected 48 kHz stereo')
    raw = subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',path,'-map','0:a:0',
                                   '-f','f32le','-'])
    return np.frombuffer(raw,dtype='<f4').reshape(-1,2).astype(float)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video',type=Path)
    parser.add_argument('--summit-plan',type=Path)
    args = parser.parse_args()
    tones = []
    if args.summit_plan:
        events = json.loads(args.summit_plan.read_text())['events']
        tones = [(events['gold'],880),(events['blue'],659.25)]
    print(json.dumps(analyze(decode(args.video),tones),indent=2))
