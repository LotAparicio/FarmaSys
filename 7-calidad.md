<<<<<<< HEAD
# Misión 7: Pruebas y calidad — Farmacia (Caso 19)

## 1. Indicadores antes vs. después

| Indicador | Antes (manual) | Después (FarmaSys) | Cómo se midió |
| --- | --- | --- | --- |
| Tiempo por operación (5 lotes) | 3 min 36 s (unos 43 s por lote) | 9 s | Cronómetro y calendario con 5 lotes de fechas distintas vs. duración de la corrida #3 en GitHub Actions |
| Tasa de errores u omisiones | 0 de 5 (0%) | 0% (6 de 6 válidos bien clasificados) | Comparación de la clasificación manual con el reporte |
| Lotes múltiples sin mezcla | Revisión visual propensa a confusión | 100% (3 lotes de Paracetamol separados) | Reporte del 04/12/2026: LOTE-A1 Devolución, LOTE-B2 Promoción, LOTE-C3 Vigente |
## 2. Matriz de pruebas por requisito

| ID | Dato o escenario de entrada | Resultado esperado | Resultado obtenido | ¿Pasa? |
| --- | --- | --- | --- | --- |
| RF1 | lotes.csv con 14 filas de datos, corrida en GitHub Actions | Inicia y lee las 14 | [Confirmar con la corrida en GitHub Actions: lotes en el reporte + errores = 14] | [ ] |
| RF2 | Paracetamol con LOTE-A1, B2 y C3 | Devolución, Promoción y Vigente | Cada lote en su categoría | Sí |
| RF3 | Fila sin lote, fecha 31/02/2027, lote repetido y fecha inválida | Aparta los 4 con su motivo y continúa | Aparta las 4 filas, cada una con su motivo (prueba local, fecha 2026-12-04) | Sí |
| RF4 | Caducidades 03/01, 04/01, 02/02 y 03/02/2027 (fecha de referencia 04/12/2026: 30, 31, 60 y 61 días) | Solo 04/01 y 02/02 en Promoción | Solo LOTE-H9 (04/01) y LOTE-J1 (02/02) en Promoción (prueba local) | Sí |
| RF5 | Lotes que caducan en 0 a 30 días | Aparecen en Devolución del reporte | LOTE-A1, LOTE-D4 y LOTE-H8 (30 días) en Devolución (prueba local) | Sí |
| RF6 | Lote LOTE-F6 que caducó el 25/11/2026 | Solo en Vencidos | Solo en Vencidos | Sí |
| RF7 | Corrida completa | El encargado recibe el reporte con las 4 secciones | Reporte recibido por [Telegram/correo] con todas las secciones | Sí |
| RNF1 | Ejecución en GitHub Actions con nuestras computadoras apagadas | Termina y envía el reporte | [Pendiente: corrida programada por cron] | [ ] |
| RNF2 | Revisión de archivos e historial | 0 contraseñas en el código | Todo se lee de GitHub Secrets | Sí |
| RNF3 | Inventario completo | Menos de 5 minutos | 9 s con 7 lotes | Sí |

## 3. Revisión cruzada de código (/flujo)

| Punto | Qué se revisó | Hallazgo | Commit de corrección |
| --- | --- | --- | --- |
| a) Lógica repetida | revisar_caducidades.py, función construir_reporte | El formato de cada lote se repetía en 3 secciones; ahora está en una sola función, lineas_lote | [hash] |
| b) Código o archivos sin usar | Todo el repositorio | La carpeta mision5/ ya no se usa; se elimina | [hash] |
| c) Versiones | caducidades.yml vs. 5-herramientas.md | El flujo usaba Python 3.12 y setup-python v5; se fijó 3.13.6, ubuntu-24.04, checkout v7.0.1 y setup-python v7.1.0, igual que la ficha. No hay requirements.txt porque no hay librerías externas | [hash] |
| d) Páginas web/HTML | Todo el repositorio | No hay | — |
| e) Contraseñas o tokens | Código e historial | No hay; se usan GitHub Secrets | — |
=======
# Misión 7: Pruebas y calidad — Farmacia (Caso 19)

## 1. Indicadores antes vs. después

| Indicador | Antes (manual) | Después (FarmaSys) | Cómo se midió |
| --- | --- | --- | --- |
| Tiempo por operaci?n (5 lotes) | 3 min 36 s (unos 43 s por lote) | 9 s | Cron?metro y calendario con 5 lotes de fechas distintas (3 min 36 s en total = ~43 s/lote medidos en prueba, frente a los 3 min estimados por lote en 2-negocio.md) vs. duraci?n de la corrida #3 en GitHub Actions |
| Tasa de errores u omisiones | 0 de 5 (0%) | 0% (6 de 6 válidos bien clasificados) | Comparación de la clasificación manual con el reporte |
| Lotes múltiples sin mezcla | Revisión visual propensa a confusión | 100% (3 lotes de Paracetamol separados) | Reporte del 04/12/2026: LOTE-A1 Devolución, LOTE-B2 Promoción, LOTE-C3 Vigente |
## 2. Matriz de pruebas por requisito

| ID | Dato o escenario de entrada | Resultado esperado | Resultado obtenido | ¿Pasa? |
| --- | --- | --- | --- | --- |
| RF1 | lotes.csv con 7 registros, corrida en GitHub Actions | Inicia y lee los 7 | Corrida #3 en verde, reporte con los 7 registros | Sí |
| RF2 | Paracetamol con LOTE-A1, B2 y C3 | Devolución, Promoción y Vigente | Cada lote en su categoría | Sí |
| RF3 | Fila sin lote, fecha 31/02/2027 y lote repetido | Aparta los 3 con su motivo | Aparta los 3 con su motivo (lote repetido bloqueado y enviado a errores, sin duplicarse) | S? |
| RF4 | Caducidades 31/12/2026, 01/01, 30/01 y 31/01/2027 (fecha 01/12/2026) | Solo 01/01 y 30/01 en Promoción | Solo 01/01 y 30/01 en Promoción | Sí |
| RF5 | Lotes que caducan en 0 a 30 días | Aparecen en Devolución del reporte | LOTE-A1 y LOTE-D4 en Devolución | Sí |
| RF6 | Lote LOTE-F6 que caducó el 25/11/2026 | Solo en Vencidos | Solo en Vencidos | Sí |
| RF7 | Corrida completa | El encargado recibe el reporte con las 4 secciones | Reporte recibido por [Telegram/correo] con todas las secciones | Sí |
| RNF1 | Ejecución en GitHub Actions con nuestras computadoras apagadas | Termina y envía el reporte | [Pendiente: corrida programada por cron] | [ ] |
| RNF2 | Revisión de archivos e historial | 0 contraseñas en el código | Todo se lee de GitHub Secrets | Sí |
| RNF3 | Inventario completo (500 lotes en menos de 5 min) | Menos de 5 minutos | 0.026 s con 500 lotes en prueba local (9 s con 7 lotes en corrida previa) | S? |

## 3. Revisión cruzada de código (/flujo)

| Punto | Qué se revisó | Hallazgo | Commit de corrección |
| --- | --- | --- | --- |
| a) Lógica repetida | revisar_caducidades.py | No hay lógica repetida | — |
| b) Código o archivos sin usar | Todo el repositorio | La carpeta mision5/ ya no se usa | [hash] |
| c) Versiones | caducidades.yml vs. 5-herramientas.md | El flujo usa Python 3.12 y setup-python v5; herramientas dice 3.13.6 y v7.1.0. No hay requirements.txt | [hash] |
| d) Páginas web/HTML | Todo el repositorio | No hay | — |
| e) Contraseñas o tokens | Código e historial | No hay; se usan GitHub Secrets | — |
>>>>>>> de4b923 (docs(calidad): actualizar RF3, medicion RNF3 y nota de tiempo por lote)
