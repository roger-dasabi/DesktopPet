import argparse
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from core.controller import Controller

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--save-dir', type=Path)
    parser.add_argument('--smoke', action='store_true')
    args = parser.parse_args()
    app = QApplication([])
    app.setApplicationName('超元桌宠日记')
    app.setWindowIcon(QIcon(str(ROOT/'assets'/'ChaoYuan.ico')))
    app.setQuitOnLastWindowClosed(False)
    controller = Controller(app, ROOT, args.save_dir)
    if args.smoke:
        assert sum(p.isVisible() for p in controller.pets.values()) >= 2
        controller.open_panel()
        for index in range(controller.panel.tabs.count()):
            controller.panel.tabs.setCurrentIndex(index)
        controller.panel.tabs.setCurrentIndex(0)
        assert controller.start('lingxiao','baixian','chat')
        QTimer.singleShot(9500, app.quit)
    code = app.exec()
    if args.smoke:
        assert controller.game.state['total'] > 0
        assert controller.game.save.path.is_file()
    return code


if __name__=='__main__':
    raise SystemExit(main())

