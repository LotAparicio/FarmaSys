# Misión 7: Pruebas y calidad — Farmacia (Caso 19)

## 1. Indicadores antes vs. después

Todas las comparaciones usan **la misma muestra**: los 7 registros de `flujo/lotes.csv` (6 válidos y 1 con fecha inválida). La corrida automática usó la fecha de referencia `2026-12-05` y la revisión manual la `2026-12-10`; con ambas fechas **las 7 categorías correctas son idénticas** (A1 Devolución, B2 Promoción, C3 Vigente, D4 Devolución, E5 Promoción, F6 Vencido y ERR error), así que los conteos sí se comparan sobre el mismo conjunto.

| Indicador | Antes (manual) | Después (FarmaSys) | Cómo se midió |
| --- | --- | --- | --- |
| Tiempo **por lote** | 43.2 s/lote (216 s ÷ 5 lotes, cronometrado) | ≤ 0.14 s/lote (paso «Ejecutar revisión» ≤ 1 s ÷ 7 registros) | Manual: cronómetro revisando 5 lotes con fechas distintas. Automático: en la ejecución programada 47701277822 (06/12/2026) el paso «Ejecutar revisión de caducidades», que incluye el envío por Telegram, va de 21:01:54 a 21:01:55 UTC. GitHub registra segundos enteros, así que la duración es de 1 s como máximo; el job completo duró 7 s. |
| Tiempo **por corrida completa** (7 registros) | 480 s (8 min, cronometrado; 68.6 s por registro) | 9 s (corrida #5 en GitHub Actions, incluye el envío por Telegram) | Manual: cronómetro, revisión manual del 10/12/2026. Automático: duración total del job en Actions. Los 9 s son de una corrida completa, **no** de un lote, y no se comparan directamente con los 43.2 s/lote. |
| Errores u omisiones | 0 de 7 (0 %) mal clasificados u omitidos. Hubo 1 error de cálculo de días: en `LOTE-E5` se anotaron 40 días y eran 39, sin cambiar su categoría | 0 de 7 (0 %): 6 válidos bien clasificados y 1 error reportado con su motivo | Se comparó cada fila contra la clasificación esperada según la tabla de 3-requisitos.md. |
| Lotes del mismo producto separados correctamente | 3 de 3 (100 %): `LOTE-A1` Devolución, `LOTE-B2` Promoción, `LOTE-C3` Vigente | 3 de 3 (100 %): `LOTE-A1` Devolución, `LOTE-B2` Promoción, `LOTE-C3` Vigente | Mismo conjunto. Manual: revisión del 10/12/2026. Automático: ejecución programada 47701277822. |

**Cómo se midió la columna manual:** el 10/12/2026 se revisaron a mano las 7 filas de `flujo/lotes.csv` con fecha de referencia `2026-12-10`: para cada fila se calcularon los días restantes, se anotó la categoría y se cronometró el tiempo total (8 minutos). Después se compararon las categorías con la clasificación correcta (P1, P2 y P6): las 7 coincidieron. El único desliz fue un día de diferencia en el cálculo de `LOTE-E5` (40 en vez de 39), que no cambió su categoría. Conclusión: a mano se clasifica bien, pero es unas 53 veces más lento (480 s contra 9 s) y el cálculo de días es propenso a errores.

## 2. Matriz de pruebas por requisito

### 2.1 Pruebas de frontera (RF4, RF5, RF6)

Archivo de prueba: `flujo/fronteras.csv` (6 lotes, uno por cada frontera). Fecha de referencia fija: **`2026-12-10`**. Se ejecutó el script real `flujo/revisar_caducidades.py` con `FECHA_REFERENCIA=2026-12-10` y `RUTA_LOTES=flujo/fronteras.csv` (ejecución local, Python 3.13.18, 10/12/2026).

| Prueba | Requisito | Lote | Caducidad | Días restantes | Esperado | Obtenido | ¿Pasa? |
| --- | --- | --- | --- | --- | --- | --- | --- |
| F1 | RF6 | `F-1` | `2026-12-09` | −1 | Vencido | Vencido | Sí |
| F2 | RF5 | `F+0` | `2026-12-10` | 0 | Devolución | Devolución | Sí |
| F3 | RF5 | `F+30` | `2027-01-09` | 30 | Devolución | Devolución | Sí |
| F4 | RF4 | `F+31` | `2027-01-10` | 31 | Promoción | Promoción | Sí |
| F5 | RF4 | `F+60` | `2027-02-08` | 60 | Promoción | Promoción | Sí |
| F6 | RF4 | `F+61` | `2027-02-09` | 61 | Vigente | Vigente | Sí |

Conteo del reporte obtenido: Devolución 2, Promoción 2, Vencidos 1, Vigentes 1. Las 6 fronteras se clasifican como se esperaba.

### 2.2 Matriz general

| Prueba | ID | Dato o escenario de entrada | Resultado esperado | Resultado obtenido | ¿Pasa? |
| --- | --- | --- | --- | --- | --- |
| P1 | RF1 | `flujo/lotes.csv` con 7 registros, ejecución programada en GitHub Actions | Inicia sola y lee los 7 registros | Ejecución 47701277822: 6 lotes clasificados + 1 error = 7 | Sí |
| P2 | RF2 | `Paracetamol 500mg` con `LOTE-A1`, `LOTE-B2` y `LOTE-C3` | Cada lote queda en su rango, sin mezclarse | `LOTE-A1` Devolución, `LOTE-B2` Promoción, `LOTE-C3` Vigente | Sí |
| P3 | RF3 | `LOTE-ERR` con `fecha-invalida`; prueba local con fila sin lote, `31/02/2027`, lote repetido y coma extra | Aparta cada fila con su motivo en español y sigue con las demás | 1 error en la corrida; 4 errores con su motivo en la prueba local | Sí |
| P4 | RF4 | Fronteras 31, 60 y 61 días (F4 a F6, sección 2.1) | 31 y 60 en Promoción; 61 en Vigente | Igual a lo esperado | Sí |
| P5 | RF5 | Fronteras 0 y 30 días (F2 y F3, sección 2.1) | Ambos en Devolución | Igual a lo esperado | Sí |
| P6 | RF6 | Frontera −1 día (F1) y `LOTE-F6` caducado el `2026-11-25` al `2026-12-05` | Solo en Vencidos | Solo en Vencidos | Sí |
| P7 | RF7 | Corrida completa y reporte largo (> 4,096 caracteres) en Telegram | El encargado recibe el consolidado completo, en partes ordenadas si es largo | Recibido por Telegram (ejecución 47701277822); fragmentación probada localmente con 500 lotes (4 partes de 3,775, 3,742, 3,783 y 2,238 caracteres) | Sí |
| P8 | RF5 / RF7 | Run workflow con `archivo_lotes` = `flujo/fronteras.csv` y `fecha_referencia` = `2026-12-10` (lotes de 0 a 30 días de **dos proveedores ficticios**: `F+0` de Distribuidora Sur y `F+30` de Laboratorios Centro) | Cada proveedor de prueba recibe un aviso solo con sus lotes; el encargado recibe el consolidado con «✅ aviso enviado» para cada proveedor; la ejecución queda en verde | Local (11/12/2026, envío simulado): 2 avisos, uno por proveedor, cada uno con 1 lote, y el consolidado con el estado de ambos. Nube: corrida #13 (ID 48691928137, `workflow_dispatch`, fronteras.csv, fecha 2026-12-10): llegaron los avisos de Distribuidora Sur (F+0) y Laboratorios Centro (F+30) y el consolidado con ✅ para ambos; ejecución en verde. Ver capturas en 2.3. | Sí |
| P9 | RNF1 | Ejecución programada en GitHub Actions sin computadora encendida | Termina en la nube y envía el reporte | Ejecución 47701277822 (`schedule`, 06/12/2026) en verde; log con `Telegram: True` | Sí |
| P10 | RNF2 | Revisión de archivos e historial de Git | 0 secretos o contraseñas en texto plano | Tokens y contactos de prueba leídos con `os.getenv` desde GitHub Secrets (`TELEGRAM_*`, `CORREO_PROVEEDOR_PRUEBA`, `SMTP_*`); ninguno escrito en el código ni en los CSV | Sí |
| P11 | RNF3 | **500 lotes en la nube**, de inicio a fin, **incluido el envío** (`flujo/lotes_500.csv`) | Ejecución completa menor a 5 minutos y reporte recibido | Corrida #11 (ID 48681348828, `workflow_dispatch`, rama `prueba-500`, commit `821968b`, 10/12/2026, `fecha_referencia` 2026-12-10): paso «Ejecutar revisión de caducidades» 3 s, job 8 s, corrida total 14 s. Reporte: 35 Devolución, 41 Promoción, 23 Vencidos, 401 Vigentes (mismos conteos que la prueba local P12). Log: `Telegram: True | Correo: False`; el reporte llegó a Telegram. El envío al proveedor (H1) se agregó después; se verificó en las corridas #12 (ID 48691433023) y #13 (ID 48691928137) | Sí |
| P12 | RNF3 (prueba distinta, local) | Mismo archivo de 500 lotes, solo clasificación y armado del reporte, sin envío | Menor a 5 minutos | 0.06 s en ejecución local (10/12/2026): 35 Devolución, 41 Promoción, 23 Vencidos, 401 Vigentes; reporte de 14,367 caracteres | Sí (solo local) |
| P13 | H3 | Ejecución sin canales configurados (sin secretos de Telegram ni SMTP) y con el chat del proveedor fallando | El proceso termina con código 1 para que Actions no marque éxito | Prueba local (11/12/2026): sin secretos imprime `[ERROR] el reporte al encargado no se entregó por ningún canal` y termina con código 1; con el envío al proveedor fallando, el encargado recibe «❌ el aviso NO se pudo enviar» y termina con código 1 | Sí (local) |
| P14 | RF1 / H3 | Inventario inexistente (`archivo_lotes` = archivo que no existe) y CSV vacío o solo con encabezados | El encargado recibe el reporte con el motivo y la ejecución termina con código 1 | Prueba local (11/12/2026): en los 3 casos el reporte dice que no se encontró o está vacío y termina con código 1 | Sí (local) |
| P15 | RF5 | CSV sin columna `proveedor` (versión anterior de `flujo/lotes.csv`) | Clasifica igual; el consolidado avisa cuántos lotes a devolver no tienen proveedor | Prueba local (11/12/2026): «⚠️ 2 lote(s) sin proveedor en el inventario», sin avisos a proveedores, código 0 | Sí (local) |

### 2.3 Evidencia (capturas)

**P4, P5, P6 y P8: corrida #13** (ID 48691928137, `workflow_dispatch`, `archivo_lotes` = `flujo/fronteras.csv`, `fecha_referencia` = `2026-12-10`). Consolidado que recibe el encargado: F+0 y F+30 en Devolución, F+31 y F+60 en Promoción, F−1 en Vencidos.

![P8: consolidado del encargado con las fronteras](capturas/1.png)

Final del consolidado con «✅ aviso enviado» para cada proveedor y el aviso individual que recibe Laboratorios Centro (solo su lote F+30).

![P8: avisos por proveedor](capturas/2.png)

**Cómo se midió P11 (para repetirla):** en una rama `prueba-500` se reemplazó `flujo/lotes.csv` por el contenido de `flujo/lotes_500.csv` y se lanzó **Actions → Revision Diaria de Caducidades (Caso 19) → Run workflow** sobre esa rama con `fecha_referencia` = `2026-12-10`. La duración se tomó de los tiempos de inicio y fin que GitHub registra para el paso, el job y la corrida (en segundos enteros). Cuando exista el envío al proveedor (H1), se repetirá la prueba para incluirlo.

## 3. Revisión cruzada de código (`/flujo`)

Las líneas corresponden al corte `f120897` (5/12/2026), el que revisó el docente.

| # | Archivo y línea | Hallazgo | Revisó | Commit de corrección |
| --- | --- | --- | --- | --- |
| 1 | `flujo/revisar_caducidades.py` (`_validar_registro`, líneas 62–79) | La validación estaba repetida en `_clasificar_lotes` y en la lectura del CSV; se unificó en una función | Kenia Hernández | `cd25b11` |
| 2 | `mision5/` (carpeta completa) | Versión vieja del flujo que ya no se usaba; se eliminó | Kenia Hernández | `cd25b11` |
| 3 | `.github/workflows/caducidades.yml`, línea 22 | Decía `3.12`; se fijó `3.12.16` y se agregaron `re` y `unicodedata` a la ficha | Kenia Hernández | `cd25b11` |
| 4 | `flujo/revisar_caducidades.py`, líneas 373–419 y 438–439 (H1) | Solo se enviaba al encargado; ahora `agrupar_devoluciones_por_proveedor()`, `construir_reporte_proveedor()` y `avisar_proveedores()` envían a cada proveedor solo sus lotes | Kenia Hernández | `d0343dc` |
| 5 | `flujo/revisar_caducidades.py`, líneas 441–444 (H3) | Si ningún canal enviaba, terminaba con código 0; ahora `main()` devuelve 1 y se usa `sys.exit(main())` | Kenia Hernández | `d0343dc` |
| 6 | `flujo/revisar_caducidades.py`, líneas 204–207 y `flujo/bot_telegram_foto.py`, línea 322 (H2) | El bot guardaba altas en SQLite que la revisión diaria no leía. Se dejó una sola fuente: `flujo/lotes.csv`; `revisar_lotes()` ya no consulta la base | Kenia Hernández | `d0343dc` y `6e75c02`, `f4ab78e`, `a78ad1c` |
| 7 | `flujo/bot_telegram_foto.py`, líneas 322–337 (bot) | `escuchar_telegram()` recibía órdenes (menú, consulta, foto). La guía pide que el bot solo envíe avisos: se retiraron `bot_telegram_foto.py`, `registro_foto.py` y `bd_medicamentos.py`, y se limpió `.gitignore` | Kenia Hernández | `6e75c02`, `f4ab78e`, `a78ad1c`, `0a6ad0e` |
| 8 | `flujo/revisar_caducidades.py`, línea 316 | El reporte decía «a futuro podrás registrar también por foto»; ahora explica cómo dar de alta un lote en `flujo/lotes.csv` | Kenia Hernández | `d0343dc` |
| 9 | `.github/workflows/caducidades.yml`, línea 14 (H4) | `ubuntu-latest` es una etiqueta que cambia; se fijó `ubuntu-24.04` y las acciones `checkout@v4.4.0` y `setup-python@v5.6.0` | Kenia Hernández | `73a29b3` |
| 10 | `flujo/revisar_caducidades.py`, línea 427 | `date.today()` usaba la hora del servidor (UTC); ahora `_fecha_de_hoy()` usa `America/Mexico_City` | Kenia Hernández | `d0343dc` |
| 11 | Código e historial de Git (RNF2) | Sin contraseñas ni tokens escritos; todo se lee con `os.getenv` | Kenia Hernández | No requiere corrección |
