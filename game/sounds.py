"""
音效管理。
- Mac 自带音效：直接用 afplay /System/Library/Sounds/xxx.aiff
- 自定义背景音乐：放到 assets/ 目录下，文件名对应下面的 TRACKS

背景音乐建议放置：
  assets/intro.mp3       开场白
  assets/game.mp3        游戏进行中（循环）
  assets/showdown.mp3    亮牌环节 sting（5秒左右）
  assets/reveal.mp3      揭底音效

没有音乐文件时静默跳过，不影响程序运行。
"""

import subprocess
import os
import sys

ASSETS = os.path.join(os.path.dirname(os.path.dirname(__file__)), "assets")

# 背景音乐进程（用于停止）
_bg_proc: subprocess.Popen | None = None


def _afplay(path: str, background: bool = False, volume: float = 1.0) -> subprocess.Popen | None:
    """Mac only. 其他系统静默跳过。"""
    if sys.platform != "darwin":
        return None
    if not os.path.exists(path):
        return None
    cmd = ["afplay", "-v", str(volume), path]
    if background:
        return subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return None


def _asset(name: str) -> str:
    return os.path.join(ASSETS, name)


# ── 系统音效（无需额外文件）──────────────────

def ding():
    """接近了！"""
    _afplay("/System/Library/Sounds/Ping.aiff")

def success():
    """猜对了。"""
    _afplay("/System/Library/Sounds/Glass.aiff")

def pop():
    """普通提示音。"""
    _afplay("/System/Library/Sounds/Pop.aiff")


# ── 背景音乐（需要 assets/ 文件）──────────────

def play_intro():
    """开场白背景音乐（前景，播完停止）。"""
    global _bg_proc
    stop_bg()
    _bg_proc = _afplay(_asset("intro.mp3"), background=True, volume=0.4)

def play_game():
    """游戏进行中背景音乐（后台循环）。"""
    global _bg_proc
    stop_bg()
    path = _asset("game.mp3")
    if sys.platform == "darwin" and os.path.exists(path):
        # afplay 不支持原生循环，用 shell 循环代替
        _bg_proc = subprocess.Popen(
            f'while true; do afplay -v 0.3 "{path}"; done',
            shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )

def play_showdown():
    """亮牌 sting（前景播放，会短暂阻塞）。"""
    stop_bg()
    _afplay(_asset("showdown.mp3"), volume=0.7)

def play_reveal():
    """揭底音效。"""
    stop_bg()
    _afplay(_asset("reveal.mp3"), volume=0.8)

def stop_bg():
    """停止背景音乐。"""
    global _bg_proc
    if _bg_proc and _bg_proc.poll() is None:
        _bg_proc.terminate()
        _bg_proc = None
