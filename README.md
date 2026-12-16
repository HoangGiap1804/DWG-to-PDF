# DWG to PDF Converter

Ứng dụng chuyển đổi bản vẽ AutoCAD từ định dạng **DWG sang PDF** trên Windows. Ứng dụng hỗ trợ xử lý một hoặc nhiều bản vẽ, tự động phát hiện khung bản vẽ, xuất nhiều trang PDF và chuẩn hóa font chữ tiếng Việt.

Dự án sử dụng kiến trúc kết hợp:

- **WPF / C#**: Giao diện người dùng trên Windows.
- **Python**: Core Engine, chịu trách nhiệm xử lý và chuyển đổi bản vẽ.
- **ODA File Converter**: Chuyển đổi DWG sang DXF.
- **ezdxf**: Đọc, phân tích và xử lý DXF.
- **ezdxf.addons.drawing**: Render bản vẽ DXF.
- **PyMuPDF**: Xử lý và ghép các trang PDF.

---

## 1. Mục tiêu dự án

Xây dựng công cụ desktop giúp người dùng chuyển đổi bản vẽ DWG sang PDF mà không cần thao tác thủ công trên AutoCAD.

### 1.1. Mục tiêu chính

- Chuyển đổi DWG sang PDF.
- Hỗ trợ chuyển đổi nhiều file cùng lúc (Batch Conversion).
- Phát hiện nhiều khung bản vẽ trong Modelspace.
- Xuất nhiều trang PDF từ một bản vẽ có nhiều khung.
- Hỗ trợ xuất bản vẽ từ Paperspace Layout.
- Chuẩn hóa font chữ và hỗ trợ văn bản tiếng Việt.
- Tự động xử lý và ghép các trang PDF.
- Cung cấp giao diện desktop thân thiện trên Windows.

### 1.2. Phạm vi

| Chức năng | Mô tả |
|---|---|
| DWG to DXF | Chuyển đổi DWG sang DXF |
| DXF Processing | Phân tích và xử lý dữ liệu DXF |
| Frame Detection | Phát hiện khung bản vẽ |
| Multi-page Export | Xuất nhiều trang PDF |
| Layout Export | Xuất bản vẽ từ Paperspace |
| Vietnamese Fonts | Chuẩn hóa font và xử lý TCVN3 |
| PDF Merge | Ghép nhiều trang PDF |
| Batch Conversion | Chuyển đổi nhiều file |
| Desktop UI | Giao diện quản lý chuyển đổi |

---

## 2. Kiến trúc hệ thống

Dự án sử dụng mô hình **Desktop Application + Python Core Engine**.

WPF không trực tiếp xử lý dữ liệu CAD. Thay vào đó, WPF gửi yêu cầu đến Python Engine thông qua command-line interface (CLI).

### 2.1. Tổng quan kiến trúc

```text
+-----------------------------------------+
|              WPF Application            |
|                  C#                     |
|                                         |
|  - File Selection                       |
|  - Output Configuration                 |
|  - Conversion Progress                  |
|  - Conversion History                   |
|  - Error Display                        |
+--------------------+--------------------+
                     |
                     | Process / CLI
                     | JSON Input / Output
                     v
+-----------------------------------------+
|              Python Core Engine         |
|                                         |
|  +-----------------------------------+  |
|  |       Conversion Service          |  |
|  +-----------------------------------+  |
|                   |                     |
|  +-----------------------------------+  |
|  |         DWG Converter             |  |
|  |       ODA File Converter           |  |
|  +-----------------------------------+  |
|                   |                     |
|  +-----------------------------------+  |
|  |          DXF Processor             |  |
|  |              ezdxf                 |  |
|  +-----------------------------------+  |
|                   |                     |
|  +-----------------------------------+  |
|  |       Drawing Detection            |  |
|  |     Frame / Layout Detection       |  |
|  +-----------------------------------+  |
|                   |                     |
|  +-----------------------------------+  |
|  |          PDF Renderer              |  |
|  |       ezdxf + PyMuPDF              |  |
|  +-----------------------------------+  |
|                   |                     |
|  +-----------------------------------+  |
|  |          PDF Processor              |  |
|  |          Merge / Export             |  |
|  +-----------------------------------+  |
+--------------------+--------------------+
                     |
                     v
              Output PDF Files
```

### 2.2. Nguyên tắc thiết kế

- Python chịu trách nhiệm toàn bộ nghiệp vụ CAD và PDF.
- C# không chứa logic xử lý DXF hoặc render bản vẽ.
- Giao tiếp giữa WPF và Python thông qua CLI.
- Dữ liệu giao tiếp sử dụng JSON để dễ mở rộng.
- Python Engine có thể chạy độc lập mà không cần WPF.
- Các thành phần bên ngoài phải được cấu hình thông qua configuration.
- Lỗi trong Python Engine phải được trả về cho WPF theo định dạng thống nhất.

### 2.3. Luồng xử lý

```text
User selects DWG files
        |
        v
WPF validates input
        |
        v
WPF invokes Python Engine
        |
        v
Python validates input
        |
        v
ODA File Converter
DWG -> DXF
        |
        v
Load DXF with ezdxf
        |
        v
Normalize Vietnamese fonts
        |
        v
Detect Modelspace frames
and Paperspace layouts
        |
        v
Render drawing to PDF
        |
        v
Merge PDF pages if necessary
        |
        v
Validate output
        |
        v
Return result to WPF
```

---

## 3. Công nghệ sử dụng

### 3.1. Desktop Application

| Công nghệ | Mục đích |
|---|---|
| C# | Ngôn ngữ phát triển giao diện |
| .NET 10 | Runtime và framework |
| WPF | Xây dựng giao diện Windows |
| MVVM | Tổ chức mã nguồn giao diện |
| CommunityToolkit.Mvvm | Hỗ trợ MVVM |
| Microsoft.Extensions.DependencyInjection | Dependency Injection |

### 3.2. Python Core Engine

| Thư viện / Công cụ | Mục đích |
|---|---|
| Python 3.12+ | Ngôn ngữ xử lý nghiệp vụ |
| ezdxf | Đọc và xử lý DXF |
| ezdxf.addons.drawing | Render bản vẽ |
| PyMuPDF | Tạo, đọc và ghép PDF |
| ODA File Converter | Chuyển DWG sang DXF |
| Pillow | Hỗ trợ xử lý hình ảnh nếu cần |
| pytest | Unit Testing |
| PyInstaller | Đóng gói Python thành EXE |

> Phiên bản Python và các dependency cần được cố định trong quá trình phát triển để bảo đảm tính ổn định khi build.

### 3.3. Công cụ phát triển

- Visual Studio 2022 hoặc phiên bản tương thích với .NET SDK.
- Visual Studio Code hoặc PyCharm.
- Git.
- Python virtual environment (`venv`).
- ODA File Converter.

---

## 4. Cấu trúc thư mục

Đề xuất cấu trúc monorepo như sau:

```text
DWG-to-PDF/
│
├── README.md
├── .gitignore
├── LICENSE
│
├── docs/
│   ├── architecture.md
│   ├── installation.md
│   ├── development.md
│   └── cli-specification.md
│
├── src/
│   │
│   ├── desktop/
│   │   └── DWGToPDF.App/
│   │       ├── Views/
│   │       ├── ViewModels/
│   │       ├── Models/
│   │       ├── Services/
│   │       ├── Resources/
│   │       ├── App.xaml
│   │       └── DWGToPDF.App.csproj
│   │
│   └── python-engine/
│       │
│       ├── src/
│       │   └── dwg_to_pdf/
│       │       │
│       │       ├── __init__.py
│       │       ├── main.py
│       │       ├── cli.py
│       │       │
│       │       ├── application/
│       │       │   ├── conversion_service.py
│       │       │   └── batch_service.py
│       │       │
│       │       ├── domain/
│       │       │   ├── models.py
│       │       │   ├── exceptions.py
│       │       │   └── interfaces.py
│       │       │
│       │       ├── infrastructure/
│       │       │   ├── oda_converter.py
│       │       │   ├── dxf_loader.py
│       │       │   └── pdf_processor.py
│       │       │
│       │       ├── processors/
│       │       │   ├── font_processor.py
│       │       │   ├── tcvn3_converter.py
│       │       │   ├── frame_detector.py
│       │       │   ├── layout_detector.py
│       │       │   └── drawing_processor.py
│       │       │
│       │       ├── renderers/
│       │       │   └── pdf_renderer.py
│       │       │
│       │       └── utils/
│       │           ├── file_utils.py
│       │           └── logging.py
│       │
│       ├── tests/
│       │   ├── unit/
│       │   ├── integration/
│       │   └── fixtures/
│       │
│       ├── config/
│       │   └── default.json
│       │
│       ├── requirements.txt
│       ├── pyproject.toml
│       └── README.md
│
├── scripts/
│   ├── setup-dev.ps1
│   └── build-engine.ps1
│
├── assets/
│   └── fonts/
│
└── dist/
    └── README.md
```

> Đây là cấu trúc mục tiêu. Có thể điều chỉnh tên module và vị trí file theo mã nguồn thực tế trong quá trình triển khai.

---

## 5. Cài đặt môi trường phát triển

### 5.1. Yêu cầu hệ thống

| Thành phần | Yêu cầu |
|---|---|
| Operating System | Windows 10 / Windows 11 |
| Python | Python 3.12 trở lên |
| .NET SDK | .NET 10 SDK |
| CAD Converter | ODA File Converter |
| Git | Phiên bản mới nhất |
| RAM | Khuyến nghị từ 8 GB |

### 5.2. Clone project

```powershell
git clone https://github.com/<username>/DWG-to-PDF.git

cd DWG-to-PDF
```

### 5.3. Cài đặt Python Engine

Di chuyển vào thư mục Python Engine:

```powershell
cd src/python-engine
```

Tạo virtual environment:

```powershell
py -3.12 -m venv .venv
```

Kích hoạt môi trường:

```powershell
.\.venv\Scripts\Activate.ps1
```

Cài đặt dependency:

```powershell
python -m pip install --upgrade pip

pip install -r requirements.txt
```

Nếu PowerShell không cho phép chạy script kích hoạt môi trường, có thể sử dụng:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Sau đó kích hoạt lại virtual environment.

### 5.4. Cài đặt ODA File Converter

1. Truy cập trang chủ Open Design Alliance.
2. Tải ODA File Converter dành cho Windows.
3. Cài đặt theo hướng dẫn.
4. Xác định đường dẫn đến file thực thi.
5. Cấu hình đường dẫn trong file `default.json`.

Ví dụ:

```json
{
  "oda": {
    "executable": "C:/Program Files/ODA/ODAFileConverter/ODAFileConverter.exe",
    "input_version": "ACAD2018",
    "output_version": "ACAD2018"
  }
}
```

Đường dẫn và tên file thực thi cần được điều chỉnh theo phiên bản thực tế đã cài đặt.

### 5.5. Cài đặt .NET

Kiểm tra SDK:

```powershell
dotnet --version
```

Nếu chưa có, cài đặt .NET SDK từ:

https://dotnet.microsoft.com/download

---

## 6. Python Core Engine

Python Engine là thành phần quan trọng nhất của hệ thống. Tất cả logic chuyển đổi bản vẽ được triển khai tại đây.

### 6.1. Các module chính

#### Conversion Service

Điều phối toàn bộ quy trình chuyển đổi.

Trách nhiệm:

- Nhận yêu cầu chuyển đổi.
- Kiểm tra file đầu vào.
- Gọi ODA Converter.
- Gọi DXF Processor.
- Gọi PDF Renderer.
- Kiểm tra kết quả đầu ra.
- Trả về trạng thái xử lý.

#### ODA Converter

Chuyển đổi file DWG sang DXF bằng ODA File Converter.

Đầu vào:

```text
input.dwg
```

Đầu ra:

```text
input.dxf
```

#### DXF Processor

Đọc và xử lý dữ liệu DXF bằng `ezdxf`.

Các chức năng:

- Đọc Modelspace.
- Đọc Paperspace Layout.
- Truy xuất các entity.
- Phân tích thông tin khung bản vẽ.
- Chuẩn hóa font.
- Xử lý văn bản tiếng Việt.

#### Frame Detector

Phát hiện các khung bản vẽ trong Modelspace.

Các phương pháp có thể sử dụng:

- Phát hiện khung hình chữ nhật.
- Phân tích tọa độ entity.
- Phát hiện vùng bao của bản vẽ.
- Phân cụm các entity theo khoảng cách.
- Phân tích khoảng trắng giữa các vùng bản vẽ.

Mục tiêu là xác định được từng vùng bản vẽ để xuất thành các trang PDF riêng biệt.

#### Layout Detector

Phát hiện các Layout trong Paperspace.

Mỗi Layout có thể được xuất thành một trang PDF độc lập.

Cần lưu ý rằng Modelspace và Paperspace có cách bố trí, tỷ lệ và vùng in khác nhau. Không nên áp dụng cùng một thuật toán xuất bản vẽ cho cả hai trường hợp.

#### Font Processor

Xử lý font chữ trước khi render.

Các nhiệm vụ:

- Phân tích font được sử dụng trong DXF.
- Chuẩn hóa tên font.
- Ánh xạ font CAD sang font tương ứng.
- Xử lý trường hợp thiếu font.
- Hỗ trợ các bảng mã tiếng Việt.

#### TCVN3 Converter

Chuyển đổi văn bản từ bảng mã TCVN3 sang Unicode khi phát hiện nội dung phù hợp.

Cần phân biệt TCVN3 với Unicode và VNI. Không nên chuyển đổi toàn bộ văn bản một cách tự động nếu chưa xác định được bảng mã nguồn, vì có thể làm sai nội dung vốn đã là Unicode.

#### PDF Renderer

Sử dụng `ezdxf.addons.drawing` để render DXF sang PDF.

Các chức năng:

- Thiết lập vùng render.
- Thiết lập kích thước trang.
- Xác định tỷ lệ.
- Thiết lập hướng giấy.
- Render từng khung bản vẽ.
- Render từng Layout.

#### PDF Processor

Sử dụng PyMuPDF để xử lý PDF.

Các chức năng:

- Kiểm tra PDF đầu ra.
- Ghép nhiều trang PDF.
- Sắp xếp thứ tự trang.
- Lưu file PDF cuối cùng.

---

## 7. Giao tiếp giữa WPF và Python

Hai thành phần giao tiếp thông qua CLI và JSON.

### 7.1. Nguyên tắc

WPF khởi chạy Python Engine dưới dạng một process riêng biệt.

Không nên để WPF gọi trực tiếp từng module Python hoặc phụ thuộc vào cấu trúc nội bộ của Python Engine.

Điều này giúp:

- Tách biệt giao diện và nghiệp vụ.
- Dễ kiểm thử Python Engine.
- Có thể thay thế giao diện mà không cần sửa Core.
- Có thể chạy Python Engine độc lập.
- Dễ dàng mở rộng thêm các loại đầu vào và đầu ra.

### 7.2. Ví dụ lệnh chuyển đổi

```powershell
dwg-to-pdf.exe convert `
  --input "D:\Drawings\example.dwg" `
  --output "D:\Output\example.pdf" `
  --config "config\default.json"
```

Trong môi trường phát triển, có thể gọi trực tiếp Python:

```powershell
python -m dwg_to_pdf convert `
  --input "D:\Drawings\example.dwg" `
  --output "D:\Output\example.pdf"
```

Các lệnh trên là giao diện CLI đề xuất; cần triển khai tương ứng trong `cli.py`.

### 7.3. Ví dụ JSON Request

```json
{
  "request_id": "conversion-001",
  "command": "convert",
  "input": "D:/Drawings/example.dwg",
  "output": "D:/Output/example.pdf",
  "options": {
    "detect_frames": true,
    "export_layouts": true,
    "normalize_fonts": true,
    "convert_tcvn3": true,
    "merge_pages": true
  }
}
```

### 7.4. Ví dụ JSON Response

Thành công:

```json
{
  "request_id": "conversion-001",
  "success": true,
  "input": "D:/Drawings/example.dwg",
  "output": "D:/Output/example.pdf",
  "page_count": 4,
  "message": "Conversion completed successfully",
  "errors": []
}
```

Thất bại:

```json
{
  "request_id": "conversion-001",
  "success": false,
  "input": "D:/Drawings/example.dwg",
  "output": null,
  "page_count": 0,
  "message": "Conversion failed",
  "errors": [
    {
      "code": "ODA_CONVERTER_NOT_FOUND",
      "message": "ODA File Converter executable was not found"
    }
  ]
}
```

### 7.5. Quy ước giao tiếp

- JSON response phải được ghi ra `stdout`.
- Log và thông tin debug phải được ghi ra `stderr`.
- Không ghi log trực tiếp vào `stdout` vì sẽ làm hỏng dữ liệu JSON.
- Mỗi request cần có `request_id`.
- Exit code `0` biểu thị thành công.
- Exit code khác `0` biểu thị lỗi.
- WPF cần đọc đồng thời `stdout` và `stderr` để tránh process bị nghẽn.
- Không sử dụng đường dẫn tương đối nếu chưa xác định working directory.

Nếu cần hiển thị tiến trình, nên sử dụng giao thức JSON Lines (mỗi dòng là một JSON object) để gửi các sự kiện progress riêng biệt với kết quả cuối cùng.

---

## 8. Cấu hình ứng dụng

File cấu hình mặc định:

```text
src/python-engine/config/default.json
```

Ví dụ:

```json
{
  "application": {
    "name": "DWG to PDF Converter",
    "version": "1.0.0"
  },
  "oda": {
    "executable": "",
    "input_version": "ACAD2018",
    "output_version": "ACAD2018"
  },
  "conversion": {
    "detect_frames": true,
    "export_layouts": true,
    "normalize_fonts": true,
    "convert_tcvn3": true,
    "merge_pages": true
  },
  "pdf": {
    "default_paper": "A4",
    "orientation": "landscape",
    "margin": 10
  },
  "fonts": {
    "directory": "assets/fonts",
    "fallback": "Arial"
  },
  "logging": {
    "level": "INFO"
  }
}
```

Các giá trị trên là cấu hình mặc định đề xuất. Cần kiểm tra khả năng hỗ trợ của từng renderer trước khi triển khai các tùy chọn tương ứng.

---

## 9. Chạy ứng dụng trong môi trường phát triển

### 9.1. Chạy Python Engine độc lập

```powershell
cd src/python-engine

.\.venv\Scripts\Activate.ps1

$env:PYTHONPATH = "src"

python -m dwg_to_pdf --help
```

### 9.2. Chạy WPF Application

```powershell
cd src/desktop/DWGToPDF.App

dotnet restore

dotnet build

dotnet run
```

### 9.3. Kiểm tra Python Engine

Trước khi chạy WPF, cần kiểm tra Python Engine độc lập.

Các trường hợp tối thiểu:

- File DWG hợp lệ.
- File DWG không tồn tại.
- File DWG bị lỗi.
- File DWG không có entity.
- File DWG có nhiều khung bản vẽ.
- File DWG có nhiều Layout.
- File có font không tồn tại.
- File có văn bản tiếng Việt TCVN3.
- Thư mục output không có quyền ghi.
- ODA File Converter không tồn tại.

---

## 10. Testing

Dự án sử dụng pytest để kiểm thử Python Engine.

### 10.1. Unit Test

Kiểm thử các thành phần độc lập:

- TCVN3 Converter.
- Font Processor.
- Frame Detector.
- Layout Detector.
- File Validation.
- PDF Processor.

Chạy:

```powershell
pytest tests/unit -v
```

### 10.2. Integration Test

Kiểm thử toàn bộ luồng:

```text
DWG
 |
 v
ODA File Converter
 |
 v
DXF
 |
 v
DXF Processor
 |
 v
PDF Renderer
 |
 v
PDF Output
```

Chạy:

```powershell
pytest tests/integration -v
```

Integration Test cần có ODA File Converter và các file DWG mẫu.

### 10.3. Test dữ liệu

Nên chuẩn bị bộ dữ liệu mẫu bao gồm:

| Nhóm | Nội dung |
|---|---|
| Basic | Bản vẽ đơn giản |
| Multi-frame | Nhiều khung bản vẽ |
| Layout | Nhiều Paperspace Layout |
| Vietnamese | Văn bản tiếng Việt |
| TCVN3 | Văn bản sử dụng font TCVN3 |
| Missing Font | Bản vẽ thiếu font |
| Complex | Bản vẽ có nhiều entity |
| Invalid | File DWG không hợp lệ |

Ngoài việc kiểm tra PDF có được tạo hay không, cần kiểm tra số trang, nội dung, tỷ lệ, font và vị trí bản vẽ.

---

## 11. Build và đóng gói

Mục tiêu là tạo ứng dụng Windows có thể chạy độc lập mà không yêu cầu người dùng cài đặt Python.

### 11.1. Build Python Engine

Sử dụng PyInstaller:

```powershell
cd src/python-engine

pyinstaller `
  --name dwg-to-pdf `
  --onedir `
  --clean `
  --paths src `
  --collect-all ezdxf `
  --collect-all fitz `
  --hidden-import=fitz `
  -m dwg_to_pdf
```

> Lệnh trên là ví dụ định hướng. PyInstaller cần được cấu hình thông qua spec file hoặc điều chỉnh lệnh build theo entry point và dependency thực tế. Nếu sử dụng `-m`, cần kiểm tra phiên bản PyInstaller hỗ trợ cách truyền tham số này; phương án ổn định hơn là tạo file entry point riêng như `src/launcher.py` rồi build file đó.

Khuyến nghị sử dụng chế độ `--onedir` trong giai đoạn đầu vì:

- Dễ kiểm tra dependency.
- Dễ xử lý font và tài nguyên.
- Thời gian khởi chạy thường tốt hơn.
- Dễ debug khi xảy ra lỗi thiếu thư viện.

### 11.2. Build WPF

```powershell
cd src/desktop/DWGToPDF.App

dotnet publish -c Release -r win-x64 --self-contained true
```

Nếu muốn phát hành dưới dạng một file executable:

```powershell
dotnet publish -c Release -r win-x64 `
  --self-contained true `
  -p:PublishSingleFile=true
```

### 11.3. Cấu trúc thư mục phát hành

```text
release/
│
├── DWGToPDF.exe
│
├── engine/
│   └── dwg-to-pdf/
│       ├── dwg-to-pdf.exe
│       └── ...
│
├── config/
│   └── default.json
│
├── fonts/
│   └── ...
│
└── README.txt
```

WPF sẽ gọi executable trong thư mục `engine`.

ODA File Converter có thể được yêu cầu cài đặt riêng hoặc được cung cấp theo phương thức phân phối phù hợp với điều khoản cấp phép của ODA.

### 11.4. Kiểm tra bản phát hành

Trước khi phát hành, cần kiểm tra:

- Chạy trên máy Windows chưa cài Python.
- Chạy trên máy chưa cài Visual Studio.
- Kiểm tra ODA File Converter.
- Kiểm tra font.
- Kiểm tra đường dẫn có dấu và khoảng trắng.
- Kiểm tra quyền ghi file.
- Kiểm tra chuyển đổi nhiều file.
- Kiểm tra thông báo lỗi.
- Kiểm tra file PDF đầu ra.

---

## 12. Logging và xử lý lỗi

Python Engine cần có hệ thống logging thống nhất.

### 12.1. Các nhóm lỗi

| Error Code | Ý nghĩa |
|---|---|
| INVALID_INPUT | File đầu vào không hợp lệ |
| INPUT_NOT_FOUND | Không tìm thấy file |
| ODA_CONVERTER_NOT_FOUND | Không tìm thấy ODA |
| ODA_CONVERSION_FAILED | Chuyển DWG sang DXF thất bại |
| DXF_READ_FAILED | Không đọc được DXF |
| FRAME_DETECTION_FAILED | Không phát hiện được khung |
| FONT_NOT_FOUND | Thiếu font |
| PDF_RENDER_FAILED | Render PDF thất bại |
| PDF_MERGE_FAILED | Ghép PDF thất bại |
| OUTPUT_WRITE_FAILED | Không ghi được file đầu ra |
| CONVERSION_CANCELLED | Người dùng hủy chuyển đổi |
| INTERNAL_ERROR | Lỗi hệ thống |

### 12.2. Logging

Sử dụng Python logging:

- `DEBUG`: Thông tin phục vụ phát triển.
- `INFO`: Tiến trình xử lý thông thường.
- `WARNING`: Cảnh báo.
- `ERROR`: Lỗi xử lý.
- `CRITICAL`: Lỗi nghiêm trọng.

Log nên có thông tin:

- Thời gian.
- Request ID.
- File đầu vào.
- Bước xử lý.
- Trạng thái.
- Thông báo lỗi.

Không nên ghi thông tin nhạy cảm của người dùng vào log.

---

## 13. Hiệu năng và tối ưu hóa

Các nguyên tắc cần áp dụng:

- Xử lý file theo từng request độc lập.
- Giải phóng tài nguyên sau mỗi lần chuyển đổi.
- Tránh lưu toàn bộ dữ liệu bản vẽ lớn trong bộ nhớ nếu không cần thiết.
- Sử dụng thư mục tạm riêng cho từng request.
- Có cơ chế timeout cho tiến trình ODA.
- Hỗ trợ hủy tiến trình chuyển đổi.
- Tránh ghi đè file PDF đã tồn tại nếu người dùng chưa xác nhận.
- Có thể xử lý batch tuần tự trước khi cân nhắc chạy song song.

Không nên chạy nhiều tiến trình ODA đồng thời ngay từ đầu. Cần đánh giá giới hạn tài nguyên và tính ổn định trước khi triển khai xử lý song song.

---

## 14. Bảo mật và an toàn dữ liệu

- Không thực thi nội dung không đáng tin cậy từ file CAD.
- Kiểm tra đường dẫn đầu vào và đầu ra.
- Không ghi đè dữ liệu gốc.
- Sử dụng thư mục tạm riêng cho mỗi lần chuyển đổi.
- Xóa dữ liệu tạm sau khi hoàn tất hoặc thất bại.
- Không chạy ứng dụng với quyền Administrator nếu không cần thiết.
- Kiểm tra file trước khi xử lý.
- Không đưa thông tin nhạy cảm vào log.

---

## 15. Giấy phép và bản quyền

Các thành phần trong dự án có giấy phép độc lập.

| Thành phần | Giấy phép / Điều khoản |
|---|---|
| Python | PSF License |
| ezdxf | MIT |
| PyMuPDF | AGPL hoặc Commercial License, tùy điều khoản áp dụng |
| ODA File Converter | Điều khoản của Open Design Alliance |
| .NET | MIT |
| WPF | Thành phần của .NET |
| PyInstaller | GPL với ngoại lệ cho các ứng dụng đóng gói theo điều khoản của dự án |

**Lưu ý quan trọng:**

- Miễn phí sử dụng không đồng nghĩa với được phép phân phối lại mọi thành phần.
- Cần kiểm tra giấy phép của từng dependency trước khi phát hành thương mại.
- Cần xác minh điều khoản của ODA File Converter đối với việc tự động hóa và phân phối kèm ứng dụng.
- PyMuPDF cần được đánh giá kỹ về nghĩa vụ AGPL hoặc nhu cầu mua giấy phép thương mại.
- Không đóng gói hoặc phân phối font chữ nếu chưa có quyền sử dụng và phân phối.

---

## 16. Roadmap

### Phase 1 — Python Core Engine

- [ ] Khởi tạo cấu trúc Python project.
- [ ] Xây dựng CLI.
- [ ] Tích hợp ODA File Converter.
- [ ] Đọc DXF bằng ezdxf.
- [ ] Chuẩn hóa font.
- [ ] Xử lý TCVN3.
- [ ] Phát hiện khung bản vẽ.
- [ ] Phát hiện Layout.
- [ ] Render PDF.
- [ ] Ghép nhiều trang PDF.
- [ ] Xây dựng unit test.
- [ ] Xây dựng integration test.

### Phase 2 — WPF Desktop Application

- [ ] Khởi tạo WPF project.
- [ ] Thiết kế giao diện.
- [ ] Xây dựng MVVM.
- [ ] Chọn file DWG.
- [ ] Chọn thư mục đầu ra.
- [ ] Cấu hình tùy chọn chuyển đổi.
- [ ] Tích hợp Python Engine.
- [ ] Hiển thị tiến trình.
- [ ] Hiển thị kết quả.
- [ ] Xử lý lỗi và hủy chuyển đổi.

### Phase 3 — Packaging

- [ ] Build Python Engine bằng PyInstaller.
- [ ] Build WPF bằng dotnet publish.
- [ ] Tích hợp cấu hình.
- [ ] Tích hợp font.
- [ ] Kiểm tra trên máy Windows sạch.
- [ ] Kiểm tra dependency.
- [ ] Kiểm tra giấy phép.
- [ ] Chuẩn bị bản phát hành.

### Phase 4 — Improvement

- [ ] Tối ưu hiệu năng.
- [ ] Hỗ trợ thêm định dạng đầu vào.
- [ ] Cải thiện thuật toán phát hiện khung.
- [ ] Cải thiện chất lượng render.
- [ ] Hỗ trợ xử lý song song có kiểm soát.
- [ ] Thêm lịch sử chuyển đổi.
- [ ] Thêm cơ chế tự động cập nhật.

---

## 17. Development Guidelines

### 17.1. Quy tắc phân chia trách nhiệm

| Thành phần | Trách nhiệm |
|---|---|
| WPF | UI, thao tác người dùng |
| ViewModel | State và UI workflow |
| Python CLI | Giao tiếp với WPF |
| Application | Điều phối nghiệp vụ |
| Domain | Model và quy tắc nghiệp vụ |
| Infrastructure | Tích hợp ODA, filesystem, PDF |
| Processors | Phân tích và biến đổi DXF |
| Renderers | Render bản vẽ |

### 17.2. Coding Convention

**Python**

- Tuân thủ PEP 8.
- Sử dụng type hints.
- Sử dụng docstring cho public functions.
- Không đặt toàn bộ logic trong `main.py`.
- Tách biệt xử lý lỗi và xử lý nghiệp vụ.
- Viết unit test cho thuật toán quan trọng.

**C#**

- Sử dụng MVVM.
- Tách View và ViewModel.
- Sử dụng Dependency Injection.
- Dùng `async/await` khi gọi Python process.
- Không xử lý CAD trực tiếp trong ViewModel.

### 17.3. Git Convention

Đề xuất Conventional Commits:

```text
feat: add DWG to DXF conversion
feat: implement frame detection
feat: add PDF rendering
feat: add WPF conversion interface

fix: handle missing CAD fonts
fix: resolve invalid DXF input

refactor: separate PDF processing service
test: add frame detector unit tests

docs: update installation guide
build: configure Python engine packaging
```

---

## 18. References

- Python: https://www.python.org/
- Python Documentation: https://docs.python.org/3/
- ezdxf: https://ezdxf.readthedocs.io/
- ezdxf GitHub: https://github.com/mozman/ezdxf
- PyMuPDF: https://pymupdf.readthedocs.io/
- ODA: https://www.opendesign.com/
- PyInstaller: https://pyinstaller.org/
- .NET: https://dotnet.microsoft.com/
- WPF: https://learn.microsoft.com/dotnet/desktop/wpf/

---

## 19. License

Dự án hiện chưa xác định giấy phép phát hành cuối cùng.

Trước khi công bố mã nguồn hoặc phân phối ứng dụng, cần lựa chọn giấy phép cho phần mã nguồn do dự án phát triển và rà soát điều khoản của các dependency bên thứ ba.

