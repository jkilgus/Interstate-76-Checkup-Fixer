// Presses keyboard keys for controller buttons, for the game keys that input.map
// cannot hold (camera views, rear view, pause...). nitro.exe reads the keyboard through
// normal window messages and GetKeyState, so SendInput reaches it.
using System;
using System.Collections.Generic;
using System.Diagnostics;

namespace I76Pad
{
    class KeyCombo
    {
        public List<ushort> Vks = new List<ushort>();   // modifiers first, main key last
        public string Text;
    }

    static class KeyNames
    {
        static readonly Dictionary<string, ushort> Map = new Dictionary<string, ushort>(StringComparer.OrdinalIgnoreCase)
        {
            {"Esc",0x1B},{"Escape",0x1B},{"One",0x31},{"Two",0x32},{"Three",0x33},{"Four",0x34},{"Five",0x35},
            {"Six",0x36},{"Seven",0x37},{"Eight",0x38},{"Nine",0x39},{"Zero",0x30},{"Minus",0xBD},{"Equal",0xBB},
            {"Backspace",0x08},{"BSP",0x08},{"Tab",0x09},{"LeftBracket",0xDB},{"RightBracket",0xDD},{"Enter",0x0D},
            {"Semicolon",0xBA},{"Quote",0xDE},{"BackQuote",0xC0},{"BackSlash",0xDC},{"Comma",0xBC},{"Period",0xBE},
            {"Slash",0xBF},{"GreyStar",0x6A},{"Space",0x20},{"Home",0x24},{"UpArrow",0x26},{"PageUp",0x21},{"PGUP",0x21},
            {"GreyMinus",0x6D},{"LeftArrow",0x25},{"RightArrow",0x27},{"GreyPlus",0x6B},{"End",0x23},{"DownArrow",0x28},
            {"PageDown",0x22},{"PGDN",0x22},{"Insert",0x2D},{"Delete",0x2E},{"DEL",0x2E},{"KeypadEnter",0x0D},
            {"GreySlash",0x6F},{"GreyHome",0x24},{"GreyUpArrow",0x26},{"GreyPageUp",0x21},{"GreyLeftArrow",0x25},
            {"GreyRightArrow",0x27},{"GreyEnd",0x23},{"GreyDownArrow",0x28},{"GreyPageDown",0x22},{"GreyInsert",0x2D},
            {"GreyDelete",0x2E},{"Pause",0x13},{"Shift",0x10},{"Control",0x11},{"CTRL",0x11},{"Alt",0x12},
            {"`",0xC0},{"[",0xDB},{"]",0xDD},{";",0xBA},{"'",0xDE},{",",0xBC},{".",0xBE},{"/",0xBF},{"\\",0xDC},
            {"-",0xBD},{"=",0xBB}
        };

        public static KeyCombo Parse(string text)
        {
            if (string.IsNullOrEmpty(text)) return null;
            var c = new KeyCombo();
            c.Text = text;
            foreach (var part in text.Split('+'))
            {
                string p = part.Trim();
                if (p.Length == 0) continue;
                ushort vk;
                if (Map.TryGetValue(p, out vk)) { c.Vks.Add(vk); continue; }
                if (p.Length >= 2 && (p[0] == 'F' || p[0] == 'f'))
                {
                    int n;
                    if (int.TryParse(p.Substring(1), out n) && n >= 1 && n <= 24) { c.Vks.Add((ushort)(0x70 + n - 1)); continue; }
                }
                if (p.Length == 1)
                {
                    char ch = char.ToUpperInvariant(p[0]);
                    if ((ch >= 'A' && ch <= 'Z') || (ch >= '0' && ch <= '9')) { c.Vks.Add(ch); continue; }
                    short s = Native.VkKeyScan(p[0]);
                    if (s != -1) { c.Vks.Add((ushort)(s & 0xFF)); continue; }
                }
                return null;
            }
            return c.Vks.Count > 0 ? c : null;
        }

        static bool IsExtended(ushort vk)
        {
            return (vk >= 0x21 && vk <= 0x28) || vk == 0x2D || vk == 0x2E || vk == 0x6F;
        }

        public static bool Send(KeyCombo c, bool down)
        {
            var list = new List<Native.INPUT>();
            var order = new List<ushort>(c.Vks);
            if (!down) order.Reverse();
            foreach (var vk in order)
            {
                var inp = new Native.INPUT();
                inp.type = Native.INPUT_KEYBOARD;
                inp.u.ki.wVk = vk;
                inp.u.ki.wScan = (ushort)Native.MapVirtualKey(vk, 0);
                inp.u.ki.dwFlags = (down ? 0u : Native.KEYEVENTF_KEYUP) | (IsExtended(vk) ? Native.KEYEVENTF_EXTENDEDKEY : 0u);
                list.Add(inp);
            }
            uint n = Native.SendInput((uint)list.Count, list.ToArray(), System.Runtime.InteropServices.Marshal.SizeOf(typeof(Native.INPUT)));
            return n == list.Count;
        }
    }

    class KeySender
    {
        class Entry { public PadInput Input; public bool Shifted; public KeyCombo Keys; public bool Down; public bool Blocked; public bool Swap; public bool IsView; }
        KeyCombo lastView, defaultReturn;

        static string ForegroundName()
        {
            try
            {
                uint pid;
                Native.GetWindowThreadProcessId(Native.GetForegroundWindow(), out pid);
                using (var p = Process.GetProcessById((int)pid)) return p.ProcessName + ".exe";
            }
            catch (Exception) { return "another program"; }
        }
        readonly List<Entry> entries = new List<Entry>();
        PadInput shift;
        HashSet<PadInput> shiftedInputs = new HashSet<PadInput>();
        public bool OnlyToGame = true;
        IntPtr lastHwnd = IntPtr.Zero;
        bool lastHwndIsGame;

        public int Count { get { return entries.Count; } }
        public string LastEvent = "";   // shown in the app so you can see keys going out

        public void Configure(Settings st, Dictionary<string, string> gameKeys)
        {
            ReleaseAll();
            entries.Clear();
            lastView = null; defaultReturn = null;
            shift = st.Shift;
            OnlyToGame = st.OnlySendToGame;
            shiftedInputs = new HashSet<PadInput>(st.SenderShift.Values);
            foreach (var a in Catalog.All)
            {
                if (a.Kind != ActKind.Sender) continue;
                bool swap = a.HoldPressId != null;
                var combo = swap ? KeyFor(Catalog.Find(a.HoldPressId), gameKeys) : KeyFor(a, gameKeys);
                if (combo == null) continue;
                if (swap && defaultReturn == null) defaultReturn = KeyFor(Catalog.Find(a.HoldReturnId), gameKeys);
                bool isView = a.Id.StartsWith("PRESET_VIEW", StringComparison.OrdinalIgnoreCase);
                PadInput p;
                if (st.SenderNormal.TryGetValue(a.Id, out p) && p.IsSet) entries.Add(new Entry { Input = p, Keys = combo, Swap = swap, IsView = isView });
                if (shift.IsSet && st.SenderShift.TryGetValue(a.Id, out p) && p.IsSet) entries.Add(new Entry { Input = p, Shifted = true, Keys = combo, Swap = swap, IsView = isView });
            }
        }

        public void AddShiftedNative(IEnumerable<PadInput> natives)
        {
            foreach (var p in natives) shiftedInputs.Add(p);
        }

        public static KeyCombo KeyFor(GameAction a, Dictionary<string, string> gameKeys)
        {
            if (a == null) return null;
            if (a.HoldPressId != null)
            {
                var press = KeyFor(Catalog.Find(a.HoldPressId), gameKeys);
                var back = KeyFor(Catalog.Find(a.HoldReturnId), gameKeys);
                if (press == null || back == null) return null;
                var c = new KeyCombo();
                c.Vks = press.Vks;
                c.Text = press.Text + " held, then last view (" + back.Text + ")";
                return c;
            }
            string k;
            if (gameKeys != null && gameKeys.TryGetValue(a.Id, out k)) return KeyNames.Parse(k);
            return KeyNames.Parse(a.FixedKey);
        }

        bool GameInFront()
        {
            if (!OnlyToGame) return true;
            IntPtr h = Native.GetForegroundWindow();
            if (h == lastHwnd) return lastHwndIsGame;
            lastHwnd = h;
            lastHwndIsGame = false;
            try
            {
                uint pid;
                Native.GetWindowThreadProcessId(h, out pid);
                using (var p = Process.GetProcessById((int)pid))
                    lastHwndIsGame = p.ProcessName.StartsWith("nitro", StringComparison.OrdinalIgnoreCase);
            }
            catch (Exception) { }
            return lastHwndIsGame;
        }

        public void Tick(PadState s)
        {
            bool front = GameInFront();
            bool shiftHeld = shift.IsSet && s.IsDown(shift);
            foreach (var e in entries)
            {
                bool want;
                if (e.Shifted) want = shiftHeld && s.IsDown(e.Input);
                else want = s.IsDown(e.Input) && !(shiftHeld && shiftedInputs.Contains(e.Input));
                if (want && !front && !e.Down)
                {
                    if (!e.Blocked) LastEvent = e.Keys.Text + " not sent: the game window isn't the active window (" + ForegroundName() + " is)";
                    e.Blocked = true;
                    want = false;
                }
                if (!want) e.Blocked = false;
                if (want != e.Down && e.Swap)
                {
                    // Hold to look: tap the look-back view on press, tap the last forward view on release.
                    e.Down = want;
                    var k = want ? e.Keys : (lastView ?? defaultReturn);
                    if (k == null) continue;
                    bool ok2 = KeyNames.Send(k, true) & KeyNames.Send(k, false);
                    LastEvent = ok2 ? "Sent " + k.Text + " (" + (want ? "look back" : "back to forward view") + ") to " + ForegroundName() + " at " + DateTime.Now.ToString("HH:mm:ss")
                                    : k.Text + " was blocked by Windows (the game runs as administrator and this app doesn't)";
                    continue;
                }
                if (want && e.IsView) lastView = e.Keys;
                if (want != e.Down)
                {
                    e.Down = want;
                    bool ok = KeyNames.Send(e.Keys, want);
                    if (want) LastEvent = ok ? "Sent " + e.Keys.Text + " to " + ForegroundName() + " at " + DateTime.Now.ToString("HH:mm:ss")
                                             : e.Keys.Text + " was blocked by Windows (the game runs as administrator and this app doesn't)";
                }
            }
        }

        public void ReleaseAll()
        {
            foreach (var e in entries)
                if (e.Down) { e.Down = false; KeyNames.Send(e.Keys, false); }
        }

        public static Process FindGame()
        {
            foreach (var p in Process.GetProcesses())
            {
                try { if (p.ProcessName.StartsWith("nitro", StringComparison.OrdinalIgnoreCase)) return p; }
                catch (Exception) { }
            }
            return null;
        }
    }
}


