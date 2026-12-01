"""Reporte de keywords + schema del país -> filas de las 5 pestañas -> xlsx.

Archivos (IDIOMA y PAÍS en mayúsculas, fechas AAAA-MM-DD):
    reporte: <IDIOMA>-<PAÍS>_keyword-report_<INICIO>_<FIN>.csv
    schema:  <IDIOMA>-<PAÍS>_openAISchema_Final.xlsx (campaign_schema, adGroup_schema, creative_schema)
    salida:  <IDIOMA>-<PAÍS>_openAISchema_<INICIO>_<FIN>.xlsx
Del reporte salen los ad groups con conversiones (o con impresiones, si el reporte se filtró por
impresiones) y sus keywords. Todo lo demás (campaña, IDs,
title, copy, Link, imagen) se copia del schema. Las filas son tuplas de texto, en el orden de
las columnas de cada pestaña.
"""

import json
import re
import sys
from pathlib import Path

import pandas as pd

from .xlsx import write_workbook

TITLE_LIMIT = 24  # caracteres máximos del título
COPY_LIMIT = 48  # caracteres máximos del copy
REPORT_COLUMNS = ("Keyword", "Campaign", "Ad group", "Conversions")
# Se leen si vienen; con filter_by="impressions", "Impr." es obligatoria. Con "Keyword status" y
# "Status reasons" se descartan las keywords inactivas (si el reporte no las trae, se avisa).
OPTIONAL_REPORT_COLUMNS = ("Impr.", "Keyword status", "Status reasons")
INACTIVE_REASONS = (
    r"paused|removed|ended"  # ad group o campaña pausados, campaña eliminada o terminada
)
FILTER_COLUMNS = {"conversions": "Conversions", "impressions": "Impr."}  # criterio -> columna
PERIOD = re.compile(r"_keyword-report_(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})\.csv$", re.IGNORECASE)
HOTEL_PREFIX = "HOTEL:"  # el schema de UK nombra los hoteles 'HOTEL:<lugar>:<categoría>'
HOTEL_CAMPAIGN = ":HOTEL:"  # las campañas de hoteles se llaman '<PAÍS>:HOTEL:DEST:GLOREG'

ADGROUP_COLUMNS = (
    "campaign_name",
    "adgroup_name",
    "adgroup_id",
    "campaign_id",
    "keywords",
    "negative_keywords",
)
CREATIVE_COLUMNS = (
    "adgroup_name",
    "campaign_id",
    "adgroup_id",
    "title",
    "copy",
    "Link",
    "image_link",
)
# Ad groups del reporte que el schema no tiene, construidos para el QA. Las 6 primeras columnas son
# las de adGroup_schema (se pueden copiar allí tras revisarlas); el resto explica de dónde salen.
EXCLUDED_COLUMNS = (
    "campaign_name",
    "adgroup_name",
    "adgroup_id",
    "campaign_id",
    "keywords",
    "negative_keywords",
    "campaign_rule",
    "report_adgroup",
    "report_campaign",
    "conversions",
    "impressions",
    "keyword_count",
    "place_in_schema",
)
# Columnas de creative_schema que se leen del schema (las de adGroup_schema van en load_schema). campaign_schema se copia completo.
SCHEMA_CREATIVE_COLUMNS = ("adgroup_name", "title", "copy", "Link", "image_link")


# --- Lectura ----------------------------------------------------------------------------------


def detect_format(path) -> tuple[str, str]:
    """(encoding, separador) del reporte: Google Ads lo exporta como TSV UTF-16 o CSV UTF-8."""
    with open(path, "rb") as f:
        head = f.read(4096)
    encoding = "utf-16" if head[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    lines = head.decode(encoding, errors="ignore").splitlines()
    return encoding, "\t" if len(lines) > 2 and "\t" in lines[2] else ","


def load_keywords(path, filter_by: str = "conversions") -> pd.DataFrame:
    """Lee el reporte (2 líneas de título; TSV UTF-16 o CSV UTF-8) sin las filas 'Total: ...'."""
    encoding, sep = detect_format(path)
    wanted = {*REPORT_COLUMNS, *OPTIONAL_REPORT_COLUMNS, FILTER_COLUMNS[filter_by]}
    df = pd.read_csv(
        path,
        encoding=encoding,
        sep=sep,
        skiprows=2,
        thousands=",",
        low_memory=False,
        usecols=lambda c: c in wanted,
        # Solo "" y "--" son vacíos: una keyword 'NA' o 'None' es una keyword, y una celda "--" no
        # debe convertir toda la columna numérica en texto.
        keep_default_na=False,
        na_values=["", "--", " --"],
    )
    missing = [
        c for c in dict.fromkeys((*REPORT_COLUMNS, FILTER_COLUMNS[filter_by])) if c not in df
    ]
    if missing:
        raise ValueError(f"Faltan columnas en el reporte: {missing}")
    return df[df["Keyword"].notna()].reset_index(drop=True)


def read_tab(
    xl: pd.ExcelFile, tab: str, required, keep_all: bool = False, optional=()
) -> pd.DataFrame:
    """Pestaña del schema como texto (vacío = ''); solo `required` y `optional`, salvo keep_all.

    Los nombres de columna se reconocen sin distinguir mayúsculas ni espacios en los bordes
    ('link' = 'Link'). Las `optional` que no vengan se agregan vacías (el schema de Canadá no
    trae los IDs).
    """
    canonical = {c.lower(): c for c in (*required, *optional)}
    df = xl.parse(
        tab,
        dtype=str,
        usecols=None if keep_all else (lambda c: str(c).strip().lower() in canonical),
    )
    df = df.rename(columns=lambda c: canonical.get(str(c).strip().lower(), c))
    if df.columns.duplicated().any():
        repeated = sorted(set(df.columns[df.columns.duplicated()]))
        raise ValueError(f"Columnas repetidas en la pestaña {tab} del schema: {repeated}")
    missing = [c for c in required if c not in df]
    if missing:
        raise ValueError(f"Faltan columnas en la pestaña {tab} del schema: {missing}")
    for c in optional:
        if c not in df:
            df[c] = ""
    return df.fillna("")


def load_schema(path) -> tuple[pd.DataFrame, dict]:
    """Schema -> (campaign_schema tal cual, {adgroup_name: campaña, IDs, title, copy, Link, imagen}).

    Los IDs salen de adGroup_schema; de creative_schema solo se toman title, copy, Link e imagen.
    """
    xl = pd.ExcelFile(path)
    campaigns = read_tab(xl, "campaign_schema", ("campaign_name",), keep_all=True)
    campaigns = campaigns.rename(
        columns=lambda c: "campaign_id" if str(c).strip().lower() == "campaign_id" else c
    )
    if "campaign_id" not in campaigns:  # schema sin IDs (Canadá): columna vacía, tras el nombre
        campaigns.insert(1, "campaign_id", "")
    adgroups = read_tab(
        xl,
        "adGroup_schema",
        ("campaign_name", "adgroup_name"),
        optional=("adgroup_id", "campaign_id"),
    )
    creatives = read_tab(xl, "creative_schema", SCHEMA_CREATIVE_COLUMNS)
    for tab, df, key in (
        ("campaign_schema", campaigns, "campaign_name"),
        ("adGroup_schema", adgroups, "adgroup_name"),
        ("creative_schema", creatives, "adgroup_name"),
    ):
        if df[key].duplicated().any():
            raise ValueError(f"{key} repetido en la pestaña {tab} del schema")
    for label, names in (
        ("ad groups de adGroup_schema sin fila en creative_schema (salen sin title, copy, Link ni imagen)",
         set(adgroups["adgroup_name"]) - set(creatives["adgroup_name"])),
        ("filas de creative_schema sin ad group en adGroup_schema (se ignoran)",
         set(creatives["adgroup_name"]) - set(adgroups["adgroup_name"])),
    ):  # fmt: skip
        if names:
            print(f"Aviso: {len(names)} {label}; p. ej. {sorted(names)[:3]}", file=sys.stderr)
    merged = adgroups.merge(creatives, on="adgroup_name", how="left").fillna("")
    return campaigns, merged.set_index("adgroup_name").to_dict("index")


# --- Cruce reporte -> schema ------------------------------------------------------------------


def variant(name: str) -> str:
    """Nombre sin guiones: el reporte y el schema no escriben igual 'NONE:Long Term'/'Long-Term'."""
    return name.replace("-", " ")


def canonical(name: str) -> str:
    """Nombre con la categoría en forma canónica; el lugar queda exacto.

    La categoría es lo que sigue al último ':' (hay lugares con ':' en el nombre). Se pasa a
    minúsculas, '&' se lee como 'n' y se quita todo lo que no sea letra o número: 'B&Bs' y
    'BnBs' dan 'bnbs'; 'LongTerm', 'Long Term' y 'Long-Term' dan 'longterm'. Sin ':POI'.
    """
    place, sep, category = name.removesuffix(":POI").rpartition(":")
    if not sep:  # sin ':' no hay categoría: el nombre entero
        return category
    letters = (c for c in category.lower().replace("&", "n") if c.isalnum())
    return f"{place}:{''.join(letters)}"


def find_in_schema(name: str, schema: dict, by_variant: dict, by_canonical: dict) -> str | None:
    """Nombre en el schema del ad group del reporte, o None si no está.

    Busca el nombre exacto; si no, sin el sufijo ':POI' (el reporte llama '<base>:POI' al ad
    group '<base>' del schema); si no, el mismo nombre ignorando guiones; si no, lo mismo con
    el prefijo 'HOTEL:' por delante (el reporte no lo lleva y el schema de UK sí); si no, el
    mismo lugar con la categoría escrita distinto (`canonical`: 'B&Bs' = 'BnBs'). Este último
    es el último recurso y solo enlaza si una sola categoría del schema da esa forma canónica.
    """
    if name in schema:
        return name
    base = name.removesuffix(":POI")
    candidates = (base, HOTEL_PREFIX + base)
    for candidate in candidates:
        found = candidate if candidate in schema else by_variant.get(variant(candidate))
        if found is not None:
            return found
    for candidate in candidates:
        found = by_canonical.get(canonical(candidate))
        if found is not None:
            return found
    return None


def place_of(name: str) -> str:
    """Lugar de un ad group '<lugar>:<categoría>[:sufijo]', sin el prefijo 'HOTEL:'."""
    return name.removeprefix(HOTEL_PREFIX).split(":", 1)[0]


def is_active(frame: pd.DataFrame) -> pd.Series:
    """Keywords activas: `Keyword status` = Enabled y sin razón de pausa, baja o campaña terminada.

    Si el reporte no trae esas columnas, todas cuentan como activas.
    """
    active = pd.Series(True, index=frame.index)
    if "Keyword status" in frame:
        active &= frame["Keyword status"].astype(str).str.strip().str.lower().eq("enabled")
    if "Status reasons" in frame:
        reasons = frame["Status reasons"].fillna("").astype(str)
        active &= ~reasons.str.contains(INACTIVE_REASONS, case=False)
    return active


def fix_link(link: str) -> str:
    """Un Link sin '?' pero con '&' (p. ej. '.../a/stays/&c=...') trae los parámetros (UTM)
    pegados a la ruta: el primer '&' pasa a '?'. Los demás Links no se tocan."""
    if "?" not in link and "&" in link:
        return link.replace("&", "?", 1)
    return link


def conversions_of(frame: pd.DataFrame) -> float:
    """Suma de la columna Conversions, con 2 decimales."""
    return round(float(pd.to_numeric(frame["Conversions"], errors="coerce").sum()), 2)


def campaign_for(name: str, report_campaigns: list, schema_campaigns: list, country) -> tuple:
    """(campaña, regla) de un ad group que el schema no tiene, elegida entre las campañas del schema.

    Regla del equipo: si el nombre empieza por el país de la corrida (`CAN+...`, `CAN:...`) va a la
    campaña DOMESTIC; si no, a INTERNATIONAL. Excepciones: los genéricos `NONE:*` van a la campaña
    GENERIC y los de campañas de hoteles del reporte a la de HOTEL. Queda vacía si el schema no
    tiene una única campaña de ese tipo.
    """

    def pick(token: str) -> str:
        found = [c for c in schema_campaigns if token in c]
        return found[0] if len(found) == 1 else ""

    if name.startswith("NONE:"):
        return pick(":GENERIC:"), "genérico NONE:* -> GENERIC"
    if any(HOTEL_CAMPAIGN in campaign for campaign in report_campaigns):
        return pick(HOTEL_CAMPAIGN), "campaña de hoteles -> HOTEL"
    code = (country or "").upper()
    if code and name.startswith((f"{code}+", f"{code}:")):
        return pick(":DOMESTIC"), f"empieza por {code} -> DOMESTIC"
    return pick(":INTERNATIONAL"), "otro país -> INTERNATIONAL"


def language_mask(keywords: pd.DataFrame, country: str | None, language: str | None) -> pd.Series:
    """Filas del reporte que son del idioma de la corrida, según el prefijo de la campaña.

    Las campañas de un idioma distinto del principal llevan una etiqueta: `CAN:...` es el idioma
    principal y `CAN-FRE:...` el francés. Si el reporte trae campañas `<PAÍS>-<IDIOMA>`, la corrida
    en ese idioma conserva solo las de su etiqueta, y una corrida en otro idioma (`ENG`) conserva
    las que no llevan etiqueta. Sin campañas etiquetadas (Brasil, UK, México), no filtra nada.
    """
    keep = pd.Series(True, index=keywords.index)
    if not country or not language:
        return keep
    prefix = keywords["Campaign"].astype(str).str.split(":", n=1).str[0].str.strip().str.upper()
    tagged = {p for p in prefix.unique() if p.startswith(f"{country.upper()}-")}
    if not tagged:
        return keep
    mine = f"{country.upper()}-{language.upper()}"
    return prefix.eq(mine) if mine in tagged else ~prefix.isin(tagged)


def build_rows(
    keywords: pd.DataFrame,
    schema: dict,
    filter_by: str = "conversions",
    country: str | None = None,
    language: str | None = None,
) -> tuple[list, list, list, dict]:
    """Filas de adGroup_schema y creative_schema (en orden de aparición), filas del reporte de
    ad groups fuera del schema (de más a menos conversiones) y estadísticas.

    Solo keywords con conversiones (`filter_by="conversions"`) o con impresiones
    (`filter_by="impressions"`, para reportes ya filtrados por impresiones), sin espacios
    sobrantes ni duplicados dentro del ad group.
    Si varios ad groups del reporte son el mismo del schema (p. ej. 'X' y 'X:POI'), se unen en
    una fila, en `merged_adgroups`. Los que no están en el schema no se generan: quedan en
    `not_in_schema` y en el reporte de fuera del schema.
    """
    column = FILTER_COLUMNS[filter_by]
    in_language = language_mask(keywords, country, language)
    other = keywords[~in_language]  # campañas de otro idioma: van a otro archivo
    other_passed = other[pd.to_numeric(other[column], errors="coerce").fillna(0) > 0]
    other_selected = other_passed[is_active(other_passed)]
    mine = keywords[in_language]
    passed = mine[pd.to_numeric(mine[column], errors="coerce").fillna(0) > 0]
    active = is_active(passed)
    selected, inactive = passed[active], passed[~active]
    df = selected.copy()
    df["Keyword"] = df["Keyword"].astype(str).str.strip().str.replace(r"\s+", " ", regex=True)
    df["Ad group"] = df["Ad group"].astype(str).str.strip()
    df = df[df["Keyword"] != ""]

    groups = {}  # variante -> nombres del schema; solo si no es ambigua
    for name in schema:
        groups.setdefault(variant(name), []).append(name)
    by_variant = {v: names[0] for v, names in groups.items() if len(names) == 1}
    canon_groups = {}  # forma canónica -> nombres del schema; solo si no es ambigua
    for name in schema:
        canon_groups.setdefault(canonical(name), []).append(name)
    by_canonical = {c: names[0] for c, names in canon_groups.items() if len(names) == 1}

    impressions = pd.to_numeric(keywords["Impr."], errors="coerce") if "Impr." in keywords else None
    has_impressions = impressions is not None and impressions.notna().any()
    stats = {
        "filter_by": filter_by,
        "report_min_impressions": int(impressions.min()) if has_impressions else None,
        "report_keywords": len(keywords),
        "keywords_other_language": len(other),  # filas de campañas de otro idioma
        "keywords_other_language_selected": len(other_selected),  # las que pasarían los filtros
        "keywords_other_language_conversions": conversions_of(other_selected),
        "status_columns_read": "Keyword status" in keywords and "Status reasons" in keywords,
        "keywords_inactive": len(inactive),  # pasan el filtro pero están pausadas o dadas de baja
        "keywords_inactive_conversions": conversions_of(inactive),
        "keywords_selected": len(selected),
        "report_adgroups_selected": df["Ad group"].nunique(),
        "adgroups": 0,
        "keywords": 0,
        "poi_suffix_removed": [],  # '<base>:POI' del reporte -> '<base>' del schema
        "hotel_prefix_added": [],  # '<lugar>:Hotels' del reporte -> 'HOTEL:<lugar>:Hotels' del schema
        "renamed_to_schema": [],  # nombre del reporte -> nombre del schema (guiones)
        "category_normalized": [],  # nombre del reporte -> nombre del schema (categoría: B&Bs/BnBs)
        "merged_adgroups": [],  # ad groups del schema con varios ad groups del reporte
        "not_in_schema": [],  # no se generan
    }
    in_schema = {
        name: find_in_schema(name, schema, by_variant, by_canonical)
        for name in df["Ad group"].unique()
    }
    for name, found in in_schema.items():
        if found is None:
            stats["not_in_schema"].append(name)
            continue
        base = name.removesuffix(":POI")
        if name.endswith(":POI") and found != name:
            stats["poi_suffix_removed"].append(name)
        if found in (name, base):
            continue
        # Con guiones y prefijo HOTEL: aparte, ¿el nombre del schema es el mismo que el del reporte?
        same = variant(found.removeprefix(HOTEL_PREFIX)) == variant(base.removeprefix(HOTEL_PREFIX))
        if not same:
            stats["category_normalized"].append(f"{name} -> {found}")
        elif found.startswith(HOTEL_PREFIX) and not name.startswith(HOTEL_PREFIX):
            stats["hotel_prefix_added"].append(name)
        else:
            stats["renamed_to_schema"].append(f"{name} -> {found}")

    df = df.assign(schema_name=df["Ad group"].map(in_schema))
    missing = df[df["schema_name"].isna()]
    linked = df[df["schema_name"].notna()]
    df = linked.drop_duplicates(subset=["schema_name", "Keyword"])  # se conserva la primera fila
    dropped = linked.drop(df.index)
    stats["conversions_selected"] = conversions_of(selected)
    stats["duplicates_dropped"] = len(dropped)
    stats["duplicates_dropped_conversions"] = conversions_of(dropped)
    stats["not_in_schema_rows"] = len(missing)
    stats["not_in_schema_conversions"] = conversions_of(missing)
    stats["multi_campaign_adgroups"] = 0  # ad groups con keywords de más de una campaña del reporte
    stats["links_repaired"] = 0  # Links del schema sin '?' a los que se les puso (ver fix_link)

    adgroups, creatives = [], []
    for out_name, group in df.groupby("schema_name", sort=False):
        src = schema[out_name]
        adgroup_id = src["adgroup_id"]
        if group["Ad group"].nunique() > 1:
            stats["merged_adgroups"].append(out_name)
        if group["Campaign"].nunique() > 1:
            stats["multi_campaign_adgroups"] += 1
        keywords_json = json.dumps(
            list(group["Keyword"]), ensure_ascii=False, separators=(",", ":")
        )
        adgroups.append(
            (src["campaign_name"], out_name, adgroup_id, src["campaign_id"], keywords_json, "")
        )
        link = fix_link(src["Link"])
        if link != src["Link"]:
            stats["links_repaired"] += 1
        creatives.append(
            (out_name, src["campaign_id"], adgroup_id, src["title"], src["copy"], link,
             src["image_link"])
        )  # fmt: skip
        stats["adgroups"] += 1
        stats["keywords"] += len(group)

    place_campaigns = {}  # (lugar, ¿campaña de hoteles?) -> campañas del schema con ad groups
    for name, src in schema.items():
        key = (place_of(name), HOTEL_CAMPAIGN in src["campaign_name"])
        place_campaigns.setdefault(key, set()).add(src["campaign_name"])
    # Ad groups del schema que solo tienen keywords de otro idioma: no entran a este archivo.
    other_names = other_selected["Ad group"].astype(str).str.strip()
    other_in_schema = {
        name: find_in_schema(name, schema, by_variant, by_canonical)
        for name in other_names.unique()
    }
    out_names = {row[1] for row in adgroups}
    only_other = {s for s in other_in_schema.values() if s} - out_names
    stats["adgroups_other_language"] = len(only_other)
    stats["adgroups_other_language_conversions"] = conversions_of(
        other_selected[other_names.map(other_in_schema).isin(only_other)]
    )

    schema_campaigns = sorted({src["campaign_name"] for src in schema.values()})
    excluded = []
    # Sin ':POI', como en las pestañas principales; si 'X' y 'X:POI' faltan a la vez, se unen.
    missing = missing.assign(base=missing["Ad group"].str.removesuffix(":POI"))
    for name, group in missing.groupby("base", sort=False):
        place = place_of(name)
        report_campaigns = list(group["Campaign"].unique())
        hotel = any(HOTEL_CAMPAIGN in campaign for campaign in report_campaigns)
        known = place_campaigns.get((place, hotel)) or place_campaigns.get((place, not hotel)) or ()
        kws = list(group["Keyword"].drop_duplicates())
        conversions = pd.to_numeric(group["Conversions"], errors="coerce").sum()
        impressions = (
            pd.to_numeric(group["Impr."], errors="coerce").sum() if "Impr." in group else None
        )
        campaign, rule = campaign_for(name, report_campaigns, schema_campaigns, country)
        row = (
            campaign,
            name,  # el del reporte, sin ':POI'
            "",
            "",
            json.dumps(kws, ensure_ascii=False, separators=(",", ":")),
            "",
            rule,
            " | ".join(group["Ad group"].unique()),
            " | ".join(report_campaigns),
            f"{conversions:.2f}",
            "" if impressions is None else f"{impressions:.0f}",
            str(len(kws)),
            "yes" if known else "no",
        )
        excluded.append(row)
    # de más a menos conversiones (columna 9) y, a igual conversión, más impresiones (columna 10)
    excluded.sort(key=lambda row: (-float(row[9]), -float(row[10] or 0)))
    return adgroups, creatives, excluded, stats


def used_campaigns(campaigns: pd.DataFrame, adgroups: list) -> pd.DataFrame:
    """Filas de campaign_schema del schema, solo las campañas que quedaron con ad groups."""
    return campaigns[campaigns["campaign_name"].isin({row[0] for row in adgroups})]


# --- Validación -------------------------------------------------------------------------------


def listing(names: list, limit: int = 30) -> str:
    """Nombres separados por ' | ', cortados a `limit`."""
    text = " | ".join(names[:limit])
    return text + (f" | ... (+{len(names) - limit})" if len(names) > limit else "")


def build_validation_rows(campaigns, adgroups, creatives, stats, extra) -> list:
    """Checks recalculados desde las 3 pestañas (`campaigns` es un DataFrame); `extra` va al final."""
    campaign_ids = dict(zip(campaigns["campaign_name"], campaigns["campaign_id"], strict=True))
    names = [r[1] for r in adgroups]
    ids = [r[2] for r in adgroups if r[2]]
    checks = [
        ("campaign_schema_rows", len(campaigns)),
        ("campaign_ids_filled", sum(bool(i) for i in campaign_ids.values())),
        ("adGroup_schema_rows", len(adgroups)),
        ("unique_adgroup_names", len(set(names))),
        ("duplicate_adgroup_names", len(names) - len(set(names))),
        ("adgroup_ids_filled", len(ids)),
        ("unique_adgroup_ids", len(set(ids))),
        ("creative_schema_rows", len(creatives)),
        ("total_keywords", sum(len(json.loads(r[4])) for r in adgroups)),
        ("missing_campaign_joins", sum(r[0] not in campaign_ids for r in adgroups)),
        ("campaign_id_mismatches", sum(campaign_ids.get(r[0], r[3]) != r[3] for r in adgroups)),
        ("missing_titles", sum(not r[3] for r in creatives)),
        ("missing_copy", sum(not r[4] for r in creatives)),
        ("missing_links", sum(not r[5] for r in creatives)),
        ("missing_image_links", sum(not r[6] for r in creatives)),
        ("title_limit", TITLE_LIMIT),
        ("titles_over_limit", sum(len(r[3]) > TITLE_LIMIT for r in creatives)),
        ("copy_limit", COPY_LIMIT),
        ("copy_over_limit", sum(len(r[4]) > COPY_LIMIT for r in creatives)),
        ("filter_by", stats["filter_by"]),
        ("report_keywords", stats["report_keywords"]),
        ("keywords_selected", stats["keywords_selected"]),
        ("report_adgroups_selected", stats["report_adgroups_selected"]),
        ("adgroups_poi_suffix_removed", len(stats["poi_suffix_removed"])),
        ("adgroups_hotel_prefix_added", len(stats["hotel_prefix_added"])),
        ("adgroups_renamed_to_schema", listing(stats["renamed_to_schema"])),
        ("adgroups_category_normalized", len(stats["category_normalized"])),
        ("adgroups_category_normalized_names", listing(stats["category_normalized"])),
        ("adgroups_merged", len(stats["merged_adgroups"])),
        ("adgroups_merged_names", listing(stats["merged_adgroups"])),
        ("adgroups_not_in_schema", len(stats["not_in_schema"])),
        ("adgroups_not_in_schema_names", listing(stats["not_in_schema"])),
        # Cuadre de lo que entra y lo que sale: keywords_selected = total_keywords +
        # keywords_deduped + keywords_not_in_schema (y lo mismo con las conversiones).
        ("report_min_impressions", stats["report_min_impressions"]),
        ("status_columns_read", stats["status_columns_read"]),
        ("keywords_inactive", stats["keywords_inactive"]),
        ("keywords_inactive_conversions", stats["keywords_inactive_conversions"]),
        ("keywords_other_language", stats["keywords_other_language"]),
        ("keywords_other_language_conversions", stats["keywords_other_language_conversions"]),
        ("adgroups_other_language", stats["adgroups_other_language"]),
        ("adgroups_other_language_conversions", stats["adgroups_other_language_conversions"]),
        ("adgroups_linked", stats["report_adgroups_selected"] - len(stats["not_in_schema"])),
        ("conversions_selected", stats["conversions_selected"]),
        ("keywords_deduped", stats["duplicates_dropped"]),
        ("keywords_deduped_conversions", stats["duplicates_dropped_conversions"]),
        ("keywords_not_in_schema", stats["not_in_schema_rows"]),
        ("keywords_not_in_schema_conversions", stats["not_in_schema_conversions"]),
        ("adgroups_from_multiple_campaigns", stats["multi_campaign_adgroups"]),
        ("links_repaired", stats["links_repaired"]),
        ("links_without_place_id", sum("place_id=" not in r[5] for r in creatives)),
        ("links_without_query", sum("?" not in r[5] for r in creatives)),
    ]
    return [(k, str(v)) for k, v in checks + list(extra.items())]


# --- Ejecución --------------------------------------------------------------------------------


def check_prefix(path: Path, tag: str) -> None:
    """Termina si el archivo lleva el prefijo IDIOMA-PAÍS de otro mercado.

    El idioma puede tener 2 o 3 letras (ES-MEX) y mayúsculas o minúsculas. Un nombre que no
    sigue la convención no se comprueba.
    """
    m = re.match(r"[A-Za-z]{2,3}-[A-Za-z]{3}(?=_)", path.name)
    if m and m[0].upper() != tag:
        raise SystemExit(
            f"{path.name} es de {m[0]} pero se pidió {tag}. Revisa --country/--language o el nombre."
        )


def run(country, language, report_path, schema_path, output_dir="output", filter_by="conversions"):
    """Ejecuta el pipeline completo. Devuelve (ruta del xlsx, estadísticas)."""
    tag = f"{language.upper()}-{country.upper()}"
    report_path, schema_path = Path(report_path), Path(schema_path)
    check_prefix(report_path, tag)
    check_prefix(schema_path, tag)

    campaigns, schema = load_schema(schema_path)
    keywords = load_keywords(report_path, filter_by)
    adgroups, creatives, excluded, stats = build_rows(
        keywords, schema, filter_by, country, language
    )
    if stats["keywords_selected"] == 0:
        raise SystemExit(
            f"Ninguna keyword activa pasa el filtro por {filter_by} ({stats['report_keywords']} en "
            f"el reporte, {stats['keywords_inactive']} inactivas): revisa el reporte y --filter-by. "
            "No se generó ningún archivo."
        )
    if not stats["status_columns_read"]:
        print(
            "Aviso: el reporte no trae 'Keyword status' y 'Status reasons': no se pueden descartar "
            "las keywords pausadas ni las de campañas terminadas.",
            file=sys.stderr,
        )
    campaigns = used_campaigns(campaigns, adgroups)
    validation = build_validation_rows(
        campaigns,
        adgroups,
        creatives,
        stats,
        extra={
            "country": country.upper(),
            "language": language.upper(),
            "source_report": report_path.name,
            "source_schema": schema_path.name,
        },
    )

    period = PERIOD.search(report_path.name)
    suffix = f"_{period[1]}_{period[2]}" if period else ""
    out_path = Path(output_dir) / f"{tag}_openAISchema{suffix}.xlsx"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if not period:
        print(
            "Aviso: el nombre del reporte no trae el periodo (..._AAAA-MM-DD_AAAA-MM-DD.csv): la "
            f"salida se llama {out_path.name} y otra corrida la sobrescribiría.",
            file=sys.stderr,
        )
    if out_path.exists():
        print(f"Aviso: se sobrescribe {out_path}", file=sys.stderr)
    write_workbook(
        out_path,
        [
            ("campaign_schema", tuple(campaigns.columns), campaigns.values.tolist(), False),
            ("adGroup_schema", ADGROUP_COLUMNS, adgroups, False),
            ("creative_schema", CREATIVE_COLUMNS, creatives, False),
            ("adgroups_not_in_schema", EXCLUDED_COLUMNS, excluded, False),
            ("validation_report", ("check", "value"), validation, True),
        ],
    )
    return out_path, stats
