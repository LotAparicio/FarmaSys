# Misión 7: Pruebas y calidad — Farmacia (Caso 19)

## 1. Indicadores antes vs. después

| Indicador | Antes (manual) | Después (FarmaSys) | Cómo se midió |
| --- | --- | --- | --- |
| Tiempo por operación (5 lotes) | 3 min 36 s (unos 43 s por lote) | 9 s | Cronómetro con 5 lotes de fechas distintas (~43 s/lote medidos en prueba, frente a 3 min estimados en `2-negocio.md`) vs. corrida en GitHub Actions |
| Tasa de errores u omisiones | Revisión manual propensa a omisiones | 0% en válidos (6 de 6 bien clasificados; 1 error reportado en `flujo/lotes.csv`) | Comparación manual contra la salida de `flujo/revisar_caducidades.py` con fecha de referencia `2026-12-05` |
| Lotes múltiples sin mezcla | Revisión visual propensa a confusión | 100% (3 lotes de `Paracetamol 500mg` separados) | `LOTE-A1` (`2026-12-20`, Devolución), `LOTE-B2` (`2027-01-22`, Promoción) y `LOTE-C3` (`2027-08-15`, Vigente) |

## 2. Matriz de pruebas por requisito

| ID | Dato o escenario de entrada | Resultado esperado | Resultado obtenido | ¿Pasa? |
| --- | --- | --- | --- | --- |
| RF1 | `flujo/lotes.csv` con 7 registros (incluyendo CSV guardado desde Excel o con coma extra) | Lee todos los registros sin tronar por codificación, `;` o comas extra | Procesa los registros válidos y reporta filas inválidas/con coma extra sin abortar | Sí |
| RF2 | `Paracetamol 500mg` con `LOTE-A1`, `LOTE-B2` y `LOTE-C3` | Cada lote queda en su rango independiente | `LOTE-A1` en devolución, `LOTE-B2` en promoción y `LOTE-C3` vigente | Sí |
| RF3 | `Omeprazol 20mg` / `LOTE-ERR` con `fecha-invalida`, filas sin lote/producto, duplicados o coma extra | Aparta los inválidos con motivo y continúa con los válidos | Aparta cada error con su motivo (`Fila 8...`, duplicado o columna extra) y clasifica los válidos | Sí |
| RF4 | Lotes a 48 días (`LOTE-B2`, `2027-01-22`) y 44 días (`LOTE-E5`, `2027-01-18`) al `2026-12-05` | Marcan en promoción (31 a 60 días) | `LOTE-B2` y `LOTE-E5` listados en promoción | Sí |
| RF5 | Lotes a 15 días (`LOTE-A1`, `2026-12-20`) y 10 días (`LOTE-D4`, `2026-12-15`) al `2026-12-05` | Marcan en devolución a proveedor (0 a 30 días) | `LOTE-A1` y `LOTE-D4` listados en devolución a proveedor | Sí |
| RF6 | `Loratadina 10mg` / `LOTE-F6` caducado el `2026-11-25` al `2026-12-05` | Aparece solo en vencidos (< 0 días) | Listado únicamente en vencidos | Sí |
| RF7 | Reporte completo (incluso si supera 4,096 caracteres en Telegram) | Llega completo al encargado en fragmentos ordenados si es largo | Fragmentación automática por bloques y envío por Telegram/correo o consola | Sí |
| RNF1 | Ejecución programada en GitHub Actions sin PC encendida | Termina en la nube y envía el reporte | Disparador `cron` y `workflow_dispatch` en `.github/workflows/caducidades.yml` | Sí |
| RNF2 | Revisión de archivos e historial de Git | 0 secretos o contraseñas en texto plano | Secretos leídos desde variables de entorno / GitHub Secrets; `farmasys.db` ignorado | Sí |
| RNF3 | Inventario de 500 lotes | Ejecución menor a 5 minutos | Completada en menos de 1 s en prueba local con 500 lotes | Sí |

## 3. Revisión cruzada de código (`/flujo`)

| Punto | Qué se revisó | Hallazgo | Commit de corrección |
| --- | --- | --- | --- |
| a) Lógica repetida | `flujo/revisar_caducidades.py` | Clasificación centralizada en `_clasificar_lotes`, lectura CSV en `_leer_csv_robusto` y envío en `_fragmentar_mensaje` | `a07cedb` / `3fbfaf0` |
| b) Código o archivos sin usar | Estructura del repositorio | Módulos activos en `flujo/` (`revisar_caducidades.py`, `bd_medicamentos.py`, `bot_telegram_foto.py`, `registro_foto.py`) y `mision5/` documentada | `8118de8` |
| c) Versiones | `.github/workflows/caducidades.yml` vs. `5-herramientas.md` | Alineado con `Python 3.12` en workflow, `ubuntu-latest`, `actions/checkout@v4`, `actions/setup-python@v5`, `sqlite3` y Gemini | `8118de8` |
| d) Páginas web/HTML | Todo el repositorio | No aplica (automatización en Python/Actions y bot de Telegram) | — |
| e) Contraseñas o tokens | Código e historial | Sin credenciales hardcodeadas; uso de variables de entorno / GitHub Secrets | — |

## 4. Seguimiento Misión 1 (issues e hitos)

| Tipo | Referencia / Hito | Estado | Notas |
| --- | --- | --- | --- |
| Hito | Definición del caso de farmacia y negocio (`2-negocio.md`, `3-requisitos.md`) | Completado | Reglas de vencido, devolución (0–30 días), promoción (31–60 días) y vigentes (> 60 días) |
| Hito | Automatización en GitHub Actions y flujo (`6-flujo.md`, `caducidades.yml`) | Completado | Ejecución programada y manual con `flujo/revisar_caducidades.py` |
| Hito | Bot interactivo de Telegram, SQLite y extracción por foto (`bot_telegram_foto.py`, `bd_medicamentos.py`) | Completado | Menú, agenda, borrador por foto con Gemini y persistencia local en SQLite |
| Issue / Pendiente | Enlace de video de demostración (2 min) en `README.md` | Pendiente | Agregar URL al terminar la grabación final tras la prueba en Actions |
