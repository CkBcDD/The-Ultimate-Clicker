const std = @import("std");
const win32 = @import("win32.zig");
const clicker = @import("clicker.zig");
const utils = @import("utils.zig");
const constants = @import("constants.zig");
const config_mod = @import("config.zig");

pub fn main() !void {
    // 设置控制台编码为 UTF-8 以修复中文乱码
    // _ = win32.SetConsoleOutputCP(win32.CP_UTF8);
    // _ = win32.SetConsoleCP(win32.CP_UTF8);

    var gpa = std.heap.GeneralPurposeAllocator(.{}){};
    defer _ = gpa.deinit();
    const allocator = gpa.allocator();

    // 使用 ArenaAllocator 管理配置的生命周期，确保退出时自动释放内存
    var arena = std.heap.ArenaAllocator.init(allocator);
    defer arena.deinit();
    const config_allocator = arena.allocator();

    const config = try config_mod.load(config_allocator);

    // std.debug.print("自动点击器 (Zig 重构版) 已启动\n", .{});
    // std.debug.print("模式: {s}, 按钮: {s}, 每次点击: {d}\n", .{ config.mode, config.button, config.clicks_per_trigger });
    // std.debug.print("按 F8 开始/停止，按 ESC 退出\n\n", .{});

    var win_clicker = clicker.WindowsClicker.init();

    var running = true;
    var active = false;
    var last_click_time = std.time.milliTimestamp();

    while (running) {
        // 键盘监听 (使用 GetAsyncKeyState 模拟热键)
        if (win32.GetAsyncKeyState(win32.VK_F8) != 0) {
            active = !active;
            // const status = if (active) "已启动" else "已停止";
            // std.debug.print("\n{s} 点击\n", .{status});
            // 防止按键抖动
            std.Thread.sleep(200 * std.time.ns_per_ms);
        }

        if (win32.GetAsyncKeyState(win32.VK_ESCAPE) != 0) {
            // std.debug.print("\n正在退出...\n", .{});
            running = false;
        }

        if (active) {
            const current_time = std.time.milliTimestamp();
            const interval_ms = @as(i64, @intFromFloat(config.click_interval * 1000.0));

            if (current_time - last_click_time >= interval_ms) {
                if (config.show_cursor) {
                    if (utils.getCursorPosition()) |_| {
                        if (config.verbose) {
                            // std.debug.print("点击位置: ({d}, {d})\n", .{ pos.x, pos.y });
                        }
                    }
                }

                _ = try win_clicker.click(config.button, config.clicks_per_trigger, allocator);
                last_click_time = current_time;
            }
        }

        // 降低 CPU 占用
        std.Thread.sleep(1 * std.time.ns_per_ms);
    }
}
