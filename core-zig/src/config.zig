const std = @import("std");

pub const Config = struct {
    button: []const u8 = "left",
    clicks_per_trigger: u32 = 1,
    click_interval: f64 = 0.01,
    mode: []const u8 = "hotkey",
    verbose: bool = true,
    show_cursor: bool = true,
};

pub fn load(allocator: std.mem.Allocator) !Config {
    var config = Config{};

    const file = std.fs.cwd().openFile("config.yaml", .{}) catch {
        // std.debug.print("无法打开 config.yaml: {}\n使用默认配置。\n", .{err});
        // _ = err; // Suppress unused variable error
        return config;
    };
    defer file.close();

    const stat = try file.stat();
    const content = try file.readToEndAlloc(allocator, stat.size);
    // defer allocator.free(content); // We use slices of this content for strings, so we cannot free it unless we dupe everything.
    // For simplicity in this CLI tool, we can keep 'content' allocated.
    // But 'load' returns Config. We need to pass ownership of strings.
    // Let's dupe the strings.
    defer allocator.free(content);

    var lines = std.mem.splitScalar(u8, content, '\n');

    while (lines.next()) |line_raw| {
        const line = std.mem.trimRight(u8, line_raw, "\r");

        // Skip comments and empty lines
        if (line.len == 0 or line[0] == '#') continue;

        // Determine indentation
        var indent: usize = 0;
        while (indent < line.len and line[indent] == ' ') : (indent += 1) {}

        if (indent == line.len) continue;

        const trimmed = line[indent..];

        // Find key-value separator
        if (std.mem.indexOf(u8, trimmed, ": ")) |idx| {
            const key = trimmed[0..idx];
            const value = trimmed[idx + 2 ..];

            if (std.mem.eql(u8, key, "button")) {
                config.button = try allocator.dupe(u8, value);
            } else if (std.mem.eql(u8, key, "click_interval")) {
                config.click_interval = std.fmt.parseFloat(f64, value) catch config.click_interval;
            } else if (std.mem.eql(u8, key, "clicks_per_trigger")) {
                config.clicks_per_trigger = std.fmt.parseInt(u32, value, 10) catch config.clicks_per_trigger;
            } else if (std.mem.eql(u8, key, "verbose")) {
                config.verbose = std.mem.eql(u8, value, "true");
            } else if (std.mem.eql(u8, key, "show_cursor_position")) {
                config.show_cursor = std.mem.eql(u8, value, "true");
            } else if (std.mem.eql(u8, key, "mode")) {
                config.mode = try allocator.dupe(u8, value);
            }
        }
    }

    return config;
}
