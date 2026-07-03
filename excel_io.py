"""Read/write sprint tracker Excel in SharePoint-compatible format."""
from __future__ import annotations

import os
import re
import shutil
from copy import copy
from datetime import datetime
from threading import Lock

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
EXCEL_PATH = os.path.join(DATA_DIR, "Sanity_Sprint_Tracker.xlsx")
BACKUP_DIR = os.path.join(DATA_DIR, "backups")

STORY_HEADER_ROW = 2
STORY_DATA_START = 3
CHECKPOINT_HEADER_ROW = 26
CHECKPOINT_DATA_START = 27
STORY_COLS = 11  # B..L
CHECKPOINT_COLS = 5  # B..F

STORY_HEADERS = [
    "Story", "Story Description", "QA Name", "Backward", "Mobile",
    "Timezone", "Audit Log", "PHI Masking", "Cross Browser",
    "Cross Story Testing", "Performace report",
]
CHECKPOINT_HEADERS = ["Module", "Checkpoint", "QA Name", "Manual", "Automation"]

HEADER_FILL = PatternFill("solid", fgColor="ED7D31")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
ALT_FILL = PatternFill("solid", fgColor="DCE6F1")
THIN = Side(style="thin", color="B4B4B4")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

_file_lock = Lock()


def _cell_val(v) -> str:
    if v is None:
        return ""
    return str(v).strip()


def _is_sprint_sheet(name: str) -> bool:
    return bool(re.match(r"^Sprint\s+\d{4}\.\d+$", name, re.I))


def _style_header_row(ws, row: int, col_count: int, start_col: int = 2):
    for c in range(start_col, start_col + col_count):
        cell = ws.cell(row, c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER


def _style_data_cell(cell, alt: bool):
    cell.border = BORDER
    cell.alignment = Alignment(vertical="center", wrap_text=True)
    if alt:
        cell.fill = ALT_FILL


def ensure_workbook() -> str:
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(EXCEL_PATH):
        wb = Workbook()
        ws = wb.active
        ws.title = "Sprint 2026.8"
        _init_sheet(ws)
        wb.save(EXCEL_PATH)
    return EXCEL_PATH


def _init_sheet(ws):
    ws["A1"] = "Environment:"
    ws["B1"] = "QA"
    ws["A1"].font = Font(bold=True)

    for i, h in enumerate(STORY_HEADERS):
        ws.cell(STORY_HEADER_ROW, 2 + i, h)
    _style_header_row(ws, STORY_HEADER_ROW, STORY_COLS)

    for i, h in enumerate(CHECKPOINT_HEADERS):
        ws.cell(CHECKPOINT_HEADER_ROW, 2 + i, h)
    _style_header_row(ws, CHECKPOINT_HEADER_ROW, CHECKPOINT_COLS)

    widths = {2: 14, 3: 52, 4: 14, 5: 12, 6: 12, 7: 12, 8: 14, 9: 14, 10: 18, 11: 20, 12: 14}
    for col, w in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = w


def list_sprints() -> list[str]:
    ensure_workbook()
    wb = load_workbook(EXCEL_PATH, read_only=True, data_only=True)
    names = [s for s in wb.sheetnames if _is_sprint_sheet(s)]
    wb.close()
    return sorted(names, key=lambda n: [int(x) for x in re.findall(r"\d+", n)])


def _read_stories(ws) -> list[dict]:
    rows = []
    r = STORY_DATA_START
    while r < CHECKPOINT_HEADER_ROW - 1:
        story = _cell_val(ws.cell(r, 2).value)
        if not story:
            break
        row = {"row": r}
        for i, h in enumerate(STORY_HEADERS):
            row[h] = _cell_val(ws.cell(r, 2 + i).value)
        rows.append(row)
        r += 1
    return rows


def _read_checkpoints(ws) -> list[dict]:
    rows = []
    r = CHECKPOINT_DATA_START
    while r <= ws.max_row + 5:
        mod = _cell_val(ws.cell(r, 2).value)
        cp = _cell_val(ws.cell(r, 3).value)
        if not mod and not cp:
            if r > CHECKPOINT_DATA_START + 2:
                break
            r += 1
            continue
        row = {"row": r}
        for i, h in enumerate(CHECKPOINT_HEADERS):
            row[h] = _cell_val(ws.cell(r, 2 + i).value)
        rows.append(row)
        r += 1
    return rows


def read_sheet(sprint: str) -> dict:
    ensure_workbook()
    with _file_lock:
        wb = load_workbook(EXCEL_PATH, data_only=True)
        if sprint not in wb.sheetnames:
            wb.close()
            raise KeyError(f"Sprint '{sprint}' not found")
        ws = wb[sprint]
        data = {
            "sprint": sprint,
            "environment": _cell_val(ws["B1"].value) or "QA",
            "stories": _read_stories(ws),
            "checkpoints": _read_checkpoints(ws),
            "updated_at": datetime.fromtimestamp(os.path.getmtime(EXCEL_PATH)).isoformat(),
        }
        wb.close()
    return data


def read_all() -> dict:
    sprints = list_sprints()
    return {"sprints": sprints, "sheets": {s: read_sheet(s) for s in sprints}}


def _write_stories(ws, stories: list[dict]):
    for r in range(STORY_DATA_START, CHECKPOINT_HEADER_ROW - 1):
        for c in range(2, 2 + STORY_COLS):
            ws.cell(r, c, None)

    for idx, story in enumerate(stories):
        r = STORY_DATA_START + idx
        for i, h in enumerate(STORY_HEADERS):
            ws.cell(r, 2 + i, story.get(h, ""))
            _style_data_cell(ws.cell(r, 2 + i), idx % 2 == 1)


def _write_checkpoints(ws, checkpoints: list[dict]):
    max_r = CHECKPOINT_DATA_START + 200
    for r in range(CHECKPOINT_DATA_START, max_r):
        for c in range(2, 2 + CHECKPOINT_COLS):
            ws.cell(r, c, None)

    for idx, cp in enumerate(checkpoints):
        r = CHECKPOINT_DATA_START + idx
        for i, h in enumerate(CHECKPOINT_HEADERS):
            ws.cell(r, 2 + i, cp.get(h, ""))
            _style_data_cell(ws.cell(r, 2 + i), idx % 2 == 1)


def write_sheet(sprint: str, stories: list[dict], checkpoints: list[dict], environment: str = "QA") -> dict:
    ensure_workbook()
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    shutil.copy2(EXCEL_PATH, os.path.join(BACKUP_DIR, f"backup_{ts}.xlsx"))

    with _file_lock:
        wb = load_workbook(EXCEL_PATH)
        if sprint not in wb.sheetnames:
            wb.close()
            raise KeyError(f"Sprint '{sprint}' not found")
        ws = wb[sprint]
        ws["B1"] = environment
        _write_stories(ws, stories)
        _write_checkpoints(ws, checkpoints)
        wb.save(EXCEL_PATH)
        wb.close()

    return read_sheet(sprint)


def create_sprint(name: str, copy_from: str | None = None) -> dict:
    if not _is_sprint_sheet(name):
        raise ValueError("Name must be like 'Sprint 2026.9'")

    ensure_workbook()
    with _file_lock:
        wb = load_workbook(EXCEL_PATH)
        if name in wb.sheetnames:
            wb.close()
            raise ValueError(f"Sprint '{name}' already exists")

        if copy_from and copy_from in wb.sheetnames:
            src = wb[copy_from]
            ws = wb.copy_worksheet(src)
            ws.title = name
            for row in ws.iter_rows(min_row=STORY_DATA_START, max_row=CHECKPOINT_HEADER_ROW - 2, min_col=2, max_col=12):
                for cell in row:
                    if cell.column >= 5:
                        cell.value = None
            for row in ws.iter_rows(min_row=CHECKPOINT_DATA_START, max_row=CHECKPOINT_DATA_START + 200, min_col=5, max_col=6):
                for cell in row:
                    cell.value = None
        else:
            ws = wb.create_sheet(name)
            _init_sheet(ws)

        wb.save(EXCEL_PATH)
        wb.close()

    return read_sheet(name)


def delete_sprint(name: str) -> None:
    sprints = list_sprints()
    if len(sprints) <= 1:
        raise ValueError("Cannot delete the only sprint sheet")
    with _file_lock:
        wb = load_workbook(EXCEL_PATH)
        if name not in wb.sheetnames:
            wb.close()
            raise KeyError(f"Sprint '{name}' not found")
        del wb[name]
        wb.save(EXCEL_PATH)
        wb.close()


def file_version() -> str:
    ensure_workbook()
    return str(int(os.path.getmtime(EXCEL_PATH) * 1000))
