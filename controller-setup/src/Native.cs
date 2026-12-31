// I76 Controller Setup - Windows API calls.
// The game (nitro.exe) reads controllers through winmm joyGetPosEx, so this
// app reads them the same way: whatever button number we see is the number
// the game sees.
using System;
using System.Runtime.InteropServices;
using System.Text;

namespace I76Pad
{
    static class Native
    {
        [StructLayout(LayoutKind.Sequential)]
        public struct JOYINFOEX
        {
            public int dwSize, dwFlags, dwXpos, dwYpos, dwZpos, dwRpos, dwUpos, dwVpos;
            public int dwButtons, dwButtonNumber, dwPOV, dwReserved1, dwReserved2;
        }

        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Ansi)]
        public struct JOYCAPS
        {
            public ushort wMid, wPid;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string szPname;
            public int wXmin, wXmax, wYmin, wYmax, wZmin, wZmax, wNumButtons, wPeriodMin, wPeriodMax;
            public int wRmin, wRmax, wUmin, wUmax, wVmin, wVmax, wCaps, wMaxAxes, wNumAxes, wMaxButtons;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 32)] public string szRegKey;
            [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string szOEMVxD;
        }

        public const int JOYCAPS_HASZ = 1, JOYCAPS_HASR = 2, JOYCAPS_HASU = 4, JOYCAPS_HASV = 8, JOYCAPS_HASPOV = 0x10;
        public const int JOY_RETURNALL = 0xFF;

        [DllImport("winmm.dll", CharSet = CharSet.Ansi, EntryPoint = "joyGetDevCapsA")]
        public static extern int joyGetDevCaps(IntPtr id, ref JOYCAPS caps, int size);

        [DllImport("winmm.dll")]
        public static extern int joyGetPosEx(int id, ref JOYINFOEX info);

        [DllImport("winmm.dll")]
        public static extern int joyGetNumDevs();

        // ---- XInput: only used to guess button names (Xbox layout or not).
        [StructLayout(LayoutKind.Sequential)]
        public struct XINPUT_STATE
        {
            public uint dwPacketNumber;
            public ushort wButtons;
            public byte bLeftTrigger, bRightTrigger;
            public short sThumbLX, sThumbLY, sThumbRX, sThumbRY;
        }

        [DllImport("xinput1_4.dll", EntryPoint = "XInputGetState")]
        static extern int XInputGetState14(int index, out XINPUT_STATE state);

        [DllImport("xinput9_1_0.dll", EntryPoint = "XInputGetState")]
        static extern int XInputGetState910(int index, out XINPUT_STATE state);

        static int xinputLib; // 0 unknown, 1 = 1_4, 2 = 9_1_0, -1 none

        public static int XInputConnectedCount()
        {
            int n = 0;
            for (int i = 0; i < 4; i++)
            {
                XINPUT_STATE s;
                int r = -1;
                try
                {
                    if (xinputLib == 0 || xinputLib == 1)
                    {
                        try { r = XInputGetState14(i, out s); xinputLib = 1; }
                        catch (DllNotFoundException) { xinputLib = 2; }
                        catch (EntryPointNotFoundException) { xinputLib = 2; }
                    }
                    if (xinputLib == 2)
                    {
                        try { r = XInputGetState910(i, out s); }
                        catch (Exception) { xinputLib = -1; }
                    }
                }
                catch (Exception) { xinputLib = -1; }
                if (xinputLib == -1) return 0;
                if (r == 0) n++;
            }
            return n;
        }

        // ---- Sending keys (for the camera-view keys that input.map can't hold).
        [StructLayout(LayoutKind.Sequential)]
        public struct KEYBDINPUT
        {
            public ushort wVk, wScan;
            public uint dwFlags, time;
            public IntPtr dwExtraInfo;
        }

        [StructLayout(LayoutKind.Sequential)]
        public struct MOUSEINPUT
        {
            public int dx, dy;
            public uint mouseData, dwFlags, time;
            public IntPtr dwExtraInfo;
        }

        [StructLayout(LayoutKind.Explicit)]
        public struct InputUnion
        {
            [FieldOffset(0)] public MOUSEINPUT mi;
            [FieldOffset(0)] public KEYBDINPUT ki;
        }

        [StructLayout(LayoutKind.Sequential)]
        public struct INPUT
        {
            public uint type;
            public InputUnion u;
        }

        public const uint INPUT_KEYBOARD = 1;
        public const uint KEYEVENTF_EXTENDEDKEY = 1, KEYEVENTF_KEYUP = 2;

        [DllImport("user32.dll", SetLastError = true)]
        public static extern uint SendInput(uint count, INPUT[] inputs, int size);

        [DllImport("user32.dll")]
        public static extern uint MapVirtualKey(uint code, uint mapType);

        [DllImport("user32.dll")]
        public static extern short VkKeyScan(char ch);

        [DllImport("user32.dll")]
        public static extern IntPtr GetForegroundWindow();

        [DllImport("user32.dll")]
        public static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);

        [DllImport("user32.dll")]
        public static extern bool SetProcessDPIAware();

        // ---- Elevation check (the real install has "run as administrator" set on nitro.exe,
        // and Windows drops keys sent from a normal app into an admin app).
        [DllImport("kernel32.dll")]
        public static extern IntPtr OpenProcess(uint access, bool inherit, uint pid);

        [DllImport("kernel32.dll")]
        public static extern bool CloseHandle(IntPtr h);

        [DllImport("advapi32.dll", SetLastError = true)]
        public static extern bool OpenProcessToken(IntPtr process, uint access, out IntPtr token);

        [DllImport("advapi32.dll", SetLastError = true)]
        public static extern bool GetTokenInformation(IntPtr token, int cls, out int info, int len, out int retLen);

        public const uint PROCESS_QUERY_LIMITED_INFORMATION = 0x1000;
        public const uint TOKEN_QUERY = 8;
        const int TokenElevation = 20;

        // true = elevated, false = not, null = could not tell
        public static bool? IsProcessElevated(int pid)
        {
            IntPtr h = OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, false, (uint)pid);
            if (h == IntPtr.Zero) return null;
            try
            {
                IntPtr tok;
                if (!OpenProcessToken(h, TOKEN_QUERY, out tok)) return true; // denied: it runs above us
                try
                {
                    int elev, len;
                    if (!GetTokenInformation(tok, TokenElevation, out elev, 4, out len)) return null;
                    return elev != 0;
                }
                finally { CloseHandle(tok); }
            }
            finally { CloseHandle(h); }
        }

        public static bool AmIElevated()
        {
            bool? b = IsProcessElevated(System.Diagnostics.Process.GetCurrentProcess().Id);
            return b.HasValue && b.Value;
        }
    }
}
