from pathlib import Path
from PIL import Image, ImageDraw
import json
import math

ROOT = Path(__file__).resolve().parents[1]


def generate(character, tint, skin, action, frame):
    # 所有动作共用 192×160 逻辑画布，脚底锚点为 (96, 155)。
    canvas = Image.new('RGBA', (576, 480))
    draw = ImageDraw.Draw(canvas)
    ink = '#343857'
    step = round(math.sin(frame * math.pi / 2) * (7 if action == 'run' else 4))
    if action not in ('walk', 'run', 'climb'):
        step = 0
    low = 11 if action in ('sit', 'sleep') else abs(step)//2
    def ellipse(box, fill, outline=None, width=1):
        draw.ellipse(tuple(v*3 for v in box), fill, outline, width*3)
    def polygon(points, fill):
        draw.polygon([(x*3,y*3) for x,y in points], fill, ink, width=4)
    def line(points, fill, width=1):
        draw.line([(x*3,y*3) for x,y in points], fill, width*3, joint='curve')
    hair = '#c4ccdf' if character == 'lingxiao' else '#f4f2ff'
    eye = '#825bbb' if character == 'lingxiao' else '#4387bd'
    suit = '#536c9a' if skin == 'dye' else tint
    if character == 'lingxiao':
        polygon([(62,57),(64,97+low),(48,127),(75,125),(90,107),(121,74)], hair)
        x = 153 - (13+frame*3 if action == 'attack' else 0)
        line([(x-11,143),(x+5,35)], '#514864', 3)
        polygon([(x+4,41),(x-2,26),(x+11,9),(x+13,31)], '#d7effb')
        line([(x+3,41),(x+12,53),(x+8,60)], '#ef94a9', 3)
    if character == 'baixian':
        py = 107 - frame*8 if action == 'puppet' else 114
        line([(116,101+low),(156,py-22),(161,py+6)], '#b2a6e5')
        ellipse((147,py-13,169,py+8), '#bba5dc', ink)
        polygon([(149,py+5),(167,py+5),(170,py+23),(146,py+23)], '#6c608e')
        ellipse((153,py-4,156,py-1), ink)
        ellipse((162,py-4,165,py-1), ink)
    for x, shift in ((76,step),(102,-step)):
        ellipse((x+shift,135, x+22+shift,155), ink)
    polygon([(77,88+low),(115,88+low),(130,136),(103,143),(93,132),
             (83,143),(61,134)], suit)
    polygon([(87,96+low),(101,96+low),(110,114),(96,128),(83,114)], '#e4d8fa')
    arm = -12 if action in ('drag','hug','happy','attack') else 0
    for x, y in ((61,101+low),(113,101+low+arm)):
        ellipse((x,y,x+21,y+23), suit, ink, 2)
        ellipse((x+4,y+13,x+18,y+27), '#ffe8d9', ink)
    ellipse((59,17+low,130,95+low), hair, ink, 2)
    ellipse((66,34+low,126,96+low), '#ffe8d9', ink, 2)
    if character == 'lingxiao':
        polygon([(59,68+low),(59,35+low),(74,20+low),(105,17+low),(126,30+low),
                 (132,54+low),(113,44+low),(102,56+low),(100,37+low),(82,55+low)], hair)
    else:
        for x,y,r in ((58,30,13),(68,20,14),(86,16,15),(108,19,13),(122,32,11),(61,47,9)):
            ellipse((x-r,y-r+low,x+r,y+r+low), hair, '#c6c9df', 1)
    for x in (81,110):
        y = 63+low
        if action == 'sleep' or (action=='blink' and frame in (1,2)) or action=='kiss':
            line([(x-5,y),(x,y+2),(x+5,y)], ink, 2)
        else:
            ellipse((x-5,y-7,x+5,y+8), eye, ink)
            ellipse((x-2,y-5,x+1,y-2), 'white')
        ellipse((x-7,y+10,x+5,y+14), '#f5a2b9' if action=='blush' else '#f6c3bd')
        if action=='angry':
            line([(x-5,y-11),(x+5,y-8)], ink, 2)
    if action in ('talk','eat','happy') and frame%2:
        ellipse((92,77+low,101,84+low), '#ae657d')
    else:
        line([(92,79+low),(97,81+low),(101,78+low)], '#ab6378')
    return canvas.resize((192,160), Image.Resampling.LANCZOS)


if __name__ == '__main__':
    load = lambda name: json.loads((ROOT/'data'/f'{name}.json').read_text(encoding='utf-8-sig'))
    for character, info in load('characters').items():
        for skin in ('default','dye'):
            for action, config in load('animations').items():
                directory = ROOT/'assets'/'characters'/info.get('asset_dir', character)/skin/action
                directory.mkdir(parents=True, exist_ok=True)
                for frame in range(config['frames']):
                    generate(character, info['color'], skin, action, frame).save(directory/f'{frame:02d}.png')

    if not (ROOT/'assets'/'ChaoYuan.ico').exists():
        generate('lingxiao', '#8669c8', 'default', 'idle', 0).save(ROOT/'assets'/'ChaoYuan.ico', sizes=[(16,16),(32,32),(48,48),(64,64),(128,128)])
