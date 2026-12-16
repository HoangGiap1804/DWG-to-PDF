namespace DWGToPDF.App.Models;

public sealed class EngineRequest
{
    public string RequestId { get; set; } = Guid.NewGuid().ToString("N");
    public string Command { get; set; } = "convert";
    public List<string> Inputs { get; set; } = [];
    public string OutputDirectory { get; set; } = "";
    public string OdaExecutable { get; set; } =
        @"C:\Program Files\ODA\ODAFileConverter 27.11.0\ODAFileConverter.exe";

    public ConversionOptions Options { get; set; } = new();
}

public class EngineEvent
{
    public string Type { get; set; } = "";

    public string? Input { get; set; }

    public double? Percent { get; set; }

    public string? Message { get; set; }

    public List<EngineFileResult>? Results { get; set; }
}

public class EngineFileResult
{
    public string Input { get; set; } = "";

    public string Output { get; set; } = "";

    public bool Success { get; set; }

    public int PageCount { get; set; }

    public string? Message { get; set; }
}

public sealed class EngineError
{
    public string? Code { get; set; }
    public string? Message { get; set; }
}
