"""One-time seed: import user's CSV into Sanity_Sprint_Tracker.xlsx"""
import csv
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
from excel_io import (
    CHECKPOINT_DATA_START, CHECKPOINT_HEADER_ROW, EXCEL_PATH,
    STORY_DATA_START, STORY_HEADER_ROW, _init_sheet, ensure_workbook,
)
from openpyxl import Workbook, load_workbook

CSV_PATH = r"c:\Users\TejasNimbalkar\Downloads\Sanity & Sprint Update(Sprint 2026.csv"
SPRINT_NAME = "Sprint 2026.8"


def main():
    if not os.path.exists(CSV_PATH):
        print(f"CSV not found: {CSV_PATH}")
        return

    rows = []
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            with open(CSV_PATH, "r", encoding=enc) as f:
                rows = list(csv.reader(f))
            break
        except UnicodeDecodeError:
            rows = None
    if not rows:
        print("Could not read CSV encoding")
        return

    stories, checkpoints = [], []
    mode = "stories"
    for row in rows[1:]:
        padded = row + [""] * 12
        b = padded[1].strip() if len(padded) > 1 else ""
        if not b and mode == "stories":
            if stories:
                mode = "checkpoints"
            continue
        if mode == "checkpoints":
            if b == "Module" or (not b and not padded[2].strip()):
                continue
            if b:
                checkpoints.append({
                    "Module": b,
                    "Checkpoint": padded[2].strip(),
                    "QA Name": padded[3].strip(),
                    "Manual": padded[4].strip(),
                    "Automation": padded[5].strip() if len(padded) > 5 else "",
                })
        else:
            if b.startswith("TM-"):
                stories.append({
                    "Story": b,
                    "Story Description": padded[2].strip(),
                    "QA Name": padded[3].strip(),
                    "Backward": padded[4].strip(),
                    "Mobile": padded[5].strip(),
                    "Timezone": padded[6].strip(),
                    "Audit Log": padded[7].strip(),
                    "PHI Masking": padded[8].strip(),
                    "Cross Browser": padded[9].strip(),
                    "Cross Story Testing": padded[10].strip(),
                    "Performace report": padded[11].strip() if len(padded) > 11 else "",
                })

    os.makedirs(os.path.dirname(EXCEL_PATH), exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = SPRINT_NAME
    _init_sheet(ws)

    for i, s in enumerate(stories):
        r = STORY_DATA_START + i
        ws.cell(r, 2, s["Story"])
        ws.cell(r, 3, s["Story Description"])
        ws.cell(r, 4, s["QA Name"])
        for j, key in enumerate(["Backward", "Mobile", "Timezone", "Audit Log", "PHI Masking",
                                  "Cross Browser", "Cross Story Testing", "Performace report"], 5):
            ws.cell(r, j, s.get(key, ""))

    for i, c in enumerate(checkpoints):
        r = CHECKPOINT_DATA_START + i
        ws.cell(r, 2, c["Module"])
        ws.cell(r, 3, c["Checkpoint"])
        ws.cell(r, 4, c["QA Name"])
        ws.cell(r, 5, c["Manual"])
        ws.cell(r, 6, c["Automation"])

    wb.save(EXCEL_PATH)
    print(f"Seeded {len(stories)} stories, {len(checkpoints)} checkpoints -> {EXCEL_PATH}")


if __name__ == "__main__":
    main()
