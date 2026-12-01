r"""CLI del pipeline: reporte de keywords + schema del país -> xlsx de 5 pestañas.

python pipeline/run.py --country BRA --language POR [--report <reporte.csv>] \
    [--schema <schema.xlsx>] [--output-dir output/] [--filter-by conversions|impressions]

Los reportes viven en data/keyword_reports/ y los schemas en data/schemas/. Sin --report ni
--schema se usa el más reciente de ese país e idioma: del reporte, el periodo que termina más
tarde (a igual fin, el más largo); del schema, el modificado más recientemente. Si hay más de
uno, avisa cuál usó. Ambos aceptan una ruta o solo el nombre del archivo dentro de su carpeta.
"""

import argparse
import re
import sys
import zipfile
from datetime import date
from fnmatch import fnmatch
from pathlib import Path

from xlsxwriter.exceptions import XlsxWriterException

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))  # raíz del repo, para importar pipeline

from pipeline.build import PERIOD, run

REPORTS_DIR = ROOT / "data" / "keyword_reports"
SCHEMAS_DIR = ROOT / "data" / "schemas"
CODE = re.compile(r"[A-Za-z]{2,3}")
# Problemas de los archivos o de la carpeta de salida: se muestran como mensaje, no como traza.
EXPECTED_ERRORS = (ValueError, OSError, zipfile.BadZipFile, XlsxWriterException)


def code(value: str) -> str:
    """Código de país o idioma (2 o 3 letras), en mayúsculas."""
    if not CODE.fullmatch(value):
        raise argparse.ArgumentTypeError(f"'{value}' no es un código de 2 o 3 letras (p.ej. BRA)")
    return value.upper()


def period_key(path: Path) -> tuple:
    """Para ordenar reportes: fin del periodo y, a igual fin, el que empieza antes (más largo)."""
    m = PERIOD.search(path.name)
    try:
        return (
            (date.fromisoformat(m[2]), -date.fromisoformat(m[1]).toordinal())
            if m
            else (date.min, 0)
        )
    except ValueError:  # fechas con formato AAAA-MM-DD pero imposibles
        return (date.min, 0)


def newest_report(paths: list[Path]) -> Path:
    return max(paths, key=lambda p: (*period_key(p), p.name))


def newest_schema(paths: list[Path]) -> Path:
    return max(paths, key=lambda p: (p.stat().st_mtime, p.name))


def find(folder: Path, pattern: str, arg: Path | None, newest) -> Path:
    """Ruta dada, nombre dentro de `folder`, o el archivo más reciente (`newest`) que cumpla
    `pattern`. Un nombre suelto se busca primero en `folder`; una ruta, tal cual, luego desde
    la raíz del proyecto."""
    if arg:
        tries = [folder / arg, arg] if arg.parent == Path() else [arg, ROOT / arg, folder / arg]
        path = next((p for p in tries if p.is_file()), None)
        if path is None:
            if any(p.is_dir() for p in tries):
                raise SystemExit(f"{arg} es una carpeta, no un archivo")
            raise SystemExit("No existe el archivo: " + " ni ".join(str(p) for p in tries))
        return path
    found = [
        p for p in folder.iterdir() if p.is_file() and fnmatch(p.name.lower(), pattern.lower())
    ]
    if not found:
        raise SystemExit(f"No hay archivos {pattern} en {folder}")
    path = newest(found)
    if len(found) > 1:
        names = ", ".join(sorted(p.name for p in found))
        print(f"Aviso: hay {len(found)} archivos {pattern}: {names}. Se usa {path.name}; "
              "con --report/--schema se elige otro.", file=sys.stderr)  # fmt: skip
    return path


def impressions_note(filter_by: str, stats: dict) -> str | None:
    """Aviso si se filtra por conversiones un reporte que parece exportado filtrado por impresiones."""
    low, total = stats["report_min_impressions"], stats["report_keywords"]
    dropped = (
        total
        - stats["keywords_selected"]
        - stats["keywords_inactive"]
        - stats["keywords_other_language"]
    )
    if filter_by == "conversions" and low and dropped > 0:
        return (
            f"Aviso: el reporte no trae keywords con 0 impresiones (mínimo {low}), así que parece "
            f"exportado filtrado por impresiones. Con --filter-by conversions se descartan {dropped} "
            f"de {total} keywords sin conversiones; con --filter-by impressions se conservan todas."
        )
    return None


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--country", required=True, type=code, help="código de país, p.ej. BRA")
    p.add_argument("--language", required=True, type=code, help="código de idioma, p.ej. POR")
    p.add_argument("--report", type=Path, help="reporte (ruta o nombre en data/keyword_reports/)")
    p.add_argument("--schema", type=Path, help="schema (ruta o nombre en data/schemas/)")
    p.add_argument(
        "--output-dir",
        type=Path,
        default=ROOT / "output",
        help="carpeta de salida (por defecto output/ del proyecto, se ejecute desde donde se ejecute)",
    )
    p.add_argument(
        "--filter-by",
        choices=("conversions", "impressions"),
        default="conversions",
        help="con qué se filtró el reporte: conversions (Conversions > 0, por defecto) o "
        "impressions (Impr. > 0, si el reporte se exportó filtrado por impresiones)",
    )
    return p


def main() -> None:
    a = build_parser().parse_args()

    tag = f"{a.language}-{a.country}"
    report = find(REPORTS_DIR, f"{tag}_keyword-report_*.csv", a.report, newest_report)
    schema = find(SCHEMAS_DIR, f"{tag}_openAISchema_Final*.xlsx", a.schema, newest_schema)
    print(f"reporte: {report}\nschema: {schema}")

    try:
        out_path, stats = run(a.country, a.language, report, schema, a.output_dir, a.filter_by)
    except EXPECTED_ERRORS as e:
        raise SystemExit(f"Error ({type(e).__name__}): {e}") from e
    for k, v in stats.items():
        if isinstance(v, list):
            print(f"{k}: {len(v)}")
            for name in v[:10]:
                print(f"    {name}")
            if len(v) > 10:
                print(f"    ... (+{len(v) - 10})")
        else:
            print(f"{k}: {v}")
    print(f"xlsx: {out_path}")
    if note := impressions_note(a.filter_by, stats):
        print(note, file=sys.stderr)


if __name__ == "__main__":
    main()
