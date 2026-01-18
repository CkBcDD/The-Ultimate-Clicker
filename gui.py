"""
自动点击器 GUI - 应用程序入口点
保持向后兼容性，实际实现已拆分到 gui/ 模块
"""

import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

from gui import AutoClickerGUI


def main():
    """主函数"""
    # 启用高 DPI 缩放支持 (Qt6 默认已较好，但在此确保一致性)
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)

    # 设置应用名称和现代样式
    app.setApplicationName("Ultimate Clicker")
    app.setStyle("Fusion")

    # 全局字体设置，更符合 Win11 审美
    font = QFont("Segoe UI", 10)
    if sys.platform == "win32":
        font = QFont("Microsoft YaHei", 10)
    app.setFont(font)

    window = AutoClickerGUI()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
