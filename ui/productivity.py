from math import ceil
from time import monotonic

from PySide6.QtCore import QDate, QLocale, QRectF, QTimer, Qt
from PySide6.QtGui import QColor, QTextCharFormat
from PySide6.QtWidgets import (QCalendarWidget, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QPlainTextEdit, QProgressBar, QPushButton,
                               QSpinBox, QVBoxLayout, QWidget)


class Pomodoro(QWidget):
    def __init__(self, state, save, notify):
        super().__init__()
        self.state, self.save, self.notify = state, save, notify
        self.phase = '专注'
        self.deadline = None
        self.paused_at = None
        self.duration = 0
        self.timer = QTimer(self, interval=200)
        self.timer.timeout.connect(self.refresh)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 20)
        layout.setSpacing(12)
        settings = QHBoxLayout()
        self.inputs = {}
        for phase, default in (('专注', 25), ('休息', 5)):
            settings.addWidget(QLabel(phase))
            box = QSpinBox()
            box.setRange(1, 120)
            box.setSuffix(' 分钟')
            box.setValue(state.get(phase, default))
            box.valueChanged.connect(lambda value, key=phase: self.set_minutes(key, value))
            settings.addWidget(box)
            self.inputs[phase] = box
        settings.addStretch()
        layout.addLayout(settings)

        self.status = QLabel()
        self.status.setObjectName('section')
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status)
        self.clock = QLabel()
        self.clock.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.clock.setStyleSheet('font-size:52px;font-weight:700;color:#49316e')
        layout.addWidget(self.clock)
        self.progress = QProgressBar()
        self.progress.setAccessibleName('倒计时进度')
        self.progress.setTextVisible(False)
        layout.addWidget(self.progress)

        controls = QHBoxLayout()
        self.toggle = QPushButton()
        self.toggle.clicked.connect(self.toggle_timer)
        controls.addWidget(self.toggle)
        self.reset = QPushButton('重置')
        self.reset.clicked.connect(self.reset_timer)
        controls.addWidget(self.reset)
        self.switch = QPushButton()
        self.switch.clicked.connect(self.switch_phase)
        controls.addWidget(self.switch)
        layout.addLayout(controls)
        layout.addStretch()
        self.refresh()

    def set_minutes(self, phase, value):
        self.state[phase] = value
        self.refresh()

    def toggle_timer(self):
        now = monotonic()
        if self.deadline is None:
            self.duration = self.inputs[self.phase].value() * 60
            self.deadline = now+self.duration
            self.timer.start()
        elif self.paused_at is None:
            if now >= self.deadline:
                self.refresh()
                return
            self.paused_at = now
            self.timer.stop()
        else:
            self.deadline += now-self.paused_at
            self.paused_at = None
            self.timer.start()
        self.refresh()

    def reset_timer(self):
        self.deadline = self.paused_at = None
        self.timer.stop()
        self.refresh()

    def switch_phase(self):
        self.phase = '休息' if self.phase == '专注' else '专注'
        self.reset_timer()

    def refresh(self):
        active = self.deadline is not None
        duration = self.duration if active else self.inputs[self.phase].value()*60
        now = self.paused_at if self.paused_at is not None else monotonic()
        remaining = max(0, ceil(self.deadline-now)) if active else duration
        if active and remaining == 0:
            ended = self.phase
            self.switch_phase()
            self.notify('番茄钟', f'{ended}时间到。可以开始{self.phase}。')
            return
        self.status.setText(self.phase + (' · 已暂停' if self.paused_at is not None else ''))
        self.clock.setText(f'{remaining//60:02d}:{remaining%60:02d}')
        self.progress.setRange(0,duration)
        self.progress.setValue(duration-remaining)
        self.toggle.setText('继续' if self.paused_at is not None else '暂停' if active else '开始'+self.phase)
        self.reset.setEnabled(active)
        self.switch.setEnabled(not active)
        self.switch.setText('切换到休息' if self.phase=='专注' else '切换到专注')
        for box in self.inputs.values():
            box.setEnabled(not active)


class PlannerCalendar(QCalendarWidget):
    def paintCell(self, painter, rect, day):
        painter.save()
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        today = day == QDate.currentDate()
        selected = day == self.selectedDate()
        marker = self.dateTextFormat(day).background()
        marked = marker.style() != Qt.BrushStyle.NoBrush
        tile = QRectF(rect).adjusted(3, 3, -3, -3)
        if selected or today or marked:
            painter.setBrush(QColor('#7453ab') if selected else QColor('#f0e9fa') if today else marker.color())
            painter.setPen(QColor('#ac8bd4') if today and not selected else Qt.PenStyle.NoPen)
            painter.drawRoundedRect(tile, 7, 7)
        color = '#ffffff' if selected else '#92879f' if day.month()!=self.monthShown() else '#38274f'
        painter.setPen(QColor(color))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, str(day.day()))
        if marked:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor('#fff' if selected else
                                    '#518573' if marker.color().name()=='#cee7dd' else '#8964be'))
            painter.drawEllipse(QRectF(tile.center().x()-2,tile.bottom()-5,4,4))
        painter.restore()


class Memo(QWidget):
    DATE_FORMAT = 'yyyy-MM-dd'

    def __init__(self, state, save):
        super().__init__()
        self.days = state.setdefault('daily_planner', {})
        self.save = save
        self.marked_dates = set()
        self.timer = QTimer(self, interval=800, singleShot=True)
        self.timer.timeout.connect(self.save)
        today = QDate.currentDate()
        if state.get('memo') and not state.get('memo_migrated'):
            day = self.days.setdefault(today.toString(self.DATE_FORMAT), {'tasks': [], 'note': ''})
            day['note'] = '\n\n'.join(filter(None, (day['note'], state['memo'])))
            state['memo_migrated'] = True
            self.timer.start()

        self.setObjectName('planner')
        self.setStyleSheet("""
            QWidget#planner {background:#f6f2fb}
            QFrame#plannerCard {background:white;border:1px solid #e7def2;border-radius:15px}
            QLabel#plannerTitle {color:#382451;font-size:20px;font-weight:700}
            QLabel#plannerDate {color:#382451;font-size:22px;font-weight:700}
            QLabel#plannerMuted {color:#796989;font-size:12px}
            QLabel#plannerEmpty {color:#796989;background:#f9f6fc;border:1px dashed #decee9;border-radius:11px}
            QPushButton[secondary="true"] {background:#f3ecfa;color:#593c80;border:1px solid #e7daf3;padding:5px 10px}
            QPushButton[secondary="true"]:hover {background:#e9daf7}
            QPushButton[secondary="true"]:disabled {color:#a099aa;background:#f5f1f7}
            QCalendarWidget QTableView {background:white;alternate-background-color:white;border:0;outline:0}
            QListWidget {background:#fbf9fd;border:1px solid #eee5f4;border-radius:10px;padding:5px;outline:0}
            QListWidget::item {min-height:31px;padding:3px 7px;border-radius:5px}
            QListWidget::item:selected {background:#e9def6;color:#382451}
            QLineEdit,QPlainTextEdit {background:#fcfaff;border:1px solid #e7daf2;border-radius:9px;padding:7px;color:#382451}
            QLineEdit:focus,QPlainTextEdit:focus {border-color:#9d7bc4}
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16,16,16,16)
        layout.setSpacing(14)

        calendar_card = QFrame()
        calendar_card.setObjectName('plannerCard')
        calendar_column = QVBoxLayout(calendar_card)
        calendar_column.setContentsMargins(13,13,13,13)
        calendar_column.setSpacing(10)
        month_header = QHBoxLayout()
        self.month = QLabel()
        self.month.setObjectName('plannerTitle')
        month_header.addWidget(self.month,1)
        self.calendar = PlannerCalendar()
        self.calendar.setLocale(QLocale(QLocale.Language.Chinese, QLocale.Country.China))
        self.calendar.setFirstDayOfWeek(Qt.DayOfWeek.Monday)
        self.calendar.setHorizontalHeaderFormat(QCalendarWidget.HorizontalHeaderFormat.SingleLetterDayNames)
        self.calendar.setNavigationBarVisible(False)
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        for text,description,callback in (('‹','上个月',self.calendar.showPreviousMonth),
                                          ('›','下个月',self.calendar.showNextMonth)):
            button = QPushButton(text)
            button.setProperty('secondary',True)
            button.setAccessibleName(description)
            button.setToolTip(description)
            button.clicked.connect(callback)
            month_header.addWidget(button)
        calendar_column.addLayout(month_header)
        calendar_column.addWidget(self.calendar)
        calendar_footer = QHBoxLayout()
        legend = QLabel('紫色 · 有记录    绿色 · 全部完成')
        legend.setObjectName('plannerMuted')
        calendar_footer.addWidget(legend,1)
        today_button = QPushButton('今天')
        today_button.setProperty('secondary',True)
        today_button.clicked.connect(lambda: self.calendar.setSelectedDate(QDate.currentDate()))
        calendar_footer.addWidget(today_button)
        calendar_column.addLayout(calendar_footer)
        calendar_column.addStretch()
        self.calendar.currentPageChanged.connect(self.update_month)
        self.update_month(self.calendar.yearShown(),self.calendar.monthShown())
        layout.addWidget(calendar_card,0,Qt.AlignmentFlag.AlignTop)

        daily_card = QFrame()
        daily_card.setObjectName('plannerCard')
        daily = QVBoxLayout(daily_card)
        daily.setContentsMargins(16,13,16,15)
        daily.setSpacing(9)
        self.heading = QLabel()
        self.heading.setObjectName('plannerDate')
        daily.addWidget(self.heading)
        self.summary = QLabel()
        self.summary.setObjectName('plannerMuted')
        daily.addWidget(self.summary)
        self.progress = QProgressBar()
        self.progress.setAccessibleName('当天待办完成进度')
        self.progress.setTextVisible(False)
        daily.addWidget(self.progress)
        entry = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText('添加这一天的待办')
        self.input.setAccessibleName('新待办')
        self.input.returnPressed.connect(self.add_task)
        entry.addWidget(self.input,1)
        add = QPushButton('添加')
        add.clicked.connect(self.add_task)
        entry.addWidget(add)
        daily.addLayout(entry)
        self.tasks = QListWidget()
        self.tasks.setAccessibleName('一天的待办')
        self.tasks.setToolTip('勾选标为完成，双击修改待办')
        daily.addWidget(self.tasks,2)
        self.empty = QLabel('当天还没有待办')
        self.empty.setObjectName('plannerEmpty')
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        daily.addWidget(self.empty,2)
        self.remove = QPushButton('删除选中待办')
        self.remove.setProperty('secondary',True)
        self.remove.clicked.connect(self.remove_task)
        daily.addWidget(self.remove,alignment=Qt.AlignmentFlag.AlignRight)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText('记录当天的想法或补充说明')
        caption = QLabel('当天备注')
        caption.setObjectName('plannerTitle')
        daily.addWidget(caption)
        self.editor.setAccessibleName('当天备注')
        daily.addWidget(self.editor,1)
        layout.addWidget(daily_card,1)
        self.calendar.selectionChanged.connect(self.load_day)
        self.tasks.currentRowChanged.connect(lambda row: self.remove.setEnabled(row>=0))
        self.tasks.itemChanged.connect(self.update_task)
        self.editor.textChanged.connect(self.update_note)
        self.load_day()
        for key in self.days:
            self.mark_date(key)

    def update_month(self, year, month):
        self.month.setText(f'{year} 年 {month} 月')

    def style_task(self, item, done):
        font = item.font()
        font.setStrikeOut(done)
        item.setFont(font)
        item.setForeground(QColor('#746981' if done else '#382451'))

    def key(self):
        return self.calendar.selectedDate().toString(self.DATE_FORMAT)

    def day(self):
        return self.days.setdefault(self.key(), {'tasks': [], 'note': ''})

    def load_day(self):
        stored = self.days.get(self.key(), {'tasks': [], 'note': ''})
        self.tasks.blockSignals(True)
        self.tasks.clear()
        for task in stored['tasks']:
            item = QListWidgetItem(task['text'])
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable | Qt.ItemFlag.ItemIsEditable)
            item.setCheckState(Qt.CheckState.Checked if task['done'] else Qt.CheckState.Unchecked)
            self.style_task(item,task['done'])
            self.tasks.addItem(item)
        self.tasks.blockSignals(False)
        self.remove.setEnabled(False)
        self.editor.blockSignals(True)
        self.editor.setPlainText(stored['note'])
        self.editor.blockSignals(False)
        self.update_progress()

    def update_progress(self):
        tasks = self.days.get(self.key(), {}).get('tasks', [])
        done = sum(task['done'] for task in tasks)
        day = self.calendar.selectedDate()
        label = self.calendar.locale().toString(day,'M月d日 · dddd')
        self.heading.setText(label + (' · 今天' if day==QDate.currentDate() else ''))
        self.summary.setText(f'已完成 {done} / {len(tasks)} 项')
        self.tasks.setVisible(bool(tasks))
        self.empty.setVisible(not tasks)
        self.progress.setRange(0,max(1,len(tasks)))
        self.progress.setValue(done)

    def mark_date(self, key):
        day = self.days[key]
        if not (day['tasks'] or day['note']) and key not in self.marked_dates:
            return
        style = QTextCharFormat()
        if day['tasks'] or day['note']:
            color = '#cee7dd' if day['tasks'] and all(t['done'] for t in day['tasks']) else '#e7d9fb'
            style.setBackground(QColor(color))
            style.setForeground(QColor('#392854'))
            self.marked_dates.add(key)
        else:
            self.marked_dates.discard(key)
        self.calendar.setDateTextFormat(QDate.fromString(key,self.DATE_FORMAT),style)

    def changed(self):
        self.update_progress()
        self.mark_date(self.key())
        self.timer.start()

    def add_task(self):
        text = self.input.text().strip()
        if text:
            self.day()['tasks'].append({'text':text,'done':False})
            self.input.clear()
            self.load_day()
            self.tasks.setCurrentRow(self.tasks.count()-1)
            self.changed()

    def update_task(self, item):
        task = self.day()['tasks'][self.tasks.row(item)]
        task.update(text=item.text().strip() or task['text'],
                    done=item.checkState()==Qt.CheckState.Checked)
        self.tasks.blockSignals(True)
        if item.text()!=task['text']:
            item.setText(task['text'])
        self.style_task(item,task['done'])
        self.tasks.blockSignals(False)
        self.changed()

    def remove_task(self):
        row = self.tasks.currentRow()
        if row>=0:
            self.day()['tasks'].pop(row)
            self.load_day()
            self.changed()

    def update_note(self):
        self.day()['note'] = self.editor.toPlainText()
        self.changed()
