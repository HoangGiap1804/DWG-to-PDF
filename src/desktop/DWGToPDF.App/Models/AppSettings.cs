namespace DWGToPDF.App.Models;

public sealed class AppSettings
{
    public string EngineExecutable { get; set; } = "engine/dwg-to-pdf.exe";
    public string OutputDirectory { get; set; } =
        Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "DWGToPDF");
}
