# Misión 5: Las herramientas — Farmacia (Caso 19)

## 1. Matriz de decisión

- **Opción A:** Python con GitHub Actions
- **Opción B:** Google Apps Script
- **Opción C:** Make

Calificación de 1 a 5, multiplicada por el peso.

| Criterio | Peso | A | B | C |
| --- | --- | --- | --- | --- |
| Cumple la restricción del caso | 3 | 5 | 5 | 3 |
| Corre en la nube, sin mi computadora encendida | 3 | 5 | 5 | 5 |
| Tiene el disparador que necesito (horario diario) | 3 | 4 | 4 | 5 |
| La sabemos usar o aprender en el tiempo del proyecto | 2 | 5 | 3 | 3 |
| Es gratis o su versión de prueba alcanza | 1 | 5 | 5 | 2 |
| Se puede exportar y guardar en el repositorio | 1 | 5 | 3 | 3 |
| Criterio propio: recibe datos nuevos con solo cargar un archivo, sin editar el flujo | 2 | 5 | 4 | 3 |
| **Total ponderado** | | **72** | **64** | **56** |

**Elegimos la opción A.**

| Opción | Razones de la calificación |
| --- | --- |
| A | Permite programar la regla por lote y ya conocemos Python. El código vive en el mismo repositorio. El horario puede retrasarse en horas de mucha carga. |
| B | Tiene disparadores por horario y puede resolver la regla, pero requiere JavaScript y bajar el código con clasp. Límite de 6 minutos por ejecución. |
| C | Su horario es sencillo, pero cada paso gasta un crédito: revisar 500 lotes puede agotar en pocos días los 1,000 créditos del mes. |

## 2. Ficha del stack

Versiones que usa el workflow `.github/workflows/caducidades.yml` (Python 3.12.16 fijado en `actions/setup-python`) y el código en `flujo/` (librería estándar de Python sin dependencias externas obligatorias; el bot usa Telegram Bot API y Gemini opcionalmente).

| Pieza | Tipo | Versión exacta | Qué hace en mi proyecto | Qué otra opción descarté y por qué |
| --- | --- | --- | --- | --- |
| Python | Lenguaje de programación | 3.12.16 (workflow) / 3.13.6 (local) | Lee el CSV, valida, clasifica y arma el reporte | JavaScript: lo dominamos menos |
| csv | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Lee `flujo/lotes.csv` | pandas: es una dependencia extra para una lectura sencilla |
| datetime | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Convierte fechas y calcula los días restantes | pandas: no se necesita para restar fechas |
| pathlib | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Arma la ruta del archivo de lotes | os.path: es menos claro |
| os | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Lee los secretos y la fecha de prueba desde variables de entorno | Escribirlos en el código: expondría credenciales |
| urllib | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Envía el reporte a la API de Telegram | requests: es una dependencia extra |
| smtplib | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Envía el reporte por correo (opcional) | API de Gmail: requiere más configuración |
| email | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Arma el asunto y el contenido del correo | Texto armado a mano: es fácil equivocar el formato |
| re | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Normaliza los encabezados del CSV (quita espacios y símbolos) | Comparar texto a mano: no cubre todas las variantes |
| unicodedata | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Quita acentos de los encabezados («Fecha de caducidad» → `fecha_caducidad`) | Exigir encabezados exactos: el CSV del docente podría fallar |
| json | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Lee las respuestas de Telegram y de Gemini en el bot | Procesar el texto a mano: propenso a errores |
| base64 | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Codifica la foto para enviarla a Gemini en el bot | Ninguna: la API pide la imagen en base64 |
| mimetypes | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Detecta si la foto es JPG o PNG en el bot | Fijar el tipo a mano: falla con otros formatos |
| time | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Pausa entre consultas del bot a Telegram | Ninguna necesaria |
| uuid | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Genera nombres únicos para las fotos temporales del bot | Usar la fecha: puede repetirse |
| GitHub Actions | Servicio o API | Ejecutor GitHub Actions (runner en `ubuntu-latest`) | Inicia el proceso cada mañana y lo ejecuta en la nube | Make: sus créditos son limitados |
| ubuntu-latest | Servicio o API | ubuntu-latest (workflow) | Máquina en la nube donde corre el script en GitHub Actions | Entorno local o Windows: depende de una máquina encendida |
| actions/checkout | Librería | v4 | Copia el repositorio al ejecutor | Comandos de git a mano: más código que mantener |
| actions/setup-python | Librería | v5 | Instala la versión fijada de Python | Python preinstalado: su versión puede cambiar |
| Telegram Bot API | Servicio o API | Bot API actual (HTTPS) | Envía reportes y recibe comandos, botones y fotos del encargado (`bot_telegram_foto.py`) | Correo como único canal: la lectura es más lenta |
| Gmail SMTP | Servicio o API | Sin número de versión (smtp.gmail.com, puerto 587 con STARTTLS) | Entrega el reporte por correo si hay secretos configurados | Solo Telegram: se deja el correo como respaldo |
| YAML | Formato de datos | 1.2 | Describe el horario y los pasos del flujo | Configuración manual: GitHub Actions usa YAML |
| CSV | Formato de datos | RFC 4180 | Guarda el inventario de lotes | Google Sheets: requiere credenciales |
| Markdown | Formato de datos | GitHub Flavored Markdown | Documenta el proyecto | Word: no se lee igual en GitHub |
| Mermaid | Formato de datos | Integrado en GitHub Markdown | Dibuja los diagramas del proyecto | Imágenes: son más difíciles de actualizar |
| sqlite3 | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Persistencia local en `farmasys.db` usada solo por el bot y registro de medicamentos | Archivo plano extra o servidor externo: innecesario para el bot |
| Gemini API | Servicio o API | `gemini-2.5-flash` (configurable vía `GEMINI_VISION_MODEL`) | Extrae datos de fotos de medicamentos/etiquetas en el flujo del bot de Telegram | Captura manual sin apoyo visual: más lenta |

## 3. Decisiones de diseño

| Decisión | Opciones | Elegimos | Consecuencia |
| --- | --- | --- | --- |
| Dónde guardar el inventario | CSV, Google Sheets, SQLite | CSV en el repositorio (`flujo/lotes.csv`) | No requiere credenciales y queda versionado; SQLite (`farmasys.db`) se usa solo para el bot y los cambios al CSV se suben con un commit |
| Cómo avisar al encargado | Telegram, correo, ambos | Telegram, con correo opcional si hay secretos | El mensaje llega al instante; el bot envía alertas y recibe entradas/acciones (como menú, agenda y fotos), con el token en GitHub Secrets/entorno |
| Con qué leer y calcular | Librería estándar, pandas | Librería estándar | No hay dependencias externas y las versiones quedan fijadas en el archivo del flujo; las validaciones se programan a mano |
