from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,QComboBox,
                               QTabWidget,QScrollArea,QSpinBox,QCheckBox,QProgressBar,QFrame)

from ui.productivity import Memo, Pomodoro


class Management(QWidget):
    labels = ('人物图鉴','人物属性','人物关系','互动菜单','商店','背包','任务','成就','剧情回顾','换装','系统设置','番茄钟','备忘录')

    def __init__(self, controller):
        super().__init__()
        self.controller, self.game = controller, controller.game
        self.setWindowTitle('超元桌宠日记')
        self.resize(860,680)
        self.setMinimumSize(700,480)
        self.setStyleSheet("""
            Management {background:#f3f0fb}
            QWidget {color:#29233e;font-family:"Microsoft YaHei UI";font-size:14px}
            QLabel#title {color:#372650;font-size:28px;font-weight:700}
            QLabel#coins {color:#69491c;background:#fff0cd;border-radius:10px;padding:7px 12px;font-weight:700}
            QLabel#section {color:#423063;font-size:17px;font-weight:700;padding:8px 0 2px}
            QLabel#measure {color:#4e3c6f;font-weight:600}
            QLabel#notice {color:#563887;background:#eae0fa;padding:7px 10px;border-radius:8px}
            QFrame#card {background:#ffffff;border:1px solid #e8def4;border-radius:12px}
            QWidget#surface {background:#f8f5fc}
            QScrollArea,QTabWidget::pane {border:1px solid #e3d9f1;border-radius:11px;background:#f8f5fc}
            QPushButton {padding:7px 14px;border:1px solid #68509f;border-radius:8px;background:#7354a7;color:white}
            QPushButton:hover {background:#604090}
            QPushButton:disabled {color:#766d83;border-color:#dfd6e8;background:#f0ebf5}
            QComboBox,QSpinBox {padding:6px 10px;border:1px solid #d2c4e6;border-radius:8px;background:#fff}
            QTabBar::tab {padding:9px 7px;margin-right:2px;background:#ece5f6;border-radius:7px;font-size:12px}
            QTabBar::tab:selected {background:#7053a2;color:#fff;font-weight:bold}
            QProgressBar {height:7px;max-height:7px;border:none;border-radius:3px;background:#eee8f6}
            QProgressBar::chunk {background:#8056bd;border-radius:3px}
            QProgressBar[tone="blue"]::chunk {background:#5279b4}
            QProgressBar[tone="rose"]::chunk {background:#bc638e}
            QProgressBar[tone="green"]::chunk {background:#548b79}
            QProgressBar[tone="gold"]::chunk {background:#ad7c28}
        """)
        box = QVBoxLayout(self)
        box.setContentsMargins(19,16,19,16)
        header = QHBoxLayout()
        title = QLabel('超元桌宠日记')
        title.setObjectName('title')
        header.addWidget(title,1)
        self.coins = QLabel()
        self.coins.setObjectName('coins')
        header.addWidget(self.coins)
        box.addLayout(header)
        selectors = QHBoxLayout()
        selectors.addWidget(QLabel('当前人物'))
        self.first = QComboBox()
        selectors.addWidget(self.first)
        selectors.addWidget(QLabel('互动对象'))
        self.second = QComboBox()
        selectors.addWidget(self.second)
        selectors.addStretch()
        box.addLayout(selectors)
        self.tabs = QTabWidget()
        self.pages = {}
        self.gift_item = 'gift'
        self.utilities = {
            '番茄钟': Pomodoro(self.game.state.setdefault('pomodoro',{}), controller.save,
                            controller.notify_utility),
            '备忘录': Memo(self.game.state,controller.save),
        }
        for label in self.labels:
            if label in self.utilities:
                self.tabs.addTab(self.utilities[label],label)
                continue
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            self.tabs.addTab(scroll,label)
            self.pages[label] = scroll
        box.addWidget(self.tabs,1)
        self.notice = QLabel()
        self.notice.setObjectName('notice')
        self.notice.setWordWrap(True)
        self.notice.hide()
        box.addWidget(self.notice)
        self.first.currentIndexChanged.connect(self.refresh)
        self.second.currentIndexChanged.connect(self.refresh)
        self.tabs.currentChanged.connect(self.refresh)
        self.refresh()

    def open(self,key=None,tab=None):
        self.refresh()
        if key is not None:
            self.first.setCurrentIndex(self.first.findData(key))
        if key or tab:
            self.tabs.setCurrentIndex(self.labels.index(tab or '人物属性'))
        self.showNormal()
        self.raise_()
        self.activateWindow()

    def name(self, key):
        return self.game.characters[key]['name']

    def choices(self):
        for combo, excluded in ((self.first,None),(self.second,self.first.currentData())):
            old = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            for key in self.game.characters:
                if self.game.pets[key]['unlocked'] and key!=excluded:
                    combo.addItem(self.name(key), key)
            if combo.findData(old)>=0:
                combo.setCurrentIndex(combo.findData(old))
            combo.blockSignals(False)

    def meter(self, value, goal, tone='purple', minimum=0):
        bar = QProgressBar()
        bar.setRange(minimum, goal)
        bar.setValue(max(minimum, min(value, goal)))
        bar.setProperty('tone', tone)
        bar.setTextVisible(False)
        return bar

    def section(self, text):
        title = QLabel(text)
        title.setObjectName('section')
        self.layout.addWidget(title)

    def row(self, text, action=None, button=None, enabled=True, portrait=None, progress=None):
        card = QFrame()
        card.setObjectName('card')
        row = QHBoxLayout(card)
        row.setContentsMargins(13,8,13,8)
        if portrait:
            directory = self.game.characters[portrait].get('asset_dir', portrait)
            path = self.controller.root/'assets'/'characters'/directory/'default'/'idle'/'00.png'
            imported = path.parents[2]/'imported'/'idle'/'00.png'
            image = QLabel()
            pixmap = QPixmap(str(imported if imported.is_file() else path))
            if not pixmap.isNull():
                image.setPixmap(pixmap.scaledToHeight(66,Qt.TransformationMode.SmoothTransformation))
            row.addWidget(image)
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        label.setMinimumHeight(33)
        content = QVBoxLayout()
        content.setSpacing(5)
        content.addWidget(label)
        if progress is not None:
            label.setObjectName('measure')
            bar = self.meter(*progress)
            bar.setAccessibleName(text)
            content.addWidget(bar)
        row.addLayout(content,1)
        if action is not None:
            control = QPushButton(button)
            control.setEnabled(enabled)
            control.clicked.connect(lambda checked=False: action())
            row.addWidget(control)
        self.layout.addWidget(card)

    def act(self, callback, success, failure):
        self.notice.setText(success if callback() else failure)
        self.notice.show()
        self.refresh()

    def refresh(self,*_):
        self.choices()
        first,second = self.first.currentData(),self.second.currentData()
        state = self.game.state
        self.coins.setText(f"金币  {state['coins']}")
        label = self.labels[self.tabs.currentIndex()]
        if label in self.utilities:
            return
        scroll = self.pages[label]
        offset = scroll.verticalScrollBar().value()
        surface = QWidget()
        surface.setObjectName('surface')
        self.layout = QVBoxLayout(surface)
        self.layout.setContentsMargins(15,10,15,15)
        self.layout.setSpacing(7)
        self.section(label)
        getattr(self,f'page_{self.tabs.currentIndex()}')(first,second)
        self.layout.addStretch()
        scroll.setWidget(surface)
        scroll.verticalScrollBar().setValue(offset)

    def page_0(self, *_):
        for key, info in self.game.characters.items():
            pet = self.game.pets[key]
            caption = info['name']+' · '+info['tags']
            if pet['unlocked']:
                self.row(caption, lambda k=key,v=not pet['visible']:self.controller.visibility(k,v),
                         '隐藏' if pet['visible'] else '显示', portrait=key)
            else:
                self.row(caption+f" · {info['cost']} 金币",lambda k=key:self.unlock(k),'解锁',portrait=key)

    def unlock(self,key):
        def apply():
            if not self.game.unlock(key):
                return False
            self.controller.visibility(key,True,False)
            return True
        self.act(apply,'新伙伴来到了桌面。','金币不足或人物已解锁。')

    def page_1(self, first, _):
        p = self.game.pets[first]
        self.row(self.name(first)+' · '+self.game.characters[first]['tags'],portrait=first)
        xp = p['xp'] % 100
        self.row(f"等级 {1+p['xp']//100}  ·  本级经验 {xp} / 100", progress=(xp,100))
        for key,title,tone in (('mood','心情','rose'),('energy','体力','blue'),('hunger','饥饿','gold')):
            self.row(f"{title}  {p[key]} / 100",progress=(p[key],100,tone))
        for value, step, title, unit in ((p['seconds']//60,5,'陪伴','分钟'),(p['count'],5,'互动','次')):
            goal = (value//step+1)*step
            self.row(f"{title}  {value} {unit}  ·  下一里程碑 {goal} {unit}",
                     progress=(value,goal,'green',goal-step))
        for title,value in zip(self.game.characters[first].get('stats',[]),p['special']):
            self.row(f"{title}  {value} / 100",progress=(value,100))
        names = dict(idle='待机',blink='眨眼',walk='行走',run='奔跑',drag='被抓起',fall='下落',sit='坐下',
                     sleep='睡觉',climb='攀爬',eat='进食',eat_minion='吃小兵',pet_face='被摸脸',happy='开心',angry='生气',blush='害羞',
                     talk='对话',attack='练习',hug='拥抱',kiss='亲吻',puppet='操纵傀儡')
        skin = '日常' if p['skin']=='default' else self.game.items[p['skin']]['name']
        self.row(f"当前动作  {names.get(p['action'],'待机')}     当前装扮  {skin}")

    def page_2(self,first,second):
        if not second:
            return
        for source,target,tone in ((first,second,'rose'),(second,first,'blue')):
            score = self.game.affection(source,target)
            self.row(f'{self.name(source)} → {self.name(target)}   {score} / 100',
                     progress=(score,100,tone))
        self.row('关系阶段  '+self.game.stage(first,second)[1])
        labels = [info['label'] for key,info in self.game.interactions.items() if self.game.allow(first,second,key)]
        self.row('当前可用  '+('、'.join(labels) or '请让两位人物显示在桌面上'))

    def page_3(self,first,second):
        if not second:
            return
        for key,info in self.game.interactions.items():
            allowed = self.game.allow(first,second,key)
            item = info['item']
            if key=='gift':
                picker = QComboBox()
                picker.setAccessibleName('送礼道具')
                for item_key, product in self.game.items.items():
                    if item_key=='gift' or product.get('giftable'):
                        owned = self.game.state['bag'].get(item_key,0)
                        picker.addItem(f"{product['name']}（持有 {owned}）",item_key)
                picker.setCurrentIndex(picker.findData(self.gift_item))
                picker.currentIndexChanged.connect(
                    lambda _index, combo=picker: self.select_gift_item(combo.currentData()))
                self.layout.addWidget(picker)
                item = self.gift_item
                allowed = allowed and self.game.state['bag'].get(item,0)>0
            label = info['label']
            if not allowed:
                label += ' · 等待条件或冷却'
            if item:
                label += ' · 需要'+self.game.items[item]['name']
            self.row(label,lambda k=key:self.act(lambda:self.controller.start(first,second,k,gift_item=self.gift_item if k=='gift' else None),
                      '人物正在会合。','人物当前忙碌，或背包缺少道具。'),'开始',allowed)

    def select_gift_item(self, key):
        self.gift_item = key
        self.refresh()

    def page_4(self,*_):
        for key,info in self.game.items.items():
            if not info.get('for_sale', True):
                continue
            coins, price = self.game.state['coins'],info['price']
            self.row(f"{info['name']}  ·  {price} 金币   |   已备 {min(coins,price)} / {price}",
                     lambda k=key:self.act(lambda:self.game.buy(k),'购买成功。','金币不足或装扮已拥有。'),
                     '购买',coins>=price,progress=(coins,max(1,price),'gold'))

    def page_5(self,first,_):
        bag = self.game.state['bag']
        self.row('小兵食用后获得 16 金币，也可在互动菜单中与星纹信笺一样赠送。')
        for key,info in self.game.items.items():
            if info['type']=='skin':
                continue
            self.row(f"{info['name']} × {bag.get(key,0)}",lambda k=key:self.use(first,k),
                     '使用',key!='gift' and bag.get(key,0)>0,
                     progress=(bag.get(key,0),max(5,((bag.get(key,0)+4)//5)*5),'blue'))

    def use(self,first,key):
        info = self.game.items[key]
        def apply():
            pet = self.controller.pets[first]
            if info.get('animation') and (self.controller.busy(first) or pet.drag is not None or pet.action=='fall'):
                return False
            if not self.game.use(first,key):
                return False
            if not self.controller.busy(first) and pet.drag is None:
                default = 'eat' if info['type']=='food' else 'happy'
                pet.set_action(info.get('animation',default))
            return True
        reward = info.get('reward_coins')
        self.act(apply,f'食用成功，获得 {reward} 金币。' if reward else '道具已使用。',
                 '道具不足或角色正在忙碌。')

    def page_6(self,*_):
        signed = self.game.state['last_claim']==date.today().isoformat()
        self.row('每日签到 · 25 金币',lambda:self.act(self.game.claim,'签到成功。','今天已经签到。'),
                 '已签到' if signed else '签到',not signed,progress=(int(signed),1,'gold'))
        self.game.task('seconds',0)
        tasks = self.game.state['tasks']
        for key,goal,title in (('interactions',3,'完成 3 次互动'),('seconds',180,'陪伴 3 分钟')):
            claimed = key in tasks['claimed']
            self.row(f'{title} · {min(goal,tasks[key])}/{goal}',
                     lambda k=key:self.act(lambda:self.game.claim_task(k),'领取 20 金币。','暂时无法领取。'),
                     '已领取' if claimed else '领取',not claimed and tasks[key]>=goal,
                     progress=(tasks[key],goal,'green'))

    def page_7(self,*_):
        state = self.game.state
        values = state | dict(unlocked=sum(p['unlocked'] for p in self.game.pets.values()),
                              stories=len(state['events']))
        for item in self.game.achievements:
            status = '已达成' if item['id'] in self.game.state['achievements'] else '未达成'
            value,goal = values[item['field']],item['goal']
            unit = ' 秒' if item['field']=='seconds' else ''
            self.row(f"{item['name']}  ·  {status}   |   {min(value,goal)} / {goal}{unit}",
                     progress=(value,goal,'gold'))

    def page_8(self,*_):
        total, found = len(self.game.events),len(self.game.state['events'])
        self.row(f'已记录剧情  {found} / {total}',progress=(found,max(1,total),'green'))
        for item in self.game.events:
            story = item['story'] if item['id'] in self.game.state['events'] else '尚未记录'
            self.row(item['name']+'\n'+story)
        self.row('近期互动')
        for a,b,key,_ in self.game.state['history'][:30]:
            if a in self.game.characters and b in self.game.characters and key in self.game.interactions:
                self.row(f"{self.name(a)} → {self.name(b)} · {self.game.interactions[key]['label']}")

    def page_9(self,first,_):
        for skin in self.game.state['skins']:
            title = '日常' if skin=='default' else self.game.items[skin]['name']
            self.row(title,lambda checked=False,s=skin:self.dress(first,s),'穿上',skin in self.game.state['skins'])

    def dress(self,first,skin):
        self.game.pets[first]['skin']=skin
        self.notice.setText('已为'+self.name(first)+'换装。')

    def page_10(self,*_):
        for key,title in (('top','始终置顶'),('ledges','可降落在应用窗口顶边（实验）'),
                          ('paused','暂停自主活动')):
            check = QCheckBox(title)
            check.setChecked(self.game.options[key])
            check.toggled.connect(lambda value,k=key:self.option(k,value))
            self.layout.addWidget(check)
        for key,title,low,high,suffix in (('size','人物高度',80,230,' 像素'),
                ('speed','移动速度',30,200,' %'),('frequency','活动频率',30,200,' %')):
            box = QSpinBox()
            box.setRange(low,high)
            box.setSuffix(suffix)
            box.setValue(self.game.options[key])
            box.valueChanged.connect(lambda value,k=key:self.option(k,value))
            line = QHBoxLayout()
            metric = QVBoxLayout()
            metric.addWidget(QLabel(title))
            bar = self.meter(box.value(),high,'blue',low)
            bar.setAccessibleName(title)
            box.valueChanged.connect(bar.setValue)
            metric.addWidget(bar)
            line.addLayout(metric,1)
            line.addWidget(box)
            self.layout.addLayout(line)
        self.row('存档每分钟自动保存。',self.controller.save,'立即保存')

    def option(self,key,value):
        self.game.options[key] = value
        if key=='top':
            for pet in self.controller.pets.values():
                pet.apply_flags()
        if key=='paused':
            if value and self.controller.session:
                self.controller.cancel(self.controller.session['first'])
            self.controller.refresh_pause()
        if key=='ledges' and not value:
            for pet in self.controller.pets.values():
                if pet.ledge:
                    pet.ledge = None
                    pet.set_action('fall')


