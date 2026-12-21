// Pulso Suite for x64 Windows. Framework 4.x, no network or elevation.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using Microsoft.Win32;

public class Asset {
    public string file { get; set; }
    public string sha256 { get; set; }
}

public class Instrument {
    public string name { get; set; }
    public string version { get; set; }
    public string windowsKey { get; set; }
    public string bundleSuffix { get; set; }
    public bool CanRemovePrevious { get { return Action == "Update" && !String.IsNullOrEmpty(bundleSuffix); } }
    public Dictionary<string, Asset> assets { get; set; }
    public string Installed, Folder, Action, ClapFolder;
    public bool Selected;

    string App { get { return Path.Combine(Setup.Programs, name); } }
    public bool Needed { get { return Action == "Install" || Action == "Repair" || Action == "Update"; } }

    IEnumerable<string> Files() {
        foreach (var id in new[]{name + bundleSuffix, name + "Multi" + bundleSuffix})
            yield return Path.Combine(Folder, id + ".vst3", @"Contents\x86_64-win", id + ".vst3");
        if (!String.IsNullOrEmpty(ClapFolder))
            foreach (var id in new[]{name, name + "Multi"}) yield return Path.Combine(ClapFolder, id + "-" + version + ".clap");
        yield return Path.Combine(App, name + ".exe");
        yield return Path.Combine(App, "SDL2.dll");
        yield return Path.Combine(App, "Uninstall.exe");
    }

    public void Inspect(string destination, bool repair) {
        using (var hive = RegistryKey.OpenBaseKey(RegistryHive.CurrentUser, RegistryView.Registry32))
        using (var key = hive.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\" + windowsKey)) {
            ClapFolder = key == null ? null : key.GetValue("CLAPDir") as string;
            Installed = key == null ? null : key.GetValue("DisplayVersion") as string;
            Folder = key == null ? destination : key.GetValue("VST3Dir") as string;
            if (key == null) { Action = "Install"; return; }
        }
        Version old;
        if (!Version.TryParse(Installed, out old) || String.IsNullOrWhiteSpace(Folder))
            throw new IOException("Check the individual " + name + " installation record.");
        int cmp = old.CompareTo(new Version(version));
        Action = cmp > 0 ? "Newer" : cmp < 0 ? "Update" :
            repair || Files().Any(f => !File.Exists(f) || new FileInfo(f).Length == 0) ? "Repair" : "Current";
    }

    public void Check() {
        if (String.IsNullOrWhiteSpace(Folder) || !Path.IsPathRooted(Folder) ||
            Folder.IndexOf('"') >= 0 || Path.GetFullPath(Folder) != Folder)
            throw new IOException("Choose an absolute VST3 folder.");
        if (Installed == null) {
            foreach (var file in new[]{Path.Combine(Folder, name + bundleSuffix + ".vst3"),
                                      Path.Combine(Folder, name + "Multi" + bundleSuffix + ".vst3"), App})
                if (Directory.Exists(file) || File.Exists(file))
                    throw new IOException("Unregistered item at " + file + ". Move it or select another folder.");
        }
        foreach (var file in Files())
            if (File.Exists(file))
                using (File.Open(file, FileMode.Open, FileAccess.ReadWrite, FileShare.None)) { }
    }

    public void Install(bool removePrevious) {
        var asset = assets["windows"];
        string temp = Path.Combine(Path.GetTempPath(), "Pulso-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(temp);
        var exe = Path.Combine(temp, asset.file);
        try {
            using (var input = Setup.Resource(asset.file))
            using (var output = new FileStream(exe, FileMode.CreateNew, FileAccess.Write))
                input.CopyTo(output);
            using (var file = File.OpenRead(exe))
            using (var hash = SHA256.Create()) {
                if (BitConverter.ToString(hash.ComputeHash(file)).Replace("-", "").ToLowerInvariant() != asset.sha256)
                    throw new IOException("Damaged installer for " + name);
                var cleanup = removePrevious && CanRemovePrevious ? "/REMOVEPREVIOUS " : "";
                var start = new ProcessStartInfo(exe, "/S " + cleanup + "/VST3DIR=\"" + Folder + "\"");
                start.UseShellExecute = false;
                start.WorkingDirectory = temp;
                using (var child = Process.Start(start)) {
                    child.WaitForExit();
                    if (child.ExitCode != 0) throw new IOException("Setup failed for " + name);
                }
            }
            var expected = Folder;
            Inspect(expected, false);
            if (Action != "Current" || !String.Equals(Folder, expected, StringComparison.OrdinalIgnoreCase))
                throw new IOException("Installation check failed for " + name);
        } finally {
            File.Delete(exe);
            Directory.Delete(temp);
        }
    }
}

public class Setup {
    public string version { get; set; }
    public Instrument[] instruments { get; set; }
    public static readonly string Programs = Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "Programs");
    const string Preferences = @"HKEY_CURRENT_USER\Software\Pulso\Suite";
    string folder = Path.Combine(Programs, @"Common\VST3");
    bool repair;
    bool removePrevious;
    string[] otherExclusions;

    public static Stream Resource(string name) {
        return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
    }

    void Apply(Action<string> progress) {
        var selected = instruments.Where(p => p.Selected && p.Needed).ToArray();
        foreach (var p in selected) p.Check();
        foreach (var p in selected) {
            progress(p.Action + "  ·  " + p.name);
            p.Install(removePrevious);
        }
        Registry.SetValue(Preferences, "Excluded", instruments.Where(p => !p.Selected)
            .Select(p => p.name).Concat(otherExclusions).ToArray(), RegistryValueKind.MultiString);
    }

    static Label Caption(string text, int width) {
        return new Label { Text = text, Width = width, Height = 29, TextAlign = ContentAlignment.MiddleLeft };
    }

    int Show() {
        Application.EnableVisualStyles();
        var form = new Form {
            Text = "Pulso Suite " + version, StartPosition = FormStartPosition.CenterScreen,
            Font = new Font("Segoe UI", 10), BackColor = Color.White,
            FormBorderStyle = FormBorderStyle.FixedDialog, MaximizeBox = false,
            AutoSize = true, AutoSizeMode = AutoSizeMode.GrowAndShrink, AutoScaleMode = AutoScaleMode.Dpi
        };
        var panel = new FlowLayoutPanel { AutoSize = true, WrapContents = false,
            FlowDirection = FlowDirection.TopDown, Padding = new Padding(20) };
        form.Controls.Add(panel);
        var title = Caption("PULSO    /    Instrument Suite", 515);
        title.Font = new Font("Segoe UI", 14, FontStyle.Bold);
        title.ForeColor = Color.FromArgb(145, 67, 30);
        panel.Controls.Add(title);
        panel.Controls.Add(Caption("Close your DAW before updating stereo, Multi and standalone apps.", 520));
        var header = new FlowLayoutPanel { AutoSize = true, WrapContents = false };
        foreach (var label in new[]{Caption("Instrument", 165), Caption("Installed", 105),
                                   Caption("Available", 105), Caption("Action", 100)})
            header.Controls.Add(label);
        panel.Controls.Add(header);
        foreach (var p in instruments) {
            var row = new FlowLayoutPanel { AutoSize = true, WrapContents = false };
            var box = new CheckBox { Text = p.name, Checked = p.Selected, Enabled = p.Needed,
                                     Width = 165, Height = 29 };
            box.CheckedChanged += delegate { p.Selected = box.Checked; };
            row.Controls.Add(box);
            row.Controls.Add(Caption(p.Installed ?? "—", 105));
            row.Controls.Add(Caption(p.version, 105));
            row.Controls.Add(Caption(p.Action, 100));
            panel.Controls.Add(row);
        }
        panel.Controls.Add(Caption("VST3 folder for new instruments  ·  Updates keep their folders", 515));
        var target = new FlowLayoutPanel { AutoSize = true, WrapContents = false };
        var path = new TextBox { Text = folder, Width = 395 };
        var browse = new Button { Text = "Browse…", Width = 105, Height = 30 };
        browse.Click += delegate {
            using (var picker = new FolderBrowserDialog { SelectedPath = path.Text })
                if (picker.ShowDialog(form) == DialogResult.OK) path.Text = picker.SelectedPath;
        };
        target.Controls.Add(path);
        target.Controls.Add(browse);
        panel.Controls.Add(target);
        var cleanup = new CheckBox { AutoSize = true, Checked = removePrevious,
            Text = "Remove previous VST3s on update (older projects may need them)" };
        if (instruments.Any(p => p.CanRemovePrevious)) panel.Controls.Add(cleanup);
        var bottom = new FlowLayoutPanel { AutoSize = true, WrapContents = false };
        var status = Caption("Rescan plug-ins after installation.", 315);
        var apply = new Button { Text = "Install and update", Width = 185, Height = 38,
            BackColor = Color.FromArgb(145, 67, 30), ForeColor = Color.White, FlatStyle = FlatStyle.Flat };
        bottom.Controls.Add(status);
        bottom.Controls.Add(apply);
        panel.Controls.Add(bottom);
        apply.Click += async delegate {
            try {
                panel.Enabled = false;
                form.ControlBox = false;
                folder = Path.GetFullPath(path.Text);
                removePrevious = cleanup.Checked;
                foreach (var p in instruments) p.Inspect(folder, repair);
                IProgress<string> progress = new Progress<string>(s => status.Text = s);
                await System.Threading.Tasks.Task.Run(() => Apply(progress.Report));
                MessageBox.Show(form, "Setup complete. Rescan VST3 and CLAP plug-ins in your DAW.", form.Text);
                form.DialogResult = DialogResult.OK;
            } catch (Exception error) {
                MessageBox.Show(form, error.Message, "Pulso setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
                form.DialogResult = DialogResult.Abort;
            }
        };
        return form.ShowDialog() == DialogResult.Abort ? 1 : 0;
    }

    [STAThread]
    static int Main(string[] args) {
        bool silent = args.Contains("--yes");
        try {
            Setup setup;
            using (var stream = new StreamReader(Resource("pulso-suite.json")))
                setup = new JavaScriptSerializer().Deserialize<Setup>(stream.ReadToEnd());
            var excluded = (string[])Registry.GetValue(Preferences, "Excluded", null) ?? new string[0];
            setup.otherExclusions = excluded.Except(setup.instruments.Select(p => p.name)).ToArray();
            string[] only = null;
            for (int i = 0; i < args.Length; i++) {
                switch (args[i]) {
                    case "--yes": break;
                    case "--only": only = args[++i].Split(','); break;
                    case "--repair": setup.repair = true; break;
                    case "--remove-previous": setup.removePrevious = true; break;
                    case "--vst3-dir": setup.folder = Path.GetFullPath(args[++i]); break;
                    default: throw new ArgumentException("Unknown option " + args[i]);
                }
            }
            if (only != null && only.Except(setup.instruments.Select(p => p.name)).Any())
                throw new ArgumentException("Unknown instrument");
            foreach (var p in setup.instruments) {
                p.Inspect(setup.folder, setup.repair);
                p.Selected = only == null ? !excluded.Contains(p.name) : only.Contains(p.name);
            }
            if (!silent) return setup.Show();
            setup.Apply(s => {});
            return 0;
        } catch (Exception error) {
            if (!silent) MessageBox.Show(error.Message, "Pulso setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
            else Console.Error.WriteLine(error);
            return 1;
        }
    }
}
