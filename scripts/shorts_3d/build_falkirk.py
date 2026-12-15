"""Falkirk Wheel. Event-driven production entry and independent Blender evaluation."""
from pathlib import Path
import sys
import json
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from engine.mesh import Batch
from falkirk_art import light
from falkirk_land import landscape
from falkirk_machine import machine
from falkirk_lab import experiment, comparison
from falkirk_action import pose


def setup(preview):
    s = light(preview)
    s.frame_end = 1740
    rig = machine()
    rig['seal'] = landscape()
    rig.update(experiment())
    rig['pans'],rig['datum'] = comparison()
    b = Batch()
    for side in (-1,1):
        for i in range(3):
            for j in range(7):
                t = j/7
                x = side*(.47+.157*i+t*.719)
                y = -.96*i-2.4*t
                b.rod((x,y,.021),(x+side*.081,y-.267,.021),.024-.012*t,'spray',7)
    rig['wake'] = b.make('Foam ribbons',rig['tanks'][0])
    return s,rig


def evaluate(s,rig,f,e):
    s.frame_set(f)
    pose(s,rig,f,e)


def main():
    plan,folder,frames,*opts = sys.argv[sys.argv.index('--')+1:]
    data = json.loads(Path(plan).read_text())
    scene,rig = setup('--preview' in opts)
    scene.frame_end = data['frames']
    for f in json.loads(Path(frames).read_text()):
        evaluate(scene,rig,f,data['events'])
        scene.render.filepath = str(Path(folder)/f'frame_{f:04d}.jpg')
        bpy.ops.render.render(write_still=True)


if __name__=='__main__':
    main()
