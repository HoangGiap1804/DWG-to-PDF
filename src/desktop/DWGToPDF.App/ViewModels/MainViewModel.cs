using System.Collections.ObjectModel;
using System.Diagnostics;
using System.IO;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DWGToPDF.App.Models;
using DWGToPDF.App.Services;

namespace DWGToPDF.App.ViewModels;

public partial class MainViewModel : ObservableObject
{
    private readonly IFileDialogService _dialogs;
    private readonly ISettingsService _settingsService;
    private readonly IPythonEngineService _engine;
    private CancellationTokenSource? _conversionCts;

    public ObservableCollection<ConversionItem> Items { get; } = [];
    public ObservableCollection<string> PaperSizes { get; } = ["A4", "A3", "A2", "A1", "A0"];
    public ObservableCollection<string> Orientations { get; } = ["Landscape", "Portrait"];

    [ObservableProperty] private ConversionItem? selectedItem;
    [ObservableProperty] private string outputDirectory;
    [ObservableProperty] private string selectedPaperSize = "A4";
    [ObservableProperty] private string selectedOrientation = "Landscape";
    [ObservableProperty] private bool detectFrames = true;
    [ObservableProperty] private bool exportLayouts = true;
    [ObservableProperty] private bool normalizeFonts = true;
    [ObservableProperty] private bool convertTcvn3 = true;
    [ObservableProperty] private bool mergePages = true;
    [ObservableProperty] private bool exportColor = false;
    [ObservableProperty] private bool preserveLineweights = true;
    [ObservableProperty] private bool isConverting;
    [ObservableProperty] private double progressPercent;
    [ObservableProperty] private string progressMessage = "Sẵn sàng chuyển đổi.";
    [ObservableProperty] private string statusMessage = "";

    public MainViewModel(
        IFileDialogService dialogs,
        ISettingsService settingsService,
        IPythonEngineService engine)
    {
        _dialogs = dialogs;
        _settingsService = settingsService;
        _engine = engine;
        var settings = settingsService.Load();
        outputDirectory = settings.OutputDirectory;
    }

    public bool IsQueueEmpty => Items.Count == 0;
    public string QueueSummary => $"{Items.Count} file trong hàng đợi";
    public bool CanConvert => Items.Count > 0 && !IsConverting &&
                              !string.IsNullOrWhiteSpace(OutputDirectory);
    public string ConvertButtonText => IsConverting ? "Đang chuyển đổi..." : "Bắt đầu chuyển đổi";

    partial void OnIsConvertingChanged(bool value)
    {
        OnPropertyChanged(nameof(CanConvert));
        OnPropertyChanged(nameof(ConvertButtonText));
        AddFilesCommand.NotifyCanExecuteChanged();
        AddFolderCommand.NotifyCanExecuteChanged();
        ConvertCommand.NotifyCanExecuteChanged();
    }

    partial void OnOutputDirectoryChanged(string value)
    {
        OnPropertyChanged(nameof(CanConvert));
        SaveSettings();
    }

    private void RefreshQueueProperties()
    {
        OnPropertyChanged(nameof(IsQueueEmpty));
        OnPropertyChanged(nameof(QueueSummary));
        OnPropertyChanged(nameof(CanConvert));
        ConvertCommand.NotifyCanExecuteChanged();
    }

    [RelayCommand(CanExecute = nameof(CanAddFiles))]
    private void AddFiles()
    {
        AddPaths(_dialogs.PickDwgFiles());
    }

    [RelayCommand(CanExecute = nameof(CanAddFiles))]
    private void AddFolder()
    {
        AddPaths(_dialogs.PickDwgFolder());
    }

    private bool CanAddFiles() => !IsConverting;

    public void AddDroppedFiles(IEnumerable<string> paths)
    {
        if (IsConverting) return;
        AddPaths(paths);
    }

    private void AddPaths(IEnumerable<string> paths)
    {
        var existing = Items.Select(x => x.InputPath).ToHashSet(StringComparer.OrdinalIgnoreCase);
        foreach (var path in paths.Where(File.Exists)
                     .Where(x => string.Equals(Path.GetExtension(x), ".dwg",
                         StringComparison.OrdinalIgnoreCase)))
        {
            if (existing.Add(path))
                Items.Add(new ConversionItem(path));
        }
        RefreshQueueProperties();
    }

    [RelayCommand]
    private void RemoveItem(ConversionItem? item)
    {
        if (IsConverting || item is null) return;
        Items.Remove(item);
        RefreshQueueProperties();
    }

    [RelayCommand]
    private void RemoveSelected()
    {
        if (SelectedItem is null || IsConverting) return;
        Items.Remove(SelectedItem);
        SelectedItem = null;
        RefreshQueueProperties();
    }

    [RelayCommand]
    private void ClearQueue()
    {
        if (IsConverting) return;
        Items.Clear();
        RefreshQueueProperties();
    }

    [RelayCommand]
    private void BrowseOutput()
    {
        var folder = _dialogs.PickFolder(OutputDirectory);
        if (!string.IsNullOrWhiteSpace(folder))
            OutputDirectory = folder;
    }

    [RelayCommand]
    private async Task ConvertAsync()
    {
        if (!CanConvert) return;

        if (!Directory.Exists(OutputDirectory))
            Directory.CreateDirectory(OutputDirectory);

        IsConverting = true;
        ProgressPercent = 0;
        StatusMessage = "";
        _conversionCts = new CancellationTokenSource();

        foreach (var item in Items)
        {
            item.StatusText = "Đang chờ";
            item.Progress = 0;
            item.ErrorMessage = null;
        }

        try
        {
            var request = new EngineRequest
            {
                Inputs = Items.Select(x => x.InputPath).ToList(),

                OutputDirectory = OutputDirectory,

                OdaExecutable =
                    @"C:\Program Files\ODA\ODAFileConverter 27.11.0\ODAFileConverter.exe",

                Options = new ConversionOptions
                {
                    OutputDirectory = OutputDirectory,
                    PaperSize = SelectedPaperSize,
                    Orientation = SelectedOrientation,
                    DetectFrames = DetectFrames,
                    ExportLayouts = ExportLayouts,
                    NormalizeFonts = NormalizeFonts,
                    ConvertTcvn3 = ConvertTcvn3,
                    MergePages = MergePages,
                    ExportColor = ExportColor,
                    PreserveLineweights = PreserveLineweights
                }
            };

            var progress = new Progress<EngineEvent>(HandleEngineEvent);
            var results = await _engine.ConvertAsync(request, progress, _conversionCts.Token);

            foreach (var result in results)
            {
                var item = Items.FirstOrDefault(x =>
                    string.Equals(x.InputPath, result.Input, StringComparison.OrdinalIgnoreCase));
                if (item is null) continue;

                item.OutputPath = result.Output;
                item.StatusText = result.Success ? $"Hoàn tất · {result.PageCount} trang" : "Thất bại";
                item.Progress = result.Success ? 100 : item.Progress;
                item.ErrorMessage = result.Message;
            }

            var succeeded = results.Count(x => x.Success);
            ProgressPercent = Items.Count == 0 ? 0 : 100.0 * succeeded / Items.Count;
            ProgressMessage = $"Hoàn tất: {succeeded}/{Items.Count} file thành công.";
            StatusMessage = succeeded == results.Count ? "Chuyển đổi hoàn tất." : "Một số file không thể chuyển đổi.";
        }
        catch (OperationCanceledException)
        {
            ProgressMessage = "Đã hủy chuyển đổi.";
            StatusMessage = "Quá trình chuyển đổi đã bị hủy.";
            foreach (var item in Items.Where(x => x.StatusText == "Đang xử lý"))
                item.StatusText = "Đã hủy";
        }
        catch (Exception ex)
        {
            ProgressMessage = "Có lỗi xảy ra.";
            StatusMessage = ex.Message;
            System.Windows.MessageBox.Show(ex.Message, "Lỗi chuyển đổi",
                System.Windows.MessageBoxButton.OK, System.Windows.MessageBoxImage.Error);
        }
        finally
        {
            IsConverting = false;
            _conversionCts.Dispose();
            _conversionCts = null;
        }
    }

    private void HandleEngineEvent(EngineEvent evt)
    {
        if (evt.Type == "progress")
        {
            var item = Items.FirstOrDefault(x =>
                string.Equals(x.InputPath, evt.Input, StringComparison.OrdinalIgnoreCase));
            if (item is not null)
            {
                item.StatusText = "Đang xử lý";
                item.Progress = Math.Clamp(evt.Percent ?? 0, 0, 100);
            }

            if (!string.IsNullOrWhiteSpace(evt.Message))
                ProgressMessage = evt.Message;

            var total = Items.Count == 0 ? 1 : Items.Count;
            var completedWeight = Items.Sum(x => x.Progress);
            ProgressPercent = Math.Clamp(completedWeight / total, 0, 100);
        }
        else if (evt.Type == "log" && !string.IsNullOrWhiteSpace(evt.Message))
        {
            ProgressMessage = evt.Message;
        }
        else if (evt.Type == "error")
        {
            StatusMessage = evt.Message ?? "Python Engine báo lỗi.";
        }
    }

    [RelayCommand]
    private void Cancel()
    {
        _conversionCts?.Cancel();
        ProgressMessage = "Đang yêu cầu hủy...";
    }

    [RelayCommand]
    private void OpenOutput()
    {
        if (!Directory.Exists(OutputDirectory))
        {
            Directory.CreateDirectory(OutputDirectory);
        }

        Process.Start(new ProcessStartInfo
        {
            FileName = OutputDirectory,
            UseShellExecute = true
        });
    }

    private void SaveSettings()
    {
        _settingsService.Save(new AppSettings { OutputDirectory = OutputDirectory });
    }
}
