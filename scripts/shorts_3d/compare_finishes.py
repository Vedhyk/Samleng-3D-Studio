"""Compare two reviewed A/B/C exports side by side at 30 fps."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

from opening_export import verify


def inputs(folder):
    review = json.loads((folder/'decision.json').read_text())
    for tag in 'ABC':
        record = review['candidates'][tag]
        path = folder/f'{tag}.mp4'
        if hashlib.sha256(path.read_bytes()).hexdigest() != record['sha256']:
            raise ValueError(f'Changed after review: {path}')
        yield path, record['line']


def compare(before, after, output, count=90):
    args = ['ffmpeg','-v','error','-n']
    filters = []
    for i, (left, right) in enumerate(zip(inputs(before),inputs(after))):
        if left[1] != right[1]:
            raise ValueError('Mismatched hooks')
        for path, _ in (left,right):
            verify(path, count, (1080,1920))
            args.extend(['-i',str(path)])
        filters.append(f'[{2*i}:v][{2*i+1}:v]hstack=inputs=2,scale=1080:960[p{i}]')
    filters.append('[p0][p1][p2]concat=n=3:v=1:a=0,pad=1080:1040:0:80:color=0x0b1524[pair]')
    font = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
    labels = [f'drawtext=fontfile={font}:fontsize=30:fontcolor={color}:'
              f'x={center}-tw/2:y=40-th/2:text={title}'
              for title,color,center in [('BEFORE','white',270),('AFTER','0xffcc80',810)]]
    filters.append('[pair]'+','.join(labels)+'[out]')
    subprocess.run(args+['-filter_complex',';'.join(filters),'-map','[out]','-an','-c:v',
                         'libx264','-pix_fmt','yuv420p','-crf','15','-movflags','+faststart',
                         str(output)],check=True)
    verify(output, 3*count, (1080,1040))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before',type=Path)
    parser.add_argument('after',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--frames',type=int,default=90)
    args = parser.parse_args()
    compare(args.before,args.after,args.output,args.frames)
