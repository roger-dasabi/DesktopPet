import random
from time import monotonic

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from core.game import Game
from core.save import Save
from core.platform import desktop_surfaces
from ui.pet import Pet
from ui.management import Management


class Controller:
    def __init__(self, app, root, directory=None):
        self.app, self.root = app, root
        self.game = Game(root, Save(directory))
        self.pets = {}
        self.session = None
        self.surface_cache = {}
        self.panel = Management(self)
        for key in self.game.characters:
            self.pets[key] = Pet(self, key)
        self.tray = QSystemTrayIcon(QIcon(str(root/'assets'/'ChaoYuan.ico')), self.app)
        self.tray.setToolTip('超元桌宠日记')
        self.menu = QMenu()
        self.menu.addAction('显示全部桌宠', lambda: self.all_visible(True))
        self.menu.addAction('隐藏全部桌宠', lambda: self.all_visible(False))
        self.pause_action = self.menu.addAction('暂停活动', self.toggle_pause)
        self.menu.addAction('打开管理面板', self.open_panel)
        self.menu.addAction('保存游戏', self.save)
        self.menu.addAction('设置', lambda: self.open_panel(tab='系统设置'))
        self.menu.addAction('番茄钟', lambda: self.open_panel(tab='番茄钟'))
        self.menu.addAction('备忘录', lambda: self.open_panel(tab='备忘录'))
        self.menu.addSeparator()
        self.menu.addAction('退出程序', app.quit)
        self.tray.setContextMenu(self.menu)
        self.tray.activated.connect(self.tray_activated)
        self.tray.show()
        self.refresh_pause()
        self.last = monotonic()
        self.frame_timer = QTimer(interval=40)
        self.frame_timer.timeout.connect(self.tick)
        self.frame_timer.start()
        self.minute_timer = QTimer(interval=60000)
        self.minute_timer.timeout.connect(self.minute)
        self.minute_timer.start()
        self.event_timer = QTimer(interval=19000)
        self.event_timer.timeout.connect(self.event)
        self.event_timer.start()
        app.aboutToQuit.connect(self.save)
        if self.game.save.recovery:
            self.tray.showMessage('存档恢复', '损坏文件已保留，已尝试读取最近的备份。')

    def tray_activated(self, reason):
        if reason==QSystemTrayIcon.ActivationReason.DoubleClick:
            self.open_panel()

    def open_panel(self, key=None, tab=None):
        self.panel.open(key, tab)

    def notify_utility(self, title, message):
        self.tray.showMessage(title,message)

    def save(self):
        try:
            self.game.write()
        except (OSError,ValueError) as error:
            self.tray.showMessage('存档写入失败', str(error))
        except __import__('sqlite3').Error as error:
            self.tray.showMessage('存档写入失败', str(error))

    def refresh_pause(self):
        self.pause_action.setText('恢复活动' if self.game.options['paused'] else '暂停活动')

    def toggle_pause(self):
        self.game.options['paused'] = not self.game.options['paused']
        if self.session:
            self.cancel(self.session['first'])
        self.refresh_pause()
        self.panel.refresh()

    def visibility(self, key, visible, refresh=True):
        pet = self.pets[key]
        self.cancel(key)
        pet.model['visible'] = visible and pet.model['unlocked']
        pet.setVisible(pet.model['visible'])
        if refresh:
            self.panel.refresh()

    def all_visible(self, visible):
        for key in self.pets:
            self.visibility(key,visible,False)
        self.panel.refresh()

    def feed(self,key):
        if self.game.use(key,'food'):
            self.pets[key].set_action('eat')
            self.pets[key].say('桂花香！')
        else:
            self.pets[key].say('背包里没有桂花糕。')

    def partners(self,key):
        pet = self.pets[key]
        return [k for k,p in self.pets.items()
                if k!=key and p.isVisible() and p.current_screen()==pet.current_screen()
                and p.drag is None and p.action not in ('fall','climb')]

    def automatic(self, first, others, special):
        if self.session or self.game.options['paused']:
            return False
        second = random.choices(others, [1+self.game.stage(first,k)[0]/20 for k in others])[0]
        candidates = [(key,info['weight']) for key,info in self.game.interactions.items()
                      if info.get('automatic',True) and not info['item']
                      and (not special or info['pair']) and self.game.allow(first,second,key)]
        if not candidates:
            return False
        keys, weights = zip(*candidates)
        traits = self.game.pets[first]['special']
        weights = [w*(1+(traits[1] if k=='duel' else traits[0])/40) if
                   k in ('duel','prank','chase','hug') else w
                   for k,w in zip(keys,weights)]
        return self.start(first,second,random.choices(keys,weights)[0],True)

    def busy(self, key):
        return self.session is not None and key in (self.session['first'],self.session['second'])

    def cancel(self, key):
        if self.busy(key):
            pair_positions = self.session.get('pair_positions', {})
            for member in ('first','second'):
                pet = self.pets[self.session[member]]
                pet.target = None
                pet.set_action('idle')
                if pet.key in pair_positions:
                    pet.pair_host = None
                    pet.pair_hidden = False
                    pet.render_frame()
                    pet.move(pair_positions[pet.key])
                    pet.setVisible(pet.model['visible'] and pet.model['unlocked'])
            self.session = None

    def start(self, first, second, action, automatic=False, gift_item=None):
        if self.session or not self.game.allow(first,second,action):
            return False
        a,b = self.pets[first],self.pets[second]
        if any(p.drag is not None or p.action in ('fall','climb') for p in (a,b)):
            return False
        item = self.game.interaction_item(action,gift_item)
        if item and not automatic and self.game.state['bag'].get(item,0)<1:
            return False
        rect = a.current_screen().availableGeometry()
        gap = round(max(a.width(),b.width())*(.85 if action=='stroll' else .60))
        gap = min(gap,max(0,rect.width()-max(a.width(),b.width())))
        same_screen = a.current_screen() == b.current_screen()
        center = (a.x()+b.x())//2 if same_screen else a.x()
        middle = max(rect.left(),min(center,rect.right()-max(a.width(),b.width())-gap+1))
        for index,p in enumerate(sorted((a,b), key=lambda pet:pet.x())):
            p.ledge = None
            p.move(p.x(),rect.bottom()-p.height()+5)
            p.target = middle+index*gap
            p.set_action('walk',10)
        self.session = dict(first=first, second=second, action=action, phase=0,
                            since=monotonic(), automatic=automatic, gift_item=gift_item)
        return True

    def limit_solo_step(self, pet, x, floor):
        direction = 1 if x>pet.x() else -1
        limit = x
        for other in self.pets.values():
            if (other is pet or not other.isVisible() or other.drag is not None
                or other.action=='fall' or other.current_screen()!=pet.current_screen()
                or abs(other.y()+other.height()-floor-pet.height())>14):
                continue
            distance = direction*(other.geometry().center().x()-pet.geometry().center().x())
            if distance<0:
                continue
            contact = round(min(pet.width(),other.width())*.60)
            step = min(abs(limit-pet.x()),max(0,distance-contact))
            limit = pet.x()+direction*step
        return limit

    def advance_stroll(self, pets, session, dt):
        rect = pets[0].current_screen().availableGeometry()
        left = min(p.x() for p in pets)
        right = max(p.x()+p.width() for p in pets)
        direction = session['direction']
        distance = max(1,round(64*self.game.options['speed']/100*dt))
        space = rect.right()+1-right if direction>0 else left-rect.left()
        if space<=0:
            direction = -direction
            session['direction'] = direction
            space = rect.right()+1-right if direction>0 else left-rect.left()
        offset = direction*min(distance,max(0,space))
        for pet in pets:
            pet.facing = direction
            pet.move(pet.x()+offset,rect.bottom()-pet.height()+5)
            if not offset and pet.action!='idle':
                pet.set_action('idle')
            elif offset and pet.action!='walk':
                pet.set_action('walk',5)

    def advance_interaction(self, dt=.04):
        s = self.session
        if not s:
            return
        first,second,action = (s[k] for k in ('first','second','action'))
        a,b = self.pets[first],self.pets[second]
        elapsed = monotonic()-s['since']
        if s['phase']==0:
            if any(p.x()!=p.target for p in (a,b)):
                if elapsed>15:
                    self.cancel(first)
                return
            if not self.game.interact(first,second,action,s['automatic'],s['gift_item']):
                self.cancel(first)
                return
            line_a,line_b = self.game.dialogues['pairs'][action]
            if first=='baixian' and second=='lingxiao' and action not in ('gift','pat','sneak_kiss'):
                line_a,line_b = line_b,line_a
            s.update(phase=1,since=monotonic(),reply=line_b)
            for pet,direction in ((a,1 if a.x()<b.x() else -1),(b,1 if b.x()<a.x() else -1)):
                pet.target = None
                pet.facing = direction
                pet.set_action(self.game.interactions[action]['animation'],5)
            animation = self.game.interactions[action]['animation']
            if action=='stroll':
                rect = a.current_screen().availableGeometry()
                left_space = min(a.x(),b.x())-rect.left()
                right_space = rect.right()+1-max(a.x()+a.width(),b.x()+b.width())
                s['direction'] = 1 if right_space>=left_space else -1
                self.advance_stroll((a,b),s,dt)
            pair_clip = {'nap':'nap_pair','hold':'hold_pair'}.get(action)
            if pair_clip is None:
                pair_clip = {'hug':'hug_pair','kiss':'kiss_pair'}.get(animation)
            if action in ('gift','pat','sneak_kiss'):
                actor = self.game.characters[first]['asset_dir']
                pair_clip = f'{action}_{actor}_pair'
            if pair_clip:
                host, guest = self.pets['lingxiao'], self.pets['baixian']
                rect = host.current_screen().availableGeometry()
                center = (a.geometry().center().x()+b.geometry().center().x())//2
                s['pair_positions'] = {pet.key: pet.pos() for pet in (a,b)}
                host.pair_host = pair_clip
                guest.pair_hidden = True
                guest.hide()
                host.render_frame()
                x = max(rect.left(),min(center-host.width()//2,rect.right()-host.width()+1))
                host.move(x,rect.bottom()-host.height()+5)
                host.say(line_a,2400)
            else:
                a.say(line_a,2400)
        elif elapsed>=4.7:
            self.cancel(first)
            if self.panel.isVisible():
                self.panel.refresh()
        else:
            if action=='stroll':
                self.advance_stroll((a,b),s,dt)
            if s['phase']==1 and elapsed>=2.3:
                (self.pets['lingxiao'] if 'pair_positions' in s else b).say(s['reply'],2200)
                s['phase'] = 2

    def surfaces(self, screen):
        entry = self.surface_cache.get(screen.name())
        if entry is None or monotonic()-entry[0]>1:
            ignored = {int(p.winId()) for p in self.pets.values()} | {int(self.panel.winId())}
            entry = monotonic(), desktop_surfaces(screen,ignored)
            self.surface_cache[screen.name()] = entry
        return entry[1]

    def tick(self):
        now = monotonic()
        dt,self.last = min(.08,now-self.last),now
        for pet in self.pets.values():
            if pet.isVisible():
                pet.advance(dt)
        self.advance_interaction(dt)

    def minute(self):
        self.game.minute([k for k,p in self.pets.items() if p.isVisible()])
        self.save()
        if self.panel.isVisible():
            self.panel.refresh()

    def event(self):
        result = self.game.event([k for k,p in self.pets.items() if p.isVisible()])
        if result:
            self.pets['lingxiao'].say('日记添了一页 · '+result['name'])
            self.tray.showMessage(result['name'], result['story'])
            if self.panel.isVisible():
                self.panel.refresh()


