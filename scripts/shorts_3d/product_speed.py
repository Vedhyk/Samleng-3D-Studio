"""Small diagnostics and batched review sheets for the product runner."""
import subprocess
from PIL import Image, ImageDraw, ImageFont


def draft_frames(data):
    """Sample every cut, the hook, cover, last frame and named audiovisual checks."""
    p = data['production']
    return sorted({1, min(data['fps'], data['frames']), data['frames'], p['cover_frame'],
                   *(s['first'] for s in data['shots']),
                   *(data['events'][name] for name in p['checks'])})


def sheet(tiles, path, width, fps):
    cols = min(4, len(tiles))
    rows = (len(tiles)+cols-1)//cols
    height = tiles[0][1].height
    canvas = Image.new('RGB', (6+cols*(width+6), 6+rows*(height+6)), '#1a1a1a')
    draw = ImageDraw.Draw(canvas)
    size = round(width*.078)
    try:
        font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf', size)
    except OSError:
        font = ImageFont.load_default()
    for i,(frame, image) in enumerate(tiles):
        x,y = 6+(i%cols)*(width+6), 6+(i//cols)*(height+6)
        canvas.paste(image, (x,y))
        label = f'F{frame}  {(frame-1)/fps:.3f}s'
        rect = draw.textbbox((x+6,y+3),label,font=font)
        draw.rectangle((x,y,rect[2]+6,rect[3]+4), fill='black')
        draw.text((x+6,y+3),label,font=font,fill='white')
    canvas.save(path, quality=94)


def draft_sheet(folder, frames, fps):
    tiles = []
    for frame in frames:
        with Image.open(folder/f'frame_{frame:04d}.jpg') as image:
            tiles.append((frame,image.resize((180,320),Image.Resampling.LANCZOS)))
    path = folder/'draft.jpg'
    sheet(tiles,path,180,fps)
    return path


def encoded_sheets(video, kit, pages, fps=30):
    """Decode one stream in presentation order and select exact one-based frames."""
    numbers = [f for page in pages for f in page]
    if not numbers or numbers != sorted(set(numbers)) or numbers[0] < 1:
        raise ValueError('Expected increasing, unique review frames')
    # Keep FFmpeg's expression tree shallow on episodes with 100+ checks.
    terms = [f'eq(n,{f-1})' for f in numbers]
    while len(terms) > 1:
        terms = ['(' + '+'.join(terms[i:i+12]) + ')' for i in range(0, len(terms), 12)]
    expr = terms[0]
    width, height = 270,480
    size = width*height*3
    cmd = ['ffmpeg','-nostdin','-v','error','-xerror','-i',str(video),'-an',
           '-vf',f"select='{expr}',scale={width}:{height}",'-fps_mode','passthrough',
           '-pix_fmt','rgb24','-f','rawvideo','-']
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as proc:
        try:
            for idx,page in enumerate(pages,1):
                tiles = []
                for f in page:
                    buf = proc.stdout.read(size)
                    if len(buf) != size:
                        raise ValueError(f'Missing review frame F{f}')
                    tiles.append((f,Image.frombytes('RGB',(width,height),buf)))
                sheet(tiles,kit/f'check-{idx}.jpg',width,fps)
            if proc.stdout.read(1) or proc.wait():
                raise ValueError('Unexpected frame count or review decode failure')
        except BaseException:
            proc.kill()
            raise
