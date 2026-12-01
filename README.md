# Google Ads – pipeline de keywords a xlsx por país

Toma el reporte de keywords de Google Ads de un país y el schema que entrega el equipo (`<IDIOMA>-<PAÍS>_openAISchema_Final.xlsx`) y genera un xlsx con `campaign_schema`, `adGroup_schema`, `creative_schema`, `adgroups_not_in_schema` (los ad groups del reporte que el schema no tiene) y `validation_report` (oculta). Del reporte salen los ad groups con conversiones y sus keywords; campañas, IDs, title, copy, Link e imagen se copian del schema. Guía paso a paso: [docs/SOP_pipeline.md](docs/SOP_pipeline.md).

## Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
```

No se necesitan credenciales de Google Ads: el pipeline solo lee los dos archivos.

## Uso
```bash
python pipeline/run.py --country BRA --language POR
```
Si el reporte se exportó filtrado por impresiones (p. ej. México), agrega `--filter-by impressions`; por defecto se filtra por conversiones. Sin `--report` ni `--schema` usa los más recientes de ese país e idioma (reporte: el periodo que termina más tarde; schema: el modificado más recientemente; avisa si hay varios). Salida: `output/<IDIOMA>-<PAÍS>_openAISchema_<INICIO>_<FIN>.xlsx`.

Para otro país no hay que tocar código: se dejan sus dos archivos con el nombre correcto en `data/` y se corre con su `--country` y `--language`.

## Estructura
- `pipeline/` – `run.py` (el comando), `build.py` (lee los archivos y arma las 5 pestañas) y `xlsx.py` (escribe el archivo)
- `data/keyword_reports/` – reportes de keywords de entrada, pesados (ignorado por git)
- `data/schemas/` – schemas de entrada, un xlsx por país (ignorado por git)
- `output/` – xlsx generados (ignorado por git)
- `analysis/` – notebook: reporte vs. schema y datos que respaldan las decisiones del pipeline
- `docs/` – SOP, decisiones, pendientes y resumen del análisis
