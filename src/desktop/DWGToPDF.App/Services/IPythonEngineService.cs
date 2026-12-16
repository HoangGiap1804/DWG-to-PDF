using DWGToPDF.App.Models;

namespace DWGToPDF.App.Services;

public interface IPythonEngineService
{
    Task<IReadOnlyList<EngineFileResult>> ConvertAsync(
        EngineRequest request,
        IProgress<EngineEvent>? progress,
        CancellationToken cancellationToken);
}
