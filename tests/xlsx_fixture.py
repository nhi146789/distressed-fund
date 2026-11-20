"""Build a workbook that holds formulas *and* their cached values, as Excel saves them.

openpyxl writes one or the other: a formula with no cached value, or a value with no
formula. A real Excel file has both, and the grader reads both — so a fixture with only
one half cannot test it. This writes values with openpyxl, then injects `<f>` elements
into the sheet XML, which is what Excel's own output looks like.
"""
from __future__ import annotations

import re
import shutil
import zipfile
from pathlib import Path


def add_formulas(path: Path, sheet_index: int, formulas: dict[str, str]) -> None:
    """Give these cells (A1 refs) a formula alongside the value already written."""
    src = Path(str(path) + ".tmp")
    shutil.move(path, src)
    target = f"xl/worksheets/sheet{sheet_index}.xml"
    with zipfile.ZipFile(src) as zin, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == target:
                data = _inject(data.decode("utf-8"), formulas).encode("utf-8")
            zout.writestr(item, data)
    src.unlink()


def _inject(xml: str, formulas: dict[str, str]) -> str:
    for ref, f in formulas.items():
        # <c r="C20" s="3"><v>12.3</v></c>  ->  <c r="C20" s="3"><f>…</f><v>12.3</v></c>
        pat = re.compile(rf'(<c r="{ref}"[^>]*>)(\s*<v>)')
        esc = f.lstrip("=").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        xml, n = pat.subn(rf'\1<f>{esc}</f>\2', xml, count=1)
        if not n:                       # an empty cell: give it a formula and no value
            pat2 = re.compile(rf'<c r="{ref}"([^>]*)/>')
            xml = pat2.sub(rf'<c r="{ref}"\1><f>{esc}</f></c>', xml, count=1)
    return xml
