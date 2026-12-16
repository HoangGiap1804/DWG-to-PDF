using CommunityToolkit.Mvvm.ComponentModel;
using System.IO;

namespace DWGToPDF.App.Models;

public partial class ConversionItem : ObservableObject
{
    public ConversionItem(string inputPath)
    {
        InputPath = inputPath;
        FileName = Path.GetFileName(inputPath);
        FileSizeText = FormatSize(new FileInfo(inputPath).Length);
    }

    public string InputPath { get; }
    public string FileName { get; }
    public string FileSizeText { get; }

    [ObservableProperty]
    private string statusText = "Chờ xử lý";

    [ObservableProperty]
    private double progress;

    [ObservableProperty]
    private string? outputPath;

    [ObservableProperty]
    private string? errorMessage;

    private static string FormatSize(long bytes)
    {
        string[] units = ["B", "KB", "MB", "GB"];
        double size = bytes;
        var unit = 0;
        while (size >= 1024 && unit < units.Length - 1)
        {
            size /= 1024;
            unit++;
        }
        return $"{size:0.##} {units[unit]}";
    }
}
