"""Window helpers used only by isolated native integration tests."""
import ctypes
from ctypes import wintypes as W

_ui = ctypes.WinDLL('user32', use_last_error=True)
_ui.GetWindowThreadProcessId.argtypes = [W.HWND, ctypes.POINTER(W.DWORD)]
_ui.PostMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
_callback = ctypes.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
_ui.EnumWindows.argtypes = [_callback, W.LPARAM]


def close(pid):
    @_callback
    def visit(window, _):
        owner = W.DWORD()
        _ui.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid:
            _ui.PostMessageW(window, 0x10, 0, 0)
        return True
    _ui.EnumWindows(visit, 0)
