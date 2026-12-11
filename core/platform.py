import win32gui
import win32con
import win32api
from PySide6.QtCore import QPoint


def desktop_surfaces(screen, ignored):
    """将原生物理坐标换算为当前屏幕的 Qt 逻辑坐标。"""
    surfaces = []
    geo = screen.geometry()
    ratio = screen.devicePixelRatio()

    def visit(hwnd, _):
        if hwnd in ignored or not win32gui.IsWindowVisible(hwnd) or win32gui.IsIconic(hwnd):
            return
        style = win32gui.GetWindowLong(hwnd, win32con.GWL_STYLE)
        if not style & win32con.WS_CAPTION or not win32gui.GetWindowText(hwnd):
            return
        monitor = win32api.MonitorFromWindow(hwnd, 0)
        if not monitor:
            return
        info = win32api.GetMonitorInfo(monitor)
        if info['Device'].casefold() != screen.name().casefold():
            return
        mx, my, _, _ = info['Monitor']
        left, top, right, _ = win32gui.GetWindowRect(hwnd)
        x1, x2 = (geo.x() + round((x - mx) / ratio) for x in (left, right))
        y = geo.y() + round((top - my) / ratio)
        if screen.availableGeometry().contains(QPoint((x1+x2)//2, y)):
            surfaces.append((x1, x2, y))

    win32gui.EnumWindows(visit, None)
    return surfaces


