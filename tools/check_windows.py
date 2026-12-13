"""在 Windows Qt 平台插件中执行自动化桌宠流程。"""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from core.animation import Animation
from core.controller import Controller
from core.platform import desktop_surfaces


def main():
    app = QApplication([])
    app.setQuitOnLastWindowClosed(False)
    with TemporaryDirectory() as directory:
        c = Controller(app,ROOT,directory)
        a,b = c.pets['lingxiao'],c.pets['baixian']
        assert a.isVisible() and b.isVisible() and c.tray.isVisible()
        assert set(c.pets) == {'lingxiao', 'baixian'}
        c.game.options['paused'] = True
        c.frame_timer.stop()
        QTest.qWait(100)
        start = a.pos()
        point = a.rect().center()
        assert a.mask().contains(point) and not a.mask().contains(QPoint(0,0))
        QTest.mousePress(a,Qt.MouseButton.LeftButton,pos=point)
        assert a.drag is None and a.press_point is not None
        QTest.mouseMove(a,point-QPoint(0,70))
        assert a.drag is not None and a.action=='drag'
        assert a.y()<start.y()
        QTest.mouseRelease(a,Qt.MouseButton.LeftButton,pos=point)
        assert a.drag is None and a.action=='fall'
        for _ in range(35):
            a.advance(.04)
        assert a.action=='sit'
        assert a.y()==start.y()

        # 模拟无图片的新角色，验证最后一级渲染回退。
        pixmap,mask,_ = Animation(Path(directory),'missing',c.game.animations).frame('idle',0,140,1,'missing')
        assert not pixmap.isNull() and not mask.isEmpty()

        ledge = QWidget()
        ledge.setWindowTitle('窗口顶边测试')
        rect = a.current_screen().availableGeometry()
        ledge.setGeometry(rect.center().x()-140,rect.center().y(),280,160)
        ledge.show()
        QTest.qWait(150)
        surfaces = desktop_surfaces(a.current_screen(),set())
        assert any(abs(y-ledge.y())<50 and left<ledge.x()+140<right for left,right,y in surfaces)
        ledge.close()

        c.game.options['paused'] = False
        assert c.automatic(a.key,[b.key],True)
        for _ in range(150):
            a.advance(.04)
            b.advance(.04)
            c.advance_interaction()
            if c.game.state['total']:
                break
        assert c.game.state['total']==1
        c.menu.actions()[-1].trigger()
        # 在事件循环内触发托盘退出，确保 aboutToQuit 写入存档。
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0,c.menu.actions()[-1].trigger)
        app.exec()
        assert c.game.save.load()['total']==1
    print('Windows Qt checks passed')


if __name__=='__main__':
    main()

