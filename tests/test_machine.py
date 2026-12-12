"""
test_machine.py — юнит-тесты для класса Machine.
Тестируем бизнес-логику БЕЗ зависимостей от PySide6.
"""
import pytest
from machine import Machine, MachineMode, MachineStatus


class TestMachineInitialization:
    """Тесты инициализации состояния."""

    def test_default_coordinates(self, machine):
        """Начальные координаты должны быть нулевыми."""
        assert machine.state.x == 0.0
        assert machine.state.y == 0.0
        assert machine.state.z == 0.0

    def test_default_mode(self, machine):
        """Начальный режим — MANUAL."""
        assert machine.state.mode == MachineMode.MANUAL

    def test_default_status(self, machine):
        """Начальный статус — IDLE."""
        assert machine.state.status == MachineStatus.IDLE

    def test_default_feed_override(self, machine):
        """Начальная подача — 100%."""
        assert machine.state.feed_override == 100

    def test_emergency_stop_off_by_default(self, machine):
        """Аварийный стоп по умолчанию выключен."""
        assert machine.state.emergency_stop is False


class TestJogMovement:
    """Тесты ручного движения (Jog)."""

    def test_jog_positive_x(self, machine):
        machine.jog('X', 1, 0.1)
        assert machine.state.x == pytest.approx(0.1)

    def test_jog_negative_x(self, machine):
        machine.jog('X', -1, 0.1)
        assert machine.state.x == pytest.approx(-0.1)

    def test_jog_positive_y(self, machine):
        machine.jog('Y', 1, 0.5)
        assert machine.state.y == pytest.approx(0.5)

    def test_jog_negative_y(self, machine):
        machine.jog('Y', -1, 0.5)
        assert machine.state.y == pytest.approx(-0.5)

    def test_jog_positive_z(self, machine):
        machine.jog('Z', 1, 1.0)
        assert machine.state.z == pytest.approx(1.0)

    def test_jog_negative_z(self, machine):
        machine.jog('Z', -1, 1.0)
        assert machine.state.z == pytest.approx(-1.0)

    def test_jog_small_step(self, machine):
        """Движение с микронным шагом."""
        machine.jog('X', 1, 0.001)
        assert machine.state.x == pytest.approx(0.001)

    def test_jog_multiple_moves(self, machine):
        """Несколько последовательных движений суммируются."""
        machine.jog('X', 1, 0.1)
        machine.jog('X', 1, 0.2)
        machine.jog('X', -1, 0.05)
        assert machine.state.x == pytest.approx(0.25)

    def test_jog_unknown_axis_ignored(self, machine):
        """Неизвестная ось не должна менять координаты."""
        machine.jog('W', 1, 1.0)
        assert machine.state.x == 0.0
        assert machine.state.y == 0.0
        assert machine.state.z == 0.0

    def test_jog_blocked_by_emergency_stop(self, machine):
        """Jog не работает при активном аварийном стопе."""
        machine.jog('X', 1, 5.0)  # сначала двигаем
        machine.emergency_stop_toggle()  # потом блокируем
        machine.jog('X', 1, 1.0)  # теперь jog заблокирован
        assert machine.state.x == pytest.approx(5.0)

    def test_jog_blocked_in_running_status(self, machine):
        """Jog не работает во время выполнения программы."""
        machine.jog('X', 1, 5.0)  # сначала двигаем
        machine.set_mode(MachineMode.AUTO)
        machine.cycle_start()  # теперь RUNNING
        machine.jog('X', 1, 1.0)  # jog заблокирован
        assert machine.state.x == pytest.approx(5.0)


class TestHome:
    """Тесты возврата в ноль."""

    def test_home_resets_all_axes(self, machine):
        machine.jog('X', 1, 5.0)
        machine.jog('Y', 1, 3.0)
        machine.jog('Z', 1, 2.0)
        machine.home()
        assert machine.state.x == 0.0
        assert machine.state.y == 0.0
        assert machine.state.z == 0.0

    def test_home_blocked_by_emergency_stop(self, machine):
        """Home не работает при аварийном стопе."""
        # Сначала двигаем ось (пока emergency_stop выключен)
        machine.jog('X', 1, 5.0)
        assert machine.state.x == pytest.approx(5.0)
        
        # Теперь включаем аварийный стоп
        machine.emergency_stop_toggle()
        
        # Home должен быть заблокирован
        machine.home()
        assert machine.state.x == pytest.approx(5.0)

    def test_home_blocked_in_running_status(self, machine):
        """Home не работает во время выполнения программы."""
        # Сначала двигаем ось
        machine.jog('X', 1, 5.0)
        assert machine.state.x == pytest.approx(5.0)
        
        # Переходим в RUNNING
        machine.set_mode(MachineMode.AUTO)
        machine.cycle_start()
        
        # Home должен быть заблокирован
        machine.home()
        assert machine.state.x == pytest.approx(5.0)


class TestModeSwitching:
    """Тесты переключения режимов."""

    def test_set_mode_to_mdi(self, machine):
        machine.set_mode(MachineMode.MDI)
        assert machine.state.mode == MachineMode.MDI

    def test_set_mode_to_auto(self, machine):
        machine.set_mode(MachineMode.AUTO)
        assert machine.state.mode == MachineMode.AUTO

    def test_set_mode_blocked_in_running(self, machine):
        """Нельзя менять режим во время выполнения программы."""
        machine.set_mode(MachineMode.AUTO)
        machine.cycle_start()
        machine.set_mode(MachineMode.MANUAL)
        assert machine.state.mode == MachineMode.AUTO


class TestFeedOverride:
    """Тесты регулировки подачи."""

    def test_set_feed_override_valid(self, machine):
        machine.set_feed_override(120)
        assert machine.state.feed_override == 120

    def test_set_feed_override_clamp_to_150(self, machine):
        """Значение больше 150 обрезается до 150."""
        machine.set_feed_override(200)
        assert machine.state.feed_override == 150

    def test_set_feed_override_clamp_to_0(self, machine):
        """Отрицательное значение обрезается до 0."""
        machine.set_feed_override(-50)
        assert machine.state.feed_override == 0

    def test_set_feed_override_boundary_0(self, machine):
        machine.set_feed_override(0)
        assert machine.state.feed_override == 0

    def test_set_feed_override_boundary_150(self, machine):
        machine.set_feed_override(150)
        assert machine.state.feed_override == 150


class TestEmergencyStop:
    """Тесты аварийного стопа."""

    def test_emergency_stop_toggles_on(self, machine):
        machine.emergency_stop_toggle()
        assert machine.state.emergency_stop is True
        assert machine.state.status == MachineStatus.ALARM

    def test_emergency_stop_toggles_off(self, machine):
        machine.emergency_stop_toggle()
        machine.emergency_stop_toggle()
        assert machine.state.emergency_stop is False
        assert machine.state.status == MachineStatus.IDLE

    def test_emergency_stop_sets_alarm_status(self, machine):
        machine.emergency_stop_toggle()
        assert machine.state.status == MachineStatus.ALARM

    def test_emergency_stop_clears_to_idle(self, machine):
        machine.emergency_stop_toggle()
        machine.emergency_stop_toggle()
        assert machine.state.status == MachineStatus.IDLE


class TestCycleStart:
    """Тесты запуска программы."""

    def test_cycle_start_in_auto_mode(self, machine):
        machine.set_mode(MachineMode.AUTO)
        machine.cycle_start()
        assert machine.state.status == MachineStatus.RUNNING

    def test_cycle_start_blocked_in_manual(self, machine):
        """Cycle Start не работает в MANUAL режиме."""
        machine.cycle_start()
        assert machine.state.status == MachineStatus.IDLE

    def test_cycle_start_blocked_in_mdi(self, machine):
        machine.set_mode(MachineMode.MDI)
        machine.cycle_start()
        assert machine.state.status == MachineStatus.IDLE

    def test_cycle_start_blocked_by_emergency(self, machine):
        """Cycle Start не работает при аварии."""
        machine.set_mode(MachineMode.AUTO)
        machine.emergency_stop_toggle()
        machine.cycle_start()
        assert machine.state.status == MachineStatus.ALARM


class TestFeedHold:
    """Тесты паузы подачи."""

    def test_feed_hold_from_running(self, machine):
        machine.set_mode(MachineMode.AUTO)
        machine.cycle_start()
        machine.feed_hold()
        assert machine.state.status == MachineStatus.FEED_HOLD

    def test_feed_hold_from_idle_ignored(self, machine):
        """Feed Hold не работает если станок не RUNNING."""
        machine.feed_hold()
        assert machine.state.status == MachineStatus.IDLE

    def test_feed_hold_from_alarm_ignored(self, machine):
        machine.emergency_stop_toggle()
        machine.feed_hold()
        assert machine.state.status == MachineStatus.ALARM


class TestCallbacks:
    """Тесты системы уведомлений (callback)."""

    def test_callback_called_on_jog(self, machine_with_callback):
        machine, states = machine_with_callback
        machine.jog('X', 1, 0.1)
        assert len(states) == 1
        assert states[0].x == pytest.approx(0.1)

    def test_callback_called_on_home(self, machine_with_callback):
        machine, states = machine_with_callback
        machine.jog('X', 1, 5.0)
        machine.home()
        assert len(states) == 2

    def test_callback_called_on_mode_change(self, machine_with_callback):
        machine, states = machine_with_callback
        machine.set_mode(MachineMode.AUTO)
        assert len(states) == 1
        assert states[0].mode == MachineMode.AUTO

    def test_callback_called_on_emergency(self, machine_with_callback):
        machine, states = machine_with_callback
        machine.emergency_stop_toggle()
        assert len(states) == 1
        assert states[0].emergency_stop is True

    def test_callback_not_called_when_jog_blocked(self, machine_with_callback):
        """Callback не должен вызываться, если действие заблокировано."""
        machine, states = machine_with_callback
        machine.emergency_stop_toggle()
        machine.jog('X', 1, 1.0)
        assert len(states) == 1  # только от emergency_stop_toggle

    def test_multiple_callbacks(self):
        """Можно зарегистрировать несколько callback-ов."""
        machine = Machine()
        states1, states2 = [], []
        machine.on_state_changed(lambda s: states1.append(s))
        machine.on_state_changed(lambda s: states2.append(s))
        machine.jog('X', 1, 0.1)
        assert len(states1) == 1
        assert len(states2) == 1