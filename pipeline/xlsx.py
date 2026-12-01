"""Escritura del xlsx (xlsxwriter en modo constant_memory: ~120k filas sin cargarlas en Excel)."""

import os
import tempfile
from pathlib import Path

import xlsxwriter

GREEN = "#0F766E"
BLACK = "#000000"
ID_COLUMNS = {"campaign_id", "adgroup_id"}  # cabeceras en negro; el resto en verde
MAX_WIDTH = 60  # ancho máximo de columna


def header_width(header: str) -> int:
    return 30 if len(header) > 40 else max(14, min(len(header) + 4, 40))


def write_workbook(path, sheets) -> None:
    """`sheets`: lista de (nombre, cabeceras, filas, oculta). Todo se escribe como texto.

    Falla con un mensaje que dice pestaña, fila y columna si una celda no es texto, si una fila no
    tiene tantas celdas como cabeceras o si algo no entra en Excel (celda de más de 32.767
    caracteres, más de 1.048.576 filas o 16.384 columnas): xlsxwriter lo recortaría en silencio.
    El archivo se escribe en una carpeta temporal y reemplaza al destino solo al terminar: si
    falla, el xlsx anterior queda intacto y no sobran temporales.
    """
    path = Path(path)
    if sheets and sheets[0][3]:
        raise ValueError("La primera pestaña no puede estar oculta (Excel la dejaría visible)")
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".xlsx-") as tmp:
        tmp_path = Path(tmp) / path.name
        wb = xlsxwriter.Workbook(str(tmp_path), {"constant_memory": True, "tmpdir": tmp})
        text = wb.add_format({"num_format": "@"})
        head = {"num_format": "@", "bold": True, "font_color": "#FFFFFF"}
        green = wb.add_format({**head, "bg_color": GREEN})
        black = wb.add_format({**head, "bg_color": BLACK})
        for name, headers, rows, hidden in sheets:
            rows = list(rows)
            ws = wb.add_worksheet(name)
            ws.hide_gridlines(2)
            ws.freeze_panes(1, 0)
            for col, header in enumerate(headers):
                longest = max(
                    (len(r[col]) for r in rows if col < len(r) and isinstance(r[col], str)),
                    default=0,
                )
                width = max(header_width(header), min(longest + 2, MAX_WIDTH))
                ws.set_column(col, col, width, text)
                ws.write_string(0, col, header, black if header in ID_COLUMNS else green)
            for i, row in enumerate(rows, start=1):
                if len(row) != len(headers):
                    raise ValueError(
                        f"{name}, fila {i}: {len(row)} celdas y {len(headers)} cabeceras"
                    )
                for col, value in enumerate(row):
                    where = f"{name}, fila {i}, columna {col} ({headers[col]})"
                    if not isinstance(value, str):
                        raise TypeError(f"{where}: {value!r} no es texto")
                    if ws.write_string(i, col, value, text) != 0:
                        raise ValueError(
                            f"{where}: no entra en Excel (máx. 32.767 caracteres por celda, "
                            "1.048.576 filas y 16.384 columnas)"
                        )
            if hidden:
                ws.hide()
        wb.close()
        os.replace(tmp_path, path)
