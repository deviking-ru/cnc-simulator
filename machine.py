from dataclasses import dataclass
from enum import Enum
from typing import Callable

class MachineMode(Enum):
    MANUAL = "MANUAL"
    MDI = "MDI"
    AUTO = "AUTO"

@dataclass
class MachineState:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    mode: MachineMode = MachineMode.MANUAL
    feed_override: int = 100
    emergency_stop: bool = False

class Machine:
    def __init__(self):
        self.state = MachineState()
        self._callbacks = []
    
    def on_state_changed(self, callback: Callable):
        """Регистрация callback для уведомлений об изменениях"""
        self._callbacks.append(callback)
    
    def _notify(self):
        """Уведомить всех подписчиков об изменении состояния"""
        for callback in self._callbacks:
            callback(self.state)
    
    def jog(self, axis: str, direction: int, step: float):
        """Движение по осям (ручное управление - Jog)"""
        if self.state.emergency_stop:
            return
        
        if axis == 'X':
            self.state.x += direction * step
        elif axis == 'Y':
            self.state.y += direction * step
        elif axis == 'Z':
            self.state.z += direction * step
        
        self._notify()
    
    def home(self):
        """Возврат в ноль"""
        if self.state.emergency_stop:
            return
        
        self.state.x = 0.0
        self.state.y = 0.0
        self.state.z = 0.0
        self._notify()
    
    def set_mode(self, mode: MachineMode):
        """Устанавливаем режим работы"""
        self.state.mode = mode
        self._notify()
    
    def set_feed_override(self, value: int):
        """Устанавливаем подачу (0-150%) по умолчанию скорость подачи 100%"""
        self.state.feed_override = max(0, min(150, value))
        self._notify()
    
    def emergency_stop_toggle(self):
        """Аварийный стоп"""
        self.state.emergency_stop = not self.state.emergency_stop
        self._notify()