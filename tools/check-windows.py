"""Compatibility entry point for published Windows package acceptance."""
import argparse
import ctypes
from ctypes import wintypes
from pathlib import Path
import subprocess
import sys


def close_window(pid):
    user=ctypes.windll.user32
    @ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    def visit(hwnd,_):
        owner=wintypes.DWORD()
        user.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
        if owner.value==pid and user.IsWindowVisible(hwnd):
            user.PostMessageW(hwnd,0x10,0,0)
        return True
    user.EnumWindows(visit,0)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("packages",type=Path)
    parser.add_argument("--out",required=True,type=Path)
    parser.add_argument("--browser",help="Older invocations may supply this. Beta.4 uses bundled Chromium.")
    args=parser.parse_args()
    subprocess.run([sys.executable,Path(__file__).with_name("check-cognitive-windows.py"),args.packages,"--out",args.out],check=True)
