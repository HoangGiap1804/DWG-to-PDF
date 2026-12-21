
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
import traceback
from pathlib import Path
from typing import Any

from dwg_to_pdf import dwg_to_dxf, dxf_to_pdf
from dwg_to_pdf.converter import (
    configure_ezdxf_fonts,
    resolve_oda_path,
)


# ============================================================
# JSON OUTPUT
# ============================================================

def emit(event: dict[str, Any]) -> None:
    """Write one JSON event to stdout for the C# application."""
    print(
        json.dumps(event, ensure_ascii=False),
        flush=True,
    )


def emit_progress(
    input_file: str,
    percent: float,
    message: str,
) -> None:
    emit({
        "type": "progress",
        "input": input_file,
        "percent": percent,
        "message": message,
    })


def emit_result(
    input_file: str,
    output_file: str,
    success: bool,
    page_count: int = 0,
    message: str = "",
) -> None:
    emit({
        "type": "result",
        "results": [
            {
                "input": input_file,
                "output": output_file,
                "success": success,
                "pageCount": page_count,
                "message": message,
            }
        ],
    })


# ============================================================
# REQUEST HELPERS
# ============================================================

def get_option(
    options: dict[str, Any],
    name: str,
    default: Any = None,
) -> Any:
    """Read a JSON option without depending on property casing."""
    for key, value in options.items():
        if key.lower() == name.lower():
            return value

    return default


def load_request(request_file: str) -> dict[str, Any]:
    path = Path(request_file).expanduser().resolve()

    if not path.is_file():
        raise FileNotFoundError(
            f"Request file not found: {path}"
        )

    with path.open("r", encoding="utf-8-sig") as file:
        request = json.load(file)

    if not isinstance(request, dict):
        raise ValueError("Request JSON must be an object.")

    return request


def resolve_request_oda(
    request: dict[str, Any],
    options: dict[str, Any],
):
    """Resolve ODA path from request, options or environment."""
    oda_path = (
        get_option(options, "OdaExecutable")
        or get_option(options, "OdaPath")
        or request.get("odaExecutable")
        or os.environ.get("ODA_FILE_CONVERTER")
    )

    if not oda_path:
        raise ValueError(
            "ODAFileConverter path is missing. "
            "Set Options.OdaExecutable in EngineRequest "
            "or environment variable ODA_FILE_CONVERTER."
        )

    return resolve_oda_path(oda_path)


# ============================================================
# SINGLE FILE CONVERSION
# ============================================================

def convert_one(
    input_file: str,
    output_dir: str,
    oda_path: Path,
    index: int,
    total: int,
    export_color: bool = False,
    preserve_lineweights: bool = True,
) -> dict[str, Any]:

    source = Path(input_file).expanduser().resolve()
    destination_dir = Path(output_dir).expanduser().resolve()

    output_file = destination_dir / f"{source.stem}.pdf"

    started = time.perf_counter()

    try:
        if not source.is_file():
            raise FileNotFoundError(
                f"DWG file not found: {source}"
            )

        if source.suffix.lower() != ".dwg":
            raise ValueError(
                f"Input must be a .dwg file: {source}"
            )

        destination_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        emit_progress(
            str(source),
            5,
            f"[{index}/{total}] Starting conversion",
        )

        configure_ezdxf_fonts()

        with tempfile.TemporaryDirectory(
            prefix="dwg_to_pdf_"
        ) as temp:

            temp_dir = Path(temp)
            dxf_dir = temp_dir / "output"

            # ------------------------------------------------
            # DWG -> DXF
            # ------------------------------------------------

            emit_progress(
                str(source),
                25,
                "Converting DWG to DXF",
            )

            stage = time.perf_counter()

            dxf_file = dwg_to_dxf(
                source,
                dxf_dir,
                oda_path,
            )

            dxf_seconds = time.perf_counter() - stage

            emit({
                "type": "log",
                "input": str(source),
                "message": (
                    f"DWG to DXF completed in "
                    f"{dxf_seconds:.2f}s"
                ),
            })

            # ------------------------------------------------
            # DXF -> PDF
            # ------------------------------------------------

            emit_progress(
                str(source),
                55,
                "Rendering PDF",
            )

            stage = time.perf_counter()

            page_count = dxf_to_pdf(
                dxf_file,
                output_file,
                export_color=export_color,
                preserve_lineweights=preserve_lineweights,
            )

            render_seconds = time.perf_counter() - stage

        elapsed = time.perf_counter() - started

        emit_progress(
            str(source),
            100,
            "Conversion completed",
        )

        return {
            "input": str(source),
            "output": str(output_file),
            "success": True,
            "pageCount": page_count,
            "message": (
                f"Completed in {elapsed:.2f}s "
                f"(render: {render_seconds:.2f}s)"
            ),
        }

    except Exception as exc:
        elapsed = time.perf_counter() - started

        return {
            "input": str(source),
            "output": "",
            "success": False,
            "pageCount": 0,
            "message": (
                f"{exc} "
                f"(elapsed: {elapsed:.2f}s)"
            ),
        }


# ============================================================
# BATCH CONVERSION
# ============================================================

def convert_request(
    request: dict[str, Any],
) -> int:

    command = request.get("command", "convert")

    if str(command).lower() != "convert":
        raise ValueError(
            f"Unsupported command: {command}"
        )

    inputs = request.get("inputs", [])

    if not isinstance(inputs, list) or not inputs:
        raise ValueError(
            "Request must contain at least one input DWG file."
        )

    options = request.get("options") or {}

    if not isinstance(options, dict):
        raise ValueError("Options must be a JSON object.")

    output_dir = (
        request.get("outputDirectory")
        or get_option(options, "OutputDirectory")
    )

    if not output_dir:
        raise ValueError(
            "OutputDirectory is required."
        )

    request_id = request.get("requestId", "")

    emit({
        "type": "log",
        "message": f"Request started: {request_id}",
    })

    # --------------------------------------------------------
    # Resolve ODA
    # --------------------------------------------------------

    try:
        oda_path = resolve_request_oda(
            request,
            options,
        )

    except Exception as exc:
        for input_file in inputs:
            emit_result(
                str(input_file),
                "",
                False,
                message=str(exc),
            )

        return 0

    # --------------------------------------------------------
    # Prepare output directory
    # --------------------------------------------------------

    destination = Path(output_dir).expanduser().resolve()

    destination.mkdir(
        parents=True,
        exist_ok=True,
    )

    total = len(inputs)
    successful = 0
    failed = 0

    export_color = bool(get_option(options, "ExportColor", False))
    preserve_lineweights = bool(get_option(options, "PreserveLineweights", True))

    emit({
        "type": "log",
        "message": f"Found {total} input file(s).",
    })

    # --------------------------------------------------------
    # Convert each file
    # --------------------------------------------------------

    for index, input_file in enumerate(inputs, start=1):

        result = convert_one(
            input_file=str(input_file),
            output_dir=str(destination),
            oda_path=oda_path,
            index=index,
            total=total,
            export_color=export_color,
            preserve_lineweights=preserve_lineweights,
        )

        if result["success"]:
            successful += 1
        else:
            failed += 1

        # Match C# EngineEvent.Results exactly.
        emit({
            "type": "result",
            "input": result["input"],
            "results": [result],
        })

        emit({
            "type": "log",
            "message": (
                f"[{index}/{total}] "
                f"{'SUCCESS' if result['success'] else 'FAILED'}: "
                f"{result['input']}"
            ),
        })

    # --------------------------------------------------------
    # Batch summary
    # --------------------------------------------------------

    emit({
        "type": "progress",
        "percent": 100,
        "message": (
            f"Batch completed: "
            f"{successful} succeeded, "
            f"{failed} failed."
        ),
    })

    emit({
        "type": "log",
        "message": (
            f"Request {request_id} completed. "
            f"Success: {successful}, Failed: {failed}."
        ),
    })

    # Return zero for a valid batch request, even if
    # individual files failed. Their errors are in Results.
    return 0


# ============================================================
# LEGACY CLI SUPPORT
# ============================================================

def convert_cli(
    input_file: str,
    output_dir: str,
    oda_path: str,
    export_color: bool = False,
    preserve_lineweights: bool = True,
) -> int:

    oda = resolve_oda_path(oda_path)

    result = convert_one(
        input_file=input_file,
        output_dir=output_dir,
        oda_path=oda,
        index=1,
        total=1,
        export_color=export_color,
        preserve_lineweights=preserve_lineweights,
    )

    emit({
        "type": "result",
        "results": [result],
    })

    return 0


# ============================================================
# MAIN
# ============================================================

def main() -> int:

    parser = argparse.ArgumentParser(
        description="DWG to PDF converter engine"
    )

    parser.add_argument(
        "--request-file",
        help="JSON request file from WPF application",
    )

    subparsers = parser.add_subparsers(
        dest="command",
    )

    convert_parser = subparsers.add_parser(
        "convert",
        help="Convert one DWG file",
    )

    convert_parser.add_argument(
        "--input",
        required=True,
        help="Input DWG file",
    )

    convert_parser.add_argument(
        "--output",
        required=True,
        help="Output directory",
    )

    convert_parser.add_argument(
        "--oda",
        required=True,
        help="ODAFileConverter executable",
    )

    convert_parser.add_argument(
        "--color",
        action="store_true",
        help="Export PDF in color instead of black and white",
    )

    convert_parser.add_argument(
        "--no-lineweights",
        action="store_true",
        help="Render uniform thin strokes instead of preserving CAD lineweights",
    )

    args = parser.parse_args()

    try:
        if args.request_file:
            request = load_request(args.request_file)
            return convert_request(request)

        if args.command == "convert":
            return convert_cli(
                args.input,
                args.output,
                args.oda,
                export_color=args.color,
                preserve_lineweights=not args.no_lineweights,
            )

        parser.print_help()
        return 2

    except KeyboardInterrupt:
        emit({
            "type": "log",
            "message": "Conversion cancelled.",
        })
        return 130

    except Exception as exc:
        emit({
            "type": "log",
            "message": f"Fatal error: {exc}",
        })

        print(
            traceback.format_exc(),
            file=sys.stderr,
            flush=True,
        )

        return 1


if __name__ == "__main__":
    raise SystemExit(main())
