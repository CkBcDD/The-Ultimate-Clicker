"""
点击器 - 使用 CFFI API 调用 Windows API
"""

from cffi import FFI

from core.constants import (
    INPUT_HARDWARE,
    INPUT_KEYBOARD,
    INPUT_MOUSE,
    KEYEVENTF_KEYUP,
    KEYEVENTF_UNICODE,
    MOUSEEVENTF_LEFTDOWN,
    MOUSEEVENTF_LEFTUP,
    MOUSEEVENTF_MIDDLEDOWN,
    MOUSEEVENTF_MIDDLEUP,
    MOUSEEVENTF_RIGHTDOWN,
    MOUSEEVENTF_RIGHTUP,
)
from core.utils import InputBlockingDetector


class WindowsClicker:
    def __init__(self):
        """初始化 FFI 并加载 Windows API"""
        self.ffi = FFI()

        # 定义 Windows API 的结构体和函数
        self.ffi.cdef(
            """
            typedef struct {
                long x;
                long y;
            } POINT;

            typedef struct {
                unsigned long dx;
                unsigned long dy;
                unsigned long mouseData;
                unsigned long dwFlags;
                unsigned long time;
                void* dwExtraInfo;
            } MOUSEINPUT;

            typedef struct {
                unsigned short wVk;
                unsigned short wScan;
                unsigned long dwFlags;
                unsigned long time;
                void* dwExtraInfo;
            } KEYBDINPUT;

            typedef struct {
                unsigned long type;
                unsigned long wVk;
                unsigned short wScan;
                unsigned long dwFlags;
                unsigned long time;
                void* dwExtraInfo;
            } HARDWAREINPUT;

            typedef struct {
                unsigned long type;
                union {
                    MOUSEINPUT mi;
                    KEYBDINPUT ki;
                    HARDWAREINPUT hi;
                };
            } INPUT;

            unsigned int SendInput(unsigned int nInputs, INPUT* pInputs, int cbSize);
            int GetCursorPos(POINT* lpPoint);
            unsigned long GetQueueStatus(unsigned int flags);
        """
        )

        self.user32 = self.ffi.dlopen("user32.dll")

        # 将常量绑定到实例以保持向后兼容（可选）
        self.INPUT_MOUSE = INPUT_MOUSE
        self.INPUT_KEYBOARD = INPUT_KEYBOARD
        self.INPUT_HARDWARE = INPUT_HARDWARE

        self.MOUSEEVENTF_LEFTDOWN = MOUSEEVENTF_LEFTDOWN
        self.MOUSEEVENTF_LEFTUP = MOUSEEVENTF_LEFTUP
        self.MOUSEEVENTF_RIGHTDOWN = MOUSEEVENTF_RIGHTDOWN
        self.MOUSEEVENTF_RIGHTUP = MOUSEEVENTF_RIGHTUP
        self.MOUSEEVENTF_MIDDLEDOWN = MOUSEEVENTF_MIDDLEDOWN
        self.MOUSEEVENTF_MIDDLEUP = MOUSEEVENTF_MIDDLEUP

        self.KEYEVENTF_KEYUP = KEYEVENTF_KEYUP
        self.KEYEVENTF_UNICODE = KEYEVENTF_UNICODE

        # 初始化阻塞检测器
        self.blocking_detector = InputBlockingDetector(self.user32, self.ffi)

    def send_input_with_blocking_check(self, inputs, total_inputs: int) -> tuple:
        """
        发送输入并检测阻塞

        Args:
            inputs: FFI INPUT 数组
            total_inputs: 总输入数量

        Returns:
            tuple: (成功的输入数量, 总输入数量, 是否阻塞)
        """
        return self.blocking_detector.send_input_with_blocking_check(
            inputs, total_inputs, self.ffi.sizeof("INPUT")
        )

    def reset_blocking_state(self):
        """重置阻塞检测状态"""
        self.blocking_detector.reset_blocking_state()

    def click(self, button="left", count=1):
        """
        使用 SendInput API 批量发送鼠标点击

        Args:
            button: 点击的按钮类型，'left', 'right', 或 'middle'
            count: 点击次数，默认为 1

        Returns:
            tuple: (成功的输入数量, 总输入数量)
        """
        if count <= 0:
            raise ValueError("点击次数必须大于 0")

        # 每次点击需要 2 个 INPUT（按下和释放）
        total_inputs = count * 2
        inputs = self.ffi.new(f"INPUT[{total_inputs}]")

        # 根据按钮类型确定标志
        if button == "left":
            down_flag = self.MOUSEEVENTF_LEFTDOWN
            up_flag = self.MOUSEEVENTF_LEFTUP
        elif button == "right":
            down_flag = self.MOUSEEVENTF_RIGHTDOWN
            up_flag = self.MOUSEEVENTF_RIGHTUP
        elif button == "middle":
            down_flag = self.MOUSEEVENTF_MIDDLEDOWN
            up_flag = self.MOUSEEVENTF_MIDDLEUP
        else:
            raise ValueError(f"不支持的按钮类型: {button}")

        # 填充所有的 INPUT 结构
        for i in range(count):
            # 按下事件
            idx_down = i * 2
            inputs[idx_down].type = self.INPUT_MOUSE
            inputs[idx_down].mi.dx = 0
            inputs[idx_down].mi.dy = 0
            inputs[idx_down].mi.mouseData = 0
            inputs[idx_down].mi.dwFlags = down_flag
            inputs[idx_down].mi.time = 0
            inputs[idx_down].mi.dwExtraInfo = self.ffi.NULL

            # 释放事件
            idx_up = i * 2 + 1
            inputs[idx_up].type = self.INPUT_MOUSE
            inputs[idx_up].mi.dx = 0
            inputs[idx_up].mi.dy = 0
            inputs[idx_up].mi.mouseData = 0
            inputs[idx_up].mi.dwFlags = up_flag
            inputs[idx_up].mi.time = 0
            inputs[idx_up].mi.dwExtraInfo = self.ffi.NULL

        # 一次性发送所有输入
        result = self.user32.SendInput(total_inputs, inputs, self.ffi.sizeof("INPUT"))  # type: ignore

        return (result, total_inputs)

    def press_key(self, key_code, count=1):
        """
        使用 SendInput API 批量发送键盘按键

        Args:
            key_code: 虚拟键码 (VK code)
            count: 按键次数，默认为 1

        Returns:
            tuple: (成功的输入数量, 总输入数量)
        """
        if count <= 0:
            raise ValueError("按键次数必须大于 0")

        # 每次按键需要 2 个 INPUT（按下和释放）
        total_inputs = count * 2
        inputs = self.ffi.new(f"INPUT[{total_inputs}]")

        # 填充所有的 INPUT 结构
        for i in range(count):
            # 按下事件
            idx_down = i * 2
            inputs[idx_down].type = self.INPUT_KEYBOARD
            inputs[idx_down].ki.wVk = key_code
            inputs[idx_down].ki.wScan = 0
            inputs[idx_down].ki.dwFlags = 0
            inputs[idx_down].ki.time = 0
            inputs[idx_down].ki.dwExtraInfo = self.ffi.NULL

            # 释放事件
            idx_up = i * 2 + 1
            inputs[idx_up].type = self.INPUT_KEYBOARD
            inputs[idx_up].ki.wVk = key_code
            inputs[idx_up].ki.wScan = 0
            inputs[idx_up].ki.dwFlags = self.KEYEVENTF_KEYUP
            inputs[idx_up].ki.time = 0
            inputs[idx_up].ki.dwExtraInfo = self.ffi.NULL

        # 一次性发送所有输入
        result = self.user32.SendInput(total_inputs, inputs, self.ffi.sizeof("INPUT"))  # type: ignore

        return (result, total_inputs)

    def type_text(self, text):
        """
        使用 SendInput API 发送文本（Unicode 模式）

        Args:
            text: 要输入的文本字符串

        Returns:
            tuple: (成功的输入数量, 总输入数量)
        """
        if not text:
            raise ValueError("文本不能为空")

        # 每个字符需要 2 个 INPUT（按下和释放）
        total_inputs = len(text) * 2
        inputs = self.ffi.new(f"INPUT[{total_inputs}]")

        # 填充所有的 INPUT 结构
        for i, char in enumerate(text):
            char_code = ord(char)

            # 按下事件
            idx_down = i * 2
            inputs[idx_down].type = self.INPUT_KEYBOARD
            inputs[idx_down].ki.wVk = 0
            inputs[idx_down].ki.wScan = char_code
            inputs[idx_down].ki.dwFlags = self.KEYEVENTF_UNICODE
            inputs[idx_down].ki.time = 0
            inputs[idx_down].ki.dwExtraInfo = self.ffi.NULL

            # 释放事件
            idx_up = i * 2 + 1
            inputs[idx_up].type = self.INPUT_KEYBOARD
            inputs[idx_up].ki.wVk = 0
            inputs[idx_up].ki.wScan = char_code
            inputs[idx_up].ki.dwFlags = self.KEYEVENTF_UNICODE | self.KEYEVENTF_KEYUP
            inputs[idx_up].ki.time = 0
            inputs[idx_up].ki.dwExtraInfo = self.ffi.NULL

        # 一次性发送所有输入
        result = self.user32.SendInput(total_inputs, inputs, self.ffi.sizeof("INPUT"))  # type: ignore

        return (result, total_inputs)
