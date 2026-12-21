namespace DWGToPDF.App.Models;


public sealed class ConversionOptions
{
    public string OutputDirectory { get; set; } = "";

    public string OdaExecutable { get; set; } = "";

    public string PaperSize { get; set; } = "A4";

    public string Orientation { get; set; } = "Landscape";

    public bool DetectFrames { get; set; } = true;

    public bool ExportLayouts { get; set; } = true;

    public bool NormalizeFonts { get; set; } = true;

    public bool ConvertTcvn3 { get; set; } = true;

    public bool MergePages { get; set; } = true;

    public bool ExportColor { get; set; } = false;

    public bool PreserveLineweights { get; set; } = true;
}

