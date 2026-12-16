
namespace DWGToPDF.App;

public partial class MainWindow : System.Windows.Window
{
    public MainWindow()
    {
        InitializeComponent();

        AllowDrop = true;
        PreviewDragOver += OnPreviewDragOver;
        PreviewDrop += OnPreviewDrop;
    }

    private void OnPreviewDragOver(
        object sender,
        System.Windows.DragEventArgs e)
    {
        e.Effects = e.Data.GetDataPresent(
            System.Windows.DataFormats.FileDrop)
            ? System.Windows.DragDropEffects.Copy
            : System.Windows.DragDropEffects.None;

        e.Handled = true;
    }

    private void OnPreviewDrop(
        object sender,
        System.Windows.DragEventArgs e)
    {
        if (e.Data.GetData(System.Windows.DataFormats.FileDrop)
            is string[] paths &&
            DataContext is ViewModels.MainViewModel vm)
        {
            vm.AddDroppedFiles(paths);
        }
    }
}
