const std = @import("std");
const win32 = @import("win32.zig");
const constants = @import("constants.zig");

pub const InputBlockingDetector = struct {
    failure_threshold: u32,
    consecutive_failures: u32 = 0,

    pub fn init(failure_threshold: u32) InputBlockingDetector {
        return .{
            .failure_threshold = failure_threshold,
        };
    }

    pub fn checkInputQueueBlocked(self: *InputBlockingDetector) bool {
        _ = self;
        const status = win32.GetQueueStatus(win32.QS_INPUT);
        const queue_status = status & 0xFFFF;
        return queue_status != 0;
    }

    pub fn sendInputWithBlockingCheck(
        self: *InputBlockingDetector,
        inputs: []const win32.INPUT,
    ) struct { result: u32, total: u32, is_blocked: bool } {
        const total = @as(u32, @intCast(inputs.len));
        const result = win32.SendInput(total, inputs.ptr, @sizeOf(win32.INPUT));

        var is_blocked = false;
        if (result < total) {
            self.consecutive_failures += 1;
            if (self.consecutive_failures >= self.failure_threshold) {
                is_blocked = true;
            }
        } else {
            self.consecutive_failures = 0;
        }

        if (!is_blocked and self.checkInputQueueBlocked()) {
            is_blocked = true;
        }

        return .{
            .result = result,
            .total = total,
            .is_blocked = is_blocked,
        };
    }

    pub fn resetBlockingState(self: *InputBlockingDetector) void {
        self.consecutive_failures = 0;
    }
};

pub fn getCursorPosition() ?win32.POINT {
    var pt: win32.POINT = undefined;
    if (win32.GetCursorPos(&pt) != 0) {
        return pt;
    }
    return null;
}
