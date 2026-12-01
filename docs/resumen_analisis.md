# Resumen: reporte de keywords vs. schema de Brasil

Periodo del reporte: 1 abr – 30 sep 2026. Moneda: USD. Las cifras se pueden reproducir con `analysis/comparar_archivos.ipynb`.

## Archivos
| # | Archivo | Formato |
|---|---|---|
| 1 | `data/keyword_reports/POR-BRA_keyword-report_2026-04-01_2026-09-30.csv` | TSV en UTF-16, 2 líneas de cabecera, 1.420.857 filas (9 son totales) |
| 2 | `data/schemas/POR-BRA_openAISchema_Final.xlsx` | xlsx con `campaign_schema` (4 campañas), `adGroup_schema` y `creative_schema` (123.770 ad groups cada una), `validation_report` |

Las decisiones que salen de este análisis están en `docs/decisiones.md`; lo abierto, en `docs/pendientes.md`.

## Hallazgos del reporte (archivo 1)
- 1.420.848 keywords, 289 campañas, 120.427 ad groups. Todas Broad match y Enabled; `Max. CPC` vacío.
- Cubre ~20% de los clics y ~18,5% de las conversiones de la cuenta (el resto: URL inclusions, AI Max, Performance Max y lo que quedó fuera del filtro Enabled + Broad). No hay datos de coste.
- 94,8% de las keywords tiene 0 impresiones; 95,6% está "Not eligible / rarely served".
- Concentración extrema: ~0,7% de las keywords genera el 80% de las conversiones.
- CTR 6,6%, CVR (conv/clic) 4,0%. Brasil aporta ~90% de las conversiones; São Paulo es la mayor campaña.
- Sin duplicados por keyword + match type + campaña + ad group. Anomalías: 49 filas con clics > impresiones y 71 con conversiones > clics (posible atribución fraccional).
- Nombres de campaña: `BRA:NB:DEST:<NIVEL>:<GEO>`, `BRA:HOTEL:DEST:GLOREG:<REGIÓN>` y `BRA:<NB|HOTEL>:GENERIC:NONE:NONE`. Aparecen "NAM" y "NAMER".
- No todas las keywords están en minúsculas (hay casos como "Hotéis econômicos", "Chalés"). Algunas usan `:` como separador en lugar de ` - `.

## Hallazgos del schema (archivo 2)
- 4 campañas: `DOMESTIC` (55.860 ad groups), `INTERNATIONAL` (63.907), `HOTEL:GLOREG` (3.980) y `GENERIC:NONE:NONE` (23). Presupuesto 200 y país `br` en todas; fechas, objective y goals vacíos.
- 123.770 ad groups únicos, con la misma lista en `adGroup_schema` y `creative_schema`. 1–37 keywords por ad group (mediana 18); parece una matriz generada por plantilla (lugar × categoría).
- Las 123.770 filas llevan las mismas 8 negative keywords, en inglés.
- No tiene ad groups con sufijo `:POI`: los POI del reporte están en el schema como `<base>`, sin el sufijo (confirmado por el equipo).
- `title` y `copy` respetan los límites de 24 y 48 caracteres. Solo `ITA:Farms` no tiene imagen.
- En `creative_schema`, los 23 genéricos tienen `campaign_id` y `adgroup_id` intercambiados; en `adGroup_schema` están bien. El `validation_report` del archivo está desactualizado (3 campañas y 123.747 ad groups).

## Comparación reporte vs. schema
- Por nombre de ad group: 99.506 en común, 20.921 solo en el reporte (20.914 son `:POI`), 24.264 solo en el schema.
- El schema **no se reproduce filtrando el reporte por conversiones**: con `Conversions > 0` el reporte tiene 16.791 ad groups y solo 13.848 están en el schema; además el schema contiene unos 85 mil ad groups con 0 conversiones.
- De los 2.943 ad groups con conversiones que no están en el schema por nombre exacto, 2.936 son POI (53.326 conversiones, el 18,6% del total) y 7 son genéricos: 4 están con otro guion y 3 (`NONE:Farms`, `NONE:Hotels-Luxury`, `NONE:Treehouses`) no existen.
- Quitándoles `:POI`, los 20.914 POI del reporte coinciden con un ad group del schema (`<base>`) que tiene `adgroup_id`: ninguna base se repite y la base nunca aparece aparte en el reporte. La campaña que el reporte indica para cada ad group (`GENERIC` > `HOTEL`+`GLOREG` > `COUNREG:BRA+` > resto) coincide con la del schema en los 99.506 ad groups comunes y con la de su base en los POI.
- ~97% de las keywords del reporte (normalizadas a minúsculas) están en las del schema; el schema tiene ~883 mil keywords que no están en el reporte. Lectura (inferencia, no confirmada): el reporte parece el resultado de subir el schema a Google Ads.
- Keywords sin destino (formato distinto a `<frase> - <lugar>`): 1.461 con conversiones en 927 ad groups (16.420 conversiones), sobre todo hoteles/resorts y campañas genéricas.

## Resultado del pipeline con estos datos
- 16.791 ad groups con conversiones (33.097 keywords) → 16.788 ad groups y 33.091 keywords en la salida, en 4 campañas.
- Los 16.788 ad groups llevan el `adgroup_id` del schema. De ellos, 2.936 son POI a los que se les quitó `:POI` y 18 son genéricos (4 enlazados ignorando guiones). Ninguno se unió con otro (`adgroups_merged` = 0).
- 3 ad groups genéricos no se generan (no están en el schema; 188 conversiones). El equipo confirmó que los genéricos no se tocan, así que se descartan.
- Contra el schema: campaña, `adgroup_id`, `campaign_id`, `title`, `copy`, `Link` e `image_link` coinciden al 100% en los 16.788 ad groups.
