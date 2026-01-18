"""
自动点击器主窗口模块
"""

from pathlib import Path

import yaml
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from core.constants import (
    CLICK_BUTTON_LEFT,
    CLICK_BUTTON_MIDDLE,
    CLICK_BUTTON_RIGHT,
    TRIGGER_MODE_CONTINUOUS,
    TRIGGER_MODE_HOTKEY,
    TRIGGER_MODE_INTERVAL,
)
from gui.styles import (
    get_app_stylesheet,
    get_config_button_style,
    get_position_label_style,
    get_status_style,
)
from gui.worker import ClickerWorker


class AutoClickerGUI(QMainWindow):
    """自动点击器GUI主窗口"""

    def __init__(self):
        super().__init__()
        self.config_path = Path("config.yaml")
        self.config = self.load_config()
        self.worker: ClickerWorker | None = None

        self.init_ui()
        self.load_config_to_ui()
        self.on_mode_changed(TRIGGER_MODE_HOTKEY)

    def init_ui(self):
        """初始化用户界面"""
        self.setWindowTitle("Ultimate Clicker")
        # 强制最小高度，防止界面被压扁导致内容重叠
        # 并平衡宽度，使其符合现代 Windows 应用审美
        self.setMinimumSize(680, 720)

        # 设置全局样式表 - Windows 11 现代风格优化版
        self.setStyleSheet(get_app_stylesheet())

        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(15, 10, 15, 10)
        main_layout.setSpacing(8)

        # 标题
        title_label = QLabel("Ultimate Clicker")
        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)

        # 状态栏
        self._create_status_bar(main_layout)

        # 点击配置
        self._create_click_config(main_layout)

        # 触发模式配置
        self._create_trigger_config(main_layout)

        # 其他选项
        self._create_options(main_layout)

        # 极速模式配置
        self._create_turbo_mode(main_layout)

        # 添加一个弹性空间，将上面的配置推上去
        main_layout.addStretch(1)

        # 控制按钮
        self._create_control_buttons(main_layout)

        # 配置管理按钮
        self._create_config_buttons(main_layout)

        # 日志输出
        self._create_log_output(main_layout)

        # 初始化显示相应模式的配置
        self.on_mode_changed("hotkey")

    def _create_status_bar(self, parent_layout: QVBoxLayout):
        """创建状态栏"""
        status_group = QGroupBox("系统状态")
        status_layout = QHBoxLayout()

        self.status_label = QLabel("未启动")
        self.status_label.setObjectName("status_display")

        status_layout.addWidget(QLabel("运行状态:"))
        status_layout.addWidget(self.status_label)
        status_layout.addStretch()

        self.position_label = QLabel("坐标: (-, -)")
        self.position_label.setObjectName("position_display")

        status_layout.addWidget(self.position_label)
        status_group.setLayout(status_layout)
        parent_layout.addWidget(status_group)

    def _create_click_config(self, parent_layout: QVBoxLayout):
        """创建点击配置区域"""
        click_group = QGroupBox("点击配置")
        click_layout = QVBoxLayout()
        click_layout.setSpacing(10)  # 增加行间距
        click_layout.setContentsMargins(15, 25, 15, 15)  # 顶部留出更多空间给标题

        # 按钮类型
        button_layout = QHBoxLayout()
        button_layout.addWidget(QLabel("按钮类型:"))
        self.button_combo = QComboBox()
        self.button_combo.addItems(
            [CLICK_BUTTON_LEFT, CLICK_BUTTON_RIGHT, CLICK_BUTTON_MIDDLE]
        )
        button_layout.addWidget(self.button_combo)
        button_layout.addStretch()
        click_layout.addLayout(button_layout)

        # 每次点击次数
        clicks_layout = QHBoxLayout()
        clicks_layout.addWidget(QLabel("每次触发点击数:"))
        self.clicks_spin = QSpinBox()
        self.clicks_spin.setRange(1, 1000)
        self.clicks_spin.setValue(1)
        clicks_layout.addWidget(self.clicks_spin)
        clicks_layout.addStretch()
        click_layout.addLayout(clicks_layout)

        # 点击间隔
        interval_layout = QHBoxLayout()
        interval_layout.addWidget(QLabel("点击间隔(秒):"))
        self.click_interval_spin = QDoubleSpinBox()
        self.click_interval_spin.setRange(0.001, 10.0)
        self.click_interval_spin.setSingleStep(0.01)
        self.click_interval_spin.setDecimals(3)
        self.click_interval_spin.setValue(0.01)
        interval_layout.addWidget(self.click_interval_spin)
        interval_layout.addStretch()
        click_layout.addLayout(interval_layout)

        click_group.setLayout(click_layout)
        parent_layout.addWidget(click_group)

    def _create_trigger_config(self, parent_layout: QVBoxLayout):
        """创建触发模式配置区域"""
        trigger_group = QGroupBox("触发模式")
        trigger_layout = QVBoxLayout()
        trigger_layout.setSpacing(10)
        trigger_layout.setContentsMargins(15, 25, 15, 15)

        # 模式选择
        mode_layout = QHBoxLayout()
        mode_layout.addWidget(QLabel("触发模式:"))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(
            [TRIGGER_MODE_HOTKEY, TRIGGER_MODE_INTERVAL, TRIGGER_MODE_CONTINUOUS]
        )
        self.mode_combo.currentTextChanged.connect(self.on_mode_changed)
        mode_layout.addWidget(self.mode_combo)
        mode_layout.addStretch()
        trigger_layout.addLayout(mode_layout)

        # 快捷键配置
        self.hotkey_widget = self._create_hotkey_config()
        trigger_layout.addWidget(self.hotkey_widget)

        # 时间间隔配置
        self.interval_widget = self._create_interval_config()
        trigger_layout.addWidget(self.interval_widget)

        # 持续点击配置
        self.continuous_widget = self._create_continuous_config()
        trigger_layout.addWidget(self.continuous_widget)

        trigger_group.setLayout(trigger_layout)
        parent_layout.addWidget(trigger_group)

    def _create_hotkey_config(self) -> QWidget:
        """创建快捷键配置"""
        hotkey_widget = QWidget()
        hotkey_layout = QVBoxLayout(hotkey_widget)
        hotkey_layout.setContentsMargins(0, 0, 0, 0)

        toggle_key_layout = QHBoxLayout()
        toggle_key_layout.addWidget(QLabel("切换键:"))
        self.toggle_key_input = QLineEdit()
        self.toggle_key_input.setText("F8")
        toggle_key_layout.addWidget(self.toggle_key_input)
        toggle_key_layout.addStretch()
        hotkey_layout.addLayout(toggle_key_layout)

        return hotkey_widget

    def _create_interval_config(self) -> QWidget:
        """创建时间间隔配置"""
        interval_widget = QWidget()
        interval_config_layout = QVBoxLayout(interval_widget)
        interval_config_layout.setContentsMargins(0, 0, 0, 0)

        delay_layout = QHBoxLayout()
        delay_layout.addWidget(QLabel("触发间隔(秒):"))
        self.delay_spin = QDoubleSpinBox()
        self.delay_spin.setRange(0.1, 3600.0)
        self.delay_spin.setSingleStep(0.1)
        self.delay_spin.setValue(1.0)
        delay_layout.addWidget(self.delay_spin)
        delay_layout.addStretch()
        interval_config_layout.addLayout(delay_layout)

        self.interval_autostart_check = QCheckBox("自动开始")
        interval_config_layout.addWidget(self.interval_autostart_check)

        return interval_widget

    def _create_continuous_config(self) -> QWidget:
        """创建持续点击配置"""
        continuous_widget = QWidget()
        continuous_layout = QVBoxLayout(continuous_widget)
        continuous_layout.setContentsMargins(0, 0, 0, 0)

        cps_layout = QHBoxLayout()
        cps_layout.addWidget(QLabel("点击频率(CPS):"))
        self.cps_spin = QSpinBox()
        self.cps_spin.setRange(1, 1000)
        self.cps_spin.setValue(10)
        cps_layout.addWidget(self.cps_spin)
        cps_layout.addStretch()
        continuous_layout.addLayout(cps_layout)

        self.continuous_autostart_check = QCheckBox("自动开始")
        continuous_layout.addWidget(self.continuous_autostart_check)

        return continuous_widget

    def _create_options(self, parent_layout: QVBoxLayout):
        """创建其他选项区域"""
        options_group = QGroupBox("其他选项")
        options_layout = QVBoxLayout()
        options_layout.setSpacing(8)
        options_layout.setContentsMargins(15, 25, 15, 15)

        self.verbose_check = QCheckBox("显示详细日志")
        self.verbose_check.setChecked(True)
        options_layout.addWidget(self.verbose_check)

        self.show_cursor_check = QCheckBox("显示光标位置")
        self.show_cursor_check.setChecked(True)
        options_layout.addWidget(self.show_cursor_check)

        options_group.setLayout(options_layout)
        parent_layout.addWidget(options_group)

    def _create_turbo_mode(self, parent_layout: QVBoxLayout):
        """创建极速模式配置区域"""
        turbo_group = QGroupBox("极速模式")
        turbo_layout = QVBoxLayout()
        turbo_layout.setSpacing(8)
        turbo_layout.setContentsMargins(15, 25, 15, 15)

        self.turbo_enabled_check = QCheckBox("启用极速模式")
        self.turbo_enabled_check.setChecked(True)
        self.turbo_enabled_check.setToolTip(
            "当ECPS超过阈值时自动启用极速模式\n在极速模式下不记录日志和更新坐标以提高性能"
        )
        turbo_layout.addWidget(self.turbo_enabled_check)

        ecps_layout = QHBoxLayout()
        ecps_layout.addWidget(QLabel("ECPS阈值:"))
        self.ecps_threshold_spin = QSpinBox()
        self.ecps_threshold_spin.setRange(1, 10000)
        self.ecps_threshold_spin.setValue(100)
        self.ecps_threshold_spin.setToolTip(
            "等效CPS (ECPS) = 每次触发点击数 / 点击间隔\n当ECPS超过此值时自动进入极速模式"
        )
        ecps_layout.addWidget(self.ecps_threshold_spin)
        ecps_layout.addStretch()
        turbo_layout.addLayout(ecps_layout)

        turbo_group.setLayout(turbo_layout)
        parent_layout.addWidget(turbo_group)

    def _create_control_buttons(self, parent_layout: QVBoxLayout):
        """创建控制按钮"""
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)

        self.start_button = QPushButton("启动点击器")
        self.start_button.setObjectName("start_button")
        self.start_button.setMinimumHeight(40)  # 控制主按钮高度
        self.start_button.clicked.connect(self.start_clicker)
        button_layout.addWidget(self.start_button)

        self.stop_button = QPushButton("停止点击器")
        self.stop_button.setObjectName("stop_button")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_clicker)
        button_layout.addWidget(self.stop_button)

        self.toggle_button = QPushButton("暂停/恢复 (Hotkey)")
        self.toggle_button.setObjectName("toggle_button")
        self.toggle_button.setEnabled(False)
        self.toggle_button.clicked.connect(self.toggle_active)
        button_layout.addWidget(self.toggle_button)

        parent_layout.addLayout(button_layout)

    def _create_config_buttons(self, parent_layout: QVBoxLayout):
        """创建配置管理按钮"""
        config_button_layout = QHBoxLayout()
        config_button_layout.setSpacing(10)

        self.save_button = QPushButton("保存当前配置")
        self.save_button.setStyleSheet(get_config_button_style())
        self.save_button.setMinimumHeight(30)
        self.save_button.clicked.connect(self.save_config)
        config_button_layout.addWidget(self.save_button)

        self.load_button = QPushButton("从文件加载")
        self.load_button.setStyleSheet(get_config_button_style())
        self.load_button.setMinimumHeight(30)
        self.load_button.clicked.connect(self.load_config_from_file)
        config_button_layout.addWidget(self.load_button)

        parent_layout.addLayout(config_button_layout)

    def _create_log_output(self, parent_layout: QVBoxLayout):
        """创建日志输出区域"""
        log_group = QGroupBox("日志")
        log_layout = QVBoxLayout()
        log_layout.setContentsMargins(10, 15, 10, 10)
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setMinimumHeight(80)  # 保证基础高度
        self.log_text.setMaximumHeight(120)  # 限制最大高度，防止过度扩张
        log_layout.addWidget(self.log_text)
        log_group.setLayout(log_layout)
        parent_layout.addWidget(log_group)

    def on_mode_changed(self, mode: str):
        """当模式改变时更新UI显示"""
        self.hotkey_widget.setVisible(mode == TRIGGER_MODE_HOTKEY)
        self.interval_widget.setVisible(mode == TRIGGER_MODE_INTERVAL)
        self.continuous_widget.setVisible(mode == TRIGGER_MODE_CONTINUOUS)

    def load_config(self) -> dict:
        """加载配置文件"""
        if not self.config_path.exists():
            QMessageBox.warning(
                self, "警告", f"配置文件不存在: {self.config_path}\n将使用默认配置。"
            )
            return self.get_default_config()

        try:
            with open(self.config_path, encoding="utf-8") as f:
                return yaml.safe_load(f)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"无法读取配置文件: {str(e)}")
            return self.get_default_config()

    def get_default_config(self) -> dict:
        """获取默认配置"""
        return {
            "click_config": {
                "button": CLICK_BUTTON_LEFT,
                "clicks_per_trigger": 1,
                "click_interval": 0.01,
            },
            "triggers": {
                "mode": TRIGGER_MODE_HOTKEY,
                "hotkey": {"toggle_key": "F8", "exit_key": "ESC"},
                "interval": {"delay": 1.0, "auto_start": False},
                "continuous": {"clicks_per_second": 10, "auto_start": False},
            },
            "options": {"verbose": True, "show_cursor_position": True},
            "turbo_mode": {"enabled": True, "ecps_threshold": 100},
        }

    def load_config_to_ui(self):
        """将配置加载到UI"""
        # 点击配置
        click_config = self.config.get("click_config", {})
        button = click_config.get("button", CLICK_BUTTON_LEFT)
        index = self.button_combo.findText(button)
        if index >= 0:
            self.button_combo.setCurrentIndex(index)

        self.clicks_spin.setValue(click_config.get("clicks_per_trigger", 1))
        self.click_interval_spin.setValue(click_config.get("click_interval", 0.01))

        # 触发器配置
        triggers = self.config.get("triggers", {})
        mode = triggers.get("mode", TRIGGER_MODE_HOTKEY)
        index = self.mode_combo.findText(mode)
        if index >= 0:
            self.mode_combo.setCurrentIndex(index)

        hotkey = triggers.get("hotkey", {})
        self.toggle_key_input.setText(hotkey.get("toggle_key", "F8"))

        interval = triggers.get("interval", {})
        self.delay_spin.setValue(interval.get("delay", 1.0))
        self.interval_autostart_check.setChecked(interval.get("auto_start", False))

        continuous = triggers.get("continuous", {})
        self.cps_spin.setValue(continuous.get("clicks_per_second", 10))
        self.continuous_autostart_check.setChecked(continuous.get("auto_start", False))

        # 其他选项
        options = self.config.get("options", {})
        self.verbose_check.setChecked(options.get("verbose", True))
        self.show_cursor_check.setChecked(options.get("show_cursor_position", True))

        # 极速模式
        turbo_mode = self.config.get("turbo_mode", {})
        self.turbo_enabled_check.setChecked(turbo_mode.get("enabled", True))
        self.ecps_threshold_spin.setValue(turbo_mode.get("ecps_threshold", 100))

    def get_config_from_ui(self) -> dict:
        """从UI获取配置"""
        config = {
            "click_config": {
                "button": self.button_combo.currentText(),
                "clicks_per_trigger": self.clicks_spin.value(),
                "click_interval": self.click_interval_spin.value(),
            },
            "triggers": {
                "mode": self.mode_combo.currentText(),
                "hotkey": {
                    "toggle_key": self.toggle_key_input.text(),
                    "exit_key": "ESC",
                },
                "interval": {
                    "delay": self.delay_spin.value(),
                    "auto_start": self.interval_autostart_check.isChecked(),
                },
                "continuous": {
                    "clicks_per_second": self.cps_spin.value(),
                    "auto_start": self.continuous_autostart_check.isChecked(),
                },
            },
            "options": {
                "verbose": self.verbose_check.isChecked(),
                "show_cursor_position": self.show_cursor_check.isChecked(),
            },
            "turbo_mode": {
                "enabled": self.turbo_enabled_check.isChecked(),
                "ecps_threshold": self.ecps_threshold_spin.value(),
            },
        }
        return config

    def save_config(self):
        """保存配置到文件"""
        try:
            config = self.get_config_from_ui()
            with open(self.config_path, "w", encoding="utf-8") as f:
                yaml.dump(
                    config, f, default_flow_style=False, allow_unicode=True, indent=2
                )
            self.append_log("✓ 配置已保存\n")
            QMessageBox.information(self, "成功", "配置已保存")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存配置失败: {str(e)}")

    def load_config_from_file(self):
        """从文件加载配置"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择配置文件", "", "YAML Files (*.yaml *.yml)"
        )

        if not file_path:
            return

        try:
            with open(file_path, encoding="utf-8") as f:
                self.config = yaml.safe_load(f)
            self.config_path = Path(file_path)
            self.load_config_to_ui()
            self.append_log(f"✓ 已加载配置文件: {file_path}\n")
            QMessageBox.information(self, "成功", "配置已加载")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"加载配置失败: {str(e)}")

    def start_clicker(self):
        """启动点击器"""
        if self.worker and self.worker.running:
            QMessageBox.warning(self, "警告", "点击器已在运行中")
            return

        # 从UI获取最新配置
        self.config = self.get_config_from_ui()

        # 创建工作线程
        self.worker = ClickerWorker(self.config)
        self.worker.log_signal.connect(self.append_log)
        self.worker.position_signal.connect(self.update_position)
        self.worker.status_signal.connect(self.update_status)

        # 启动点击器
        self.worker.start_clicker()

        # 更新UI状态
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.toggle_button.setEnabled(True)
        self.append_log("✓ 点击器已启动\n")

    def stop_clicker(self):
        """停止点击器"""
        if not self.worker or not self.worker.running:
            return

        self.worker.stop_clicker()

        # 更新UI状态
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.toggle_button.setEnabled(False)
        self.update_status("已停止")

    def toggle_active(self):
        """切换激活状态"""
        if self.worker and self.worker.running:
            self.worker.toggle_active()

    def append_log(self, text: str):
        """追加日志"""
        self.log_text.append(text.rstrip())
        # 自动滚动到底部
        self.log_text.verticalScrollBar().setValue(
            self.log_text.verticalScrollBar().maximum()
        )

    def update_position(self, x: int, y: int):
        """更新光标位置"""
        self.position_label.setText(f"坐标: ({x}, {y})")
        self.position_label.setStyleSheet(get_position_label_style())

    def update_status(self, status: str):
        """更新状态显示，并根据状态背景上色"""
        self.status_label.setText(status)
        self.status_label.setStyleSheet(get_status_style(status))

    def resizeEvent(self, event):
        """窗口调整大小时触发，限制纵横比防止窗口过扁"""
        super().resizeEvent(event)
        w = self.width()
        h = self.height()

        # 定义一个最小比例：高度不应小于宽度的 150%
        min_ratio = 1.5
        if h < w * min_ratio:
            self.resize(w, int(w * min_ratio))

    def closeEvent(self, event):
        """窗口关闭事件"""
        if self.worker and self.worker.running:
            reply = QMessageBox.question(
                self,
                "确认",
                "点击器正在运行，是否要停止并退出？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )

            if reply == QMessageBox.StandardButton.Yes:
                self.stop_clicker()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
