using DWGToPDF.App.Models;

namespace DWGToPDF.App.Services;

public interface ISettingsService
{
    AppSettings Load();
    void Save(AppSettings settings);
}
