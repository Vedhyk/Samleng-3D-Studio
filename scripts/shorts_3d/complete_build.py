"""Entry point for the Shorts Generator's Create With All action."""
import json
import sys
import tempfile
from pathlib import Path
from build_render import ROOT,BASE,picture,progress,run
from build_sound import produce
from build_audit import measure

def finish(plan,folder,master):
    progress('Encoding 1080 × 1920 video',80)
    grades=['saturation=1.11:contrast=1.035','gamma=1.04:saturation=1.16','contrast=1.06:saturation=1.03']
    # The high overhead pool view exposes up to ~190 px below the soil block.
    framing='crop=972:1728:54:0,scale=1080:1920:flags=lanczos,' if plan['kind']=='pool' else ''
    # Run libass relative to this build to avoid filter syntax in user paths.
    run(['ffmpeg','-loglevel','error','-y','-i',master,'-i','master.wav',
         '-vf',f"{framing}eq={grades[plan['variant']]},ass=captions.ass",
         '-c:v','libx264','-threads','5','-preset','fast','-crf','16','-pix_fmt','yuv420p',
         '-c:a','aac','-b:a','192k','-movflags','+faststart','video.mp4'],cwd=folder)
    progress('Checking all 1,200 frames and the audio mix',94)
    measure(folder,plan)

def main(output):
    plan=json.loads((output/'plan.json').read_text())
    BASE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BASE) as scratch:
        folder=Path(scratch)
        progress('Creating narration, captions, music and effects',6)
        produce(plan,folder)
        master=picture(plan['kind'])
        finish(plan,folder,master)
        for name in ['report.json','sound.json','frames.csv','captions.srt','contact.jpg','video.mp4']:
            (folder/name).replace(output/name)
    progress('Checking final file',99)

if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
