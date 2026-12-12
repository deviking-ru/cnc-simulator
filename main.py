import sys
from PySide6.QtWidgets import QApplication, QMainWindow
from PySide6.QtCore import QFile, QTimer
from PySide6.QtUiTools import QUiLoader
from machine import Machine, MachineMode

class CNCPanel(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # Загружаем UI
        loader = QUiLoader()
        ui_file = QFile("form1.ui")
        ui_file.open(QFile.ReadOnly)
        self.ui = loader.load(ui_file)
        ui_file.close()
        
        # Создаем машину
        self.machine = Machine()
        self.machine.on_state_changed(self.update_ui)
        
        # Создаем таймер для мигания аварийной кнопки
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
        self.machine.emergency_stop_toggle()
        state = self.machine.state
        if state.emergency_stop:
            self.log_event("⚠ EMERGENCY STOP АКТИВИРОВАН!")
            self.blink_timer.start(500)  # Запускаем мигание каждые 500 мс
        else:
            self.log_event("✓ EMERGENCY STOP СНЯТ!")
            self.blink_timer.stop()      # Останавливаем мигание
            # Возвращаем обычный стиль
            self.ui.btn_emergency.setStyleSheet(
                "QPushButton { background-color: #ff0000; color: #ffffff; font-size: 20px; "
                "font-weight: bold; border: 4px solid #cc0000; border-radius: 10px; } "
                "QPushButton:hover { background-color: #ff3333; } "
                "QPushButton:pressed { background-color: #cc0000; }"
            )
    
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
        self.ui.label_x.setText(f"X: {state.x:.3f}")
        self.ui.label_y.setText(f"Y: {state.y:.3f}")
        self.ui.label_z.setText(f"Z: {state.z:.3f}")
        self.ui.label_feed_value.setText(f"{state.feed_override}%")
    
    def toggle_emergency_style(self):
        """Мигание аварийной кнопки"""
        self.blink_state = not self.blink_state
        if self.blink_state:
            self.ui.btn_emergency.setStyleSheet(
                "QPushButton { background-color: #ff0000; border: 4px solid #ff0000; "
                "color: white; font-size: 20px; font-weight: bold; border-radius: 10px; }"
            )
        else:
            self.ui.btn_emergency.setStyleSheet(
                "QPushButton { background-color: #330000; border: 4px solid #550000; "
                "color: #555555; font-size: 20px; font-weight: bold; border-radius: 10px; }"
            )

if __name__ == "__main__":
    app = QApplication(sys.argv)
    panel = CNCPanel()
    sys.exit(app.exec())