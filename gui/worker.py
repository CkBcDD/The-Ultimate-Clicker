"""
点击器工作线程模块
"""

import threading
import time

from pynput import keyboard
from PySide6.QtCore import QObject, Signal

from core.clicker import WindowsClicker
from core.constants import (
    CLICK_BUTTON_LEFT,
    CLICK_BUTTON_MIDDLE,
    CLICK_BUTTON_RIGHT,
    DEFAULT_BLOCK_CHECK_INTERVAL,
    DEFAULT_BLOCK_RECOVERY_DELAY,
    TRIGGER_MODE_CONTINUOUS,
    TRIGGER_MODE_HOTKEY,
    TRIGGER_MODE_INTERVAL,
)
from core.utils import get_cursor_position


class ClickerWorker(QObject):
    """点击器工作线程 - 使用信号避免UI阻塞"""

    log_signal = Signal(str)  # 日志输出信号
    position_signal = Signal(int, int)  # 光标位置信号
    status_signal = Signal(str)  # 状态信号

    def __init__(self, config: dict):
        super().__init__()
        self.config = config
        self.clicker = WindowsClicker()
        self.running = False
        self.active = False
        self.worker_thread: threading.Thread | None = None
        self.keyboard_listener: keyboard.Listener | None = None
        self.turbo_mode_active = False  # 极速模式是否激活
        self.input_blocked = False  # 输入阻塞状态
        self.block_cooldown = 0.0  # 阻塞冷却时间
        self.block_check_interval = DEFAULT_BLOCK_CHECK_INTERVAL  # 阻塞检测间隔(秒)
        self.block_recovery_delay = DEFAULT_BLOCK_RECOVERY_DELAY  # 阻塞恢复延迟(秒)

    def update_config(self, config: dict):
        """更新配置"""
        self.config = config

    def check_turbo_mode(self) -> bool:
        """检查是否应该启用极速模式"""
        turbo_config = self.config.get("turbo_mode", {})
        if not turbo_config.get("enabled", False):
            return False

        # 计算ECPS (等效CPS)
        clicks_per_trigger = self.config.get("click_config", {}).get(
            "clicks_per_trigger", 1
        )
        click_interval = self.config.get("click_config", {}).get("click_interval", 0.01)

        if click_interval <= 0:
            return False

        ecps = clicks_per_trigger / click_interval
        threshold = turbo_config.get("ecps_threshold", 100)

        return ecps > threshold

    def start_clicker(self):
        """启动点击器"""
        if self.running:
            return

        self.running = True
        self.turbo_mode_active = self.check_turbo_mode()

        if self.turbo_mode_active:
            self.log_signal.emit("⚡ 极速模式已启用\n")

        mode = self.config.get("triggers", {}).get("mode", TRIGGER_MODE_HOTKEY)

        if mode == TRIGGER_MODE_HOTKEY:
            self.start_hotkey_mode()
        elif mode == TRIGGER_MODE_INTERVAL:
            self.start_interval_mode()
        elif mode == TRIGGER_MODE_CONTINUOUS:
            self.start_continuous_mode()

    def stop_clicker(self):
        """停止点击器"""
        self.running = False
        self.active = False

        if self.keyboard_listener:
            self.keyboard_listener.stop()
            self.keyboard_listener = None

        if self.worker_thread and self.worker_thread.is_alive():
            self.worker_thread.join(timeout=2)

        self.status_signal.emit("已停止")
        self.log_signal.emit("✓ 点击器已停止\n")

    def perform_click(self) -> bool:
        """
        执行点击操作

        Returns:
            bool: True 如果检测到输入阻塞（仅极速模式），False 否则
        """
        button = self.config.get("click_config", {}).get("button", CLICK_BUTTON_LEFT)
        clicks_per_trigger = self.config.get("click_config", {}).get(
            "clicks_per_trigger", 1
        )
        show_cursor = self.config.get("options", {}).get("show_cursor_position", True)

        # 在极速模式下跳过坐标获取和位置更新
        if not self.turbo_mode_active and show_cursor:
            pos = get_cursor_position()
            if pos:
                self.position_signal.emit(pos[0], pos[1])

        # 执行点击
        try:
            # 在极速模式下使用极速点击方法（带阻塞检测）
            if self.turbo_mode_active:
                result, total, is_blocked = self._turbo_click(
                    button, clicks_per_trigger
                )
                return is_blocked
            else:
                result, total = self.clicker.click(button, clicks_per_trigger)
                if clicks_per_trigger == 1:
                    status = "成功" if result == total else "失败"
                    self.log_signal.emit(f"点击 {button} 按钮: {status}\n")
                else:
                    self.log_signal.emit(
                        f"批量点击 {button} 按钮: {result}/{total} 输入成功\n"
                    )
                return False
        except Exception as e:
            # 即使在极速模式下也要记录错误
            self.log_signal.emit(f"错误: {str(e)}\n")
            return False

    def _turbo_click(self, button: str, count: int) -> tuple:
        """
        极速点击方法 - 专为高频点击场景优化

        此方法专门为极速模式设计，特点：
        - 批量构建INPUT数组，减少函数调用开销
        - 使用SendInput一次性发送所有点击事件
        - 内置阻塞检测，避免输入队列溢出
        - 跳过不必要的日志和状态更新，最大化性能

        Args:
            button: 鼠标按钮类型 ('left', 'right', 'middle')
            count: 点击次数（每次点击包含按下和释放两个事件）

        Returns:
            tuple[int, int, bool]: (成功发送的输入数, 总输入数, 是否检测到阻塞)
        """
        # 计算总输入数：每次点击需要按下和释放两个事件
        total_inputs = count * 2
        inputs = self.clicker.ffi.new(f"INPUT[{total_inputs}]")

        # 根据按钮类型映射对应的事件标志
        button_flags = {
            CLICK_BUTTON_LEFT: (
                self.clicker.MOUSEEVENTF_LEFTDOWN,
                self.clicker.MOUSEEVENTF_LEFTUP,
            ),
            CLICK_BUTTON_RIGHT: (
                self.clicker.MOUSEEVENTF_RIGHTDOWN,
                self.clicker.MOUSEEVENTF_RIGHTUP,
            ),
            CLICK_BUTTON_MIDDLE: (
                self.clicker.MOUSEEVENTF_MIDDLEDOWN,
                self.clicker.MOUSEEVENTF_MIDDLEUP,
            ),
        }

        if button not in button_flags:
            return (0, total_inputs, False)

        down_flag, up_flag = button_flags[button]

        # 批量填充INPUT数组：按下-释放-按下-释放...
        for i in range(count):
            # 按下事件
            idx_down = i * 2
            inputs[idx_down].type = self.clicker.INPUT_MOUSE
            inputs[idx_down].mi.dwFlags = down_flag
            inputs[idx_down].mi.dwExtraInfo = self.clicker.ffi.NULL

            # 释放事件
            idx_up = i * 2 + 1
            inputs[idx_up].type = self.clicker.INPUT_MOUSE
            inputs[idx_up].mi.dwFlags = up_flag
            inputs[idx_up].mi.dwExtraInfo = self.clicker.ffi.NULL

        # 一次性发送所有输入并检测是否发生阻塞
        return self.clicker.send_input_with_blocking_check(inputs, total_inputs)

    def start_hotkey_mode(self):
        """启动快捷键模式"""
        self.log_signal.emit("✓ 快捷键模式已激活\n")
        self.status_signal.emit("运行中 (快捷键模式)")

        hotkey_config = self.config.get("triggers", {}).get("hotkey", {})
        toggle_key = hotkey_config.get("toggle_key", "F8")

        self.log_signal.emit(f"按 {toggle_key} 开始/停止点击\n")

        # 启动工作线程
        self.worker_thread = threading.Thread(target=self._hotkey_worker, daemon=True)
        self.worker_thread.start()

        # 启动键盘监听
        self._start_keyboard_listener(toggle_key)

    def _handle_click_with_blocking(self) -> bool:
        """
        处理点击操作和阻塞检测的公共逻辑

        Returns:
            bool: True 如果应该继续，False 如果检测到阻塞需要延迟
        """
        # 检查是否在阻塞冷却期
        if self.input_blocked:
            current_time = time.time()
            if current_time < self.block_cooldown:
                time.sleep(self.block_check_interval)
                return False

            # 阻塞冷却期结束，恢复正常
            self.input_blocked = False
            self.clicker.reset_blocking_state()
            if self.turbo_mode_active:
                self.log_signal.emit("⚡ 输入队列恢复正常，继续点击\n")

        # 执行点击并检测阻塞
        is_blocked = self.perform_click()

        # 极速模式下处理阻塞
        if self.turbo_mode_active and is_blocked:
            self.input_blocked = True
            self.block_cooldown = time.time() + self.block_recovery_delay
            self.log_signal.emit("⚠️ 检测到输入栈阻塞，暂缓输入...\n")
            time.sleep(self.block_recovery_delay)
            return False

        return True

    def _hotkey_worker(self):
        """快捷键模式工作线程"""
        click_interval = self.config.get("click_config", {}).get("click_interval", 0.01)

        while self.running:
            # 空闲状态处理
            if not self.active:
                time.sleep(0.01)  # 空闲时降低CPU使用率
                continue

            # 处理点击和阻塞检测
            if self._handle_click_with_blocking():
                time.sleep(click_interval)

    def start_interval_mode(self):
        """启动时间间隔模式"""
        self.log_signal.emit("✓ 时间间隔模式已激活\n")

        interval_config = self.config.get("triggers", {}).get("interval", {})
        delay = interval_config.get("delay", 1.0)
        auto_start = interval_config.get("auto_start", False)

        self.log_signal.emit(f"点击间隔: {delay} 秒\n")

        if auto_start:
            self.active = True
            self.status_signal.emit("运行中 (时间间隔模式)")

        self.worker_thread = threading.Thread(target=self._interval_worker, daemon=True)
        self.worker_thread.start()

    def _interval_worker(self):
        """时间间隔模式工作线程"""
        interval_config = self.config.get("triggers", {}).get("interval", {})
        delay = interval_config.get("delay", 1.0)

        while self.running:
            # 非活跃状态直接等待
            if not self.active:
                time.sleep(delay)
                continue

            # 处理点击和阻塞检测
            if self._handle_click_with_blocking():
                time.sleep(delay)

    def start_continuous_mode(self):
        """启动持续点击模式"""
        self.log_signal.emit("✓ 持续点击模式已激活\n")

        continuous_config = self.config.get("triggers", {}).get("continuous", {})
        cps = continuous_config.get("clicks_per_second", 10)
        auto_start = continuous_config.get("auto_start", False)

        self.log_signal.emit(f"点击频率: {cps} CPS\n")

        if auto_start:
            self.active = True
            self.status_signal.emit("运行中 (持续点击模式)")

        self.worker_thread = threading.Thread(
            target=self._continuous_worker, daemon=True
        )
        self.worker_thread.start()

    def _continuous_worker(self):
        """持续点击模式工作线程"""
        continuous_config = self.config.get("triggers", {}).get("continuous", {})
        cps = continuous_config.get("clicks_per_second", 10)
        interval = 1.0 / cps if cps > 0 else 0.1

        while self.running:
            if self.active:
                # 处理点击和阻塞检测
                if self._handle_click_with_blocking():
                    time.sleep(interval)
            else:
                time.sleep(0.01)

    def toggle_active(self):
        """切换激活状态"""
        self.active = not self.active
        state = "激活" if self.active else "暂停"
        self.log_signal.emit(f"✓ 点击器已{state}\n")

        if self.active:
            mode = self.config.get("triggers", {}).get("mode", TRIGGER_MODE_HOTKEY)
            self.status_signal.emit(f"运行中 ({mode} 模式)")
        else:
            self.status_signal.emit("已暂停")

    def _start_keyboard_listener(self, toggle_key: str):
        """启动键盘监听器"""

        def on_press(key):
            try:
                # 处理特殊键
                if hasattr(key, "name"):
                    key_name = key.name.upper()
                else:
                    key_name = str(key).replace("'", "").upper()

                if key_name == toggle_key.upper():
                    self.toggle_active()

            except Exception as e:
                self.log_signal.emit(f"键盘监听错误: {str(e)}\n")

        self.keyboard_listener = keyboard.Listener(on_press=on_press)
        self.keyboard_listener.daemon = True
        self.keyboard_listener.start()
