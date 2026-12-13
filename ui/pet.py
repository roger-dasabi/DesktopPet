import random
from datetime import datetime
from time import monotonic

from PySide6.QtCore import QPoint, Qt, QTimer
from PySide6.QtGui import QGuiApplication, QPainter
from PySide6.QtWidgets import QWidget, QLabel, QMenu, QApplication

from core.animation import Animation
from core.behavior import choose_action
from core.platform import desktop_surfaces


class Pet(QWidget):
    def __init__(self, controller, key):
        super().__init__()
        self.controller, self.key = controller, key
        self.game = controller.game
        self.info = self.game.characters[key]
        self.model = self.game.pets[key]
        self.animation = Animation(controller.root, key, self.game.animations, self.info.get('asset_dir'))
        self.facing, self.vy = 1, 0
        self.drag = None
        self.press_point = None
        self.target = None
        self.ledge = None
        self.last_frame = None
        self.pair_host = None
        self.pair_hidden = False
        self.action = 'idle'
        self.idle_egg = False
        self.since = monotonic()
        self.until = self.since + random.uniform(1,4)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.apply_flags()
        self.bubble = QLabel()
        self.bubble.setWindowFlags(Qt.WindowType.ToolTip | Qt.WindowType.WindowTransparentForInput |
                                   Qt.WindowType.WindowDoesNotAcceptFocus)
        self.bubble.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.bubble.setWordWrap(True)
        self.bubble.setMaximumWidth(235)
        self.bubble.setStyleSheet('background:#f5f1ff;color:#373359;border:1px solid #c8bce8;'
                                  'border-radius:12px;padding:9px;font-size:14px;')
        self.bubble_timer = QTimer(self, singleShot=True)
        self.bubble_timer.timeout.connect(self.bubble.hide)
        self.render_frame()
        rect = QGuiApplication.primaryScreen().availableGeometry()
        self.move(rect.center().x() + len(controller.pets)*150 - 160, rect.bottom()-self.height()+5)

    def apply_flags(self):
        flags = (Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint |
                 Qt.WindowType.WindowDoesNotAcceptFocus)
        if self.game.options['top']:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setVisible(self.model['visible'] and self.model['unlocked'] and not self.pair_hidden)

    def set_action(self, name, duration=3):
        self.action = self.model['action'] = name
        self.idle_egg = False
        self.since = monotonic()
        self.until = self.since + duration

    def say(self, line, duration=3300):
        if not self.isVisible():
            return
        self.bubble.setText(line)
        self.bubble.adjustSize()
        self.position_bubble()
        self.bubble.show()
        self.bubble_timer.start(duration)

    def position_bubble(self):
        if not hasattr(self, 'bubble'):
            return
        rect = self.current_screen().availableGeometry()
        x = self.x() + (self.width()-self.bubble.width())//2
        self.bubble.move(max(rect.left(),min(x,rect.right()-self.bubble.width()+1)),
                         max(rect.top(),self.y()-self.bubble.height()-3))

    def current_screen(self):
        return QGuiApplication.screenAt(self.geometry().center()) or self.screen() or QGuiApplication.primaryScreen()

    def render_frame(self):
        action = self.pair_host or ('idle_egg' if self.idle_egg else self.action)
        pixmap, mask, next_action = self.animation.frame(
            action, monotonic()-self.since,
            self.game.options['size'], 1 if self.pair_host else self.facing,
            'default' if self.pair_host or self.idle_egg else self.model['skin'])
        if pixmap is not self.last_frame:
            self.last_frame = pixmap
            self.resize(pixmap.size())
            self.setMask(mask)
            self.update()
        if next_action and self.action not in ('drag','fall') and not self.controller.busy(self.key):
            self.set_action(next_action)

    def paintEvent(self, _):
        if self.last_frame is not None:
            QPainter(self).drawPixmap(0,0,self.last_frame)

    def hideEvent(self, _):
        if hasattr(self, 'bubble'):
            self.bubble.hide()

    def moveEvent(self, _):
        self.position_bubble()

    def mousePressEvent(self, event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.press_point = event.globalPosition().toPoint()
            event.accept()

    def mouseMoveEvent(self, event):
        point = event.globalPosition().toPoint()
        if self.drag is None and self.press_point is not None:
            if (point-self.press_point).manhattanLength()<QApplication.startDragDistance():
                return
            self.controller.cancel(self.key)
            self.drag = self.press_point-self.pos()
            self.press_point = None
            self.ledge = None
            self.set_action('drag')
            self.grabMouse()
        if self.drag is not None:
            self.move(point-self.drag)

    def mouseReleaseEvent(self, event):
        if event.button()!=Qt.MouseButton.LeftButton:
            return
        if self.drag is not None:
            self.drag = None
            self.releaseMouse()
            self.vy = 0
            self.set_action('fall')
        elif self.press_point is not None:
            self.controller.cancel(self.key)
            repeat = self.action=='pet_face'
            clip = self.game.animations['pet_face']
            self.set_action('pet_face',clip['frames']/clip['fps'])
            if repeat:
                self.since -= 2/clip['fps']
            self.render_frame()
        self.press_point = None

    def mouseDoubleClickEvent(self, event):
        # 连点的第二次按下会以双击事件送达，仍按普通轻点处理。
        self.mousePressEvent(event)

    def contextMenuEvent(self, event):
        menu = QMenu()
        menu.addAction('查看人物', lambda: self.controller.open_panel(self.key))
        menu.addAction('喂桂花糕', lambda: self.controller.feed(self.key))
        menu.addAction('隐藏', lambda: self.controller.visibility(self.key, False))
        menu.exec(event.globalPos())

    def advance(self, dt):
        self.render_frame()
        if self.drag is not None or self.press_point is not None:
            return
        rect = self.current_screen().availableGeometry()
        floor = rect.bottom()-self.height()+5
        if self.ledge:
            left,right,top = self.ledge
            if left <= self.geometry().center().x() <= right:
                floor = top-self.height()+5
            else:
                self.ledge = None
        if self.action=='fall':
            self.vy += 1150*dt
            y = self.y()+max(1,round(self.vy*dt))
            if self.game.options['ledges'] and not self.ledge:
                for surface in self.controller.surfaces(self.current_screen()):
                    left,right,top = surface
                    if left <= self.geometry().center().x() <= right and self.y()+self.height()-5 <= top <= y+self.height()-5:
                        self.ledge = surface
                        floor = top-self.height()+5
                        break
            self.move(max(rect.left(),min(self.x(),rect.right()-self.width()+1)), min(y,floor))
            if y >= floor:
                self.set_action('sit', 2)
            return
        if self.target is not None:
            diff = self.target - self.x()
            if diff:
                self.facing = 1 if diff>0 else -1
                self.move(self.x()+self.facing*min(abs(diff),max(1,round(200*dt))), self.y())
            if self.x()==self.target and self.action!='idle':
                self.set_action('idle')
            return
        if self.controller.busy(self.key) or self.game.options['paused']:
            return
        if self.action=='climb':
            self.move(self.x(), max(rect.top(),self.y()-max(1,round(48*dt))))
        else:
            dx = 0
            if self.action in ('walk','run'):
                speed = (135 if self.action=='run' else 64) * self.game.options['speed']/100
                dx = self.facing * max(1,round(speed*dt))
            x = max(rect.left()-25,min(self.x()+dx,rect.right()-self.width()+26))
            if dx and x!=self.x()+dx:
                self.facing *= -1
                if not self.ledge and random.random()<.25:
                    self.set_action('climb', 1.3)
            if dx:
                allowed_x = self.controller.limit_solo_step(self, x, floor)
                if allowed_x!=x:
                    self.set_action('idle')
                x = allowed_x
            self.move(x,floor)
        if monotonic() >= self.until:
            if self.action=='climb':
                self.vy = 0
                self.set_action('fall')
                return
            self.decide()

    def decide(self):
        others = self.controller.partners(self.key)
        weight = 0 if not others else 2+max(self.game.stage(self.key,p)[0] for p in others)/12
        action = choose_action(self.model, self.info, weight, self.action)
        if action in ('seek','special') and others:
            if self.controller.automatic(self.key, others, action=='special'):
                return
        if action=='special':
            action = {'lingxiao':'attack','baixian':'puppet'}.get(self.key,'happy')
            self.model['special'][1] = min(self.model['special'][1]+1,100)
        if action=='seek':
            action = 'walk'
        if action=='eat' and not self.game.use(self.key,'food'):
            action = 'talk'
            self.say('有桂花糕吗？')
        elif random.random()<.30:
            self.daily()
        self.set_action(action, random.uniform(1.6,5)*100/self.game.options['frequency'])
        if action=='idle':
            chance = self.info.get('idle_egg_chance',0)
            self.idle_egg = chance>0 and random.random()<chance

    def daily(self):
        lines = self.game.dialogues
        context = lines['context'].get(self.key,{})
        if datetime.now().hour in (23,0,1,2,3,4,5) and 'night' in context:
            self.say(context['night'])
        elif self.model['mood']<40 and 'sad' in context:
            self.say(context['sad'])
        elif any(self.game.stage(self.key,p)[0]>=70 for p in self.controller.partners(self.key)) and 'close' in context:
            self.say(context['close'])
        else:
            self.say(random.choice(lines.get(self.key,['今天也一起待一会儿吧。'])))

