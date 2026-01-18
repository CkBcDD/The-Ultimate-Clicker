"""
自动点击器 CLI - 命令行界面
支持通过配置文件控制点击行为
"""

import argparse
import sys
import threading
import time
from pathlib import Path

import yaml
from pynput import keyboard

from core.clicker import WindowsClicker
from core.constants import (
    CLICK_BUTTON_LEFT,
    TRIGGER_MODE_CONTINUOUS,
    TRIGGER_MODE_HOTKEY,
    TRIGGER_MODE_INTERVAL,
)
from core.utils import get_cursor_position


class AutoClicker:
    """自动点击器主类"""

    def __init__(self, config_path: str):
        """初始化自动点击器"""
        self.config = self.load_config(config_path)
        self.clicker = WindowsClicker()
        self.running = False
        self.active = False
        self.thread = None

        # 解析配置
        self.button = self.config.get("click_config", {}).get(
            "button", CLICK_BUTTON_LEFT
        )
        self.clicks_per_trigger = self.config.get("click_config", {}).get(
            "clicks_per_trigger", 1
        )
        self.click_interval = self.config.get("click_config", {}).get(
            "click_interval", 0.01
        )

        self.mode = self.config.get("triggers", {}).get("mode", TRIGGER_MODE_HOTKEY)
        self.verbose = self.config.get("options", {}).get("verbose", True)
        self.show_cursor = self.config.get("options", {}).get(
            "show_cursor_position", True
        )

    def load_config(self, config_path: str) -> dict:
        """加载配置文件"""
        path = Path(config_path)

        if not path.exists():
            print(f"错误: 配置文件不存在: {config_path}")
            sys.exit(1)

        try:
            with open(path, encoding="utf-8") as f:
                config = yaml.safe_load(f)
                if self.verbose:
                    print(f"✓ 已加载配置文件: {config_path}")
                return config
        except Exception as e:
            print(f"错误: 无法读取配置文件: {e}")
            sys.exit(1)

    def perform_click(self):
        """执行点击操作"""
        if self.show_cursor:
            pos = get_cursor_position()
            if pos and self.verbose:
                print(f"点击位置: ({pos[0]}, {pos[1]})")

        result, total = self.clicker.click(self.button, self.clicks_per_trigger)
        if self.verbose:
            if self.clicks_per_trigger == 1:
                status = "成功" if result == total else "失败"
                print(f"点击 {self.button} 按钮: {status}")
            else:
                print(f"批量点击 {self.button} 按钮: {result}/{total} 输入成功")

    def hotkey_worker(self):
        """快捷键模式工作线程"""
        print("\n快捷键模式已激活")
        hotkey_config = self.config.get("triggers", {}).get("hotkey", {})
        toggle_key = hotkey_config.get("toggle_key", "F8")

        print(f"按 {toggle_key} 开始/停止点击")
        print("等待快捷键触发...")

        # 此模式下等待键盘监听器触发
        while self.running:
            if self.active:
                self.perform_click()
            time.sleep(0.001)  # 短暂延迟以避免占用过多CPU

    def interval_worker(self):
        """时间间隔模式工作线程"""
        interval_config = self.config.get("triggers", {}).get("interval", {})
        delay = interval_config.get("delay", 1.0)

        print(f"\n时间间隔模式已激活 (间隔: {delay} 秒)")

        while self.running:
            if self.active:
                self.perform_click()
                time.sleep(delay)
            else:
                time.sleep(0.1)

    def continuous_worker(self):
        """持续点击模式工作线程"""
        continuous_config = self.config.get("triggers", {}).get("continuous", {})
        cps = continuous_config.get("clicks_per_second", 10)
        delay = 1.0 / cps

        print(f"\n持续点击模式已激活 (CPS: {cps})")

        while self.running:
            if self.active:
                self.perform_click()
                time.sleep(delay)
            else:
                time.sleep(0.1)

    def on_press(self, key):
        """键盘按键按下事件处理"""
        hotkey_config = self.config.get("triggers", {}).get("hotkey", {})
        toggle_key = hotkey_config.get("toggle_key", "F8").lower()
        exit_key = hotkey_config.get("exit_key", "ESC").lower()

        try:
            # 处理功能键
            key_name = key.name.lower() if hasattr(key, "name") else str(key).lower()

            if (
                key_name == toggle_key
                or str(key).replace("Key.", "").lower() == toggle_key
            ):
                self.active = not self.active
                status = "已启动" if self.active else "已停止"
                print(f"\n{status} 点击")

            elif (
                key_name == exit_key
                or str(key).replace("Key.", "").lower() == exit_key
                or key_name == "esc"
            ):
                print("\n正在退出...")
                self.stop()
                # 通过设置 running 标志停止，监听器会在主循环中被停止

        except AttributeError:
            pass

    def start(self):
        """启动自动点击器"""
        self.running = True

        # 根据模式选择工作线程
        if self.mode == TRIGGER_MODE_HOTKEY:
            self.thread = threading.Thread(target=self.hotkey_worker, daemon=True)

        elif self.mode == TRIGGER_MODE_INTERVAL:
            interval_config = self.config.get("triggers", {}).get("interval", {})
            auto_start = interval_config.get("auto_start", False)
            if auto_start:
                self.active = True
                print("自动开始模式已启用")
            else:
                hotkey_config = self.config.get("triggers", {}).get("hotkey", {})
                toggle_key = hotkey_config.get("toggle_key", "F8")
                print(f"按 {toggle_key} 开始/停止点击")
            self.thread = threading.Thread(target=self.interval_worker, daemon=True)

        elif self.mode == TRIGGER_MODE_CONTINUOUS:
            continuous_config = self.config.get("triggers", {}).get("continuous", {})
            auto_start = continuous_config.get("auto_start", False)
            if auto_start:
                self.active = True
                print("自动开始模式已启用")
            else:
                hotkey_config = self.config.get("triggers", {}).get("hotkey", {})
                toggle_key = hotkey_config.get("toggle_key", "F8")
                print(f"按 {toggle_key} 开始/停止点击")
            self.thread = threading.Thread(target=self.continuous_worker, daemon=True)
        else:
            print(f"错误: 不支持的触发模式: {self.mode}")
            return

        self.thread.start()

        # 启动键盘监听
        hotkey_config = self.config.get("triggers", {}).get("hotkey", {})
        exit_key = hotkey_config.get("exit_key", "ESC")
        print(f"按 {exit_key} 退出程序\n")

        listener = keyboard.Listener(on_press=self.on_press)
        listener.start()

        # 等待程序结束
        while self.running:
            time.sleep(0.1)

        listener.stop()

    def stop(self):
        """停止自动点击器"""
        self.running = False
        self.active = False
        if self.thread:
            self.thread.join(timeout=1)
        print("程序已停止")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="自动点击器 CLI - 通过配置文件控制鼠标点击",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  %(prog)s                          # 使用默认配置文件 config.yaml
  %(prog)s -c custom.yaml           # 使用自定义配置文件
  %(prog)s --config myconfig.yaml   # 使用自定义配置文件
        """,
    )

    parser.add_argument(
        "-c",
        "--config",
        default="config.yaml",
        help="配置文件路径 (默认: config.yaml)",
    )

    args = parser.parse_args()

    print("=" * 60)
    print("自动点击器 CLI v0.1.0")
    print("=" * 60)

    try:
        clicker = AutoClicker(args.config)
        clicker.start()
    except KeyboardInterrupt:
        print("\n\n程序被用户中断")
        sys.exit(0)
    except Exception as e:
        print(f"\n错误: {e}")
        import traceback

        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
