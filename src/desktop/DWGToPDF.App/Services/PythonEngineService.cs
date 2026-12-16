
using System.Diagnostics;
using System.Text;
using System.Text.Json;
using DWGToPDF.App.Models;

namespace DWGToPDF.App.Services;

public sealed class PythonEngineService : IPythonEngineService
{
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
        PropertyNamingPolicy = JsonNamingPolicy.CamelCase
    };

    private readonly ISettingsService _settings;

    public PythonEngineService(ISettingsService settings)
    {
        _settings = settings;
    }

    public async Task<IReadOnlyList<EngineFileResult>> ConvertAsync(
        EngineRequest request,
        IProgress<EngineEvent>? progress,
        CancellationToken cancellationToken)
    {
        var executable = ResolveEnginePath();

        if (!File.Exists(executable))
            throw new FileNotFoundException(
                $"Không tìm thấy Python Engine: {executable}");

        var tempRequest = Path.Combine(
            Path.GetTempPath(),
            $"dwg-pdf-{Guid.NewGuid():N}.json");

        try
        {
            var json = JsonSerializer.Serialize(request, JsonOptions);

            await File.WriteAllTextAsync(
                tempRequest,
                json,
                new UTF8Encoding(false),
                cancellationToken);

            var startInfo = new ProcessStartInfo
            {
                FileName = executable,
                WorkingDirectory = Path.GetDirectoryName(executable)!,
                UseShellExecute = false,
                CreateNoWindow = true,
                RedirectStandardOutput = true,
                RedirectStandardError = true,
                StandardOutputEncoding = Encoding.UTF8,
                StandardErrorEncoding = Encoding.UTF8
            };

            startInfo.ArgumentList.Add("--request-file");
            startInfo.ArgumentList.Add(tempRequest);

            using var process = new Process
            {
                StartInfo = startInfo
            };

            if (!process.Start())
                throw new InvalidOperationException(
                    "Không thể khởi chạy Python Engine.");

            var stderrTask = process.StandardError.ReadToEndAsync();
            var results = new List<EngineFileResult>();

            try
            {
                while (await process.StandardOutput.ReadLineAsync(
                           cancellationToken) is { } line)
                {
                    if (string.IsNullOrWhiteSpace(line))
                        continue;

                    EngineEvent? evt;

                    try
                    {
                        evt = JsonSerializer.Deserialize<EngineEvent>(
                            line, JsonOptions);
                    }
                    catch (JsonException)
                    {
                        progress?.Report(new EngineEvent
                        {
                            Type = "log",
                            Message = line
                        });

                        continue;
                    }

                    if (evt is null)
                        continue;

                    progress?.Report(evt);

                    if (evt.Type == "result" && evt.Results is not null)
                        results.AddRange(evt.Results);
                }

                await process.WaitForExitAsync(cancellationToken);

                var stderr = await stderrTask;

                if (process.ExitCode != 0)
                {
                    throw new InvalidOperationException(
                        string.IsNullOrWhiteSpace(stderr)
                            ? $"Python Engine exit code: {process.ExitCode}"
                            : stderr.Trim());
                }

                return results;
            }
            catch (OperationCanceledException)
            {
                if (!process.HasExited)
                    process.Kill(entireProcessTree: true);

                await process.WaitForExitAsync();
                await stderrTask;

                throw;
            }
        }
        finally
        {
            try
            {
                File.Delete(tempRequest);
            }
            catch
            {
                // Best effort cleanup.
            }
        }
    }

    private string ResolveEnginePath()
    {
        var configured = _settings.Load().EngineExecutable;

        return Path.GetFullPath(
            Path.IsPathRooted(configured)
                ? configured
                : Path.Combine(AppContext.BaseDirectory, configured));
    }
}
