# DWG to PDF - Python Engine

## Structure

```text
python-engine/
├── main.py
├── requirements.txt
├── README.md
└── dwg_to_pdf/
    ├── __init__.py
    └── converter.py
```

`dwg_to_pdf/converter.py` contains the supplied conversion implementation, including ODA DWG-to-DXF conversion, TCVN3 Vietnamese text normalization, modelspace sheet detection, paperspace layout rendering, and PDF merging.

## Setup (Windows PowerShell)

```powershell
cd D:\Project\DWG-to-PDF\DWG-to-PDF\src\python-engine
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Run

```powershell
python main.py convert `
  --input "C:\Users\hgiap\Downloads\Binh do duoi thang QL1.dwg" `
  --output "C:\Users\hgiap\Downloads" `
  --oda "C:\Program Files\ODA\ODAFileConverter 27.11.0\ODAFileConverter.exe"
```

The CLI writes JSON Lines events to stdout. A successful conversion ends with a `result` event containing `success: true`, `output`, and `pageCount`.

## Optional font folders

Set `EZDXF_FONT_DIRS` to one or more font directories separated by the platform path separator (`;` on Windows):

```powershell
$env:EZDXF_FONT_DIRS = "C:\Windows\Fonts;D:\CAD\Fonts"
```

## Important performance note

The renderer may still take a long time on drawings containing many entities. Disabling PDF optional-content layers alone does not guarantee faster rendering. The supplied renderer's PDF backend and drawing data should be benchmarked before removing or simplifying CAD entities.
