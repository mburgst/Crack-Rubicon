"""Run VICE without visible windows: SW_HIDE start plus a guard that hides
any top-level window owned by the started process (Windows only)."""
import ctypes, subprocess, threading
from ctypes import wintypes

_user = ctypes.windll.user32
_EnumProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)


def _hide_owned(pid):
    def visit(hwnd, _):
        owner = wintypes.DWORD()
        _user.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and _user.IsWindowVisible(hwnd):
            _user.ShowWindow(hwnd, 0)
        return True
    _user.EnumWindows(_EnumProc(visit), 0)


def patch(module):
    """Replace module.subprocess.Popen with a hidden-window variant."""
    real = subprocess.Popen

    def popen(*args, **kw):
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = subprocess.SW_HIDE
        kw['startupinfo'] = si
        kw['creationflags'] = kw.get('creationflags', 0) | subprocess.CREATE_NO_WINDOW
        p = real(*args, **kw)

        def guard():
            while p.poll() is None:
                _hide_owned(p.pid)
                threading.Event().wait(.02)
        threading.Thread(target=guard, daemon=True).start()
        return p

    class Shim:
        def __getattr__(self, name):
            return popen if name == 'Popen' else getattr(subprocess, name)
    module.subprocess = Shim()
