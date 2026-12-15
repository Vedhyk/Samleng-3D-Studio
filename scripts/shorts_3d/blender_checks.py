"""Select scene-specific checks without applying Summit assumptions to unrelated films."""
import json
import subprocess
from shot_render import HERE, BLENDER

RACE = ('build_race.py', 'build_summit.py', 'build_duel.py', 'build_voices.py')
ACTORS = RACE[2:]


def dependencies(profile):
    modules = ['blender_checks']
    if profile.get('ambience') == 'summit':
        modules.append('check_stereo')
    if profile['builder'] in ACTORS:
        modules.append('check_acting')
    if profile['builder'] == 'build_voices.py':
        modules.extend(['check_dialogue', 'check_mouth_pixels'])
    return modules


def visibility(plan, data, preview):
    builder = data['production']['builder']
    if builder not in RACE:
        return
    args = [BLENDER, '-b', '--factory-startup', '--python-exit-code', '1',
            '-P', str(HERE/builder), '--', str(plan.resolve()), 'tmp', 'unused', '--check']
    subprocess.run(args + (['--preview'] if preview else []), check=True)


def encoded(plan, movie, data, motion, audit, folder):
    """Use this encode's motion and audit, never a previous run's files."""
    profile = data['production']
    builder = profile['builder']
    checks = {}
    if profile.get('ambience') == 'summit':
        from check_stereo import analyze, decode
        e = data['events']
        checks['stereo'] = analyze(decode(movie), [(e['gold'],880), (e['blue'],659.25)])
    if builder in ACTORS:
        from check_acting import verify
        speech = json.loads((folder/'speech.json').read_text())
        checks['acting'] = verify(data,speech,motion,audit)
        if builder == 'build_voices.py':
            from check_dialogue import check
            from check_mouth_pixels import check as pixels
            checks['dialogue'] = check(data,speech)
            checks['mouth-pixels'] = pixels(plan,movie)
    return checks
