"""从用户提供的动作整图导入现有桌宠动画。"""
from argparse import ArgumentParser
import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SETS = {
    'lingxiao': {
        'idle': ('Chibi Warrior Idle Animation Frames-1', [0,543,1086,1629,2172], 3),
        'walk': ('Chibi Silver Warrior Walk Cycle-2', [0,272,543,814,1086,1357,1628,1900,2172], 12),
        'drag': ('Chibi Warrior Drag Animation Sequence-1', [0,543,1086,1629,2172], 6),
        'fall': ('Chibi Warrior Spear Sprite Sequence-3', [0,543,1086,1629,2172], 8),
        'attack': ('Chibi Purple Spear Warrior Attack Sequence-3', [0,330,694,1030,1454,1842,2172], 8),
    },
    'baixian': {
        'idle': ('Chibi Puppet Master Sprite Sheet-4', [0,543,1086,1629,2172], 3),
        'drag': ('Chibi Puppetmaster Sway Animation Sprite Sheet-2', [0,546,1093,1639,2186], 6),
        'fall': ('Chibi Yuange Midair Sequence Sprite Sheet-4', [0,543,1086,1629,2172], 8),
        'puppet': ('Chibi Puppetmaster Sprite Sheet-5', [0,375,731,1093,1453,1823,2172], 7),
    },
    'puppet': {
        'summon': ('Chibi Puppet Robot Sprite Sheet-6', [0,345,660,1026,1445,1810,2172], 7),
    },
}


def split(source, cuts, cleanup=False):
    if source.width != cuts[-1]:
        raise ValueError(f'素材宽度错误: {source.width}')
    frames = []
    for left, right in zip(cuts,cuts[1:]):
        frame = source.crop((left,0,right,source.height))
        if cleanup:
            # 此整图的浅灰底半透明，剔除低透明度浅色像素，保留脸和高光。
            frame.putdata([(r,g,b,0 if a<120 or (min(r,g,b)>210 and a<175) else
                            min(255,round((a-110)*255/140)))
                           for r,g,b,a in frame.getdata()])
        alpha = frame.getchannel('A')
        box = alpha.point(lambda n: 255 if n>24 else 0).getbbox()
        if box is None:
            raise ValueError('发现空帧')
        frames.append(frame.crop(box))
    return frames


def place(frame, scale, anchor=192, ground=309):
    image = Image.new('RGBA',(384,320))
    frame = frame.resize((round(frame.width*scale),round(frame.height*scale)),Image.Resampling.LANCZOS)
    bottom = frame.getchannel('A').crop((0, int(frame.height*.86),frame.width,frame.height)).getbbox()
    center = (bottom[0]+bottom[2])//2 if bottom else frame.width//2
    x = max(3,min(anchor-center,381-frame.width))
    image.alpha_composite(frame,(x,max(2,ground-frame.height)))
    return image


def main():
    parser = ArgumentParser()
    parser.add_argument('directory',type=Path)
    args = parser.parse_args()
    frames = {}
    config = {}
    characters = json.loads((ROOT/'data'/'characters.json').read_text(encoding='utf-8-sig'))
    for character, actions in SETS.items():
        frames[character] = {}
        config[character] = {}
        for action,(name,cuts,fps) in actions.items():
            sheet = Image.open(args.directory/f'{name}.png').convert('RGBA')
            frames[character][action] = split(sheet,cuts,action=='puppet')
            config[character][action] = {'frames':len(cuts)-1,'fps':fps}

    for character, actions in frames.items():
        for action, poses in actions.items():
            if character == 'puppet':
                asset_dir = Path(characters['baixian']['asset_dir']) / 'puppet'
            else:
                asset_dir = Path(characters[character].get('asset_dir', character))
            target = ROOT/'assets'/'characters'/asset_dir/'imported'/action
            target.mkdir(parents=True,exist_ok=True)
            max_height = 283 if action not in ('drag','fall') else 267
            # 同一动作内共用缩放比，避免每一帧被拉伸到相同高度。
            scale = min(max_height/max(p.height for p in poses), 365/max(p.width for p in poses))
            if action=='puppet':
                scale = min(270/max(p.height for p in poses),237/max(p.width for p in poses))
            for index, pose in enumerate(poses):
                image = place(pose,scale,anchor=153 if action=='puppet' else 192,
                              ground=291 if action in ('drag','fall') else 309)
                if action=='puppet':
                    doll = frames['puppet']['summon'][index]
                    ratio = min(120/doll.height,115/doll.width)
                    layer = place(doll,ratio,anchor=314,ground=212 if index in (1,2) else 302)
                    layer.alpha_composite(image)
                    image = layer
                image.save(target/f'{index:02d}.png')
    del config['puppet']
    for char, aliases in {
        'lingxiao': {'run':'walk','climb':'drag','puppet':'idle'},
        'baixian': {'attack':'puppet','climb':'drag'},
    }.items():
        config[char]['aliases'] = aliases
    manifest = ROOT/'data'/'imported_animations.json'
    # 保留单独导入的动作，整图批量导入只更新本次处理的条目。
    previous = json.loads(manifest.read_text(encoding='utf-8')) if manifest.exists() else {}
    for character, clips in config.items():
        previous.setdefault(character, {}).update(clips)
    manifest.write_text(json.dumps(previous,indent=2)+'\n',encoding='utf-8')


if __name__=='__main__':
    main()

