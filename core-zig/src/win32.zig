const std = @import("std");

pub const WINAPI = std.os.windows.WINAPI;

pub const INPUT_MOUSE = 0;
pub const INPUT_KEYBOARD = 1;
pub const INPUT_HARDWARE = 2;

pub const MOUSEEVENTF_MOVE = 0x0001;
pub const MOUSEEVENTF_LEFTDOWN = 0x0002;
pub const MOUSEEVENTF_LEFTUP = 0x0004;
pub const MOUSEEVENTF_RIGHTDOWN = 0x0008;
pub const MOUSEEVENTF_RIGHTUP = 0x0010;
pub const MOUSEEVENTF_MIDDLEDOWN = 0x0020;
pub const MOUSEEVENTF_MIDDLEUP = 0x0040;
pub const MOUSEEVENTF_WHEEL = 0x0800;
pub const MOUSEEVENTF_ABSOLUTE = 0x8000;

pub const KEYEVENTF_EXTENDEDKEY = 0x0001;
pub const KEYEVENTF_KEYUP = 0x0002;
pub const KEYEVENTF_UNICODE = 0x0004;
pub const KEYEVENTF_SCANCODE = 0x0008;

pub const QS_MOUSEMOVE = 0x0001;
pub const QS_MOUSEBUTTON = 0x0002;
pub const QS_MOUSE = QS_MOUSEMOVE | QS_MOUSEBUTTON;
pub const QS_KEY = 0x0004;
pub const QS_RAWINPUT = 0x0400;
pub const QS_INPUT = QS_MOUSE | QS_KEY | QS_RAWINPUT;

pub const POINT = extern struct {
    x: i32,
    y: i32,
};

pub const MOUSEINPUT = extern struct {
    dx: i32,
    dy: i32,
    mouseData: u32,
    dwFlags: u32,
    time: u32,
    dwExtraInfo: usize,
};

pub const KEYBDINPUT = extern struct {
    wVk: u16,
    wScan: u16,
    dwFlags: u32,
    time: u32,
    dwExtraInfo: usize,
};

pub const HARDWAREINPUT = extern struct {
    uMsg: u32,
    wParamL: u16,
    wParamH: u16,
};

pub const INPUT = extern struct {
    type: u32,
    u: extern union {
        mi: MOUSEINPUT,
        ki: KEYBDINPUT,
        hi: HARDWAREINPUT,
    },
};

pub extern "user32" fn SendInput(
    nInputs: u32,
    pInputs: [*]const INPUT,
    cbSize: i32,
) callconv(.winapi) u32;

pub extern "user32" fn GetCursorPos(
    lpPoint: *POINT,
) callconv(.winapi) i32;

pub extern "user32" fn GetQueueStatus(
    flags: u32,
) callconv(.winapi) u32;

pub extern "user32" fn GetAsyncKeyState(
    vKey: i32,
) callconv(.winapi) i16;

pub extern "kernel32" fn SetConsoleOutputCP(
    wCodePageID: u32,
) callconv(.winapi) i32;

pub extern "kernel32" fn SetConsoleCP(
    wCodePageID: u32,
) callconv(.winapi) i32;

pub const CP_UTF8 = 65001;

pub const VK_F8 = 0x77;
pub const VK_ESCAPE = 0x1B;
pub const VK_LBUTTON = 0x01;
pub const VK_RBUTTON = 0x02;
pub const VK_MBUTTON = 0x04;
