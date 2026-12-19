using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Windows.Forms;

internal static class AdLifeSetup
{
    const string Magic = "ADLIFE01";
    const uint WmSettingChange = 0x001A;
    const uint SmtoAbortIfHung = 0x0002;

    [DllImport("user32.dll", SetLastError = true, CharSet = CharSet.Auto)]
    static extern IntPtr SendMessageTimeout(
        IntPtr hWnd, uint msg, UIntPtr wParam, string lParam,
        uint flags, uint timeout, out UIntPtr result);

    [STAThread]
    static int Main(string[] args)
    {
        bool silent = Has(args, "/S");
        bool noPath = Has(args, "/NoPath");
        bool noShortcut = Has(args, "/NoShortcut");
        string destArg = Value(args, "/D=");
        try
        {
            if (Has(args, "/uninstall"))
            {
                Uninstall(silent);
                return 0;
            }
            string dest = string.IsNullOrEmpty(destArg)
                ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "AdLife")
                : destArg;
            Install(dest, !noPath, !noShortcut, silent);
            return 0;
        }
        catch (Exception error)
        {
            Log(error.ToString());
            if (!silent)
            {
                MessageBox.Show(error.Message, "AdLife Lab Setup", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
            return 1;
        }
    }

    static void Install(string dest, bool addPath, bool shortcut, bool silent)
    {
        string self = Assembly.GetExecutingAssembly().Location;
        string zipPath = ExtractPayload(self);
        string staging = Path.Combine(Path.GetTempPath(), "adlife-setup-" + Guid.NewGuid().ToString("N"));
        ZipFile.ExtractToDirectory(zipPath, staging);
        if (Directory.Exists(dest))
        {
            Directory.Delete(dest, true);
        }
        Directory.CreateDirectory(Path.GetDirectoryName(dest));
        Directory.Move(staging, dest);
        string launcher = Path.Combine(dest, "bin", "adlife.cmd");
        if (!File.Exists(launcher))
        {
            throw new InvalidDataException("The payload has no adlife command.");
        }
        if (addPath)
        {
            AddToUserPath(Path.Combine(dest, "bin"));
        }
        if (shortcut)
        {
            CreateShortcut(launcher);
        }
        WriteUninstall(dest);
        string doctor = RunDoctor(launcher);
        if (doctor.IndexOf("\"all_ok\": true", StringComparison.OrdinalIgnoreCase) < 0
            && doctor.IndexOf("\"all_ok\":true", StringComparison.OrdinalIgnoreCase) < 0)
        {
            try { Directory.Delete(dest, true); } catch (IOException) { }
            throw new InvalidOperationException(FailedChecks(doctor));
        }
        Log("installed " + dest);
        if (!silent)
        {
            MessageBox.Show(
                "AdLife Lab is installed.\n\nOpen a new terminal and run:\n  adlife doctor --offline\n  adlife app",
                "AdLife Lab Setup",
                MessageBoxButtons.OK,
                MessageBoxIcon.Information);
        }
    }

    static string ExtractPayload(string self)
    {
        byte[] blob = File.ReadAllBytes(self);
        if (blob.Length < 24)
        {
            throw new InvalidDataException("This setup file has no AdLife payload.");
        }
        int footer = blob.Length - 24;
        ulong offset = BitConverter.ToUInt64(blob, footer);
        ulong length = BitConverter.ToUInt64(blob, footer + 8);
        string magic = Encoding.ASCII.GetString(blob, footer + 16, 8);
        if (magic != Magic)
        {
            throw new InvalidDataException("This setup file has no AdLife payload.");
        }
        long end = (long)offset + (long)length;
        if (end > footer || blob[offset] != (byte)'P' || blob[offset + 1] != (byte)'K')
        {
            throw new InvalidDataException("The AdLife payload is corrupt.");
        }
        string zipPath = Path.Combine(Path.GetTempPath(), "adlife-payload-" + Guid.NewGuid().ToString("N") + ".zip");
        using (var input = new FileStream(self, FileMode.Open, FileAccess.Read, FileShare.Read))
        using (var output = new FileStream(zipPath, FileMode.Create, FileAccess.Write))
        {
            input.Seek((long)offset, SeekOrigin.Begin);
            byte[] buffer = new byte[1024 * 1024];
            long left = (long)length;
            while (left > 0)
            {
                int n = input.Read(buffer, 0, (int)Math.Min(buffer.Length, left));
                if (n <= 0)
                {
                    throw new EndOfStreamException("The AdLife payload ended early.");
                }
                output.Write(buffer, 0, n);
                left -= n;
            }
        }
        return zipPath;
    }

    static string FailedChecks(string doctor)
    {
        var failed = new System.Collections.Generic.List<string>();
        int cursor = 0;
        while (true)
        {
            int nameAt = doctor.IndexOf("\"name\":", cursor, StringComparison.Ordinal);
            if (nameAt < 0)
            {
                break;
            }
            int okAt = doctor.IndexOf("\"ok\":", nameAt, StringComparison.Ordinal);
            if (okAt < 0)
            {
                break;
            }
            string tail = doctor.Substring(okAt + 5).TrimStart();
            if (tail.StartsWith("false", StringComparison.OrdinalIgnoreCase))
            {
                int quote = doctor.IndexOf('"', nameAt + 7);
                int end = quote < 0 ? -1 : doctor.IndexOf('"', quote + 1);
                if (quote >= 0 && end > quote)
                {
                    failed.Add(doctor.Substring(quote + 1, end - quote - 1));
                }
            }
            cursor = okAt + 5;
        }
        if (failed.Count == 0)
        {
            return "AdLife did not pass its install check.";
        }
        return "AdLife did not pass: " + string.Join(", ", failed.ToArray()) + ".";
    }

    static string RunDoctor(string launcher)
    {
        var start = new ProcessStartInfo
        {
            FileName = "cmd.exe",
            Arguments = "/c \"\"" + launcher + "\" --format json doctor --offline\"",
            UseShellExecute = false,
            RedirectStandardOutput = true,
            RedirectStandardError = true,
            CreateNoWindow = true,
            WorkingDirectory = Path.GetTempPath(),
        };
        start.EnvironmentVariables["PYTHONUTF8"] = "1";
        start.EnvironmentVariables["PYTHONIOENCODING"] = "utf-8";
        using (var process = Process.Start(start))
        {
            string stdout = process.StandardOutput.ReadToEnd();
            string stderr = process.StandardError.ReadToEnd();
            process.WaitForExit();
            if (process.ExitCode != 0)
            {
                throw new InvalidOperationException("adlife doctor failed.\n" + stderr + stdout);
            }
            return stdout;
        }
    }

    static void AddToUserPath(string bin)
    {
        string current = Environment.GetEnvironmentVariable("Path", EnvironmentVariableTarget.User) ?? "";
        foreach (string part in current.Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries))
        {
            if (string.Equals(part.Trim(), bin, StringComparison.OrdinalIgnoreCase))
            {
                return;
            }
        }
        string next = string.IsNullOrEmpty(current) ? bin : current.TrimEnd(';') + ";" + bin;
        Environment.SetEnvironmentVariable("Path", next, EnvironmentVariableTarget.User);
        UIntPtr unused;
        SendMessageTimeout(new IntPtr(0xffff), WmSettingChange, UIntPtr.Zero, "Environment", SmtoAbortIfHung, 1000, out unused);
    }

    static void CreateShortcut(string launcher)
    {
        string programs = Environment.GetFolderPath(Environment.SpecialFolder.Programs);
        string link = Path.Combine(programs, "AdLife Lab.lnk");
        Type shellType = Type.GetTypeFromProgID("WScript.Shell");
        object shell = Activator.CreateInstance(shellType);
        object shortcut = shellType.InvokeMember("CreateShortcut", BindingFlagsInvoke, null, shell, new object[] { link });
        Type linkType = shortcut.GetType();
        linkType.InvokeMember("TargetPath", BindingFlagsSet, null, shortcut, new object[] { "cmd.exe" });
        linkType.InvokeMember("Arguments", BindingFlagsSet, null, shortcut, new object[] { "/k \"" + launcher + "\" app" });
        linkType.InvokeMember("WorkingDirectory", BindingFlagsSet, null, shortcut, new object[] { Environment.GetFolderPath(Environment.SpecialFolder.UserProfile) });
        linkType.InvokeMember("Description", BindingFlagsSet, null, shortcut, new object[] { "AdLife Lab" });
        linkType.InvokeMember("Save", BindingFlagsInvoke, null, shortcut, null);
    }

    const System.Reflection.BindingFlags BindingFlagsInvoke =
        System.Reflection.BindingFlags.InvokeMethod | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance;
    const System.Reflection.BindingFlags BindingFlagsSet =
        System.Reflection.BindingFlags.SetProperty | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance;

    static void WriteUninstall(string dest)
    {
        string version = "0.1.0";
        string versionFile = Path.Combine(dest, "VERSION");
        if (File.Exists(versionFile))
        {
            version = File.ReadAllText(versionFile).Trim();
        }
        string key = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\AdLifeLab";
        using (var uninstall = Microsoft.Win32.Registry.CurrentUser.CreateSubKey(key))
        {
            uninstall.SetValue("DisplayName", "AdLife Lab");
            uninstall.SetValue("DisplayVersion", version);
            uninstall.SetValue("Publisher", "AdLife");
            uninstall.SetValue("InstallLocation", dest);
            uninstall.SetValue("NoModify", 1, Microsoft.Win32.RegistryValueKind.DWord);
            uninstall.SetValue("NoRepair", 1, Microsoft.Win32.RegistryValueKind.DWord);
            uninstall.SetValue("UninstallString", "cmd.exe /c \"" + Path.Combine(dest, "uninstall.cmd") + "\"");
        }
        File.WriteAllText(Path.Combine(dest, "uninstall.cmd"), UninstallScript(dest), Encoding.ASCII);
    }

    static string UninstallScript(string dest)
    {
        return
            "@echo off\r\n" +
            "powershell -NoProfile -Command \"" +
            "$bin='" + dest.Replace("\\", "\\\\") + "\\bin'; " +
            "$p=[Environment]::GetEnvironmentVariable('Path','User'); " +
            "if ($p) { $n=($p -split ';' | Where-Object { $_ -and ($_.Trim() -ne $bin) }) -join ';'; " +
            "[Environment]::SetEnvironmentVariable('Path',$n,'User') }\"\r\n" +
            "del /f /q \"%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\AdLife Lab.lnk\" 2>nul\r\n" +
            "reg delete \"HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\AdLifeLab\" /f >nul\r\n" +
            "start \"\" cmd /c \"timeout /t 2 >nul & rmdir /s /q \\\"" + dest + "\\\"\"\r\n";
    }

    static void Uninstall(bool silent)
    {
        string key = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\AdLifeLab";
        using (var uninstall = Microsoft.Win32.Registry.CurrentUser.OpenSubKey(key))
        {
            if (uninstall == null)
            {
                if (!silent)
                {
                    MessageBox.Show("AdLife Lab is not installed.", "AdLife Lab Setup");
                }
                return;
            }
            string dest = uninstall.GetValue("InstallLocation") as string;
            if (!string.IsNullOrEmpty(dest))
            {
                string script = Path.Combine(dest, "uninstall.cmd");
                if (File.Exists(script))
                {
                    Process.Start(new ProcessStartInfo
                    {
                        FileName = "cmd.exe",
                        Arguments = "/c \"" + script + "\"",
                        UseShellExecute = false,
                        CreateNoWindow = true,
                    });
                }
            }
        }
    }

    static bool Has(string[] args, string flag)
    {
        foreach (string arg in args)
        {
            if (string.Equals(arg, flag, StringComparison.OrdinalIgnoreCase))
            {
                return true;
            }
        }
        return false;
    }

    static string Value(string[] args, string prefix)
    {
        foreach (string arg in args)
        {
            if (arg.StartsWith(prefix, StringComparison.OrdinalIgnoreCase))
            {
                return arg.Substring(prefix.Length);
            }
        }
        return "";
    }

    static void Log(string message)
    {
        try
        {
            File.AppendAllText(Path.Combine(Path.GetTempPath(), "adlife-setup.log"), message + Environment.NewLine);
        }
        catch (IOException)
        {
        }
    }
}
