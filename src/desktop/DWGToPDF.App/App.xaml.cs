
using Microsoft.Extensions.DependencyInjection;
using DWGToPDF.App.Services;
using DWGToPDF.App.ViewModels;

namespace DWGToPDF.App;

public partial class App : System.Windows.Application
{
    public static ServiceProvider Services { get; private set; } = null!;

    protected override void OnStartup(System.Windows.StartupEventArgs e)
    {
        base.OnStartup(e);

        var services = new ServiceCollection();

        services.AddSingleton<IFileDialogService, FileDialogService>();
        services.AddSingleton<ISettingsService, JsonSettingsService>();
        services.AddSingleton<IPythonEngineService, PythonEngineService>();
        services.AddSingleton<MainViewModel>();

        Services = services.BuildServiceProvider();

        var window = new MainWindow
        {
            DataContext = Services.GetRequiredService<MainViewModel>()
        };

        window.Show();
    }

    protected override void OnExit(System.Windows.ExitEventArgs e)
    {
        Services?.Dispose();
        base.OnExit(e);
    }
}
