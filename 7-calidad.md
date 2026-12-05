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
| RF1 | `flujo/lotes.csv` con 7 registros (incluyendo `;`, `cp1252`, `20/12/2026` y `Fecha de caducidad`) | Lee todos los registros y normaliza fechas/encabezados | Procesa los registros válidos y reporta filas inválidas con motivo en español | Sí |
| RF2 | `Paracetamol 500mg` con `LOTE-A1`, `LOTE-B2` y `LOTE-C3` | Cada lote queda en su rango independiente | `LOTE-A1` en devolución, `LOTE-B2` en promoción y `LOTE-C3` vigente | Sí |
| RF3 | `Omeprazol 20mg` / `LOTE-ERR` con `fecha-invalida`, sin lote/producto, duplicados o datos extra | Aparta los inválidos con motivo en español y continúa con los válidos | Aparta cada error con motivo en español y clasifica los válidos | Sí |
| RF4 | Lotes a 48 días (`LOTE-B2`, `2027-01-22`) y 44 días (`LOTE-E5`, `2027-01-18`) al `2026-12-05` | Marcan en promoción (31 a 60 días) | `LOTE-B2` y `LOTE-E5` listados en promoción | Sí |
| RF5 | Lotes a 15 días (`LOTE-A1`, `2026-12-20`) y 10 días (`LOTE-D4`, `2026-12-15`) al `2026-12-05` | Marcan en devolución a proveedor (0 a 30 días) | `LOTE-A1` y `LOTE-D4` listados en devolución a proveedor | Sí |
| RF6 | `Loratadina 10mg` / `LOTE-F6` caducado el `2026-11-25` al `2026-12-05` | Aparece solo en vencidos (< 0 días) | Listado únicamente en vencidos | Sí |
| RF7 | Corrida completa y reporte largo (> 4,096 caracteres) en Telegram | Llega completo al encargado en partes ordenadas | Telegram (corrida #5) y fragmentación en bloques seguros | Sí |
| RNF1 | Ejecución programada en GitHub Actions sin PC encendida | Termina en la nube y envía el reporte | corrida #5, cron del 05/12, en verde | Sí |
| RNF2 | Revisión de archivos e historial de Git | 0 secretos o contraseñas en texto plano | Secretos leídos desde variables de entorno / GitHub Secrets; `farmasys.db` ignorado | Sí |
| RNF3 | Inventario de 500 lotes | Ejecución menor a 5 minutos | Completada en menos de 1 s en prueba local con 500 lotes | Sí |

## 3. Revisión cruzada de código (`/flujo`)

| Punto | Qué se revisó | Hallazgo | Sí/No | Dónde (archivo y línea) | Commit |
| --- | --- | --- | --- | --- | --- |
| a) Lógica repetida | Validación de lotes y lectura de CSV | Centralizada en `_validar_registro` y `_leer_csv_robusto` | Sí | `flujo/revisar_caducidades.py` (`_validar_registro`, `_leer_csv_robusto`) | `20e2ecd` |
| b) Código o archivos sin usar | Carpeta `mision5/` y archivos en desuso | Eliminada carpeta `mision5/` sin uso | Sí | Raíz del repositorio (`mision5/`) | Pendiente |
| c) Versiones | Workflow vs. `5-herramientas.md` | Alineadas versiones y dependencias | Sí | `.github/workflows/caducidades.yml`, `5-herramientas.md` | `8118de8` |
| d) Páginas web/HTML | Todo el repositorio | No aplica en el proyecto | No | — | — |
| e) Contraseñas o tokens | Código e historial de Git | Sin credenciales hardcodeadas | Sí | `flujo/revisar_caducidades.py` (`os.getenv`) | — |
