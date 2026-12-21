
import argparse
import copy
import os
import re
import shutil
import subprocess
import tempfile
import sys
from pathlib import Path

import ezdxf
import ezdxf.bbox
from ezdxf.addons.drawing import Frontend, RenderContext
from ezdxf.addons.drawing import config as drawing_config
from ezdxf.addons.drawing import layout, properties as drawing_properties, pymupdf
from ezdxf.addons.drawing.recorder import Player, Recorder
from ezdxf.fonts import fonts as ezdxf_fonts
from ezdxf.math import BoundingBox2d, Vec2
import pymupdf as fitz


def configure_ezdxf_fonts():
    """Register font directories from EZDXF_FONT_DIRS with ezdxf."""
    raw_dirs = os.environ.get("EZDXF_FONT_DIRS", "")
    font_dirs = [d for d in raw_dirs.split(os.pathsep) if d and Path(d).is_dir()]
    if not font_dirs:
        return
    ezdxf_fonts.font_manager.scan_all(font_dirs)
    ezdxf_fonts.font_manager.add_synonyms(ezdxf_fonts.FONT_SYNONYMS, reverse=True)


def resolve_oda_path(oda_path):
    """Resolve and validate the ODAFileConverter executable path."""
    path = Path(oda_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"ODAFileConverter not found: {path}")
    return path


def _find_qt_platform_plugin(oda_dir: Path) -> Path | None:
    """Find ODA's own Qt Windows platform plugin, if it is installed."""
    if sys.platform != "win32":
        return None

    # Prefer the conventional Qt layout, then search the ODA installation.
    candidates = [
        oda_dir / "platforms" / "qwindows.dll",
        oda_dir / "platform" / "qwindows.dll",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate.parent

    try:
        for candidate in oda_dir.rglob("qwindows.dll"):
            return candidate.parent
    except OSError:
        pass

    return None


def _build_oda_environment(oda_path: Path) -> dict[str, str]:
    """Build a child environment that avoids Qt/Python DLL contamination."""
    env = os.environ.copy()

    # These variables can make ODA load Qt plugins belonging to PyQt/PySide
    # from the active Python environment instead of its own installation.
    for key in (
        "QT_PLUGIN_PATH",
        "QT_QPA_PLATFORM_PLUGIN_PATH",
        "QT_QPA_FONTDIR",
        "QT_QPA_PLATFORM",
        "QML2_IMPORT_PATH",
        "QML_IMPORT_PATH",
    ):
        env.pop(key, None)

    if sys.platform == "win32":
        # Use the Windows Qt platform plugin, not offscreen.
        env["QT_QPA_PLATFORM"] = "windows"

        plugin_dir = _find_qt_platform_plugin(oda_path.parent)
        if plugin_dir is not None:
            env["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(plugin_dir)

        # Put ODA's DLLs first. Remove common Python Qt package paths from
        # PATH so a PyQt/PySide DLL cannot shadow ODA's bundled Qt libraries.
        old_path = env.get("PATH", "")
        filtered_path = []
        for item in old_path.split(os.pathsep):
            normalized = item.lower().replace("/", "\\")
            if any(token in normalized for token in (
                r"site-packages\pyqt",
                r"site-packages\pyside",
                r"site-packages\qt",
                "\\pyqt",
                "\\pyside",
            )):
                continue
            if item and item not in filtered_path:
                filtered_path.append(item)

        env["PATH"] = os.pathsep.join(
            [str(oda_path.parent), *filtered_path]
        )

    return env


def dwg_to_dxf(dwg_file, dxf_dir, oda_path):
    """Convert one DWG file to DXF using ODA File Converter CLI."""
    dwg_file = Path(dwg_file).expanduser().resolve()
    dxf_dir = Path(dxf_dir).expanduser().resolve()
    oda_path = resolve_oda_path(oda_path)

    if not dwg_file.is_file():
        raise FileNotFoundError(f"DWG file not found: {dwg_file}")
    if dwg_file.suffix.lower() != ".dwg":
        raise ValueError(f"Input must be a .dwg file: {dwg_file}")

    dxf_dir.mkdir(parents=True, exist_ok=True)

    # ODA CLI order:
    # InputFolder, OutputFolder, OutputVersion, OutputType,
    # Recursive, Audit, InputFilter
    oda_args = [
        str(oda_path),
        str(dwg_file.parent),
        str(dxf_dir),
        "ACAD2018",
        "DXF",
        "0",                 # Do not recurse into subfolders
        "1",                 # Audit input drawing
        dwg_file.name,        # Convert only this DWG file
    ]

    if oda_path.suffix.lower() == ".appimage":
        if not shutil.which("appimage-run"):
            raise RuntimeError(
                "appimage-run not found in PATH. Enter nix-shell or install appimage-run."
            )
        command = ["appimage-run", *oda_args]
    else:
        command = oda_args

    env = _build_oda_environment(oda_path)

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            errors="replace",
            env=env,
            cwd=str(oda_path.parent),
            timeout=300,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError(
            "ODAFileConverter timed out after 300 seconds. "
            "Check whether ODA is waiting for a dialog or confirmation."
        ) from exc
    except OSError as exc:
        raise RuntimeError(
            f"Could not start ODAFileConverter: {exc}"
        ) from exc

    dxf_file = dxf_dir / f"{dwg_file.stem}.dxf"

    if result.returncode != 0:
        details = "\n".join(
            part.strip()
            for part in (result.stdout, result.stderr)
            if part and part.strip()
        )
        code = result.returncode & 0xFFFFFFFF
        raise RuntimeError(
            "ODAFileConverter failed "
            f"(exit code {result.returncode}, 0x{code:08X})"
            + (f":\n{details}" if details else "")
        )

    if not dxf_file.is_file():
        generated = list(dxf_dir.glob("*.dxf"))
        generated_names = ", ".join(p.name for p in generated) or "none"
        raise FileNotFoundError(
            f"ODA returned exit code 0 but DXF was not found: {dxf_file}. "
            f"DXF files currently in output folder: {generated_names}. "
            f"stdout: {result.stdout.strip()} "
            f"stderr: {result.stderr.strip()}"
        )

    return dxf_file


TCVN3_MAP = {
    "\u00a1": "Ă",
    "\u00a2": "Â",
    "\u00a3": "Ê",
    "\u00a4": "Ô",
    "\u00a5": "Ơ",
    "\u00a6": "Ư",
    "\u00a7": "Đ",
    "\u00a8": "ă",
    "\u00a9": "â",
    "\u00aa": "ê",
    "\u00ab": "ô",
    "\u00ac": "ơ",
    "\u00ad": "ư",
    "\u00ae": "đ",
    "\u00b5": "à",
    "\u00b6": "ả",
    "\u00b7": "ã",
    "\u00b8": "á",
    "\u00b9": "ạ",
    "\u00bb": "ằ",
    "\u00bc": "ẳ",
    "\u00bd": "ẵ",
    "\u00be": "ắ",
    "\u00c6": "ặ",
    "\u00c7": "ầ",
    "\u00c8": "ẩ",
    "\u00c9": "ẫ",
    "\u00ca": "ấ",
    "\u00cb": "ậ",
    "\u00cc": "è",
    "\u00cd": "ẻ",
    "\u00ce": "ẽ",
    "\u00d0": "é",
    "\u00d1": "ẹ",
    "\u00d2": "ề",
    "\u00d3": "ể",
    "\u00d4": "ễ",
    "\u00d5": "ế",
    "\u00d6": "ệ",
    "\u00d7": "ì",
    "\u00d8": "ỉ",
    "\u00dc": "ĩ",
    "\u00dd": "í",
    "\u00de": "ị",
    "\u00df": "ò",
    "\u00e1": "ỏ",
    "\u00e2": "õ",
    "\u00e3": "ó",
    "\u00e4": "ọ",
    "\u00e5": "ồ",
    "\u00e6": "ổ",
    "\u00e7": "ỗ",
    "\u00e8": "ố",
    "\u00e9": "ộ",
    "\u00ea": "ờ",
    "\u00eb": "ở",
    "\u00ec": "ỡ",
    "\u00ed": "ớ",
    "\u00ee": "ợ",
    "\u00ef": "ù",
    "\u00f1": "ủ",
    "\u00f2": "ũ",
    "\u00f3": "ú",
    "\u00f4": "ụ",
    "\u00f5": "ừ",
    "\u00f6": "ử",
    "\u00f7": "ữ",
    "\u00f8": "ứ",
    "\u00f9": "ự",
    "\u00fa": "ỳ",
    "\u00fb": "ỷ",
    "\u00fc": "ỹ",
    "\u00fd": "ý",
    "\u00fe": "ỵ",
}
_AMBIGUOUS_LATIN1 = {"\u00b5", "\u00d7", "\u00d8", "\u00f7"}
_MTEXT_FONT_RE = re.compile(r"(\\[fF])([^|;]+)")
_MTEXT_CODE_RE = re.compile(r"(\\[fFAHWQCSTp][^;]*;|\\[PLlKkOo~\\{}]|\{|\})")


def _is_tcvn3_font_name(font_name: str) -> bool:
    name = font_name.strip().lower()
    return name.startswith(".vn") or name.startswith("vntime") or name.startswith("vnarial")


def _is_tcvn3_caps_font(font_name: str) -> bool:
    base = Path(font_name.strip()).stem.lower()
    return _is_tcvn3_font_name(base) and base.endswith("h")


def _has_tcvn3_markers(text: str) -> bool:
    if any(ord(ch) > 0x00FF for ch in text):
        return False
    for idx, ch in enumerate(text):
        if ch not in TCVN3_MAP:
            continue
        if ch not in _AMBIGUOUS_LATIN1:
            return True
        prev_ch = text[idx - 1] if idx > 0 else ""
        next_ch = text[idx + 1] if idx + 1 < len(text) else ""
        if prev_ch.isalpha() or next_ch.isalpha():
            return True
    return False


def _convert_tcvn3_segment(text: str, force: bool = False, uppercase: bool = False) -> str:
    if not text or any(ord(ch) > 0x00FF for ch in text):
        return text
    if not force and not _has_tcvn3_markers(text):
        return text

    out: list[str] = []
    n = len(text)
    for idx, ch in enumerate(text):
        if not force and ch in _AMBIGUOUS_LATIN1:
            prev_ch = text[idx - 1] if idx > 0 else ""
            next_ch = text[idx + 1] if idx + 1 < n else ""
            if ch == "\u00d8" and next_ch.isdigit():
                out.append(ch)
                continue
            if ch in {"\u00d7", "\u00f7"} and prev_ch.isdigit() and next_ch.isdigit():
                out.append(ch)
                continue
            if ch == "\u00b5" and prev_ch.isdigit():
                out.append(ch)
                continue
        out.append(TCVN3_MAP.get(ch, ch))

    converted = "".join(out)
    return converted.upper() if uppercase else converted


def _convert_mtext_value(text: str, force: bool = False, uppercase: bool = False) -> str:
    if not text:
        return text

    def _replace_inline_font(match: re.Match) -> str:
        prefix, font_name = match.group(1), match.group(2)
        if _is_tcvn3_font_name(font_name):
            return f"{prefix}DejaVu Sans"
        return match.group(0)

    has_inline_tcvn3 = any(
        _is_tcvn3_font_name(m.group(2)) for m in _MTEXT_FONT_RE.finditer(text)
    )
    use_force = force or has_inline_tcvn3
    parts = _MTEXT_CODE_RE.split(text)
    converted_parts: list[str] = []
    for part in parts:
        if not part:
            continue
        if _MTEXT_CODE_RE.fullmatch(part):
            converted_parts.append(_MTEXT_FONT_RE.sub(_replace_inline_font, part))
        else:
            converted_parts.append(
                _convert_tcvn3_segment(part, force=use_force, uppercase=uppercase)
            )
    return "".join(converted_parts)


def normalize_vietnamese_fonts(doc) -> None:
    """Convert legacy TCVN3 Vietnamese CAD text to Unicode and normalize .Vn* styles."""
    tcvn3_styles: set[str] = set()
    tcvn3_caps_styles: set[str] = set()

    for style in doc.styles:
        style_key = style.dxf.name.lower()
        font_name = style.dxf.get("font", "")
        ext_family, italic, bold = style.get_extended_font_data()

        if _is_tcvn3_font_name(font_name) or _is_tcvn3_font_name(ext_family):
            tcvn3_styles.add(style_key)
            if _is_tcvn3_caps_font(font_name) or _is_tcvn3_caps_font(ext_family):
                tcvn3_caps_styles.add(style_key)
            style.dxf.font = "DejaVuSans.ttf"
            if ext_family:
                style.set_extended_font_data("DejaVu Sans", italic=italic, bold=bold)

    def _style_flags(entity) -> tuple[bool, bool]:
        style_key = entity.dxf.get("style", "Standard").lower()
        return style_key in tcvn3_styles, style_key in tcvn3_caps_styles

    def _fix_text_entity(entity) -> None:
        dxftype = entity.dxftype()
        if dxftype in ("TEXT", "ATTRIB", "ATTDEF"):
            raw = entity.dxf.get("text", "")
            if raw:
                force, caps = _style_flags(entity)
                entity.dxf.text = _convert_tcvn3_segment(raw, force=force, uppercase=caps)
        elif dxftype == "MTEXT":
            raw = entity.text
            if raw:
                force, caps = _style_flags(entity)
                entity.text = _convert_mtext_value(raw, force=force, uppercase=caps)
        elif dxftype == "DIMENSION":
            raw = entity.dxf.get("text", "")
            if raw:
                entity.dxf.text = _convert_tcvn3_segment(raw)

    for block in doc.blocks:
        for entity in block:
            _fix_text_entity(entity)
            if entity.dxftype() == "INSERT":
                for attrib in entity.attribs:
                    _fix_text_entity(attrib)


def _box_area(box: BoundingBox2d) -> float:
    return max(0.0, box.size.x) * max(0.0, box.size.y)


def _overlap_area(a: BoundingBox2d, b: BoundingBox2d) -> float:
    dx = min(a.extmax.x, b.extmax.x) - max(a.extmin.x, b.extmin.x)
    dy = min(a.extmax.y, b.extmax.y) - max(a.extmin.y, b.extmin.y)
    if dx <= 0.0 or dy <= 0.0:
        return 0.0
    return dx * dy


def _is_entity_visible(entity, doc) -> bool:
    if entity.dxftype() in ("XLINE", "RAY"):
        return False
    if entity.dxf.get("invisible", 0) == 1:
        return False
    layer_name = entity.dxf.get("layer", "0")
    if layer_name in doc.layers:
        layer = doc.layers.get(layer_name)
        return layer.is_on() and not layer.is_frozen()
    return True


def _rect_from_polyline(entity) -> BoundingBox2d | None:
    dxftype = entity.dxftype()
    if dxftype == "LWPOLYLINE":
        pts = [Vec2(p[0], p[1]) for p in entity.get_points("xy")]
        closed = bool(entity.closed)
    elif dxftype == "POLYLINE" and entity.is_2d_polyline:
        pts = [Vec2(v.dxf.location.x, v.dxf.location.y) for v in entity.vertices]
        closed = bool(entity.is_closed)
    else:
        return None

    if len(pts) == 5 and pts[0].isclose(pts[-1], abs_tol=1e-3):
        pts = pts[:-1]
        closed = True
    if not closed or len(pts) != 4:
        return None

    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    w, h = x_max - x_min, y_max - y_min
    if w <= 0.0 or h <= 0.0:
        return None

    aspect = w / h
    if not (0.25 <= aspect <= 8.0):
        return None

    tol = max(w, h) * 1e-3
    edges = []
    for i in range(4):
        p1, p2 = pts[i], pts[(i + 1) % 4]
        is_h = abs(p1.y - p2.y) <= tol and abs(p1.x - p2.x) > tol
        is_v = abs(p1.x - p2.x) <= tol and abs(p1.y - p2.y) > tol
        if is_h == is_v:
            return None
        edges.append(is_h)

    if edges[0] == edges[1] or edges[1] == edges[2] or edges[2] == edges[3]:
        return None

    return BoundingBox2d([Vec2(x_min, y_min), Vec2(x_max, y_max)])


def _merge_touching_boxes(
    items: list[tuple[BoundingBox2d, int]], pad: float = 0.0
) -> list[tuple[BoundingBox2d, int]]:
    """Merge bounding boxes whose edges touch or overlap until convergence."""
    current = list(items)
    while len(current) > 1:
        current.sort(key=lambda item: item[0].extmin.x)
        n = len(current)
        parent = list(range(n))

        def find(x: int) -> int:
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a: int, b: int) -> None:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra

        for i in range(n):
            box_i = current[i][0]
            max_xi = box_i.extmax.x + pad
            min_yi = box_i.extmin.y - pad
            max_yi = box_i.extmax.y + pad
            for j in range(i + 1, n):
                box_j = current[j][0]
                if box_j.extmin.x > max_xi:
                    break
                if box_j.extmax.y >= min_yi and box_j.extmin.y <= max_yi:
                    union(i, j)

        groups: dict[int, tuple[BoundingBox2d, int]] = {}
        for idx, (box, count) in enumerate(current):
            root = find(idx)
            if root not in groups:
                groups[root] = (BoundingBox2d([box.extmin, box.extmax]), count)
            else:
                merged_box, merged_count = groups[root]
                merged_box.extend(box)
                groups[root] = (merged_box, merged_count + count)

        merged = list(groups.values())
        if len(merged) == len(current):
            return merged
        current = merged
    return current


def _combined_box_and_count(
    items: list[tuple[BoundingBox2d, int]]
) -> tuple[BoundingBox2d, int]:
    total_box = BoundingBox2d()
    total_count = 0
    for box, count in items:
        total_box.extend(box)
        total_count += count
    return total_box, total_count


def _split_axis(
    items: list[tuple[BoundingBox2d, int]], axis: int
) -> list[list[tuple[BoundingBox2d, int]]]:
    """Split items along whitespace gaps on the given axis (0=x, 1=y)."""
    if len(items) < 2:
        return [items]

    get_min = (lambda b: b.extmin.x) if axis == 0 else (lambda b: b.extmin.y)
    get_max = (lambda b: b.extmax.x) if axis == 0 else (lambda b: b.extmax.y)

    sorted_items = sorted(items, key=lambda item: get_min(item[0]))
    groups: list[list[tuple[BoundingBox2d, int]]] = [[sorted_items[0]]]
    cur_max = get_max(sorted_items[0][0])

    for item in sorted_items[1:]:
        if get_min(item[0]) > cur_max:
            groups.append([item])
            cur_max = get_max(item[0])
        else:
            groups[-1].append(item)
            cur_max = max(cur_max, get_max(item[0]))

    if len(groups) < 2:
        return [items]

    # Merge tiny side groups into nearest neighbor so small labels don't split off
    summaries = [_combined_box_and_count(g) for g in groups]
    max_area = max(_box_area(b) for b, _ in summaries)
    significant_indices = [
        i
        for i, (b, count) in enumerate(summaries)
        if count >= 10 and _box_area(b) >= 0.03 * max_area
    ]
    if len(significant_indices) < 2:
        return [items]

    merged_groups: list[list[tuple[BoundingBox2d, int]]] = [[] for _ in significant_indices]
    sig_centers = [
        (get_min(summaries[i][0]) + get_max(summaries[i][0])) * 0.5
        for i in significant_indices
    ]
    for idx, group in enumerate(groups):
        box, _ = summaries[idx]
        center = (get_min(box) + get_max(box)) * 0.5
        nearest = min(
            range(len(significant_indices)),
            key=lambda k: abs(center - sig_centers[k]),
        )
        merged_groups[nearest].extend(group)
    return [g for g in merged_groups if g]


def _split_by_whitespace(
    items: list[tuple[BoundingBox2d, int]]
) -> list[tuple[BoundingBox2d, int]]:
    """Recursively split unbordered drawings along whitespace bands (XY-cut)."""
    def _recurse(group: list[tuple[BoundingBox2d, int]]) -> list[list[tuple[BoundingBox2d, int]]]:
        y_parts = _split_axis(group, axis=1)
        if len(y_parts) > 1:
            result = []
            for part in y_parts:
                result.extend(_recurse(part))
            return result
        x_parts = _split_axis(group, axis=0)
        if len(x_parts) > 1:
            result = []
            for part in x_parts:
                result.extend(_recurse(part))
            return result
        return [group]

    return [_combined_box_and_count(g) for g in _recurse(items)]


def _sort_sheet_boxes(boxes: list[BoundingBox2d]) -> list[BoundingBox2d]:
    """Order sheets top-to-bottom (descending Y), left-to-right (ascending X)."""
    if len(boxes) <= 1:
        return boxes

    by_top = sorted(boxes, key=lambda b: -b.extmax.y)
    rows: list[list[BoundingBox2d]] = []
    for box in by_top:
        placed = False
        for row in rows:
            ref = row[0]
            overlap_y = min(ref.extmax.y, box.extmax.y) - max(ref.extmin.y, box.extmin.y)
            min_h = min(ref.size.y, box.size.y)
            if min_h > 0 and overlap_y >= 0.5 * min_h:
                row.append(box)
                placed = True
                break
        if not placed:
            rows.append([box])

    ordered: list[BoundingBox2d] = []
    for row in rows:
        row.sort(key=lambda b: b.extmin.x)
        ordered.extend(row)
    return ordered


def detect_modelspace_sheets(doc, msp, bbox_cache) -> list[BoundingBox2d]:
    """Detect separate drawing sheet regions inside modelspace."""
    entity_boxes: list[tuple[object, BoundingBox2d]] = []
    for entity in msp:
        if not _is_entity_visible(entity, doc):
            continue
        box = ezdxf.bbox.extents([entity], fast=True, cache=bbox_cache)
        if box.has_data:
            entity_boxes.append((entity, BoundingBox2d([box.extmin, box.extmax])))

    if not entity_boxes:
        return []

    # 1. Explicit rectangular frames (closed polylines or enclosing INSERT blocks)
    candidates: list[tuple[BoundingBox2d, bool]] = []
    for entity, box2d in entity_boxes:
        rect = _rect_from_polyline(entity)
        if rect is not None:
            candidates.append((rect, False))
            continue
        if entity.dxftype() == "INSERT":
            w, h = box2d.size.x, box2d.size.y
            if w > 0.0 and h > 0.0 and 0.25 <= (w / h) <= 8.0:
                candidates.append((box2d, True))

    if candidates:
        candidates.sort(key=lambda item: _box_area(item[0]), reverse=True)
        top_frames: list[tuple[BoundingBox2d, bool]] = []
        for cand_box, is_insert in candidates:
            cand_area = _box_area(cand_box)
            if cand_area <= 0.0:
                continue
            nested = any(
                _overlap_area(cand_box, kept_box) / cand_area >= 0.7
                for kept_box, _ in top_frames
            )
            if not nested:
                top_frames.append((cand_box, is_insert))

        max_area = max(_box_area(b) for b, _ in top_frames)
        valid_frames: list[BoundingBox2d] = []
        covered_entities = 0
        for frame_box, is_insert in top_frames:
            if _box_area(frame_box) < 0.10 * max_area:
                continue
            inner_count = sum(
                1
                for _, ebox in entity_boxes
                if _box_area(ebox) > 0.0
                and _overlap_area(ebox, frame_box) / _box_area(ebox) >= 0.5
            )
            if inner_count >= (3 if is_insert else 2):
                valid_frames.append(frame_box)
                covered_entities += inner_count

        if len(valid_frames) >= 2 and covered_entities >= 0.4 * len(entity_boxes):
            return _sort_sheet_boxes(valid_frames)

    # 2. Fallback: connected bounding-box clusters + XY whitespace splitting
    components = _merge_touching_boxes([(box, 1) for _, box in entity_boxes])
    if len(components) >= 2:
        non_stray = [(b, c) for b, c in components if c >= 5]
        if len(non_stray) >= 2:
            components = non_stray

    if len(components) > 40:
        split_components = _split_by_whitespace(components)
        if 2 <= len(split_components) < len(components):
            components = split_components
        elif len(split_components) > 100:
            return []

    if len(components) >= 2:
        max_area = max(_box_area(b) for b, _ in components)
        significant = [
            (b, c)
            for b, c in components
            if c >= 5 and _box_area(b) >= 0.02 * max_area
        ]
        if len(significant) >= 2:
            return _sort_sheet_boxes([b for b, _ in significant])

    return []


def get_paperspace_layouts(doc):
    """Return active non-empty paperspace layouts in tab order."""
    layouts = []
    for name in doc.layouts.names_in_taborder():
        if name.lower() == "model":
            continue
        dxf_layout = doc.layouts.get(name)
        has_content = any(
            e.dxftype() != "VIEWPORT" or e.dxf.get("id", 0) > 1
            for e in dxf_layout
        )
        if has_content:
            layouts.append(dxf_layout)
    return layouts


def _render_player_region(recorder: Recorder, region_box: BoundingBox2d) -> bytes | None:
    """Render a cropped region from a recorded layout into single-page PDF bytes."""
    pad = max(region_box.size.x, region_box.size.y) * 0.005
    padded_box = BoundingBox2d([
        Vec2(region_box.extmin.x - pad, region_box.extmin.y - pad),
        Vec2(region_box.extmax.x + pad, region_box.extmax.y + pad),
    ])

    subset_records = [
        copy.deepcopy(rec)
        for rec in recorder.records
        if (rec_box := rec.bbox()).has_data and padded_box.has_intersection(rec_box)
    ]
    if not subset_records:
        return None

    player = Player()
    player.config = recorder.config
    player.background = recorder.background
    player.records = subset_records
    player.properties = recorder.properties

    page_backend = pymupdf.PyMuPdfBackend()
    player.replay(page_backend)

    return page_backend.get_pdf_bytes(
        layout.Page(0, 0, layout.Units.mm),
        settings=layout.Settings(crop_at_margins=True),
        render_box=padded_box,
    )


def _write_merged_pdf(pages_bytes: list[bytes], pdf_file: Path) -> int:
    pdf_file.parent.mkdir(parents=True, exist_ok=True)
    if len(pages_bytes) == 1:
        pdf_file.write_bytes(pages_bytes[0])
        return 1

    merged = fitz.open()
    try:
        for page_bytes in pages_bytes:
            with fitz.open("pdf", page_bytes) as page_doc:
                merged.insert_pdf(page_doc)
        merged.save(pdf_file)
    finally:
        merged.close()
    return len(pages_bytes)


def create_render_config(
    export_color: bool = False,
    preserve_lineweights: bool = True,
):
    """Create render configuration for color/B&W output and lineweight preservation."""
    color_policy = (
        drawing_config.ColorPolicy.COLOR
        if export_color
        else drawing_config.ColorPolicy.BLACK
    )
    return drawing_config.Configuration(
        color_policy=color_policy,
        background_policy=drawing_config.BackgroundPolicy.WHITE,
        lineweight_policy=drawing_config.LineweightPolicy.ABSOLUTE,
        lineweight_scaling=1.0 if preserve_lineweights else 0.0,
    )


def create_black_white_render_config():
    """Render every CAD entity in black on a white page background."""
    return create_render_config(export_color=False, preserve_lineweights=True)


def dxf_to_pdf(
    dxf_file,
    pdf_file,
    export_color: bool = False,
    preserve_lineweights: bool = True,
):
    doc = ezdxf.readfile(dxf_file)
    normalize_vietnamese_fonts(doc)
    bbox_cache = ezdxf.bbox.Cache()
    pages_bytes: list[bytes] = []
    render_config = create_render_config(
        export_color=export_color,
        preserve_lineweights=preserve_lineweights,
    )

    psp_layouts = get_paperspace_layouts(doc)
    if psp_layouts:
        for psp in psp_layouts:
            backend = pymupdf.PyMuPdfBackend()
            Frontend(
                RenderContext(doc),
                backend,
                config=render_config,
                bbox_cache=bbox_cache,
            ).draw_layout(psp, finalize=True)

            dxf_page = layout.Page.from_dxf_layout(psp.dxf_layout)
            if dxf_page.width <= 0 or dxf_page.height <= 0:
                dxf_page = layout.Page(0, 0, layout.Units.mm)

            pages_bytes.append(backend.get_pdf_bytes(dxf_page))
    else:
        msp = doc.modelspace()
        sheet_boxes = detect_modelspace_sheets(doc, msp, bbox_cache)
        ctx = RenderContext(doc)
        msp_layout_properties = (
            drawing_properties.LayoutProperties(
                msp.name,
                "#ffffff",
                "#000000",
                units=ctx.units,
            )
            if export_color
            else None
        )

        if len(sheet_boxes) >= 2:
            recorder = Recorder()
            Frontend(
                ctx,
                recorder,
                config=render_config,
                bbox_cache=bbox_cache,
            ).draw_layout(
                msp,
                finalize=True,
                layout_properties=msp_layout_properties,
            )

            for sheet_box in sheet_boxes:
                page_bytes = _render_player_region(recorder, sheet_box)
                if page_bytes:
                    pages_bytes.append(page_bytes)

        if not pages_bytes:
            backend = pymupdf.PyMuPdfBackend()
            Frontend(
                RenderContext(doc),
                backend,
                config=render_config,
                bbox_cache=bbox_cache,
            ).draw_layout(
                msp,
                finalize=True,
                layout_properties=msp_layout_properties,
            )
            pages_bytes.append(
                backend.get_pdf_bytes(layout.Page(0, 0, layout.Units.mm))
            )

    return _write_merged_pdf(pages_bytes, pdf_file)


def batch_convert(
    input_dir,
    output_dir,
    oda_path,
    export_color: bool = False,
    preserve_lineweights: bool = True,
):
    input_dir = Path(input_dir).expanduser().resolve()
    output_dir = Path(output_dir).expanduser().resolve()
    oda_path = resolve_oda_path(oda_path)
    configure_ezdxf_fonts()

    if not input_dir.is_dir():
        print(f"Input directory not found: {input_dir}")
        return

    files = sorted(
        p for p in input_dir.iterdir()
        if p.is_file() and p.suffix.lower() == ".dwg"
    )

    if not files:
        print("No DWG files found.")
        return

    print(f"Found {len(files)} DWG files.")

    for index, dwg_file in enumerate(files, 1):
        print(f"\n[{index}/{len(files)}] {dwg_file.name}")

        try:
            with tempfile.TemporaryDirectory() as temp:
                temp_dir = Path(temp)

                dxf_file = dwg_to_dxf(
                    dwg_file,
                    temp_dir / "dxf",
                    oda_path
                )

                pdf_file = output_dir / f"{dwg_file.stem}.pdf"

                page_count = dxf_to_pdf(
                    dxf_file,
                    pdf_file,
                    export_color=export_color,
                    preserve_lineweights=preserve_lineweights,
                )

                print(f"SUCCESS: {pdf_file} ({page_count} page(s))")

        except Exception as error:
            print(f"FAILED: {dwg_file.name}")
            print(f"Reason: {error}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Batch DWG to PDF converter"
    )

    parser.add_argument("--input", default="input")
    parser.add_argument("--output", default="output")
    parser.add_argument(
        "--oda",
        required=True,
        help="Path to ODAFileConverter executable"
    )
    parser.add_argument(
        "--color",
        action="store_true",
        help="Export PDF in color instead of black and white"
    )
    parser.add_argument(
        "--no-lineweights",
        action="store_true",
        help="Render uniform thin strokes instead of preserving CAD lineweights"
    )

    args = parser.parse_args()

    batch_convert(
        args.input,
        args.output,
        args.oda,
        export_color=args.color,
        preserve_lineweights=not args.no_lineweights,
    )