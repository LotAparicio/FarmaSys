# Misión 7: Pruebas y calidad — Farmacia (Caso 19)

## 1. Indicadores antes vs. después

| Indicador | Antes (manual) | Después (FarmaSys) | Cómo se midió |
| --- | --- | --- | --- |
| Tiempo por operación (5 lotes) | 3 min 36 s (unos 43 s por lote) | 9 s | Cronómetro con 5 lotes de fechas distintas (~43 s/lote medidos en prueba, frente a 3 min estimados en `2-negocio.md`) vs. corrida en GitHub Actions |
| Tasa de errores u omisiones | Revisión manual propensa a omisiones | 0% en válidos (6 de 6 bien clasificados; 1 error reportado en `flujo/lotes.csv`) | Comparación de la clasificación manual con el reporte generado |
| Lotes múltiples sin mezcla | Revisión visual propensa a confusión | 100% (lotes del mismo producto evaluados por separado) | Verificación de lotes múltiples de un mismo producto en distintas categorías |

## 2. Matriz de pruebas por requisito

| ID | Dato o escenario de entrada | Resultado esperado | Resultado obtenido | ¿Pasa? |
| --- | --- | --- | --- | --- |
| RF1 | `flujo/lotes.csv` con 7 registros, ejecución en GitHub Actions / local | Inicia y lee los 7 registros | Lee los 7 registros y arma el reporte | Sí |
| RF2 | Producto con varios lotes en distintas fechas de caducidad | Cada lote queda en su categoría independiente | Cada lote clasificado por separado según su fecha | Sí |
| RF3 | Registros con `fecha-invalida`, sin lote/producto o duplicados | Aparta registros inválidos/repetidos con motivo y continúa | Aparta los inválidos/duplicados con su motivo sin detener el flujo | Sí |
| RF4 | Lotes con 31 a 60 días restantes | Se marcan solo los que caen en 31 a 60 días | Clasificados en promoción solo los del rango 31–60 días | Sí |
| RF5 | Lotes con 0 a 30 días restantes | Aparecen en devolución a proveedor | Listados en devolución a proveedor con días restantes | Sí |
| RF6 | Lote con menos de 0 días restantes | Aparece solo en vencidos | Clasificado exclusivamente en vencidos | Sí |
| RF7 | Corrida completa con notificaciones configuradas | El encargado recibe el reporte con las secciones correspondientes | Reporte enviado por Telegram y/o correo (o impreso en consola sin secretos) | Sí |
| RNF1 | Ejecución programada en GitHub Actions sin PC encendida | Termina en la nube y envía el reporte | Configurado por `cron` y `workflow_dispatch` en `.github/workflows/caducidades.yml` | Sí |
| RNF2 | Revisión de archivos e historial de Git | 0 secretos o contraseñas en texto plano | Credenciales leídas desde variables de entorno / GitHub Secrets; `.db` ignorado | Sí |
| RNF3 | Inventario amplio (hasta 500 lotes) | Ejecución menor a 5 minutos | Completada en menos de 1 s en prueba local con 500 lotes | Sí |

## 3. Revisión cruzada de código (`/flujo`)

| Punto | Qué se revisó | Hallazgo | Commit de corrección |
| --- | --- | --- | --- |
| a) Lógica repetida | `flujo/revisar_caducidades.py` | Clasificación y armado de reporte centralizados en `_clasificar_lotes` y `construir_reporte` | `a07cedb` |
| b) Código o archivos sin usar | Estructura del repositorio | Se mantienen los módulos activos en `flujo/` y se documenta el estado de la carpeta `mision5/` | `8118de8` |
| c) Versiones | `.github/workflows/caducidades.yml` vs. `5-herramientas.md` | Documentación alineada con `Python 3.12`, `ubuntu-latest`, `actions/checkout@v4`, `actions/setup-python@v5`, `sqlite3` y Gemini | `8118de8` |
| d) Páginas web/HTML | Todo el repositorio | No aplica (proyecto de flujo automatizado y bot de Telegram) | — |
| e) Contraseñas o tokens | Código e historial | No hay secretos hardcodeados; uso de variables de entorno / GitHub Secrets | — |

## 4. Seguimiento Misión 1 (issues e hitos)

| Tipo | Referencia / Hito | Estado | Notas |
| --- | --- | --- | --- |
| Hito | Definición del caso de farmacia y negocio (`2-negocio.md`, `3-requisitos.md`) | Completado | Reglas de vencido, devolución (0–30 días), promoción (31–60 días) y vigentes (> 60 días) |
| Hito | Automatización en GitHub Actions y flujo (`6-flujo.md`, `caducidades.yml`) | Completado | Ejecución programada y manual con `flujo/revisar_caducidades.py` |
| Hito | Bot interactivo de Telegram, SQLite y extracción por foto (`bot_telegram_foto.py`, `bd_medicamentos.py`) | Completado | Menú, agenda, borrador por foto con Gemini y persistencia local en SQLite |
| Issue / Pendiente | Enlace de video de demostración (2 min) en `README.md` | Pendiente | Agregar URL al terminar la grabación final tras la prueba en Actions |
