from dataclasses import dataclass
from enum import Enum
from typing import Callable


class MachineMode(Enum):
    MANUAL = "MANUAL"
    MDI = "MDI"
    AUTO = "AUTO"


class MachineStatus(Enum):
    IDLE = "IDLE"
    RUNNING = "RUNNING"
    FEED_HOLD = "FEED HOLD"
    ALARM = "ALARM"


@dataclass
class MachineState:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    mode: MachineMode = MachineMode.MANUAL
    status: MachineStatus = MachineStatus.IDLE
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
        if self.state.emergency_stop or self.state.status == MachineStatus.RUNNING:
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
        if self.state.emergency_stop or self.state.status == MachineStatus.RUNNING:
            return
        self.state.x = 0.0
        self.state.y = 0.0
        self.state.z = 0.0
        self._notify()

    def set_mode(self, mode: MachineMode):
        """Устанавливаем режим работы"""
        if self.state.status == MachineStatus.RUNNING:
            return
        self.state.mode = mode
        self._notify()

    def set_feed_override(self, value: int):
        """Устанавливаем подачу (0-150%)"""
        self.state.feed_override = max(0, min(150, value))
        self._notify()

    def emergency_stop_toggle(self):
        """Аварийный стоп"""
        self.state.emergency_stop = not self.state.emergency_stop
        if self.state.emergency_stop:
            self.state.status = MachineStatus.ALARM
        else:
            if self.state.status == MachineStatus.ALARM:
                self.state.status = MachineStatus.IDLE
        self._notify()

    def cycle_start(self):
        """Запуск программы (только в AUTO режиме и без аварии)"""
        if self.state.emergency_stop or self.state.mode != MachineMode.AUTO:
            return
        self.state.status = MachineStatus.RUNNING
        self._notify()

    def feed_hold(self):
        """Пауза подачи (только если станок RUNNING)"""
        if self.state.status == MachineStatus.RUNNING:
            self.state.status = MachineStatus.FEED_HOLD
            self._notify()