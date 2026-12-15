"""Inventory preview generations. Move only superseded frames to reversible storage."""
import argparse
import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
KEY = re.compile(r'[a-f0-9]{20}')
FRAME = re.compile(r'frame_[0-9]{4,}\.jpg')
SLUG = re.compile(r'[a-z0-9][a-z0-9-]*_preview')
BATCH = re.compile(r'[0-9]{8}-[0-9]{6}-[0-9]+')
STORE = 'retired-previews'


def _current(folder):
    """No retirement on ambiguous or incomplete state."""
    marker = folder/'frames.json'
    try:
        data = json.loads(marker.read_text())
        preview = json.loads((folder/'preview.json').read_text())
        review = json.loads((folder/'review.json').read_text())
        if (not preview['media'] or preview['media'] != review['media']
                or preview['version'] != review['version'] or not review['observations']
                or marker.stat().st_mtime > (folder/'review.json').stat().st_mtime):
            return None
        key = data['signature']
        dest = folder/key
        expected = data['expected']
        if (not KEY.fullmatch(key) or dest.is_symlink() or marker.is_symlink()
                or Path(data['path']) != dest or type(expected) is not int or expected < 1
                or not (dest/'picture.json').is_file()):
            return None
        if not all((dest/f'frame_{i:04d}.jpg').is_file() for i in range(1, expected+1)):
            return None
        return key
    except (OSError, KeyError, ValueError, TypeError):
        return None


def inventory(root, days=14):
    if type(days) is not int or days < 0:
        raise ValueError('Days must be a nonnegative integer')
    if root.is_symlink():
        raise ValueError('Refusing a linked cache root')
    cutoff = time.time() - days*86400
    result = []
    for folder in sorted(root.glob('*_preview')):
        if folder.is_symlink() or not SLUG.fullmatch(folder.name) or not folder.is_dir():
            continue
        current = _current(folder)
        for dest in sorted(folder.iterdir()):
            if not KEY.fullmatch(dest.name) or dest.is_symlink() or not dest.is_dir():
                continue
            files = list(dest.iterdir())
            frames = [p for p in files if FRAME.fullmatch(p.name) and not p.is_symlink() and p.is_file()]
            if not frames:
                continue
            latest = max(p.lstat().st_mtime for p in [dest, *files])
            if not current or dest.name == current:
                status = 'protected'
            elif any(p.is_symlink() for p in files) or not (dest/'picture.json').is_file():
                status = 'unverified'
            elif latest >= (folder/'frames.json').stat().st_mtime:
                status = 'newer-work'
            elif latest >= cutoff:
                status = 'recent'
            else:
                status = 'eligible'
            result.append(dict(folder=folder.name, key=dest.name, frames=len(frames),
                               bytes=sum(p.stat().st_size for p in frames), status=status))
    return result


def _move(source, target, root):
    for path in (source, target):
        if not path.resolve().is_relative_to(root.resolve()) or path.absolute() != path.resolve():
            raise ValueError(f'Invalid cache path {path}')
    files = [p for p in source.iterdir() if FRAME.fullmatch(p.name)]
    if any(p.is_symlink() or not p.is_file() or (target/p.name).exists()
           or (target/p.name).is_symlink() for p in files):
        raise ValueError(f'Refusing to overwrite or move linked frames in {source}')
    target.mkdir(parents=True, exist_ok=True)
    for p in files:
        p.rename(target/p.name)


def retire(root, days=14):
    batch = time.strftime('%Y%m%d-%H%M%S') + '-' + str(time.time_ns())
    moved = []
    for item in inventory(root, days):
        if item['status'] != 'eligible':
            continue
        folder = root/item['folder']
        key = item['key']
        if _current(folder) in (None, key):
            continue
        _move(folder/key, root/STORE/batch/folder.name/key, root)
        moved.append(item)
    return dict(batch=batch if moved else None, moved=moved)


def restore(root, batch):
    if not BATCH.fullmatch(batch):
        raise ValueError('Invalid batch ID')
    location = root/STORE/batch
    if not location.is_dir():
        raise ValueError('Unknown batch')
    restored = []
    for path in location.glob('*/*'):
        if KEY.fullmatch(path.name) and SLUG.fullmatch(path.parent.name) and path.is_dir():
            _move(path, root/path.parent.name/path.name, root)
            restored.append(str(path.relative_to(location)))
    return restored


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--days', type=int, default=14)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--retire', action='store_true', help='Move eligible JPEGs. Run between renders only.')
    mode.add_argument('--restore', metavar='BATCH')
    args = parser.parse_args()
    root = ROOT/'tmp'
    if args.restore:
        output = restore(root, args.restore)
    elif args.retire:
        output = retire(root, args.days)
    else:
        rows = inventory(root, args.days)
        output = dict(days=args.days, eligibleFrames=sum(i['frames'] for i in rows if i['status']=='eligible'),
                      generations=rows)
    print(json.dumps(output, indent=2))
