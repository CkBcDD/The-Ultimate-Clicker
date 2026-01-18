"""工具函数模块"""

from core.constants import DEFAULT_FAILURE_THRESHOLD, QS_INPUT


class InputBlockingDetector:
    """输入阻塞检测器

    用于检测Windows输入队列是否阻塞，避免在极速模式下造成输入堆积
    """

    def __init__(
        self,
        user32_handle,
        ffi_instance,
        failure_threshold: int = DEFAULT_FAILURE_THRESHOLD,
    ):
        """
        初始化阻塞检测器

        Args:
            user32_handle: user32.dll 的 FFI 句柄
            ffi_instance: FFI 实例
            failure_threshold: 连续失败阈值，默认为 3
        """
        self.user32 = user32_handle
        self.ffi = ffi_instance
        self.failure_threshold = failure_threshold
        self.consecutive_failures = 0

        # 输入队列状态标志
        self.QS_INPUT = QS_INPUT

    def check_input_queue_blocked(self) -> bool:
        """
        检测输入队列是否阻塞

        Returns:
            bool: True 如果检测到阻塞，False 否则
        """
        try:
            # GetQueueStatus 返回值的高位字包含新消息，低位字包含队列中的消息
            status = self.user32.GetQueueStatus(self.QS_INPUT)  # type: ignore

            # 提取低位字（当前队列中的消息类型）
            queue_status = status & 0xFFFF

            # 如果有输入消息在队列中等待处理，可能存在阻塞
            return queue_status != 0
        except Exception:
            return False

    def send_input_with_blocking_check(
        self, inputs, total_inputs: int, input_size: int
    ) -> tuple:
        """
        发送输入并检测阻塞

        Args:
            inputs: FFI INPUT 数组
            total_inputs: 总输入数量
            input_size: 单个INPUT结构的大小

        Returns:
            tuple: (成功的输入数量, 总输入数量, 是否阻塞)
        """
        result = self.user32.SendInput(total_inputs, inputs, input_size)  # type: ignore

        # 检测发送失败（部分输入未被处理）
        is_blocked = False
        if result < total_inputs:
            self.consecutive_failures += 1
            if self.consecutive_failures >= self.failure_threshold:
                is_blocked = True
        else:
            self.consecutive_failures = 0

        # 额外检查输入队列状态
        if not is_blocked and self.check_input_queue_blocked():
            is_blocked = True

        return (result, total_inputs, is_blocked)

    def reset_blocking_state(self):
        """重置阻塞检测状态"""
        self.consecutive_failures = 0


def get_cursor_position() -> tuple[int, int] | None:
    """获取当前鼠标光标位置

    Returns:
        tuple[int, int] | None: (x, y) 坐标，失败时返回 None
    """
    try:
        from cffi import FFI

        ffi = FFI()
        ffi.cdef(
            """
            typedef struct {
                long x;
                long y;
            } POINT;
            int GetCursorPos(POINT* lpPoint);
        """
        )

        user32 = ffi.dlopen("user32.dll")
        point = ffi.new("POINT*")

        result = user32.GetCursorPos(point)  # type: ignore
        if result:
            return (int(point.x), int(point.y))  # type: ignore
        return None
    except Exception:
        return None
