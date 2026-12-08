using System;
using System.Diagnostics;
using System.IO;

class Program
{
    static void Main()
    {
        // Get the exact folder where this .exe is located
        string exeFolder = AppDomain.CurrentDomain.BaseDirectory;
        string batPath = Path.Combine(exeFolder, "run_context.bat");

        if (!File.Exists(batPath))
        {
            Console.WriteLine("Could not find run_context.bat in: " + exeFolder);
            Console.ReadKey();
            return;
        }

        ProcessStartInfo psi = new ProcessStartInfo
        {
            FileName = "cmd.exe",
            Arguments = "/c \"" + batPath + "\"",
            WorkingDirectory = exeFolder,
            UseShellExecute = false
        };

        Process.Start(psi);
    }
}
