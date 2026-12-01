# Pendientes por definir (priorizados)

Actualizado: 2026-11-13, tras correr Canadá (cuarto país; sección "Canadá" más abajo). Los proveedores de información son sugerencias; confirmar quién corresponde.

## Resuelto
- **IDs de ad group y campaña**: salen del `adGroup_schema` del schema. En México se verificó con código independiente: los 5.113 ad groups de la salida tienen el `adgroup_id`, `campaign_id` y `campaign_name` del schema, sin una discrepancia.
- **Link e imagen de `creative_schema`**: salen del `creative_schema` del schema.
- **Nombres de campaña**: salen del `campaign_schema` del schema. La regla que deducía la campaña desde el reporte se comprobó (coincide al 100% con el schema) y ya no se usa.
- **Ad groups POI**: confirmado con el equipo que están en el schema sin el sufijo `:POI`. El pipeline les quita `:POI` y salen con el `adgroup_id`, la campaña, `title`, `copy`, `Link` e imagen del schema, como cualquier otro (2.936 en Brasil, 18,6% de las conversiones; 1.372 en UK; 1 en México).
- **Ad groups genéricos**: el equipo confirmó que no se tocan y van en todos los mercados. Se incluyen con la regla normal, copiados del schema. Los que el schema no tiene se descartan: Brasil `NONE:Farms`, `NONE:Hotels-Luxury` y `NONE:Treehouses` (188 conversiones); México `NONE:Farms` (216).
- **Hoteles con prefijo `HOTEL:`**: el schema de UK (17.300 ad groups) y el de México (2.163) los nombran `HOTEL:<lugar>:<categoría>` y el reporte no. El pipeline prueba el prefijo como último recurso: enlazan 4.842 ad groups en UK (53.638 conversiones) y 1.341 en México, todos desde campañas `<PAÍS>:HOTEL` y hacia la campaña de hoteles del schema. En Brasil la salida no cambia. Falta confirmar que el prefijo es intencional (pendiente 5).
- **Nombre de los archivos de UK**: se renombraron a `ENG-GBR_...` (idioma `ENG`, país `GBR`).
- **Reporte filtrado por impresiones (México)**: el pipeline tiene la opción `--filter-by impressions` (por defecto `conversions`). Con ella entran las 13.062 keywords del reporte (5.113 ad groups); con `Conversions > 0` se habrían perdido 4.963 keywords y 1.575 ad groups.
- **Reporte en CSV UTF-8**: el pipeline detecta solo si el reporte es TSV UTF-16 (Brasil, UK) o CSV UTF-8 (México).
- **Ad groups que el schema no tiene**: el xlsx los lista en la pestaña `adgroups_not_in_schema` (nombre y campaña del reporte, conversiones, impresiones, keywords, si el lugar existe en el schema y campaña sugerida), de más a menos conversiones. Brasil: 3; UK: 66; México: 5.
- **Localización de ciudades y plantillas e imágenes por idioma**: ya no hacen falta; `title`, `copy` e imagen se copian del schema.
- **`target_countries` y presupuesto**: salen del `campaign_schema` del schema.

## Canadá (`ENG-CAN`, corrida del 2026-11-13)
Reporte 2026-01-01 a 2026-09-30 (273 días; los otros países, 183). Trae todas las keywords con `Impr.` > 10 (mínimo 11), 38.196 de ellas sin conversiones. Se corre con `--filter-by conversions` (criterio del equipo; la primera corrida del 2026-11-13 usó `impressions` por error y se rehízo): 26.626 keywords con conversiones → 24.610 en la salida, en 12.614 ad groups (con la regla de categoría de la decisión 22; sin ella, 21.795 y 11.216); 861 ad groups (9.295 de 131.216 conversiones, 7,1%) quedan en `adgroups_not_in_schema` (2.437 y 17,0% sin la regla). Sin corte por percentil: el equipo decidió quedarse solo con `Conversions > 0`.
Las cifras de C1 a C7 de abajo son del reporte completo (64.822 keywords, corrida por impresiones: 54.191 keywords y 20.350 ad groups en la salida; conciliación exacta 64.822 = 54.191 + 1.497 duplicados + 9.134 de ad groups sin schema; recálculo independiente con 0 diferencias). Se recalcularán sobre el universo con conversiones. C1 está en revisión: el equipo indicó que el idioma de las keywords no importa porque el objetivo es filtrar keywords; se evalúa nombrar los archivos solo por país.

### C1. Campañas francesas (`CAN-FRE:`) mezcladas en un schema solo inglés
- 21.976 keywords del reporte (33,9%; 57.267 conversiones, 43,6%) son de campañas `CAN-FRE:*`: keywords en francés (`hébergements · aruba`) y URL `fr.airbnb.ca`. El schema es solo inglés (`www.airbnb.ca`, `title` y `copy` en inglés).
- El pipeline agrupa por nombre de ad group e ignora la campaña: 15.557 de las 54.191 keywords de la salida (28,7%) se conservan desde una campaña francesa; 4.624 ad groups tienen solo keywords francesas y 4.988 mezclan inglés y francés (de 20.350). Los 3 `adgroups_merged` son esto (`NONE:Long-Term` junta el `Long Term` inglés con el `Long-Term` francés; igual `Family-Friendly` y `Pet-Friendly`), no un `<base>` + `<base>:POI`.
- Escenarios (ad groups / keywords de salida): actual 20.350 / 54.191; sin `CAN-FRE:` 15.726 / 38.639; además sin experimentos y `DTM` igual (15.726 / 38.639); además solo `Keyword status = Enabled` 13.730 / 33.774.
- Con `Conversions > 0` y la regla de categoría (2026-11-13): de 12.614 ad groups, 6.497 solo inglés, 3.944 solo francés y 2.173 mezclados (48,5% con keywords francesas); 9.528 de 24.610 keywords (38,7%) y 45,6% de las conversiones retenidas son francesas.
- El schema tampoco es solo inglés: en 2.974 de 8.656 ad groups con keywords inglesas (34,4%), el país del `Link` está en francés (`états-unis` 1.079, `italie` 352, `mexique` 244, `royaume-uni` 196, `espagne` 118) donde la campaña inglesa usa `united-states`, `italy`..., y los `title` llevan lugares en francés (`Stays in Vienne`, `Accommodations in Estrie`). En los ad groups mezclados el schema usa el lugar francés en 1.147 casos y el inglés en 0 (en 1.013 el nombre es igual).
- IMPLEMENTADO el 2026-11-16 (decisión 28): `ENG-CAN` usa solo campañas `CAN:`; sale con 7.626 ad groups y 13.261 keywords. Pendiente a futuro: un `FRE-CAN` con su propio schema (los 4.199 ad groups solo franceses ya existen por nombre en el schema inglés, 6.040 de los 6.042 franceses); haría falta que `check_prefix` compare solo el país del reporte, porque el reporte es único para los dos idiomas.
- CUANTIFICADO el 2026-11-16 (reunión: el idioma del archivo manda, `ENG-CAN` = solo inglés): quitar las campañas `CAN-FRE:` deja 7.626 ad groups y 13.261 keywords en la salida (hoy 11.825 y 22.649). Se pierden 9.388 keywords (41,4%) y 55.451 conversiones (50,7% de la salida). Desaparecen 4.199 ad groups (35,5%; 29.567 conversiones), de ellos 1.066 de `CAN+Quebec`, 373 `USA`, 300 `FRA`, 232 `ITA`; los 1.841 mixtos se quedan con sus keywords en inglés. Los mayores: `FRA:Cabins` (741 conversiones), `CRI:Villas` (438), `CAN+Quebec+Eastern Townships:Accommodations` (365). Dejan de existir las uniones (124 → 0) y los ad groups con keywords de varias campañas (1.841 → 0). Lo no enlazado no cambia (451 ad groups, 5.260 conversiones). Verificado con el pipeline real sobre un reporte sin `CAN-FRE:`. Pendiente de implementar.
- Se necesita: decidir cómo se tratan las keywords francesas (mezcladas por nombre como hoy, una fila por idioma, o excluidas) y cómo se nombran los archivos (por país o por idioma-país).

### C2. Categorías que se escriben distinto en el reporte y en el schema
- El reporte dice `B&Bs` (1.705 ad groups) y `LongTerm` (1.024); el schema, `BnBs` y `Long-Term`. La regla de variantes del pipeline solo ignora guiones/espacios, así que no los enlaza. Una normalización de categoría (`&`→`n`, sin guiones ni espacios, sin mayúsculas, solo fuera de `NONE`) enlazaría 2.702 ad groups (6.040 keywords, 13.040 conversiones) sin ambigüedades y con el `place_id` del Link coincidiendo en el 100%.
- El 85% de esas conversiones viene de campañas francesas (10.985 + 152 de experimento, frente a 1.903 de inglesas): solo 674 de los 2.702 ad groups tienen algún origen inglés. 429 destinos ya los usa otro ad group, así que sumarían keywords francesas a ad groups existentes. Conviene decidirlo junto con C1.
- Aplicada el 2026-11-13 (decisión 22): con `Conversions > 0` enlaza 1.576 ad groups (955 `B&Bs`, 613 `LongTerm`, 8 `PetFriendly`); el `place_id` del `Link` coincide en 1.574 (2 sin `place_id`, 0 discrepancias). 1.229 son solo de campañas francesas, 150 solo inglesas y 197 de ambas. Como cada idioma escribe distinto la categoría (inglés `Long Term`, francés `LongTerm`), `merged_adgroups` pasó de 3 a 181, y los 181 juntan un ad group inglés con uno francés.
- Falta confirmar con el equipo del schema que `B&Bs` = `BnBs` y `LongTerm` = `Long-Term`.

### C3. Categorías y lugares que el schema no tiene
- IMPLEMENTADO el 2026-11-16 (decisión 29): estos ad groups se construyen (nombre del reporte, campaña por regla DOMESTIC/INTERNATIONAL) y van a la pestaña de QA `adgroups_not_in_schema`, no a las principales. En Canadá, 451 ad groups (287 DOMESTIC, 163 INTERNATIONAL, 1 GENERIC), 5.260 conversiones. Los nombres salen sin el sufijo `:POI` (148 lo llevaban en el reporte; el nombre original queda en `report_adgroup`), y para el QA la regla manda a INTERNATIONAL los nombres sin el código del país aunque sean locales. El nombre de la pestaña se mantiene como `adgroups_not_in_schema` (decidido el 2026-11-16).
- Tras C2 quedarían 1.407 ad groups sin enlace (9.295 conversiones, 7,1%): 1.226 son de un lugar que existe en el schema pero sin esa categoría (`Cabins` 823; el schema trae `Cabins` en solo 2.444 de 9.801 lugares), 177 de lugares ausentes o con nombre antiguo (35: `CAN+Ontario++Ottawa`, `USA+Florida+Tampa+Tampa`, `GRC+the Aegean+Rhodes`...), 3 de `Hotel+EXACT:` (campaña `DTM`) y `NONE:Nearby` (165 conversiones).
- Se necesita: agregar al schema o descartar. Los 5 genéricos del schema sin contraparte en el reporte (`Glamping`, `Hotels`, `Hotels-Cheap`, `Hotels-Long Term`, `Resorts`) son informativos.

### C4. Keywords pausadas y campañas terminadas entran como activas
- RESUELTO el 2026-11-16 (decisión 26): solo se usan keywords activas. Canadá pasa a 11.825 ad groups y 22.649 keywords; se descartan 3.140 filas inactivas (16.496 conversiones, 12,6%). Lo de abajo es el diagnóstico previo, sobre el universo sin este filtro.
- 5.874 de las 54.191 keywords de la salida (10,8%): 4.865 `Paused` y 1.009 de las campañas `... 2026-01-29 experiment` (`campaign removed; campaign ended`, con la keyword `Enabled`). 1.420 ad groups de la salida (7,0%) no tienen ninguna fila activa. En el reporte, las pausadas son 6.436 keywords (14.732 conversiones, 11,2%).
- La pausa es por ad group (2.765 ad groups con todas sus keywords pausadas, ninguno mixto): con `Enabled` quedarían vacíos 1.341 ad groups de la salida.
- Los experimentos (88 campañas `... 2026-01-29 experiment`, 2.201 keywords, todos de `CAN-FRE:` salvo uno de `DTM`) son casi copias de su campaña base (81% de pares idénticos). Como el pipeline conserva la primera fila del reporte, en 672 duplicados se queda la del experimento terminado y se descarta la de producción. Excluir solo los experimentos da 20.279 ad groups y 53.852 keywords (pierde 71 ad groups y 339 keywords) y cubre más conversiones que hoy (+2.289).
- Se necesita: decidir si se filtra por `Keyword status = Enabled` y se excluyen las campañas terminadas (mismo caso que el pendiente 4 de México).

### C5. Schema sin IDs y con otras diferencias de formato
- Sin `campaign_id` ni `adgroup_id` (en las 3 pestañas): la salida los lleva vacíos (decisión 21). Tampoco trae `Campaign Goals` ni `validation_report`; `link` va en minúscula. Pedir al equipo el schema con IDs.
- `keywords` del schema usa `", "` (la salida, `","`); `negative_keywords` (8 negativas en 69.008 filas) se ignoran, como en los otros países.

### C6. Link del schema frente a la URL final del reporte
- El `place_id` coincide en 15.706 de los 15.726 ad groups con keywords de campañas inglesas (el enlace apunta al mismo lugar), pero la ruta solo en 2.885: el reporte usa `/a/vacation-homes/`, `/a/apartments/`... y el schema `/a/stays/`. 1.622 ad groups (4.037 filas) usan `www.airbnb.com` en el reporte y `www.airbnb.ca` en el schema.
- Medido el 2026-11-13 sobre la salida con `Conversions > 0` (12.614 ad groups), comparando el `Link` con las URLs finales del reporte de cada idioma: el texto nunca es idéntico (el schema agrega `c=.pi163...`, distinto en cada ad group, 12.596 de 12.614; el reporte solo trae `place_id`). El `place_id` coincide en el 100% (inglesas y francesas). Host: 89,6% de los ad groups con keywords inglesas (el resto usa `airbnb.com` en el reporte) y 0% con francesas (`fr.airbnb.ca` frente a `www.airbnb.ca`). Categoría de ruta (`/a/<cat>/`): 44,3% inglesas y 80,7% francesas. Lugar (slug): 51,7% inglesas y 100% francesas. 638 ad groups tienen keywords inglesas que apuntan a categorías distintas entre sí (`cottages` frente a `cabins-gb`). Como la salida se usa para crear anuncios, las keywords francesas quedarían con un Link a `www.airbnb.ca`.
- ACTUALIZADO en la reunión del 2026-11-16 (decisión 27): los Links sin `?` se reparan (18 genéricos, `links_repaired`); los 10 "Downtown" sin `place_id=` siguen copiándose tal cual, a confirmar. Además, el `Link` del schema no es todo inglés: el dominio es `www.airbnb.ca` en el 100%, pero el país de la ruta está en francés en el 53,8% de los 69.031 Links (`états-unis` 10.708, `estats-units` 7.358, `royaume-uni` 2.940, `italie` 1.667...), 4.262 de los 11.825 ad groups de la salida; aun sin keywords francesas serían 2.551 de 7.626 (33,5%). DECIDIDO el 2026-11-16: se respetan los Links del schema tal cual, aunque el país de la ruta esté en francés; no se corrigen. Texto anterior: los `Link` malformados del schema se copiaban tal cual (opción A). En la salida (solo keywords activas) son 28 ad groups y 12.226 conversiones (10,7%): 18 genéricos con `&c=` sin `?` (`https://www.airbnb.ca/a/stays/&c=...`; Brasil y México traen `.../a/stays/` limpio) y 10 "Downtown" con `?ChIJ...` sin `place_id=` (el código coincide con el `place_id` del reporte en los 9 comparables). Se ven en `links_without_query` y `links_without_place_id`. Alternativa descartada por ahora: repararlos en el pipeline (`&c=` → `?c=`; `?ChIJ` → `?place_id=ChIJ`) y avisar. Pedir al equipo del schema el arreglo en origen.
- Defectos del schema: 180 `Link` sin `place_id=` (21 lugares "Downtown"; 20 llegan a la salida) y los 23 genéricos con URL malformada (`/a/stays/&c=...`, sin `?`; 18 llegan a la salida). Confirmar cuál es el Link correcto.

### C7. Otras rarezas
- 30 ad groups `GBR*` están bajo la campaña `DOMESTIC` del schema (11 llegan a la salida; el reporte los trae como internacionales).
- El schema trae 24 ad groups con `:` dentro del nombre del lugar (`Santa's Village: Muskoka's Theme Park`); `place_of` los parte mal. El reporte no trae ninguno.
- Las 7 filas de la campaña `CAN:DTM:...[EXACT]` no se enlazan. El reporte cubre el 13,7% de las conversiones de la cuenta (131.217 de 956.373). `validation_report`: `keywords_selected` no aporta con `--filter-by impressions` y los checks de IDs salen 0.
- Con `--filter-by conversions` la salida bajaría a 11.216 ad groups y 21.795 keywords (se pierden 32.396 keywords con 0 conversiones, 1,13 M de impresiones y USD 97.135 de gasto).

## Prioridad alta
### 1. Categorías de UK que el schema no tiene
- 66 ad groups con conversiones (13.963, 2,8% del total) no están en el schema de UK: `Ski` (32), `Glamping` (10), `Treehouses` (8), `Chateau` (6), `Houseboats`, `Castles`, `Chalet`, `Farms`, `Campers`, y `GBR+England+Hillsborough:Accommodations`/`:Stays` (el lugar no está en el schema). Los más grandes: `GBR+Wales:Glamping` (2.354) y `GBR+Northern Ireland:Glamping` (1.322). El listado completo, con keywords y conversiones, sale en la pestaña `adgroups_not_in_schema` del xlsx.
- Los 5 genéricos entre ellos (`NONE:Campers` 1.335, `NONE:Farms` 926, `NONE:Houseboats` 902, `NONE:Treehouses` 755, `NONE:Hotels-Luxury`) se descartan por la regla de que los genéricos no se tocan. `Campers` y `Houseboats` son nuevos respecto a Brasil y pesan bastante: confirmar que la regla sigue aplicando.
- Los no genéricos son por lugar y esa regla no los cubre. Se necesita: agregarlos al schema (con ID, título, copy, Link e imagen) o confirmar que se descartan.

### 2. México: ad groups fuera del schema (5, 549,7 conversiones, 0,46% del total)
- `Ciudad de México:Pure` (301 conversiones, 127.433 impresiones; campaña `MEX:NB:PURE:COUNREG:MEX+DF`, que el schema no tiene) es el mayor. `NONE:Farms` (216): el schema solo tiene `ESP+Ibiza:Farms`, de otro lugar. `Ciudad de México:Comp Booking - Trivago` (0 conversiones; campaña `COMP`, tampoco en el schema).
- Los dos `...:ENG-SPA-Test` (32 conversiones) son copias de `MEX+DF+Polanco:Hotels` y `MEX+MX+Ciudad de México:Resorts`, que ya están en la salida con las mismas keywords y la misma URL: no se pierde ninguna keyword.
- Se necesita: decidir si `Pure` y `Comp` se agregan al schema (con campaña, ID, textos, Link e imagen) o se descartan.

### 3. México: campaña de prueba `...LATAM:ENG-SPA` fundida con la de producción
- 36 ad groups aparecen en `MEX:HOTEL:DEST:GLOREG:LATAM` y en `...:LATAM:ENG-SPA`. El pipeline agrupa por nombre de ad group e ignora la campaña: une las keywords, descarta 62 filas repetidas y conserva la primera del reporte, sin comparar métricas.
- Efectos medidos: 4 keywords que solo existen en la campaña de prueba entran en ad groups de producción (p. ej. `complejos turísticos en isla holbox` en `MEX+QI+Isla Holbox:Resorts`); `MEX+TA+Matamoros:Resorts` solo existe en la campaña de prueba y aun así se genera; `adgroups_merged` marca 0 porque el nombre es el mismo.
- Se necesita: decidir si las campañas de prueba (`ENG-SPA`) se excluyen, o si se agrupa por campaña y ad group.

### 4. México: keywords pausadas o con poco servicio entran como activas
- RESUELTO el 2026-11-16 (decisión 26): se filtra por keyword activa. México pierde 73 keywords pausadas y el ad group `MEX+QE+Puerto Aventuras:Cheap`. El xlsx de `output/` de México todavía es el anterior; se actualiza al volver a correrlo. `Limited` y `Not eligible` (razones como `rarely served`) no se consideran inactivas.
- 73 keywords con `Keyword status = Paused`, en 63 ad groups (26 con conversiones, 56,84 en total; 1 ad group con todas pausadas: `MEX+QE+Puerto Aventuras:Cheap`). Además 99 con `Status = Limited` y 42 `Not eligible`. El pipeline no lee el estado.
- Se necesita: decidir si se filtra por `Keyword status = Enabled`.

## Prioridad media
### 5. Prefijo `HOTEL:` de los schemas de UK y México
- Confirmar que el prefijo es intencional. El reporte no lo trae, lo que sugiere que existe solo en el schema. Si fue un descuido, corregirlo en la fuente; con la regla actual el pipeline funciona igual. Los ad groups de hoteles salen con `HOTEL:` en `adgroup_name`, como en el schema. El de Brasil no lo usa.

### 6. Filtro y cobertura de los reportes de UK y México
- UK: las 65.238 keywords tienen conversiones (mínimo 0,01) e impresiones, y todas son Enabled y Broad match; `Conversions > 0` no elimina nada.
- México: todas tienen `Impr.` ≥ 11 (149 con 11, ninguna entre 1 y 10), así que el corte real parece ser más de 10 impresiones, no más de 0. Y no es solo eso: el reporte cubre el 66,3% de las impresiones pero solo el 26,7% de las conversiones de "Keywords in your account" (119.859 de 448.855), y el 16,5% de las conversiones de la cuenta.
- El SOP pide exportar sin filtrar: confirmar con qué filtros se exportaron UK y México.

### 7. Nombre de los archivos de México
- Llegaron como `ES-MEX_...` (idioma de 2 letras); la convención es de 3 letras (¿`SPA-MEX`?). Con 2 letras `check_prefix` no valida que el archivo sea del país pedido. Se corrió con `--country MEX --language ES`. Definir el código de idioma y renombrar.

### 8. México: el Link del schema no coincide con la URL final del reporte en 11 ad groups
- La ruta coincide en 5.102 de 5.113 (el resto de la URL se ignoró). Difieren 10 genéricos (`NONE:Homes`, `NONE:Stays`, `NONE:Resorts`...): el reporte usa `/a/discover` y el schema `/a/stays/` (o `/a/hotels-vr` en Resorts). Y el único POI (`...Catedral Metropolitana...:Rooms:POI`): el reporte apunta a `stays-near/...` y el schema a `stays/...`.
- El pipeline copia el Link del schema. Confirmar cuál es el correcto. En Brasil y UK el reporte no trae URL final, así que no se pudo contrastar.

### 9. México: keywords exactas con corchetes
- 3 keywords `Exact match` de `NONE:Accommodations` (`[Hospedajes]`, `[Alojamientos]`, `[Alojamientos Vacacionales]`) salen con los corchetes en el texto. La salida no lleva tipo de concordancia: es la única señal. Decidir si se quitan o se conservan.

### 10. Nombres de genéricos distintos entre reporte y schema
- El reporte dice `NONE:Long Term`, `NONE:Family Friendly`, `NONE:Pet Friendly` y `NONE:Hotels-Long-Term`; el schema, `Long-Term`, `Family-Friendly`, `Pet-Friendly` y `Hotels-Long Term`. El pipeline los enlaza ignorando guiones, pero conviene unificar el nombre en la fuente.
- El reporte tiene también una campaña `<PAÍS>:HOTEL:GENERIC:NONE:NONE` (en México: `NONE:Hotels`, `NONE:Hotels-Cheap`, `NONE:Resorts`) y el schema solo una genérica (`NB`): la salida usa la del schema.

### 11. Errores y rarezas en los schemas (avisar a quien los arma)
- Brasil, `creative_schema`: los 23 genéricos traen `campaign_id` y `adgroup_id` intercambiados (el pipeline no usa esos IDs).
- Brasil: `ITA:Farms` no tiene `image_link`. Su `validation_report` está desactualizado (3 campañas y 123.747 ad groups; hay 4 y 123.770).
- UK: el `validation_report` interno dice 143.810 nombres únicos para 144.405 filas (595 repetidos), pero la pestaña tiene 144.428 filas (144.405 más 23 genéricos) y todas con nombre único, también ignorando mayúsculas.
- UK: `campaign_id` y las columnas de `creative_schema` son fórmulas `VLOOKUP`, y hay una pestaña `creative_matrix`. El pipeline lee los valores calculados; si alguien regenera el archivo sin recalcular, llegarían vacíos (aparecerían como `missing_*`).
- UK: `keywords` usa `", "` (con espacio) salvo en los 23 genéricos; la salida usa `","` (compacto, como Brasil y México). Confirmar que el formato no importa a quien carga el archivo.
- México: `ESP+Ibiza:Farms` es el único `image_link` que es una carpeta de Drive y no un archivo (¿un genérico `Farms` mal ubicado?).
- México: códigos de país no estándar `HDN` (16 ad groups; `HND` tiene 67), `JAP` (51; Brasil y UK usan `JPN`) y `UAE` (34; los otros `ARE`). `UAE+Abu Dhabi` (campañas normales) y `HOTEL:UAE+Abu Dabi` (hoteles) escriben distinto el mismo lugar. El reporte usa los mismos nombres.
- México: 7.481 keywords repetidas solo por mayúsculas en 4.899 ad groups (en Brasil 2, en UK 0). No afecta la salida, que usa las keywords del reporte. `BRA+Balneário Camboriú` y `BRA+Camboriú` comparten 161 keywords.
- Los hoteles de México tienen 3 categorías (`Hotels`, `Hotels-Cheap`, `Resorts`); Brasil y UK tienen 5 (suman `Hotels-Luxury` y `Hotels-Long Term`).
- Brasil y UK: hay nombres de ad group que solo difieren en acentos (131 en Brasil, 4 en UK, p. ej. `BRA+Alcantara` y `BRA+Alcântara`) con IDs distintos. Con el nombre exacto no se confunden, pero conviene revisar si son lugares repetidos.

### 12. `negative_keywords`
- Hoy: vacías. Los tres schemas traen las mismas 8 en todas las filas, en inglés. En UK, al ser inglés, sí aplican; en México (español) probablemente no bloquearían nada. Decidir si se copian del schema o se dejan vacías.

### 13. Fechas, objective y goals de `campaign_schema`
- Vienen vacíos en el schema de Brasil. En UK y México, `Campaign Goals` viene llenado, pero fechas y `objective` siguen vacíos. Decidir si se llenarán algún día y quién.

### 14. Mejoras pendientes del pipeline
- `validation_report` no concilia las keywords: la diferencia entre `report_keywords` y `total_keywords` (79 en México: 62 duplicados y 17 de ad groups excluidos) no tiene un check. Con `--filter-by impressions`, `keywords_selected` es igual a `report_keywords` y no aporta. `adgroups_merged` no detecta el mismo nombre en dos campañas.
- En `adgroups_not_in_schema`, `conversions`, `impressions` y `keyword_count` se escriben como texto: en Excel ordenan y suman mal.
- Las filas salen en orden de primera aparición en el reporte, no agrupadas por campaña (585 bloques de campaña en México).
- `place_in_schema` es siempre `yes` para los genéricos, porque su "lugar" es `NONE`.

## Prioridad baja
### 15. Keywords con conversiones sin destino o fuera del schema
- Brasil: 1.461 keywords sin formato `<frase> - <lugar>` y ~1.220 con conversiones fuera de las keywords del schema; ¿se tratan distinto? (de `resumen_analisis.md`). En UK y México casi ninguna usa ese formato; el pipeline no depende de él.

### 16. Anomalías del reporte
- Brasil: 49 filas con clics > impresiones y 71 con conversiones > clics (posible atribución fraccional). Decidir si filtrar.

## Riesgos transversales
- El reporte de Brasil cubre ~20% de clics y ~18,5% de conversiones de la cuenta (excluye URL inclusions, AI Max, Performance Max y lo fuera del filtro Enabled + Broad). El de UK cubre ~24% de las conversiones de la cuenta y el de México ~16,5% (ver pendiente 6). Otro país con filtros distintos dará otra cobertura.
- Concentración: ~0,7% de las keywords genera el 80% de las conversiones en Brasil; con `Conversions > 0` los resultados dependen del periodo elegido.
- La lectura de que el reporte es el resultado de subir el schema a Google Ads es una inferencia no confirmada, y en Canadá no se sostiene: solo 483 de las 24.610 keywords de salida (2,0%) están en las keywords del schema para ese ad group (Brasil ~97%, México 90,7%). El 99,7% de las keywords del schema de Canadá lleva doble espacio (`rentals  toronto`) y las del reporte dicen `cabins in banff`; las de México no llevan doble espacio. Preguntar al equipo qué versión del schema se subió a la cuenta antes de dar por buenos `title`, `copy` y `Link` (decisión 23). Aceptado por el equipo (2026-11-16): que las keywords no coincidan no es un problema; no se actúa.
- El reporte no trae `adgroup_id`: el enlace es solo por nombre, y no se puede comprobar contra los IDs reales de la cuenta.
- Hipótesis vigente (2026-11-13, decisión 23): el `Link` del schema es el correcto. La salida lo copia tal cual aunque no coincide con la URL final del reporte. En Canadá: texto idéntico 0%, `place_id` 100%, host 89,6% (inglesas) y 0% (francesas), categoría de ruta 44,3% y 80,7% (ver C6). Si el schema estuviera equivocado, las keywords francesas irían a `www.airbnb.ca` y muchas inglesas a otra categoría de página.
- Hipótesis vigente (2026-11-13, decisión 23): el ad group del schema manda sobre el del reporte (nombre, campaña, IDs y creatividad). Medido en Canadá: 4.923 nombres del reporte salen con el nombre del schema, y 6 ad groups `GBR:*` (30 conversiones) quedan en la campaña `DOMESTIC` del schema aunque el reporte los trae en `CAN:NB:DEST:COUNTRY:GBR` (internacional); conviene corregirlos en el schema. Lo único del reporte que sigue mandando en la salida es el orden de las filas (primera aparición en el reporte) y las keywords.
