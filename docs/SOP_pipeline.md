# SOP: del reporte de keywords y el schema al xlsx por país

Última actualización: 2026-10-21.

## Qué hace
Toma dos archivos del país y genera un xlsx con 5 pestañas, con el mismo formato que el schema de Brasil:

| Pestaña | De dónde sale |
|---|---|
| `campaign_schema` | Filas del `campaign_schema` del schema, solo las campañas que quedaron con ad groups. |
| `adGroup_schema` | Una fila por ad group con conversiones. Keywords del reporte; campaña, `campaign_id` y `adgroup_id` del `adGroup_schema` del schema. |
| `creative_schema` | `title`, `copy`, `Link` e `image_link` del `creative_schema` del schema; IDs iguales a los de `adGroup_schema`. |
| `adgroups_not_in_schema` | QA: ad groups del reporte con keywords activas con conversiones que el schema no tiene. No entran a las pestañas principales: se construyen aquí (nombre idéntico al del reporte, campaña por regla) para revisarlos. De más a menos conversiones. |
| `validation_report` | Pestaña oculta con conteos de control. |

En `POR-BRA`, `POR` es el idioma y `BRA` el país. Para otro país cambian los dos.

## 1. Preparar el entorno (una sola vez)
Necesitas Python 3.10 o superior.

```bash
cd /home/luijenrique/projects/google_ads
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

No hacen falta credenciales de Google Ads: el pipeline solo lee los archivos.

## 2. Conseguir los dos archivos

### 2.1 Reporte de keywords → `data/keyword_reports/`
Exporta de Google Ads el reporte de keywords de búsqueda del país, sin tocarlo. Puede ser un TSV en UTF-16 o un CSV en UTF-8 (el pipeline detecta cuál), con las 2 líneas de título que Google agrega al inicio. No lo abras ni lo guardes con Excel. Expórtalo con la interfaz de Google Ads en inglés: el pipeline busca las columnas `Keyword`, `Campaign`, `Ad group` y `Conversions`; si el reporte se exportó filtrado por impresiones (`--filter-by impressions`), también `Impr.` (las demás no se usan, pero no estorban).

Nombre: `<IDIOMA>-<PAÍS>_keyword-report_<INICIO>_<FIN>.csv`, por ejemplo `POR-BRA_keyword-report_2026-04-01_2026-09-30.csv`.

| Parte | Significado | Ejemplo |
|---|---|---|
| `<IDIOMA>` | 2 o 3 letras mayúsculas, idioma de los textos | `POR` (México usa `ES`) |
| `<PAÍS>` | 3 letras mayúsculas, país o región | `BRA` |
| `keyword-report` | Tipo de archivo (fijo) | |
| `<INICIO>_<FIN>` | Periodo del reporte, fechas `AAAA-MM-DD` | `2026-04-01_2026-09-30` |

### 2.2 Schema del país → `data/schemas/`
Es el libro xlsx que entrega el equipo, con las pestañas `campaign_schema`, `adGroup_schema` y `creative_schema`. Nombre: `<IDIOMA>-<PAÍS>_openAISchema_Final.xlsx`, por ejemplo `POR-BRA_openAISchema_Final.xlsx`. Tiene que ser el libro completo, no una sola pestaña.

Columnas que usa el pipeline:

| Pestaña | Columnas |
|---|---|
| `campaign_schema` | todas (se copian tal cual; deben estar `campaign_name` y `campaign_id`) |
| `adGroup_schema` | `campaign_name`, `adgroup_name`, `adgroup_id`, `campaign_id` |
| `creative_schema` | `adgroup_name`, `title`, `copy`, `Link`, `image_link` |

Los nombres de campaña y ad group no pueden estar repetidos dentro de su pestaña.

Tolerancias: los nombres de columna se reconocen sin distinguir mayúsculas (`link` = `Link`), y `campaign_id` y `adgroup_id` son opcionales: si el schema no los trae (es el caso de Canadá), la salida los lleva vacíos y `validation_report` muestra `adgroup_ids_filled` = 0. Lo ideal es pedirle al equipo el schema con IDs.

## 3. Ejecutar
```bash
source .venv/bin/activate
python pipeline/run.py --country BRA --language POR
```

Sin `--report` ni `--schema` usa los más recientes de ese país e idioma: del reporte, el periodo que termina más tarde (a igual fin, el más largo; un nombre sin periodo pierde); del schema, el modificado más recientemente. Los nombres se buscan sin distinguir mayúsculas (`.CSV` vale). Si hay varios, avisa cuál usó. Si quieres uno concreto, indica su nombre (un nombre suelto se busca primero en `data/`; una ruta se usa tal cual, y para un archivo de la carpeta actual conviene la ruta absoluta):

```bash
python pipeline/run.py --country BRA --language POR \
    --report POR-BRA_keyword-report_2026-04-01_2026-09-30.csv \
    --schema POR-BRA_openAISchema_Final.xlsx
```

Tarda unos 30 segundos con los datos de Brasil (la mayor parte es leer el schema).

| Opción | Para qué sirve |
|---|---|
| `--country` (obligatoria) | Código del país, 2 o 3 letras (ej. `BRA`); cualquier otro carácter se rechaza. |
| `--language` (obligatoria) | Código del idioma, 2 o 3 letras (ej. `POR`; México, `ES`). |
| `--report` | Nombre del reporte en `data/keyword_reports/` (o una ruta). Si se omite, el más reciente del país. |
| `--schema` | Nombre del schema en `data/schemas/` (o una ruta). Si se omite, el más reciente del país. |
| `--output-dir` | Carpeta de salida. Por defecto `output/` del proyecto, se ejecute desde donde se ejecute. |
| `--filter-by` | Con qué se filtró el reporte: `conversions` (por defecto, `Conversions > 0`) o `impressions` (`Impr. > 0`, para un reporte exportado filtrado por impresiones, como el de México). Queda anotado en `validation_report`. |

Al terminar imprime un resumen (keywords leídas, ad groups generados, ad groups con `:POI` quitado, con `HOTEL:` agregado, renombrados, con la categoría normalizada, unidos y fuera del schema; de cada lista, la cantidad y los 10 primeros nombres, aunque la cantidad sea 0) y la ruta del xlsx. Antes imprime la ruta completa del reporte y del schema usados.

Código de salida: 0 si terminó; 1 si hay un problema con los archivos o la carpeta de salida (mensaje `Error (Tipo): ...` o uno de los de la sección 8, sin traza de Python); 2 si un argumento es inválido. Si el filtro deja 0 keywords, no genera ningún archivo. Los avisos van por la salida de error y no frenan la corrida: hay varios archivos candidatos, el nombre del reporte no trae periodo (la salida pierde el periodo en el nombre), se sobrescribe un xlsx existente, o el reporte parece exportado filtrado por impresiones (no trae keywords con 0 impresiones) mientras se filtra por conversiones.

## 4. Qué obtienes
Un archivo `output/<IDIOMA>-<PAÍS>_openAISchema_<INICIO>_<FIN>.xlsx`, por ejemplo `output/POR-BRA_openAISchema_2026-04-01_2026-09-30.xlsx`. El periodo sale del nombre del reporte.

Reglas que aplica:
- Solo keywords de campañas del idioma del archivo: si el reporte trae campañas `<PAÍS>-<IDIOMA>` (en Canadá, `CAN-FRE:`), `ENG-CAN` usa solo las `CAN:` y deja fuera las francesas (`keywords_other_language`, `adgroups_other_language`). Sin campañas etiquetadas no filtra.
- Solo ad groups con keywords con `Conversions > 0` (por defecto) o con `Impr. > 0` (`--filter-by impressions`), y solo keywords activas: `Keyword status` = Enabled y sin razón de pausa, baja o campaña terminada en `Status reasons` (`paused`, `removed`, `ended`). Este filtro va antes de deduplicar. Si el reporte no trae esas dos columnas, avisa y no filtra. Con un reporte filtrado por impresiones, usa `impressions`: con `conversions` se perderían las keywords que tuvieron impresiones pero 0 conversiones (en México, 4.963 de 13.062).
- Las keywords quedan como vienen en el reporte, en su orden original. Solo se quitan espacios sobrantes y duplicados dentro del ad group. Sin `negative_keywords`.
- Campaña, `campaign_id`, `adgroup_id`, `title`, `copy`, `Link` e `image_link` se copian del schema por nombre de ad group. El pipeline no deduce ni inventa nada de eso, salvo reparar un `Link` sin `?` pero con `&` (los parámetros UTM pegados a la ruta): el primer `&` pasa a `?` (`links_repaired`).
- Los ad groups genéricos (`NONE:*`) se incluyen como cualquier otro: solo si pasan el filtro del reporte (conversiones o impresiones) y copiados del schema, sin modificarlos. Son los mismos en todos los mercados.
- Los POI (`<base>:POI` en el reporte) son el ad group `<base>` del schema: se les quita `:POI` y salen con el nombre, el `adgroup_id`, la campaña, el `title`, el `copy`, el `Link` y la imagen del schema, como cualquier otro.
- Si dos ad groups del reporte dan el mismo del schema (por ejemplo `<base>` y `<base>:POI` con conversiones a la vez), se genera una sola fila con las keywords de ambos, sin duplicados.
- Si el nombre del reporte solo difiere en guiones (`NONE:Long Term` en el reporte, `NONE:Long-Term` en el schema), se enlaza y la salida usa el nombre del schema.
- Si el schema nombra los hoteles con el prefijo `HOTEL:` y el reporte no (en UK: `ESP+Málaga:Hotels` en el reporte, `HOTEL:ESP+Málaga:Hotels` en el schema), se enlaza agregándolo y la salida usa el nombre del schema, con el prefijo. Es el último recurso: solo se prueba si no hubo otro enlace. En Brasil no se usa.
- Si el reporte y el schema escriben distinto solo la categoría (lo que sigue al último `:`; en Canadá `B&Bs`/`BnBs` y `LongTerm`/`Long-Term`), se enlaza con el mismo lugar exacto y la categoría en forma canónica (minúsculas, `&` = `n`, solo letras y números). Es el último recurso, solo enlaza si una única categoría del schema da esa forma, y la salida usa el nombre del schema.
- Los ad groups del reporte que no están en el schema (ni sin `:POI`, ni con esa variante de guiones, ni con el prefijo `HOTEL:`, ni con la categoría normalizada) no se generan. Quedan en la pestaña `adgroups_not_in_schema` y sus conteos, en `validation_report`.
- Pestaña `adgroups_not_in_schema` (QA): una fila por ad group que el reporte tiene y el schema no. Las 6 primeras columnas son las de `adGroup_schema` (`campaign_name`, `adgroup_name`, `adgroup_id`, `campaign_id`, `keywords`, `negative_keywords`), para copiarlas allí tras revisarlas. `adgroup_name` es el del reporte sin el sufijo `:POI` (el nombre original queda en `report_adgroup`); `adgroup_id` y `campaign_id` van vacíos. La campaña sale por regla entre las del schema: si el nombre empieza por el país de la corrida (`CAN+`, `CAN:`) es DOMESTIC, si no INTERNATIONAL; los genéricos `NONE:*` van a la campaña GENERIC y los de campañas de hoteles a la de HOTEL. `campaign_rule` dice qué regla se aplicó. Siguen `report_campaign` (como viene en el reporte), `conversions`, `impressions` (vacía si el reporte no trae `Impr.`), `keyword_count` y `place_in_schema` (`yes` si el lugar ya tiene ad groups en el schema, o sea que falta la categoría; `no` si falta el lugar; en los `NONE:*` siempre `yes`).

## 5. Revisar el resultado
1. Abre el xlsx. Para ver `validation_report`: clic derecho sobre cualquier pestaña, "Mostrar".
2. Estos valores deben ser 0: `missing_campaign_joins`, `campaign_id_mismatches`, `duplicate_adgroup_names`, `titles_over_limit` y `copy_over_limit`.
3. `adgroup_ids_filled` debe ser igual a `adGroup_schema_rows`: todos los ad groups, POI incluidos, llevan el ID del schema. Si es menor, el schema trae ad groups sin `adgroup_id`.
4. `adgroups_not_in_schema` mayor que 0: mira la pestaña `adgroups_not_in_schema` (los nombres también salen en `adgroups_not_in_schema_names`). Son ad groups con conversiones que el schema no tiene. En Brasil son 3 genéricos (`NONE:Farms`, `NONE:Hotels-Luxury`, `NONE:Treehouses`) que el equipo decidió descartar; cualquier otro nombre, o un país donde falten genéricos, hay que revisarlo con el equipo.
5. `adgroups_merged` mayor que 0: el reporte trae a la vez `<base>` y `<base>:POI` con conversiones, y se unieron en una fila (nombres en `adgroups_merged_names`). En Brasil es 0; si aparece en otro país, confirma que unirlos es lo correcto.
6. `adgroups_hotel_prefix_added` mayor que 0: son hoteles que se enlazaron agregándoles `HOTEL:` (en UK, 4.842). Es informativo. Si es 0 en un país con hoteles en el reporte, mira `adgroups_not_in_schema_names`: puede que el schema los nombre de otra forma.
7. `missing_titles`, `missing_copy`, `missing_links` y `missing_image_links` mayores que 0 vienen vacíos del schema (en Brasil, `ITA:Farms` no tiene imagen).
8. `adgroups_category_normalized` mayor que 0: ad groups enlazados porque solo cambia cómo se escribe la categoría (nombres en `adgroups_category_normalized_names`, 30 como máximo; la consola muestra los 10 primeros). Revisa que sean los mismos lugares con la categoría equivalente. En Brasil, UK y México es 0; en Canadá, 1.576 (`B&Bs` → `BnBs`, `LongTerm` → `Long-Term`).
9. Cuadre de lo que entra y lo que sale (`keywords_selected` ya excluye las inactivas, que se cuentan aparte en `keywords_inactive` y `keywords_inactive_conversions`): `keywords_selected` = `total_keywords` + `keywords_deduped` + `keywords_not_in_schema`, y `conversions_selected` = conversiones de la salida + `keywords_deduped_conversions` + `keywords_not_in_schema_conversions`. `keywords_deduped` son filas del reporte con la misma keyword en el mismo ad group del schema (se conserva la primera; en Canadá, 437, casi todas de una campaña francesa y su copia "experiment"). `adgroups_from_multiple_campaigns` mayor que 0: ad groups con keywords de más de una campaña del reporte (en Canadá, 2.223). `links_without_place_id` y `links_without_query` mayores que 0: `Link` del schema sin `place_id=` o sin `?` (genéricos y lugares mal formados; se copian tal cual). `report_min_impressions` mayor que 0 indica un reporte exportado filtrado por impresiones.

## 6. Qué queda manual
- Fechas, objective y goals de `campaign_schema`: vienen vacíos en el schema de Brasil.
- Revisar el xlsx antes de usarlo.

Lista completa, con prioridades, en `docs/pendientes.md`.

## 7. Agregar un país nuevo
No hay que tocar código.
1. Exporta el reporte del país (sección 2.1) y deja el schema del país (sección 2.2), cada uno en su carpeta y con el nombre `<IDIOMA>-<PAÍS>_...`.
2. Ejecuta con su `--country` y `--language` (sección 3).
3. Revisa el `validation_report` (sección 5).

Supuestos que cada país nuevo debe cumplir: el reporte se exporta igual que el de Brasil (sección 2.1), el schema tiene las mismas pestañas y columnas y trae los genéricos (`NONE:*`), y los POI del reporte se llaman `<ad group del schema>:POI` (el schema los trae sin el sufijo). Los hoteles pueden llevar el prefijo `HOTEL:` en el schema, como en UK: el pipeline lo prueba solo. Si el schema de otro país ya trae los POI con el sufijo, se usan tal cual, con sus propios IDs.

El schema manda sobre el reporte: ad group (nombre, campaña, IDs) y creatividad (`title`, `copy`, `Link`, imagen) salen del schema; del reporte solo salen las keywords. Hipótesis sin confirmar: que el `Link` del schema es el correcto. En Canadá no coincide con la URL final del reporte (mismo `place_id`, distinto host, ruta y nombre del lugar); ver `docs/pendientes.md` (C6) y la decisión 23.

## 8. Problemas comunes
| Qué ves | Qué hacer |
|---|---|
| `No hay archivos ... en data/...` | Falta el reporte o el schema de ese país, o el nombre no sigue la nomenclatura. |
| `No existe el archivo: ...` | Revisa la ruta o el nombre pasado a `--report`/`--schema`. |
| `... es de XXX-YYY pero se pidió ...` | El prefijo del nombre del archivo no coincide con `--country`/`--language`. Corrige el nombre o las opciones. |
| `Faltan columnas en el reporte` | Vuelve a exportar con las columnas de la sección 2.1 y la interfaz en inglés. |
| `Faltan columnas en la pestaña ... del schema` | El schema no trae las columnas de la sección 2.2. |
| `... repetido en la pestaña ... del schema` | El schema tiene nombres repetidos: corrígelos en el schema. |
| `Error (EmptyDataError)`, `Error (UnicodeDecodeError)` o caracteres raros en el reporte | El reporte tiene que ser el TSV UTF-16 o el CSV UTF-8 que exporta Google Ads. Vuelve a exportarlo sin pasar por Excel. |
| `Error (ValueError): Excel file format cannot be determined`, `Worksheet named ... not found` o `Error (BadZipFile)` | El schema no es un libro xlsx completo (con `campaign_schema`, `adGroup_schema` y `creative_schema`). |
| `Ninguna keyword pasa el filtro ...` | El reporte no trae keywords con conversiones (o con impresiones, según `--filter-by`). Revisa el reporte y la opción. No se genera archivo. |
| `... es una carpeta, no un archivo` | `--report` o `--schema` apunta a una carpeta. |
| `Aviso: ... parece exportado filtrado por impresiones` | Informativo. Con `--filter-by conversions` se descartan las keywords con 0 conversiones; si las quieres, usa `--filter-by impressions`. |
| `Aviso: el nombre del reporte no trae el periodo` | La salida se llama `<IDIOMA>-<PAÍS>_openAISchema.xlsx` y otra corrida la sobrescribe. Renombra el reporte con `_<INICIO>_<FIN>`. |
| Salen muy pocos ad groups | Hay pocas conversiones en el periodo. Prueba con un periodo más largo. |
| Error al escribir el xlsx | Cierra el archivo si lo tienes abierto en Excel. |

## 9. Para quien mantiene el código
```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check .
```
El código está en `pipeline/` (`run.py`, `build.py`, `xlsx.py`). El notebook de `analysis/` compara el reporte con el schema y respalda con datos las decisiones del pipeline (se ejecuta con el kernel del `.venv`).
