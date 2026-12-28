# INCIDENTE HMA-07 — instalación automática de dependencias y conexiones externas no previstas
Redactado 2026-12-27. Etiquetas: **[REG]** confirmado por registros · **[COD]** inferido por código · **[NO OBS]** no observable · **[NO DEM]** no demostrado.

## 1. Resumen
Al lanzar Hermes con un `HERMES_HOME` nuevo (`sandbox\hermes_home_hma07`) para la prueba de delegación contra el MOCK, Hermes preparó por su cuenta un entorno Python propio de ese directorio, descargó dependencias y plugins por red y consultó catálogos externos. No era inferencia. Afirmaciones **separadas por su grado de evidencia** (corregidas en HMA-07R; la versión anterior de este resumen afirmaba que "no se enviaron datos nuestros", cosa que no puede garantizarse):
- **[REG/diseño]** No se había previsto ningún documento de producción como entrada: el proceso solo recibió una consulta sintética y un MOCK local.
- **[REG]** No se observó inferencia externa (el único endpoint de inferencia fue el MOCK en loopback).
- **[REG]** Sí hubo comunicaciones externas de mantenimiento (PyPI, GitHub, catálogo de plugins), observadas por muestreo de conexiones y caché DNS.
- **[NO OBS]** El contenido del tráfico cifrado (TLS) no es observable con los medios disponibles.
- **[NO DEM]** No se ha demostrado transferencia de información privada; **tampoco puede descartarse categóricamente** sin observabilidad del contenido. Lo que sí es verificable: en ese proceso no había datos de proyectos ni credenciales externas configuradas en el entorno.
Fue, por tanto, **instalación y comunicaciones externas fuera de lo autorizado**. **Hallazgo adicional de esta revisión:** el mismo patrón ocurrió el 26-dic en `hermes_home_test` (el entorno "aprobado") y no se identificó entonces (ver §7).

## 2. Cronología [REG]
| Hora local (27-dic) | Evento | Fuente |
|---|---|---|
|13:05:15|Inicio de `hma07_delegacion_mock.py`, comando `hermes.exe chat --query-file … --provider custom --base-url http://127.0.0.1:11558/v1 -m mock-model -t delegation`, `HERMES_HOME=…\hermes_home_hma07`|`HMA_07_resultado.json`|
|13:05:19|Se crea `installs\…\pm-runtime`|marcas de tiempo del directorio|
|13:06:17–13:06:34|Sincronización de dependencias (`kind: sync`, `venv_rebuild.ok=true`, extras `["all"]`, `outcome: ok`)|`logs\update_receipts\pm_20261227T180634Z-sync-…json`|
|13:06:37|`GET https://hermes-assets.nousresearch.com/api/plugin-catalog.json` → 200|`logs\default-plugins.log`|
|13:06:46|Se escribe `models_dev_cache.json` (7,2 MB) y su etag|marcas de archivo; **[COD]** fetch de models.dev (`config_defaults.py`: "fetched on startup")|
|13:06:41–13:06:49|Arranca el gateway del home (`--sessions-only --idle-exit`), recibe el mensaje y ejecuta el agente|`logs\gateway.log`|
|13:06:55|Fin de la prueba; returncode 0|`HMA_07_resultado.json`|

## 3. Componente responsable y motivo
- **Componente [COD]:** el gestor de paquetes `pm` de Hermes, a través de `hermes_cli/venv_sync.py::prepare_launch → _prepare_borrowed_launch → _sync_source_dependencies` (mensaje en stderr: *"hermes: preparing dependencies for this data root (the checkout's updates belong to C:\Users\LEON6\AppData\Local\hermes)"*). **[REG]** el mensaje aparece en stderr de la prueba.
- **Motivo:** un `HERMES_HOME` distinto del que posee el checkout "toma prestado" el código y necesita su **propio entorno de dependencias**; si no existe, `prepare_launch` lo construye antes de importar la aplicación. La ruta se omite si `HERMES_DISABLE_LAZY_INSTALLS` es verdadero (línea 701), si el comando es de solo metadatos/diagnóstico o si el árbol no es un checkout autogestionado. Nuestro lanzador no fijaba esa variable.
- **Desencadenante:** el uso de un directorio `HERMES_HOME` nuevo. **No** fue una orden del modelo ni del MOCK.

## 4. Qué se creó y cambió
- **[REG]** `sandbox\hermes_home_hma07\installs\fcb60678b13d544d` (16.425 archivos, **410.253.397 bytes ≈ 391 MiB**, entorno virtual propio en `environments\64b8f0a2…\venv`, `uv.lock` con **336 paquetes registrados en el lockfile** — NO equivale al número de paquetes instalados —, **115 distribuciones instaladas** reportadas en el venv) y `cache\uv` (293 MB de ruedas descargadas) + `cache\plugin-catalog.json` (6,5 MB).
- **Versiones [REG]** (`uv.lock`): p. ej. aiohttp 3.14.5, anthropic 0.125.0 (SDK instalado como dependencia; no se usó ni se configuró), anyio 4.16.0, … Lista completa en `installs\…\workspace\uv.lock`. Fuentes del lock: registro PyPI (`https://pypi.org/simple`), y repositorios Git `giampaolo/psutil` y `NousResearch/misaki` fijados por commit.
- **Procesos [REG]** (muestreador de red): `uv.exe` (×2), `git-remote-https.exe`, `python.exe` del intérprete administrado por Hermes (`…\hermes\tools\python-3.14.9…`), hasta 13 descendientes a la vez.
- **Directorios modificados:** solo `hermes_home_hma07` (home nuevo, creado por la prueba) [REG]. **Instalación global** (`C:\Users\LEON6\AppData\Local\hermes`): 13 archivos de bytecode `__pycache__` con fecha de hoy (creados al importar módulos; no son fuentes) y ningún cambio en `tools\`, `hermes-agent` (sin pycache) ni `config.yaml` [REG, comprobado con huellas: recuento, bytes y fecha máxima].
- **Python global del sistema:** no tocado [REG] (el intérprete usado es el administrado por Hermes).

## 5. Destinos externos
| Destino | Evidencia | Estado |
|---|---|---|
|`github.com` (140.82.113.4/5:443)|`git-remote-https.exe`, `python.exe`|**[REG]** conexión; **[COD]** clonado/obtención de `psutil` y `misaki` fijados por commit|
|PyPI/Fastly (151.101.x:443)|`uv.exe`|**[REG]** conexión; **[COD]** descarga de ruedas|
|Cloudflare 172.67.220.122:443|`python.exe` (gateway)|**[REG]** conexión; **[COD]** `hermes-assets.nousresearch.com` (registrado en `default-plugins.log`)|
|79.127.214.29:443|`python.exe`|**[REG]** conexión; **[NO OBS]** identidad/propósito no determinados|
|`models.dev`|`models_dev_cache.json`|**[COD]** (archivo escrito; no hay conexión registrada por el muestreo)|
**Contenido transferido: [NO OBS].** No se capturó tráfico; no hay evidencia de que saliera información nuestra, pero **no se puede afirmar con certeza su ausencia**. Sí es **[REG]** que el proceso no tenía acceso a proyectos reales (CWD sintético, sin archivos de proyecto) y que el entorno del hijo no contenía credenciales de proveedores.

## 6. Estado actual
- `hermes_home_hma07`: conservado sin ejecutar; huella estable desde 13:06:39 (comprobada por `test_incidente_hma07.py`). **Recomendación §9.**
- Gateways residuales **[REG]**: el del `hermes_home_test` (PID 7656, arrancado 13:01:59 por mi prueba de regresión) y el de hma07 (PID 22632, 13:06:38) ya **no existen** (salieron por `--idle-exit`; sin procesos `hermes.exe` hoy). Estado en `gateway_state.json`.
- Efectos sobre otros perfiles: **[REG]** ninguno detectado en `hermes_home_test` por el incidente (las huellas antes/después de las pruebas posteriores son estables); instalación global sin cambios de fuentes.

## 7. Hallazgo adicional: el mismo patrón ocurrió en `hermes_home_test` (26-dic)
**[REG]** `hermes_home_test` se creó el 26-dic a las 20:01:39. Entre 20:01 y 20:13 se generaron `installs\fcb60678b13d544d` (mismos 16.425 archivos, 410.253.262 bytes), `cache\uv`, 10 recibos de sincronización (`pm_…sync…` del 27-dic 01:11–01:13 UTC) y la **instalación de 4 plugins por defecto desde el catálogo** (`google`, `hermes-mobile-app-connector`, `qqbot`, `weixin`; `fetch+place` 5–11 s cada uno, tras `GET plugin-catalog.json` a las 20:11:54). Además, el 27-dic a las 10:03:34 hubo otra consulta al catálogo y se refrescaron `models_dev_cache.json`/etag (coincide con el preflight de arranque). Es decir: **el entorno "aprobado" ya contactó redes externas en su primer uso y en usos rutinarios**; no se detectó porque la primera preparación ocurrió fuera de las ventanas muestreadas. **Corrige** informes anteriores que afirmaban "sin conexiones externas": eso solo valía para las ventanas de muestreo (B04), no para el ciclo de vida completo de Hermes.

## 8. Qué NO está demostrado
- Que no se transfirieran datos: **[NO DEM]**.
- Que la combinación de mitigaciones impida **toda** conexión futura: **[NO DEM]** (ver `PREVENCION_INSTALACIONES_Y_RED.md`).
- Que `models.dev` se contactara en ambos homes: **[COD]**, no [REG].

## 8b. Tamaños, sin mezclar (HMA-07R, medidos con Python tras la revisión del auditor)
| Concepto | Valor | Etiqueta |
|---|---|---|
| Paquetes en `uv.lock` | 336 | [REG] lockfile (resolución, no instalación) |
| Distribuciones instaladas en el venv | 115 | [REG] dist-info del venv |
| `installs\fcb60678b13d544d` (entorno propiamente dicho) | 410.253.397 B ≈ 391 MiB, 16.425 archivos | [REG] |
| `installs\` completo | 430.988.788 B ≈ 411 MiB (431 MB), 18.570 archivos | [REG]: la cifra "411 MB" de informes previos era en realidad **411 MiB de `installs`** |
| `cache\uv` (ruedas descargadas) | 307.344.190 B ≈ 293 MiB (307 MB), 8.413 archivos | [REG], aparte |
| `cache\` completo (uv + catálogo de plugins + models.dev) | 314.198.441 B ≈ 300 MiB | [REG] |
| **Total de `hermes_home_hma07`** | **773.263.755 B ≈ 737 MiB (773 MB)**, 27.356 archivos | [REG] |
Las cifras anteriores "391 MiB" y "411 MB" no se contradicen: son niveles distintos (entorno / `installs` / total del home).

## 9. Recomendación sobre `hermes_home_hma07` (737 MiB en total; entorno 391 MiB)
Conservarlo **cerrado y sin uso** hasta terminar esta revisión, y eliminarlo después con autorización explícita: no aporta nada que no tenga `hermes_home_test`, y su contenido ya está inventariado en este documento (versiones en `uv.lock`, recibos y registros). Recomiendo **copiar primero a `reports\evidencia_HMA07\`** solo los recibos, `facts.json`, `uv.lock` y los registros (≈ 7 MB) y borrar después el resto. **Hecho en HMA-07R**: copia mínima (10 archivos, 0.0 MB) en `reports\evidencia_HMA07\` (con `INDEX.json` y sha256), local y **no publicada** (ignorada por `.gitignore`). El borrado del resto sigue **pendiente de su decisión (D2)**; no se ha borrado nada.

## 10. Medidas de prevención adoptadas
`HERMES_DISABLE_LAZY_INSTALLS=1` en `build_env()` del adaptador (todas las ejecuciones); `security.allow_lazy_installs: false`, `plugins.auto_update_check_hours: 0`, `plugins.auto_apply: false` y `model_catalog.enabled: false` durante los experimentos multiagente; HERMES_HOME único aprobado verificado por preflight (bloquea hma07 o cualquier home nuevo, probado); pruebas de regresión `test_incidente_hma07.py` y `hma_regresion_hermes.py`; preflight en 5 secciones. Detalle y límites en `PREVENCION_INSTALACIONES_Y_RED.md`.
