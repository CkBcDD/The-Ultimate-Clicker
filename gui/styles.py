"""
GUI样式配置模块
"""


def get_app_stylesheet() -> str:
    """获取应用程序主样式表"""
    return """
        QMainWindow {
            background-color: palette(window);
        }
        QGroupBox {
            font-size: 13px;
            font-weight: 600;
            border: 1px solid palette(midlight);
            border-radius: 8px;
            margin-top: 8px;
            padding-top: 12px;
        }
        QGroupBox::title {
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 10px;
            padding: 0 4px;
            color: palette(text);
        }
        QPushButton {
            border-radius: 6px;
            padding: 6px 12px;
            font-size: 13px;
            font-weight: 500;
            border: 1px solid palette(midlight);
            background-color: palette(button);
        }
        QPushButton:hover {
            background-color: palette(highlight);
            color: white;
        }
        QPushButton#start_button {
            background-color: #0078D4;
            color: white;
            border: none;
        }
        QPushButton#stop_button {
            background-color: #D13438;
            color: white;
            border: none;
        }

        /* 输入框、按钮和下拉框 Win11 风格圆角优化 - 减小高度 */
        QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
            background-color: palette(base);
            border: 1px solid palette(midlight);
            border-radius: 4px;
            padding: 3px 8px;
            min-height: 24px;
        }
        QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
            border: 1px solid #0078D4;
        }

        QTextEdit {
            border: 1px solid palette(midlight);
            border-radius: 6px;
            background-color: palette(base);
            padding: 4px;
        }
        QLabel#status_display, QLabel#position_display {
            background-color: palette(alternate-base);
            padding: 6px 12px;
            border-radius: 6px;
            font-weight: 600;
            border: 1px solid palette(midlight);
        }
    """


def get_config_button_style() -> str:
    """获取配置按钮样式"""
    return (
        "background-color: palette(button); "
        "border: 1px solid palette(midlight); "
        "font-size: 12px;"
    )


def get_status_style(status: str) -> str:
    """
    根据状态获取相应的样式

    Args:
        status: 状态文本

    Returns:
        样式字符串
    """
    if "运行中" in status:
        return """
            QLabel#status_display {
                background-color: #43A047;
                color: white;
                padding: 4px 10px;
                border-radius: 6px;
                font-weight: 600;
                border: 1px solid #43A047;
            }
        """
    elif "暂停" in status:
        return """
            QLabel#status_display {
                background-color: #FB8C00;
                color: white;
                padding: 4px 10px;
                border-radius: 6px;
                font-weight: 600;
                border: 1px solid #FB8C00;
            }
        """
    else:
        return (
            "QLabel#status_display { "
            "font-weight: 600; "
            "padding: 4px 10px; "
            "border-radius: 6px; "
            "border: 1px solid palette(midlight); "
            "}"
        )


def get_position_label_style() -> str:
    """获取位置标签样式"""
    return "QLabel#position_display { padding: 4px 10px; border-radius: 6px; }"
