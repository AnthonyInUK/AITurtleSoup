"""
游戏模式注册表。
添加新模式：实现 BaseMode 子类，在 REGISTRY 里注册一行即可。
"""

from .casual import CasualMode
from .predict import PredictMode
from .death_by_ai import DeathByAIMode
from .imposter import ImposterMode
from .turtle_soup import TurtleSoupMode

REGISTRY: dict[str, type] = {
    "casual":      CasualMode,
    "predict":     PredictMode,
    "death_by_ai": DeathByAIMode,
    "imposter":    ImposterMode,
    "turtle_soup": TurtleSoupMode,
}

def get_mode(key: str):
    cls = REGISTRY.get(key)
    if cls is None:
        raise ValueError(f"Unknown game mode: {key}")
    return cls()

def list_modes() -> list[dict]:
    return [
        {"key": cls.key, "name": cls.name, "rounds": cls.rounds, "desc": cls.desc}
        for cls in REGISTRY.values()
    ]
