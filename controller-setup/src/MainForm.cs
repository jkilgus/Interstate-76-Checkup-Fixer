using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text;
using System.Windows.Forms;

namespace I76Pad
{
    class MainForm : Form
    {
        enum CapMode { None, Normal, Shifted, ShiftButton }

        string folder;
        Settings st = new Settings();
        PadProfile prof;
        Dictionary<string, string> gameKeys = new Dictionary<string, string>();
        PadDevice[] devices = new PadDevice[16];
        PadDevice cur;
        bool xbox;
        bool dirty;
        DateTime lastScan = DateTime.MinValue, lastElevCheck = DateTime.MinValue;
        readonly KeySender sender = new KeySender();

        CapMode capMode;
        GameAction capAction;
        PadState capBase;
        DateTime capStart;

        float scale = 1f;
        int S(int px) { return (int)Math.Round(px * scale); }
        Padding P(int l, int t, int r, int b) { return new Padding(S(l), S(t), S(r), S(b)); }

        TextBox folderBox;
        ComboBox devCombo, labelsCombo;
        Label shiftLabel, banner, live, status, devNote;
        string curSig;
        Button bannerButton, adminButton;
        DataGridView grid;
        CheckBox sendBox;
        Timer timer;
        string bannerAction;

        const int ColAction = 0, ColKeys = 1, ColPad = 2, ColShift = 3;
        ToggleSwitch darkBox;

        public MainForm(string startFolder)
        {
            Text = "I76 Controller Setup";
            SuspendLayout();
            // Everything is auto-sized from the font, so no WinForms auto-scaling (it doubled
            // button sizes at 250%). The few fixed sizes go through S().
            AutoScaleMode = AutoScaleMode.None;
            using (var g = CreateGraphics()) scale = g.DpiX / 96f;
            Font = new Font("Segoe UI", 9F);
            Theme.Load();
            ClientSize = new Size(S(1040), S(780));
            KeyPreview = true;
            BuildUi();
            Theme.Apply(this);
            ResumeLayout(false);
            PerformLayout();

            folder = startFolder;
            ScanDevices();
            LoadAll();

            timer = new Timer();
            timer.Interval = 15;
            timer.Tick += OnTick;
            timer.Start();
        }

        // ------------------------------------------------------------------ UI
        void BuildUi()
        {
            var top = new TableLayoutPanel();
            top.Dock = DockStyle.Top;
            top.AutoSize = true;
            top.ColumnCount = 4;
            top.Padding = P(8, 8, 8, 0);
            top.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            top.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
            top.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            top.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));

            folderBox = new TextBox { ReadOnly = true, Dock = DockStyle.Fill };
            var browse = new Button { Text = "Change folder...", AutoSize = true };
            browse.Click += delegate { ChangeFolder(); };
            top.Controls.Add(MkLabel("Game folder:"), 0, 0);
            top.Controls.Add(folderBox, 1, 0);
            top.Controls.Add(browse, 2, 0);
            darkBox = new ToggleSwitch { Text = "Dark mode", Checked = Theme.Dark, Anchor = AnchorStyles.Top | AnchorStyles.Right, Margin = P(12, 4, 3, 3) };
            darkBox.FitToText(scale);
            darkBox.CheckedChanged += delegate { SetDark(darkBox.Checked); };
            top.Controls.Add(darkBox, 3, 0);

            devCombo = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Dock = DockStyle.Fill };
            devCombo.SelectedIndexChanged += delegate { OnDeviceChosen(); };
            var joyCpl = new Button { Text = "Windows game controllers...", AutoSize = true };
            joyCpl.Click += delegate { try { Process.Start("control.exe", "joy.cpl"); } catch (Exception) { } };
            top.Controls.Add(MkLabel("Controller:"), 0, 1);
            top.Controls.Add(devCombo, 1, 1);
            top.Controls.Add(joyCpl, 2, 1);

            var shiftRow = new FlowLayoutPanel { AutoSize = true, Dock = DockStyle.Fill, WrapContents = false, Margin = P(0, 0, 0, 0) };
            shiftLabel = new Label { AutoSize = true, Font = new Font(Font, FontStyle.Bold), Margin = P(3, 7, 12, 3) };
            var setShift = new Button { Text = "Set shift button...", AutoSize = true };
            setShift.Click += delegate { StartCapture(null, CapMode.ShiftButton); };
            var noShift = new Button { Text = "No shift button", AutoSize = true };
            noShift.Click += delegate { SetShift(PadInput.None); };
            labelsCombo = new ComboBox { DropDownStyle = ComboBoxStyle.DropDownList, Width = S(230) };
            labelsCombo.Items.AddRange(new object[] { "Names: automatic", "Names: Xbox (A, B, LB...)", "Names: button numbers" });
            labelsCombo.SelectedIndexChanged += delegate { OnLabelsChosen(); };
            shiftRow.Controls.Add(shiftLabel);
            shiftRow.Controls.Add(setShift);
            shiftRow.Controls.Add(noShift);
            shiftRow.Controls.Add(new Label { Text = "   ", AutoSize = true });
            shiftRow.Controls.Add(labelsCombo);
            top.Controls.Add(MkLabel("Shift button:"), 0, 2);
            top.Controls.Add(shiftRow, 1, 2);
            top.SetColumnSpan(shiftRow, 3);

            var bannerRow = new FlowLayoutPanel { AutoSize = true, Dock = DockStyle.Fill, WrapContents = false, Tag = "banner", Margin = P(0, 6, 0, 0) };
            banner = new Label { Tag = "banner", AutoSize = true, MaximumSize = new Size(S(820), 0), Margin = P(6, 6, 6, 6) };
            bannerButton = new Button { AutoSize = true, Visible = false };
            bannerButton.Click += delegate { OnBannerButton(); };
            bannerRow.Controls.Add(banner);
            bannerRow.Controls.Add(bannerButton);
            top.Controls.Add(bannerRow, 0, 3);
            top.SetColumnSpan(bannerRow, 4);

            grid = new DataGridView();
            grid.Dock = DockStyle.Fill;
            grid.AllowUserToAddRows = false;
            grid.AllowUserToDeleteRows = false;
            grid.AllowUserToResizeRows = false;
            grid.RowHeadersVisible = false;
            grid.ColumnHeadersHeightSizeMode = DataGridViewColumnHeadersHeightSizeMode.AutoSize;
            grid.ColumnHeadersDefaultCellStyle.Font = new Font(Font, FontStyle.Bold);
            grid.EnableHeadersVisualStyles = false;
            grid.ReadOnly = true;
            grid.MultiSelect = false;
            grid.SelectionMode = DataGridViewSelectionMode.CellSelect;
            grid.AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill;
            grid.AutoSizeRowsMode = DataGridViewAutoSizeRowsMode.AllCells;
            grid.BorderStyle = BorderStyle.None;
            grid.DefaultCellStyle.Padding = P(2, 3, 2, 3);
            grid.Columns.Add("action", "Action");
            grid.Columns.Add("keys", "Keyboard");
            grid.Columns.Add("pad", "Controller  (click, then press)");
            grid.Columns.Add("shift", "Shift + button");
            grid.Columns[ColAction].FillWeight = 34;
            grid.Columns[ColKeys].FillWeight = 16;
            grid.Columns[ColPad].FillWeight = 25;
            grid.Columns[ColShift].FillWeight = 25;
            foreach (DataGridViewColumn c in grid.Columns) c.SortMode = DataGridViewColumnSortMode.NotSortable;
            grid.CellClick += OnCellClick;
            grid.CellMouseDown += OnCellMouseDown;

            var bottom = new TableLayoutPanel { Dock = DockStyle.Bottom, AutoSize = true, ColumnCount = 1, Padding = P(8, 4, 8, 8) };
            live = new Label { AutoSize = true, Font = new Font("Consolas", 9F), Margin = P(3, 4, 3, 4) };
            devNote = new Label { AutoSize = true, MaximumSize = new Size(S(1000), 0), Tag = "warning", Font = new Font(Font, FontStyle.Bold), Margin = P(3, 2, 3, 4), Visible = false };
            status = new Label { AutoSize = true, MaximumSize = new Size(S(1000), 0), Margin = P(3, 2, 3, 6) };
            var buttons = new FlowLayoutPanel { AutoSize = true, Dock = DockStyle.Fill, WrapContents = true };
            var save = new Button { Text = "Save to input.map", AutoSize = true, Font = new Font(Font, FontStyle.Bold) };
            save.Click += delegate { Save(); };
            var reload = new Button { Text = "Undo unsaved changes", AutoSize = true };
            reload.Click += delegate { if (ConfirmDiscard()) LoadAll(); };
            var restore = new Button { Text = "Restore a backup...", AutoSize = true };
            restore.Click += delegate { ShowRestoreMenu(restore); };
            sendBox = new CheckBox { Text = "Press camera-view keys while I play (keep this window open)", AutoSize = true, Margin = P(16, 7, 3, 3) };
            sendBox.CheckedChanged += delegate { OnSendToggled(); };
            adminButton = new Button { Text = "Restart as administrator", AutoSize = true, Visible = false };
            adminButton.Click += delegate { RestartAsAdmin(); };
            buttons.Controls.Add(save);
            buttons.Controls.Add(reload);
            buttons.Controls.Add(restore);
            buttons.Controls.Add(sendBox);
            buttons.Controls.Add(adminButton);
            bottom.Controls.Add(devNote);
            bottom.Controls.Add(live);
            bottom.Controls.Add(status);
            bottom.Controls.Add(buttons);

            Controls.Add(grid);
            Controls.Add(bottom);
            Controls.Add(top);
        }

        protected override void OnHandleCreated(EventArgs e)
        {
            base.OnHandleCreated(e);
            Theme.ThemeTitleBar(this);
        }

        void SetDark(bool dark)
        {
            Theme.Dark = dark;
            Theme.SetColors();
            Theme.Save();
            SuspendLayout();
            Theme.Apply(this);
            Theme.ThemeTitleBar(this);
            FillGrid();
            ResumeLayout(true);
            // The title bar only repaints on activation changes.
            if (IsHandleCreated) { Width += 1; Width -= 1; }
            Invalidate(true);
        }

        Label MkLabel(string t)
        {
            return new Label { Text = t, AutoSize = true, Anchor = AnchorStyles.Left, Margin = P(3, 7, 6, 3) };
        }

        // ------------------------------------------------------------- loading
        string MapPath { get { return Path.Combine(folder, "input.map"); } }
        string LastSavePath { get { return Path.Combine(folder, "input.map.controller-setup-last"); } }
        string OriginalBackupPath { get { return Path.Combine(folder, "input.map.before-controller-setup"); } }
        string PrevBackupPath { get { return Path.Combine(folder, "input.map.previous"); } }

        void LoadAll()
        {
            CancelCapture(null);
            if (string.IsNullOrEmpty(folder) || !Directory.Exists(folder))
            {
                folderBox.Text = "(no game folder chosen)";
                prof = PadProfile.Load(new List<Segment>(), st);
                FillGrid();
                SetStatus("Choose the game folder (the one with nitro.exe).");
                return;
            }
            folderBox.Text = folder;
            st = Settings.Load(folder);
            gameKeys = GameKeys.Load(folder);
            var lines = File.Exists(MapPath) ? File.ReadAllLines(MapPath).ToList() : new List<string>();
            prof = PadProfile.Load(MapParser.Parse(lines), st);
            st.Shift = prof.Shift;
            dirty = false;
            UpdateTitle();

            devCombo.SelectedIndex = st.Joystick - 1;
            labelsCombo.SelectedIndex = st.Labels == "xbox" ? 1 : st.Labels == "plain" ? 2 : 0;
            UpdateLabelsMode();
            UpdateShiftLabel();
            FillGrid();

            string msg = (File.Exists(MapPath) ? "Loaded " + MapPath + "." : "No input.map yet; saving will create one.") +
                " Click a Controller cell, then press the button. Right-click a cell to clear it.";
            if (prof.KeptPadEntries > 0) msg += " " + prof.KeptPadEntries + " controller entr" + (prof.KeptPadEntries == 1 ? "y" : "ies") + " this app doesn't edit will be kept as they are.";
            SetStatus(msg);
            CheckOutsideChange();
            if (HasSenderBindings() && !sendBox.Checked) sendBox.Checked = true; // camera buttons are on whenever there are some
            else if (sendBox.Checked) ConfigureSender();
        }

        void CheckOutsideChange()
        {
            HideBanner();
            if (!File.Exists(LastSavePath) || !File.Exists(MapPath)) return;
            if (File.ReadAllText(MapPath) == File.ReadAllText(LastSavePath)) return;
            ShowBanner("input.map was changed after this app last saved it (the game's own Controls screen does this, and it drops combo buttons). The list below shows what is in the file now.",
                "Put back my last save", "restore-last");
        }

        void ShowBanner(string text, string buttonText, string action)
        {
            banner.Text = text;
            banner.Parent.Visible = true;
            bannerAction = action;
            bannerButton.Text = buttonText ?? "";
            bannerButton.Visible = buttonText != null;
        }

        void HideBanner()
        {
            banner.Text = "";
            banner.Parent.Visible = false;
            bannerAction = null;
        }

        void OnBannerButton()
        {
            if (bannerAction == "restore-last") RestoreFrom(LastSavePath);
            else if (bannerAction == "admin") RestartAsAdmin();
        }

        void ChangeFolder()
        {
            if (!ConfirmDiscard()) return;
            using (var d = new FolderBrowserDialog())
            {
                d.Description = "Choose the Interstate '76 folder (the one with nitro.exe and input.map)";
                if (!string.IsNullOrEmpty(folder)) d.SelectedPath = folder;
                if (d.ShowDialog(this) != DialogResult.OK) return;
                folder = d.SelectedPath;
                if (!File.Exists(Path.Combine(folder, "nitro.exe")))
                    MessageBox.Show(this, "There is no nitro.exe in that folder. You can still use it, but make sure it is the folder the game runs from.", Text);
                LoadAll();
            }
        }

        // ------------------------------------------------------------- devices
        void ScanDevices()
        {
            for (int i = 0; i < devices.Length; i++) devices[i] = PadDevice.Probe(i);
            lastScan = DateTime.Now;
            int sel = devCombo.SelectedIndex;
            devCombo.BeginUpdate();
            string[] want = new string[2];
            for (int i = 0; i < 2; i++)
                want[i] = "joystick" + (i + 1) + "  -  " + (devices[i].Connected ? devices[i].Name : "nothing connected");
            if (devCombo.Items.Count != 2 || (string)devCombo.Items[0] != want[0] || (string)devCombo.Items[1] != want[1])
            {
                devCombo.Items.Clear();
                devCombo.Items.AddRange(want);
                devCombo.SelectedIndex = sel < 0 ? st.Joystick - 1 : sel;
            }
            devCombo.EndUpdate();
            cur = devices[Math.Max(0, st.Joystick - 1)];
            if (cur.Signature != curSig)
            {
                // plugged in, unplugged, or switched mode (e.g. the Moga going to Xbox mode)
                curSig = cur.Signature;
                if (prof != null) { UpdateLabelsMode(); RefreshCells(); }
            }
        }

        string OtherDevicesNote()
        {
            var others = new List<string>();
            for (int i = 2; i < devices.Length; i++)
                if (devices[i].Connected) others.Add("\"" + devices[i].Name + "\" is Windows controller #" + (i + 1));
            if (others.Count == 0) return null;
            return string.Join(", ", others.ToArray()) + ". The game only uses the first two. In Windows game controllers, click Advanced and make your pad the preferred device.";
        }

        void OnDeviceChosen()
        {
            int j = devCombo.SelectedIndex + 1;
            if (j < 1 || j == st.Joystick) { cur = devices[Math.Max(0, st.Joystick - 1)]; return; }
            if (!ConfirmDiscard()) { devCombo.SelectedIndex = st.Joystick - 1; return; }
            st.Joystick = j;
            cur = devices[j - 1];
            var lines = File.Exists(MapPath) ? File.ReadAllLines(MapPath).ToList() : new List<string>();
            prof = PadProfile.Load(MapParser.Parse(lines), st);
            dirty = true;
            UpdateTitle();
            UpdateLabelsMode();
            FillGrid();
        }

        void OnLabelsChosen()
        {
            string v = labelsCombo.SelectedIndex == 1 ? "xbox" : labelsCombo.SelectedIndex == 2 ? "plain" : "auto";
            if (v == st.Labels) return;
            st.Labels = v;
            MarkDirty();
            UpdateLabelsMode();
            FillGrid();
        }

        void UpdateLabelsMode()
        {
            if (st.Labels == "xbox") xbox = true;
            else if (st.Labels == "plain") xbox = false;
            else xbox = cur == null || !cur.Connected || cur.LooksLikeXbox(); // nothing plugged in: assume an Xbox-style pad
            UpdateShiftLabel();
            UpdateDevNote();
        }

        void UpdateDevNote()
        {
            if (devNote == null) return;
            string t = null;
            if (cur != null && cur.IsMogaAndroidMode())
                t = "Your MOGA is in Android mode. In this mode the game can't see the triggers at all, and \"Z / R axis\" are the right stick. " +
                    "Fix: set its USB/BT switch to USB, plug it in by cable, then hold View + Menu (Back + Start) for 3 seconds until the light flashes 3 times. " +
                    "It then works like an Xbox 360 pad, and this app will switch to Xbox names on its own.";
            devNote.Text = t ?? "";
            devNote.Visible = t != null;
        }

        // ------------------------------------------------------------ the grid
        PadInput Get(GameAction a, bool shifted)
        {
            PadInput p;
            if (a.Kind == ActKind.Sender)
            {
                var d = shifted ? st.SenderShift : st.SenderNormal;
                return d.TryGetValue(a.Id, out p) ? p : PadInput.None;
            }
            var d2 = shifted ? prof.Shifted : prof.Normal;
            return d2.TryGetValue(a.Id, out p) ? p : PadInput.None;
        }

        void Set(GameAction a, bool shifted, PadInput p)
        {
            Dictionary<string, PadInput> d;
            if (a.Kind == ActKind.Sender) d = shifted ? st.SenderShift : st.SenderNormal;
            else d = shifted ? prof.Shifted : prof.Normal;
            if (p.IsSet) d[a.Id] = p; else d.Remove(a.Id);
            MarkDirty();
        }

        void MarkDirty()
        {
            dirty = true;
            UpdateTitle();
            if (sendBox != null && sendBox.Checked) ConfigureSender();
        }

        void UpdateTitle()
        {
            Text = "I76 Controller Setup" + (dirty ? "  *unsaved changes*" : "");
        }

        void FillGrid()
        {
            int firstRow = grid.FirstDisplayedScrollingRowIndex;
            grid.Rows.Clear();
            string g = null;
            foreach (var a in Catalog.All)
            {
                if (a.Group != g)
                {
                    g = a.Group;
                    int gi = grid.Rows.Add(g, "", "", "");
                    var row = grid.Rows[gi];
                    row.DefaultCellStyle.BackColor = Theme.GroupBack;
                    row.DefaultCellStyle.SelectionBackColor = Theme.GroupBack;
                    row.DefaultCellStyle.Font = new Font(Font, FontStyle.Bold);
                }
                int ri = grid.Rows.Add(a.Label, "", "", "");
                grid.Rows[ri].Tag = a;
            }
            RefreshCells();
            if (firstRow >= 0 && firstRow < grid.Rows.Count) grid.FirstDisplayedScrollingRowIndex = firstRow;
        }

        void RefreshCells()
        {
            // count uses per layer to show clashes
            var useN = new Dictionary<PadInput, int>();
            var useS = new Dictionary<PadInput, int>();
            foreach (var a in Catalog.All)
            {
                var n = Get(a, false); if (n.IsSet) { int c; useN.TryGetValue(n, out c); useN[n] = c + 1; }
                var s = Get(a, true); if (s.IsSet) { int c; useS.TryGetValue(s, out c); useS[s] = c + 1; }
            }
            foreach (DataGridViewRow row in grid.Rows)
            {
                var a = row.Tag as GameAction;
                if (a == null) continue;
                if (a.Kind == ActKind.Sender)
                {
                    var k = KeySender.KeyFor(a, gameKeys);
                    row.Cells[ColKeys].Value = k == null ? "" : k.Text;
                }
                else row.Cells[ColKeys].Value = PadProfile.KeyboardText(prof.Segments, a.Id);

                var n = Get(a, false);
                string txt = n.IsSet ? n.Label(xbox) : "";
                if (a.Kind == ActKind.Analog && n.IsSet)
                {
                    char sign;
                    if (prof.AxisSign.TryGetValue(a.Id, out sign) && sign == '+') txt += "   (reversed)";
                }
                if (a.Kind == ActKind.Native && n.IsSet && prof.Shift.IsSet && st.KeepWithShift.Contains(a.Id)) txt += "   (also with shift)";
                SetCell(row.Cells[ColPad], txt, n.IsSet && useN[n] > 1, capMode == CapMode.Normal && capAction == a);
                if (n.IsSet) row.Cells[ColPad].ToolTipText = "input.map name: " + n.MapName + ". Right-click to clear" + (a.Kind == ActKind.Analog ? " or reverse the direction" : "") + "." + (n.IsSet && useN[n] > 1 ? "\nAlso used by another action." : "");

                if (a.Kind == ActKind.Analog)
                {
                    row.Cells[ColShift].Value = "";
                    row.Cells[ColShift].Style.BackColor = Theme.Disabled;
                    row.Cells[ColShift].Style.SelectionBackColor = Theme.Disabled;
                    continue;
                }
                var s = Get(a, true);
                string st2 = s.IsSet ? (prof.Shift.IsSet ? prof.Shift.Label(xbox) + " + " + s.Label(xbox) : "(no shift button) " + s.Label(xbox)) : "";
                SetCell(row.Cells[ColShift], st2, s.IsSet && useS[s] > 1, capMode == CapMode.Shifted && capAction == a);
            }
        }

        static void SetCell(DataGridViewCell c, string text, bool clash, bool capturing)
        {
            c.Value = capturing ? "press a button...  (Esc cancels, Delete clears)" : text;
            Color back = capturing ? Theme.CaptureBack : clash ? Theme.ConflictBack : Color.Empty;
            c.Style.BackColor = back;
            c.Style.SelectionBackColor = back == Color.Empty ? Theme.Selection : back;
        }

        void OnCellClick(object s, DataGridViewCellEventArgs e)
        {
            if (e.RowIndex < 0) return;
            var a = grid.Rows[e.RowIndex].Tag as GameAction;
            if (a == null) return;
            if (e.ColumnIndex == ColPad) StartCapture(a, CapMode.Normal);
            else if (e.ColumnIndex == ColShift)
            {
                if (a.Kind == ActKind.Analog) return;
                if (!prof.Shift.IsSet)
                {
                    SetStatus("Pick a shift button first (\"Set shift button...\" at the top). LB is a good choice.");
                    return;
                }
                StartCapture(a, CapMode.Shifted);
            }
        }

        void OnCellMouseDown(object s, DataGridViewCellMouseEventArgs e)
        {
            if (e.Button != MouseButtons.Right || e.RowIndex < 0) return;
            var a = grid.Rows[e.RowIndex].Tag as GameAction;
            if (a == null || (e.ColumnIndex != ColPad && e.ColumnIndex != ColShift)) return;
            bool shifted = e.ColumnIndex == ColShift;
            if (shifted && a.Kind == ActKind.Analog) return;
            grid.CurrentCell = grid.Rows[e.RowIndex].Cells[e.ColumnIndex];
            var m = new ContextMenuStrip();
            m.Items.Add("Clear", null, delegate { Set(a, shifted, PadInput.None); RefreshCells(); });
            if (a.Kind == ActKind.Analog && Get(a, false).IsSet)
                m.Items.Add("Reverse direction", null, delegate
                {
                    char sign;
                    if (!prof.AxisSign.TryGetValue(a.Id, out sign)) sign = '-';
                    prof.AxisSign[a.Id] = sign == '-' ? '+' : '-';
                    MarkDirty(); RefreshCells();
                });
            if (a.Kind == ActKind.Native && !shifted)
            {
                var keep = new ToolStripMenuItem("Keep working while Shift is held");
                keep.Checked = st.KeepWithShift.Contains(a.Id);
                keep.ToolTipText = "On: holding this button still does its normal action while you hold Shift, so you can fire a shifted gun at the same time.\nShift + this button then does both actions.";
                keep.Click += delegate
                {
                    if (!st.KeepWithShift.Remove(a.Id)) st.KeepWithShift.Add(a.Id);
                    MarkDirty(); RefreshCells();
                };
                m.Items.Add(keep);
            }
            Theme.ApplyMenu(m);
            m.Show(grid, grid.PointToClient(Cursor.Position));
        }

        // ------------------------------------------------------------ capture
        void StartCapture(GameAction a, CapMode mode)
        {
            if (cur == null || !cur.Connected)
            {
                SetStatus("No controller is connected as joystick" + st.Joystick + ". Plug it in (or pick the other joystick at the top) and try again.");
                return;
            }
            capMode = mode;
            capAction = a;
            capBase = cur.Read();
            capStart = DateTime.Now;
            if (mode == CapMode.ShiftButton) SetStatus("Press the button you want as Shift (LB is a good choice). Esc cancels.");
            else if (a.Kind == ActKind.Analog) SetStatus(a.Label + ": " + a.Prompt + ". Esc cancels, Delete clears.");
            else if (mode == CapMode.Shifted) SetStatus(a.Label + " with shift: press the button to pair with " + prof.Shift.Label(xbox) + " (you don't need to hold it now). Esc cancels, Delete clears.");
            else SetStatus(a.Label + ": press a button or D-pad direction. Esc cancels, Delete clears.");
            RefreshCells();
        }

        void CancelCapture(string msg)
        {
            if (capMode == CapMode.None) return;
            capMode = CapMode.None;
            capAction = null;
            if (msg != null) SetStatus(msg);
            RefreshCells();
        }

        protected override bool ProcessCmdKey(ref Message msg, Keys keyData)
        {
            if (capMode != CapMode.None)
            {
                if (keyData == Keys.Escape) { CancelCapture("Cancelled."); return true; }
                if ((keyData == Keys.Delete || keyData == Keys.Back) && capAction != null)
                {
                    var a = capAction; bool sh = capMode == CapMode.Shifted;
                    CancelCapture("Cleared " + a.Label + ".");
                    Set(a, sh, PadInput.None);
                    RefreshCells();
                    return true;
                }
            }
            else if (keyData == Keys.Delete && grid.Focused && grid.CurrentCell != null)
            {
                var a = grid.CurrentCell.OwningRow.Tag as GameAction;
                int col = grid.CurrentCell.ColumnIndex;
                if (a != null && (col == ColPad || (col == ColShift && a.Kind != ActKind.Analog)))
                {
                    Set(a, col == ColShift, PadInput.None);
                    RefreshCells();
                    return true;
                }
            }
            return base.ProcessCmdKey(ref msg, keyData);
        }

        void CaptureTick(PadState s)
        {
            if (!s.Connected) { CancelCapture("The controller stopped answering."); return; }
            if ((DateTime.Now - capStart).TotalSeconds > 15) { CancelCapture("Timed out, nothing was changed."); return; }
            if (capMode != CapMode.ShiftButton && capAction.Kind == ActKind.Analog)
            {
                for (int i = 0; i < 6; i++)
                {
                    if (!s.HasAxis[i]) continue;
                    double d = s.Axes[i] - capBase.Axes[i];
                    if (Math.Abs(d) < 0.5) continue;
                    char sign = ((d > 0) == capAction.MinusWhenPositive) ? '-' : '+';
                    FinishCapture(new PadInput(PadKind.Axis, i), sign);
                    return;
                }
                return;
            }
            foreach (var p in s.PressedDiscrete())
            {
                if (capBase.IsDown(p)) continue;
                if (capMode != CapMode.ShiftButton && p == prof.Shift)
                {
                    if (capMode == CapMode.Normal) SetStatus(p.Label(xbox) + " is your shift button, so it can't do anything by itself. Press another button.");
                    capBase.Buttons = (bool[])s.Buttons.Clone(); capBase.Hat = (bool[])s.Hat.Clone();
                    // keep the shift held state as "base" so the pairing button counts as new
                    return;
                }
                FinishCapture(p, '-');
                return;
            }
            // released buttons can be pressed again
            for (int i = 1; i <= 32; i++) if (!s.Buttons[i]) capBase.Buttons[i] = false;
            for (int i = 0; i < 4; i++) if (!s.Hat[i]) capBase.Hat[i] = false;
        }

        void FinishCapture(PadInput p, char sign)
        {
            var mode = capMode; var a = capAction;
            capMode = CapMode.None; capAction = null;
            if (mode == CapMode.ShiftButton) { SetShift(p); return; }
            bool shifted = mode == CapMode.Shifted;

            var clashes = Catalog.All.Where(o => o != a && Get(o, shifted) == p).ToList();
            if (clashes.Count > 0)
            {
                string names = string.Join(", ", clashes.Select(o => "\"" + o.Label + "\"").ToArray());
                string what = shifted ? prof.Shift.Label(xbox) + " + " + p.Label(xbox) : p.Label(xbox);
                var r = MessageBox.Show(this, what + " is already used for " + names + ".\n\n" +
                    "Yes: move it to \"" + a.Label + "\" (take it off the other).\n" +
                    "No: keep both (one press does both).\n" +
                    "Cancel: change nothing.", Text, MessageBoxButtons.YesNoCancel, MessageBoxIcon.Question);
                if (r == DialogResult.Cancel) { SetStatus("Nothing changed."); RefreshCells(); return; }
                if (r == DialogResult.Yes) foreach (var o in clashes) Set(o, shifted, PadInput.None);
            }
            Set(a, shifted, p);
            if (a.Kind == ActKind.Sender && !sendBox.Checked) sendBox.Checked = true;
            if (a.Kind == ActKind.Analog) prof.AxisSign[a.Id] = sign;
            SetStatus(a.Label + " -> " + (shifted ? prof.Shift.Label(xbox) + " + " : "") + p.Label(xbox) + ". Click \"Save to input.map\" when you're done.");
            RefreshCells();
        }

        void SetShift(PadInput p)
        {
            if (p == prof.Shift) { RefreshCells(); return; }
            if (p.IsSet)
            {
                var users = Catalog.All.Where(o => Get(o, false) == p || Get(o, true) == p).ToList();
                if (users.Count > 0)
                {
                    string names = string.Join(", ", users.Select(o => "\"" + o.Label + "\"").ToArray());
                    var r = MessageBox.Show(this, p.Label(xbox) + " is used by " + names + ". A shift button can't do anything on its own, so those will be cleared.\n\nUse " + p.Label(xbox) + " as shift anyway?",
                        Text, MessageBoxButtons.OKCancel, MessageBoxIcon.Question);
                    if (r != DialogResult.OK) { RefreshCells(); return; }
                    foreach (var o in users)
                    {
                        if (Get(o, false) == p) Set(o, false, PadInput.None);
                        if (Get(o, true) == p) Set(o, true, PadInput.None);
                    }
                }
            }
            prof.Shift = p;
            st.Shift = p;
            st.ShiftKnown = true;
            MarkDirty();
            UpdateShiftLabel();
            SetStatus(p.IsSet ? "Shift button is now " + p.Label(xbox) + ". Hold it and press another button for the actions in the right-hand column."
                              : "No shift button. Shift combos won't be written.");
            RefreshCells();
        }

        void UpdateShiftLabel()
        {
            if (shiftLabel == null || prof == null) return;
            shiftLabel.Text = prof.Shift.IsSet ? prof.Shift.Label(xbox) : "none";
        }

        // --------------------------------------------------------------- tick
        void OnTick(object s, EventArgs e)
        {
            if ((DateTime.Now - lastScan).TotalSeconds > 3 && capMode == CapMode.None) ScanDevices();
            PadState ps = cur != null ? cur.Read() : new PadState();
            if (cur != null && cur.Connected && !ps.Connected) cur.Connected = false;

            if (capMode != CapMode.None) CaptureTick(ps);
            if (sendBox.Checked) sender.Tick(ps);
            UpdateLive(ps);

            if (sendBox.Checked && (DateTime.Now - lastElevCheck).TotalSeconds > 3)
            {
                lastElevCheck = DateTime.Now;
                CheckElevation();
            }
        }

        static readonly string[] ShortAxesX = { "LS-X", "LS-Y", "Trig", "RS-Y", "RS-X", "V" };
        static readonly string[] ShortAxes = { "X", "Y", "Z", "R", "U", "V" };
        string lastLive;

        void UpdateLive(PadState s)
        {
            string t;
            if (cur == null || !s.Connected)
            {
                t = "joystick" + st.Joystick + ": nothing connected.";
                string note = OtherDevicesNote();
                if (note != null) t += "  " + note;
            }
            else
            {
                var sb = new StringBuilder();
                sb.Append("Live: ");
                var pressed = s.PressedDiscrete();
                sb.Append(pressed.Count == 0 ? "(no buttons)" : string.Join(" + ", pressed.Select(p => p.Label(xbox)).ToArray()));
                sb.Append("   ");
                for (int i = 0; i < 6; i++)
                    if (s.HasAxis[i]) sb.Append((xbox ? ShortAxesX[i] : ShortAxes[i]) + " " + s.Axes[i].ToString("+0.00;-0.00; 0.00") + "  ");
                t = sb.ToString();
                if (sendBox.Checked && sender.LastEvent.Length > 0) t += "\n" + sender.LastEvent;
                else if (!sendBox.Checked && HasSenderBindings()) t += "\nCamera-view buttons are OFF: tick \"Press camera-view keys while I play\" below.";
            }
            if (t != lastLive) { live.Text = t; lastLive = t; }
        }

        // ------------------------------------------------------------ sending
        void ConfigureSender()
        {
            sender.Configure(st, gameKeys);
            sender.AddShiftedNative(prof.Shifted.Values);
        }

        bool HasSenderBindings()
        {
            foreach (var v in st.SenderNormal.Values) if (v.IsSet) return true;
            if (prof != null && prof.Shift.IsSet) foreach (var v in st.SenderShift.Values) if (v.IsSet) return true;
            return false;
        }

        void OnSendToggled()
        {
            if (sendBox.Checked)
            {
                ConfigureSender();
                SetStatus(sender.Count == 0 ? "Nothing to press yet: give some camera views a button first." :
                    "Pressing keys for " + sender.Count + " button" + (sender.Count == 1 ? "" : "s") + " while the game is in front. Keep this window open (minimizing is fine).");
                lastElevCheck = DateTime.MinValue;
            }
            else
            {
                sender.ReleaseAll();
                adminButton.Visible = false;
                SetStatus("Stopped pressing keys.");
            }
        }

        void CheckElevation()
        {
            var g = KeySender.FindGame();
            bool needAdmin = false;
            if (g != null)
            {
                bool? ge = Native.IsProcessElevated(g.Id);
                needAdmin = ge.HasValue && ge.Value && !Native.AmIElevated();
                g.Dispose();
            }
            if (needAdmin && !adminButton.Visible)
            {
                adminButton.Visible = true;
                ShowBanner("The game is running as administrator, so Windows blocks the keys this app presses. Restart this app as administrator to fix it.", "Restart as administrator", "admin");
            }
            else if (!needAdmin && adminButton.Visible)
            {
                adminButton.Visible = false;
                if (bannerAction == "admin") HideBanner();
            }
        }

        void RestartAsAdmin()
        {
            if (dirty)
            {
                var r = MessageBox.Show(this, "Save your changes first?", Text, MessageBoxButtons.YesNoCancel);
                if (r == DialogResult.Cancel) return;
                if (r == DialogResult.Yes && !Save()) return;
            }
            try
            {
                var psi = new ProcessStartInfo(Application.ExecutablePath, "\"" + folder + "\" --send");
                psi.Verb = "runas";
                psi.UseShellExecute = true;
                Process.Start(psi);
                dirty = false;
                Close();
            }
            catch (Exception ex) { SetStatus("Could not restart as administrator: " + ex.Message); }
        }

        public void StartSending() { sendBox.Checked = true; }
        public void ScrollToEnd() { if (grid.Rows.Count > 0) grid.FirstDisplayedScrollingRowIndex = grid.Rows.Count - 1; }

        // --------------------------------------------------------------- save
        bool Save()
        {
            if (string.IsNullOrEmpty(folder) || !Directory.Exists(folder)) { SetStatus("Choose the game folder first."); return false; }
            int discrete;
            var lines = prof.BuildFile(st, out discrete);
            if (discrete > 100)
            {
                MessageBox.Show(this, "That would make " + discrete + " button entries, and the game stops reading input.map past 100. Clear a few bindings and try again.", Text);
                return false;
            }
            try
            {
                if (File.Exists(MapPath))
                {
                    if (!File.Exists(OriginalBackupPath)) File.Copy(MapPath, OriginalBackupPath);
                    File.Copy(MapPath, PrevBackupPath, true);
                }
                string text = string.Join("\r\n", lines.ToArray()) + "\r\n";
                File.WriteAllText(MapPath, text, Encoding.ASCII);
                File.WriteAllText(LastSavePath, text, Encoding.ASCII);
                st.Save(folder);
            }
            catch (Exception ex)
            {
                MessageBox.Show(this, "Could not save: " + ex.Message, Text);
                return false;
            }
            bool sending = sendBox.Checked;
            LoadAll();
            SetStatus("Saved " + MapPath + " (" + discrete + " of 100 button entries used). The old file is in input.map.previous." +
                (Catalog.All.Any(a => a.Kind == ActKind.Sender && (Get(a, false).IsSet || Get(a, true).IsSet)) && !sending
                    ? " Camera-view buttons only work while \"Press camera-view keys\" is ticked." : ""));
            return true;
        }

        void ShowRestoreMenu(Control anchor)
        {
            var m = new ContextMenuStrip();
            AddRestore(m, "The file from before this app ever saved", OriginalBackupPath);
            AddRestore(m, "The file from before the last save", PrevBackupPath);
            AddRestore(m, "This app's last save", LastSavePath);
            AddRestore(m, "The game's stock controls (joystick.map)", Path.Combine(folder ?? "", "joystick.map"));
            Theme.ApplyMenu(m);
            m.Show(anchor, new Point(0, anchor.Height));
        }

        void AddRestore(ContextMenuStrip m, string text, string path)
        {
            var it = m.Items.Add(text, null, delegate { RestoreFrom(path); });
            it.Enabled = !string.IsNullOrEmpty(folder) && File.Exists(path);
        }

        void RestoreFrom(string path)
        {
            if (!ConfirmDiscard()) return;
            try
            {
                if (File.Exists(MapPath))
                {
                    if (!File.Exists(OriginalBackupPath)) File.Copy(MapPath, OriginalBackupPath);
                    File.Copy(MapPath, PrevBackupPath, true);
                }
                File.Copy(path, MapPath, true);
                if (path == LastSavePath || !File.Exists(LastSavePath)) { }
                else File.Delete(LastSavePath); // a restored file is not "changed outside the app"
            }
            catch (Exception ex) { MessageBox.Show(this, "Could not restore: " + ex.Message, Text); return; }
            LoadAll();
            SetStatus("Restored input.map from " + Path.GetFileName(path) + ". The file it replaced is in input.map.previous.");
        }

        bool ConfirmDiscard()
        {
            if (!dirty) return true;
            return MessageBox.Show(this, "Throw away your unsaved changes?", Text, MessageBoxButtons.OKCancel) == DialogResult.OK;
        }

        void SetStatus(string s) { status.Text = s; }

        protected override void OnFormClosing(FormClosingEventArgs e)
        {
            if (dirty)
            {
                var r = MessageBox.Show(this, "Save your changes to input.map before closing?", Text, MessageBoxButtons.YesNoCancel);
                if (r == DialogResult.Cancel) { e.Cancel = true; return; }
                if (r == DialogResult.Yes && !Save()) { e.Cancel = true; return; }
            }
            sender.ReleaseAll();
            base.OnFormClosing(e);
        }
    }
}










