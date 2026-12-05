# Misión 7: Pruebas y calidad — Farmacia (Caso 19)

## 1. Indicadores antes vs. después

| Indicador | Antes (manual) | Después (FarmaSys) | Cómo se midió |
| --- | --- | --- | --- |
| Tiempo por operación (5 lotes) | 3 min 36 s (unos 43 s por lote) | 9 s | Cronómetro con 5 lotes de fechas distintas (~43 s/lote medidos en prueba, frente a 3 min estimados en `2-negocio.md`) vs. corrida en GitHub Actions |
| Tasa de errores u omisiones | Revisión manual propensa a omisiones | 0% en válidos (6 de 6 bien clasificados; 1 error reportado en `flujo/lotes.csv`) | Comparación manual contra la salida de `flujo/revisar_caducidades.py` con fecha de referencia `2026-12-05` |
| Lotes múltiples sin mezcla | Revisión visual propensa a confusión | 100% (3 lotes de `Paracetamol 500mg` separados) | `LOTE-A1` (`2026-12-20`, Devolución), `LOTE-B2` (`2027-01-22`, Promoción) y `LOTE-C3` (`2027-08-15`, Vigente) |

## 2. Matriz de pruebas por requisito

| Prueba | ID | Dato o escenario de entrada | Resultado esperado | Resultado obtenido | ¿Pasa? |
| --- | --- | --- | --- | --- | --- |
| P1 | RF1 | `flujo/lotes.csv` con 7 registros, corrida en GitHub Actions | Inicia sola y lee los 7 registros | Reporte con 6 lotes clasificados + 1 error = 7 | Sí |
| P2 | RF2 | `Paracetamol 500mg` con `LOTE-A1`, `LOTE-B2` y `LOTE-C3` | Cada lote queda en su rango independiente | `LOTE-A1` en devolución, `LOTE-B2` en promoción y `LOTE-C3` vigente | Sí |
| P3 | RF3 | `LOTE-ERR` con `fecha-invalida` en `flujo/lotes.csv`; prueba local con fila sin lote, `31/02/2027`, lote repetido y coma extra | Aparta cada fila con su motivo en español y sigue con las demás | 1 error en la corrida; 4 errores con su motivo en la prueba local | Sí |
| P4 | RF4 | Lotes a 48 días (`LOTE-B2`, `2027-01-22`) y 44 días (`LOTE-E5`, `2027-01-18`) al `2026-12-05` | Marcan en promoción (31 a 60 días) | `LOTE-B2` y `LOTE-E5` listados en promoción | Sí |
| P5 | RF5 | Lotes a 15 días (`LOTE-A1`, `2026-12-20`) y 10 días (`LOTE-D4`, `2026-12-15`) al `2026-12-05` | Marcan en devolución a proveedor (0 a 30 días) | `LOTE-A1` y `LOTE-D4` listados en devolución a proveedor | Sí |
| P6 | RF6 | `Loratadina 10mg` / `LOTE-F6` caducado el `2026-11-25` al `2026-12-05` | Aparece solo en vencidos (< 0 días) | Listado únicamente en vencidos | Sí |
| P7 | RF7 | Corrida completa y reporte largo (> 4,096 caracteres) en Telegram | Llega completo al encargado en partes ordenadas | Recibido por Telegram (corrida #5); fragmentación probada localmente con un reporte de 500 lotes | Sí |
| P8 | RNF1 | Ejecución programada en GitHub Actions sin PC encendida | Termina en la nube y envía el reporte | Corrida #5 (cron, 05/12/2026) en verde con las computadoras apagadas | Sí |
| P9 | RNF2 | Revisión de archivos e historial de Git | 0 secretos o contraseñas en texto plano | Secretos leídos desde variables de entorno / GitHub Secrets; `farmasys.db` ignorado | Sí |
| P10 | RNF3 | Inventario de 500 lotes | Ejecución menor a 5 minutos | Completada en menos de 1 s en prueba local con 500 lotes | Sí |

## 3. Revisión cruzada de código (`/flujo`)

| Punto | Qué se revisó | Hallazgo | Sí/No | Dónde (archivo y línea) | Commit |
| --- | --- | --- | --- | --- | --- |
| a) Lógica repetida | Validación de lotes | Estaba repetida en `_clasificar_lotes` y en la lectura del CSV; ahora está en `_validar_registro` | Sí | `flujo/revisar_caducidades.py` (`_validar_registro`) | `cd25b11` |
| b) Código o archivos sin usar | Carpeta `mision5/` | Versión vieja del flujo que ya no se usaba; se eliminó | Sí | `mision5/` | `cd25b11` |
| c) Versiones | Workflow vs. `5-herramientas.md` | El workflow decía `3.12` y la ficha no tenía `re` ni `unicodedata`; se fijó `3.12.16` y se agregaron a la ficha | Sí | `.github/workflows/caducidades.yml` línea 22, `5-herramientas.md` | `cd25b11` |
| d) Páginas web/HTML | Todo el repositorio | No aplica en el proyecto | No | — | — |
| e) Contraseñas o tokens | Código e historial de Git | Sin credenciales escritas en el código | No | `flujo/revisar_caducidades.py` (`os.getenv`) | — |
