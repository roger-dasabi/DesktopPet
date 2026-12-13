import json

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPixmap, QRegion, QTransform


class Animation:
    def __init__(self, root, character, config, asset_dir=None):
        self.root, self.config = root, config
        self.asset_dir = asset_dir or character
        path = root / 'data' / 'imported_animations.json'
        self.imported = json.loads(path.read_text(encoding='utf-8')).get(character, {}) if path.exists() else {}
        self.cache = {}

    def frame(self, action, elapsed, size, facing, skin):
        spec = self.config[action]
        imported_action = self.imported.get('aliases', {}).get(action, action)
        imported_clip = (self.imported.get(imported_action) or self.imported.get('idle')) if skin == 'default' or action in ('eat_minion','pet_face') else None
        if imported_clip:
            if imported_action not in self.imported:
                imported_action = 'idle'
            folder = self.root / 'assets' / 'characters' / self.asset_dir / 'imported'
            frames = imported_clip['frames']
            fps = imported_clip['fps'] * (1.5 if action == 'run' else 1)
            index = int(elapsed * fps)
            once = imported_action in ('attack','puppet','hug','kiss','eat_minion','pet_face') or (
                imported_action.endswith('_pair') and imported_action != 'nap_pair')
            index = min(index, frames-1) if once else index % frames
            if imported_action == 'nap_pair' and elapsed * fps >= frames:
                index = 1 + (int(elapsed * fps) - 1) % (frames - 1)
            imported_path = folder / imported_action / f'{index:02d}.png'
        else:
            imported_path = None
        index = int(elapsed * spec['fps'])
        count, loops = spec['frames'], spec['loops']
        finished = loops > 0 and index >= count * loops
        index = min(index, count * loops - 1) if finished else index
        key = action, index % count if imported_path is None else imported_path.name, size, facing, skin
        if key not in self.cache:
            folder = self.root / 'assets' / 'characters'
            name = f'{index % count:02d}.png'
            candidates = [
                imported_path,
                folder / self.asset_dir / skin / action / name,
                folder / self.asset_dir / 'default' / action / name,
                folder / self.asset_dir / 'default' / 'idle' / '00.png',
            ]
            pixmap = QPixmap()
            for path in candidates:
                if path is not None and path.is_file() and pixmap.load(str(path)):
                    break
            if pixmap.isNull():
                image = QImage(180, 160, QImage.Format.Format_ARGB32)
                image.fill(0)
                from PySide6.QtGui import QPainter, QColor
                painter = QPainter(image)
                painter.setBrush(QColor('#a29ae6'))
                painter.drawEllipse(49, 68, 82, 85)
                painter.end()
                pixmap = QPixmap.fromImage(image)
            # 保持所有皮肤和素材回退的窗口尺寸一致。
            pixmap = pixmap.scaled(round(size*(1.8 if action.endswith('_pair') else 1.2)), size,
                                   Qt.AspectRatioMode.IgnoreAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation)
            if facing != spec.get('facing', 1):
                pixmap = pixmap.transformed(QTransform().scale(-1, 1))
            # 窗口遮罩与当前精灵同步，透明像素让出鼠标事件。
            self.cache[key] = pixmap, QRegion(pixmap.mask())
        return (*self.cache[key], spec.get('next', 'idle') if finished else None)

