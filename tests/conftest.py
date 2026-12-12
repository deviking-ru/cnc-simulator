"""
conftest.py — общие фикстуры для всех тестов.
Фикстуры автоматически доступны во всех тестовых файлах.
"""
import pytest
from machine import Machine, MachineMode, MachineStatus


@pytest.fixture
def machine():
    """Создаёт свежий экземпляр Machine для каждого теста."""
    return Machine()


@pytest.fixture
def machine_with_callback():
    """Machine с зарегистрированным callback для проверки уведомлений."""
    m = Machine()
    states = []
    m.on_state_changed(lambda state: states.append(state))
    return m, states