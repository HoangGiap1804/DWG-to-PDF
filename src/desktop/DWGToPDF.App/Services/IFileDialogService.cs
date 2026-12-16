namespace DWGToPDF.App.Services;

public interface IFileDialogService
{
    IReadOnlyList<string> PickDwgFiles();
    IReadOnlyList<string> PickDwgFolder();
    string? PickFolder(string? initialDirectory = null);
}
