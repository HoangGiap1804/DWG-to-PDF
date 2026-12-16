using Microsoft.Win32;
using System.Windows;

namespace DWGToPDF.App.Services;

public sealed class FileDialogService : IFileDialogService
{
    public IReadOnlyList<string> PickDwgFiles()
    {
        var dialog = new Microsoft.Win32.OpenFileDialog
        {
            Title = "Chọn bản vẽ DWG",
            Filter = "AutoCAD Drawing (*.dwg)|*.dwg",
            Multiselect = true,
            CheckFileExists = true
        };
        return dialog.ShowDialog() == true ? dialog.FileNames : [];
    }

    public IReadOnlyList<string> PickDwgFolder()
    {
        var folder = PickFolder();
        if (string.IsNullOrWhiteSpace(folder) || !Directory.Exists(folder))
            return [];

        return Directory.EnumerateFiles(folder, "*.dwg", SearchOption.TopDirectoryOnly)
            .OrderBy(x => x, StringComparer.OrdinalIgnoreCase)
            .ToArray();
    }

    public string? PickFolder(string? initialDirectory = null)
    {
        using var dialog = new System.Windows.Forms.FolderBrowserDialog
        {
            Description = "Chọn thư mục",
            UseDescriptionForTitle = true,
            SelectedPath = Directory.Exists(initialDirectory) ? initialDirectory! : ""
        };

        return dialog.ShowDialog() == System.Windows.Forms.DialogResult.OK
            ? dialog.SelectedPath
            : null;
    }
}
