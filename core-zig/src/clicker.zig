const std = @import("std");
const win32 = @import("win32.zig");
const utils = @import("utils.zig");
const constants = @import("constants.zig");

pub const WindowsClicker = struct {
    blocking_detector: utils.InputBlockingDetector,

    pub fn init() WindowsClicker {
        return .{
            .blocking_detector = utils.InputBlockingDetector.init(constants.DEFAULT_FAILURE_THRESHOLD),
        };
    }

    pub fn click(self: *WindowsClicker, button: []const u8, count: u32, allocator: std.mem.Allocator) !struct { result: u32, total: u32 } {
        if (count == 0) return error.InvalidCount;

        const total_inputs = count * 2;
        const inputs = try allocator.alloc(win32.INPUT, total_inputs);
        defer allocator.free(inputs);

        var down_flag: u32 = undefined;
        var up_flag: u32 = undefined;

        if (std.mem.eql(u8, button, "left")) {
            down_flag = win32.MOUSEEVENTF_LEFTDOWN;
            up_flag = win32.MOUSEEVENTF_LEFTUP;
        } else if (std.mem.eql(u8, button, "right")) {
            down_flag = win32.MOUSEEVENTF_RIGHTDOWN;
            up_flag = win32.MOUSEEVENTF_RIGHTUP;
        } else if (std.mem.eql(u8, button, "middle")) {
            down_flag = win32.MOUSEEVENTF_MIDDLEDOWN;
            up_flag = win32.MOUSEEVENTF_MIDDLEUP;
        } else {
            return error.UnsupportedButton;
        }

        for (0..count) |i| {
            const idx_down = i * 2;
            inputs[idx_down] = .{
                .type = win32.INPUT_MOUSE,
                .u = .{
                    .mi = .{
                        .dx = 0,
                        .dy = 0,
                        .mouseData = 0,
                        .dwFlags = down_flag,
                        .time = 0,
                        .dwExtraInfo = 0,
                    },
                },
            };

            const idx_up = i * 2 + 1;
            inputs[idx_up] = .{
                .type = win32.INPUT_MOUSE,
                .u = .{
                    .mi = .{
                        .dx = 0,
                        .dy = 0,
                        .mouseData = 0,
                        .dwFlags = up_flag,
                        .time = 0,
                        .dwExtraInfo = 0,
                    },
                },
            };
        }

        const stats = self.blocking_detector.sendInputWithBlockingCheck(inputs);
        return .{ .result = stats.result, .total = stats.total };
    }

    pub fn pressKey(self: *WindowsClicker, key_code: u16, count: u32, allocator: std.mem.Allocator) !struct { result: u32, total: u32 } {
        if (count == 0) return error.InvalidCount;

        const total_inputs = count * 2;
        const inputs = try allocator.alloc(win32.INPUT, total_inputs);
        defer allocator.free(inputs);

        for (0..count) |i| {
            const idx_down = i * 2;
            inputs[idx_down] = .{
                .type = win32.INPUT_KEYBOARD,
                .u = .{
                    .ki = .{
                        .wVk = key_code,
                        .wScan = 0,
                        .dwFlags = 0,
                        .time = 0,
                        .dwExtraInfo = 0,
                    },
                },
            };

            const idx_up = i * 2 + 1;
            inputs[idx_up] = .{
                .type = win32.INPUT_KEYBOARD,
                .u = .{
                    .ki = .{
                        .wVk = key_code,
                        .wScan = 0,
                        .dwFlags = win32.KEYEVENTF_KEYUP,
                        .time = 0,
                        .dwExtraInfo = 0,
                    },
                },
            };
        }

        const stats = self.blocking_detector.sendInputWithBlockingCheck(inputs);
        return .{ .result = stats.result, .total = stats.total };
    }

    pub fn resetBlockingState(self: *WindowsClicker) void {
        self.blocking_detector.resetBlockingState();
    }
};
