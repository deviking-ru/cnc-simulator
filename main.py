import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtCore import QFile, QTimer
from PySide6.QtUiTools import QUiLoader
from machine import Machine, MachineMode, MachineStatus


class CNCPanel(QMainWindow):
    def __init__(self):
        super().__init__()

        # Загружаем UI
        loader = QUiLoader()
        ui_file = QFile("form1.ui")
        ui_file.open(QFile.ReadOnly)
        self.ui = loader.load(ui_file)
        ui_file.close()

        # Загружаем стили
        style_file = QFile("style.qss")
        if style_file.open(QFile.ReadOnly):
            style_sheet = style_file.readAll().data().decode()
            self.ui.setStyleSheet(style_sheet)
            style_file.close()

        # Создаем машину
        self.machine = Machine()
        self.machine.on_state_changed(self.update_ui)

        # Таймер для мигания аварийной кнопки
        self.blink_timer = QTimer()
        self.blink_timer.timeout.connect(self.toggle_emergency_style)
        self.blink_state = False

        # Подключаем сигналы
        self.connect_signals()

        # Начальное обновление UI
        self.update_ui(self.machine.state)

        # Логируем стартовое состояние
        self.log_event("Система инициализирована")
        self.log_event("Режим: MANUAL")

        self.ui.show()

    def connect_signals(self):
        # Кнопки ручного управления - Jog
        self.ui.btn_plus_x.clicked.connect(lambda: self.jog_axis('X', 1))
        self.ui.btn_minus_x.clicked.connect(lambda: self.jog_axis('X', -1))
        self.ui.btn_plus_y.clicked.connect(lambda: self.jog_axis('Y', 1))
        self.ui.btn_minus_y.clicked.connect(lambda: self.jog_axis('Y', -1))
        self.ui.btn_plus_z.clicked.connect(lambda: self.jog_axis('Z', 1))
        self.ui.btn_minus_z.clicked.connect(lambda: self.jog_axis('Z', -1))

        # Home
        self.ui.btn_home.clicked.connect(self.home_action)

        # Emergency stop
        self.ui.btn_emergency.clicked.connect(self.emergency_action)

        # Cycle Start & Feed Hold
        self.ui.btn_cycle_start.clicked.connect(self.cycle_start_action)
        self.ui.btn_feed_hold.clicked.connect(self.feed_hold_action)

        # Feed override
        self.ui.slider_feed.valueChanged.connect(self.feed_changed)

        # Mode selection
        self.ui.radio_manual.toggled.connect(
            lambda checked: checked and self.mode_changed(MachineMode.MANUAL)
        )
        self.ui.radio_mdi.toggled.connect(
            lambda checked: checked and self.mode_changed(MachineMode.MDI)
        )
        self.ui.radio_auto.toggled.connect(
            lambda checked: checked and self.mode_changed(MachineMode.AUTO)
        )

    def jog_axis(self, axis: str, direction: int):
        step = float(self.ui.combo_step.currentText())
        self.machine.jog(axis, direction, step)
        self.log_event(f"JOG {direction:+d}{axis}  {step} mm")

    def home_action(self):
        self.machine.home()
        self.log_event("HOME — возврат в ноль")

    def emergency_action(self):
        # Сохраняем статус ДО переключения
        previous_status = self.machine.state.status
        
        self.machine.emergency_stop_toggle()
        state = self.machine.state
        
        if state.emergency_stop:
            # Если станок был в режиме RUNNING, логируем остановку программы
            if previous_status == MachineStatus.RUNNING:
                self.log_event("⛔ ПРОГРАММА ОСТАНОВЛЕНА (Emergency Stop)")
            
            self.log_event("⚠ EMERGENCY STOP АКТИВИРОВАН!")
            self.blink_timer.start(500)
        else:
            self.log_event("✓ EMERGENCY STOP СНЯТ!")
            self.blink_timer.stop()
            self.blink_state = False
            self.ui.btn_emergency.setProperty("blinking", False)
            self.ui.btn_emergency.style().unpolish(self.ui.btn_emergency)
            self.ui.btn_emergency.style().polish(self.ui.btn_emergency)

    def cycle_start_action(self):
        self.machine.cycle_start()
        state = self.machine.state
        if state.status == MachineStatus.RUNNING:
            self.log_event("▶ CYCLE START — Программа запущена")
        else:
            self.log_event("⚠ Ошибка: Cycle Start только в AUTO режиме!")

    def feed_hold_action(self):
        # Сохраняем статус ДО вызова
        previous_status = self.machine.state.status
        
        self.machine.feed_hold()
        state = self.machine.state
        
        # Проверяем, что переход в FEED_HOLD действительно произошёл
        if state.status == MachineStatus.FEED_HOLD:
            self.log_event("⏸ FEED HOLD — Программа приостановлена")
        else:
            # Если станок не был в RUNNING, выводим предупреждение
            if previous_status != MachineStatus.RUNNING:
                self.log_event("⚠ Ошибка: Feed Hold только во время выполнения программы!")

    def feed_changed(self, value: int):
        self.machine.set_feed_override(value)
        self.log_event(f"Feed Override: {value}%")

    def mode_changed(self, mode: MachineMode):
        self.machine.set_mode(mode)
        self.log_event(f"Режим: {mode.value}")

    def log_event(self, message: str):
        from PySide6.QtCore import QDateTime
        time = QDateTime.currentDateTime().toString("hh:mm:ss")
        self.ui.list_log.addItem(f"[{time}] {message}")
        self.ui.list_log.scrollToBottom()

    def update_ui(self, state):
        # Координаты
        self.ui.label_x.setText(f"X: {state.x:.3f}")
        self.ui.label_y.setText(f"Y: {state.y:.3f}")
        self.ui.label_z.setText(f"Z: {state.z:.3f}")
        self.ui.label_feed_value.setText(f"{state.feed_override}%")

        # Статус
        self.update_status_label(state.status)

        # Блокировка UI
        self.update_ui_locks(state)

    def update_status_label(self, status: MachineStatus):
        label = self.ui.label_status
        label.setText(f"STATUS: {status.value}")
        label.setProperty("status", status.value.lower())
        label.style().unpolish(label)
        label.style().polish(label)

    def update_ui_locks(self, state):
        # Блокируем Jog и Home в AUTO режиме или при RUNNING
        is_locked = (state.mode == MachineMode.AUTO) or (state.status == MachineStatus.RUNNING)

        self.ui.btn_plus_x.setEnabled(not is_locked)
        self.ui.btn_minus_x.setEnabled(not is_locked)
        self.ui.btn_plus_y.setEnabled(not is_locked)
        self.ui.btn_minus_y.setEnabled(not is_locked)
        self.ui.btn_plus_z.setEnabled(not is_locked)
        self.ui.btn_minus_z.setEnabled(not is_locked)
        self.ui.btn_home.setEnabled(not is_locked)

        # Блокируем смену режимов при RUNNING
        self.ui.radio_manual.setEnabled(state.status != MachineStatus.RUNNING)
        self.ui.radio_mdi.setEnabled(state.status != MachineStatus.RUNNING)
        self.ui.radio_auto.setEnabled(state.status != MachineStatus.RUNNING)

    def toggle_emergency_style(self):
        """Мигание аварийной кнопки (ярко-жёлтый)"""
        self.blink_state = not self.blink_state
        self.ui.btn_emergency.setProperty("blinking", self.blink_state)
        self.ui.btn_emergency.style().unpolish(self.ui.btn_emergency)
        self.ui.btn_emergency.style().polish(self.ui.btn_emergency)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    panel = CNCPanel()
    sys.exit(app.exec())