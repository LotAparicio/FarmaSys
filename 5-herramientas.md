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

Versiones que usa el workflow `.github/workflows/caducidades.yml` (runner `ubuntu-24.04`, Python 3.12.16 fijado en `actions/setup-python`) y el código en `flujo/` (solo librería estándar de Python, sin dependencias externas; ver `requirements.txt`). El bot de Telegram **solo envía avisos**: se retiraron el bot interactivo de fotos, Gemini y SQLite porque no forman parte del proceso del caso.

| Pieza | Tipo | Versión exacta | Qué hace en mi proyecto | Qué otra opción descarté y por qué |
| --- | --- | --- | --- | --- |
| Python | Lenguaje de programación | 3.12.16 (workflow) / 3.13.6 (local) | Lee el CSV, valida, clasifica y arma el reporte | JavaScript: lo dominamos menos |
| csv | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Lee `flujo/lotes.csv` | pandas: es una dependencia extra para una lectura sencilla |
| datetime | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Convierte fechas y calcula los días restantes | pandas: no se necesita para restar fechas |
| pathlib | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Arma la ruta del archivo de lotes | os.path: es menos claro |
| os | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Lee los secretos y la fecha de prueba desde variables de entorno | Escribirlos en el código: expondría credenciales |
| urllib | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Envía los avisos a la API de Telegram | requests: es una dependencia extra |
| smtplib | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Envía el reporte por correo (opcional) | API de Gmail: requiere más configuración |
| email | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Arma el asunto y el contenido del correo | Texto armado a mano: es fácil equivocar el formato |
| re | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Normaliza los encabezados del CSV (quita espacios y símbolos) | Comparar texto a mano: no cubre todas las variantes |
| unicodedata | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Quita acentos de los encabezados («Fecha de caducidad» → `fecha_caducidad`) | Exigir encabezados exactos: el CSV del docente podría fallar |
| sys | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Devuelve el código de salida 1 si un aviso no se entrega, para que Actions marque error | Terminar siempre en 0: Actions mostraría éxito sin aviso |
| zoneinfo | Librería | Incluida en Python 3.12.16 (workflow) / 3.13.6 (local) | Toma la fecha de hoy en la zona `America/Mexico_City`, no la del servidor (UTC) | `date.today()`: usa la hora del servidor |
| GitHub Actions | Servicio o API | Runner `ubuntu-24.04` (imagen fija, no la etiqueta móvil `ubuntu-latest`) | Inicia el proceso cada mañana y lo ejecuta en la nube | Make: sus créditos son limitados |
| actions/checkout | Librería | v4.4.0 | Copia el repositorio al ejecutor | Comandos de git a mano: más código que mantener |
| actions/setup-python | Librería | v5.6.0 | Instala la versión fijada de Python | Python preinstalado: su versión puede cambiar |
| Telegram Bot API | Servicio o API | Método `sendMessage` por HTTPS (la API no publica versiones fijas por URL) | Envía el consolidado al encargado y un aviso a cada proveedor; no recibe órdenes | Correo como único canal: la lectura es más lenta |
| Gmail SMTP | Servicio o API | Sin número de versión (smtp.gmail.com, puerto 587 con STARTTLS) | Entrega el reporte por correo al encargado y al proveedor de prueba si hay secretos configurados | Solo Telegram: se deja el correo como respaldo |
| YAML | Formato de datos | 1.2 | Describe el horario y los pasos del flujo | Configuración manual: GitHub Actions usa YAML |
| CSV | Formato de datos | RFC 4180 | Guarda el inventario de lotes | Google Sheets: requiere credenciales |
| Markdown | Formato de datos | GitHub Flavored Markdown | Documenta el proyecto | Word: no se lee igual en GitHub |
| Mermaid | Formato de datos | Integrado en GitHub Markdown | Dibuja los diagramas del proyecto | Imágenes: son más difíciles de actualizar |
| requirements.txt | Archivo | — | Deja constancia de que no hay dependencias externas (solo librería estándar) | Lista de paquetes con pip: no hay ninguno que instalar |

## 3. Decisiones de diseño

| Decisión | Opciones | Elegimos | Consecuencia |
| --- | --- | --- | --- |
| Dónde guardar el inventario | CSV, Google Sheets, SQLite | CSV en el repositorio (`flujo/lotes.csv`), única fuente de datos | No requiere credenciales y queda versionado; una alta se hace agregando la fila con un commit y aparece en el reporte siguiente. Se retiró SQLite porque el workflow no la guardaba entre ejecuciones |
| Cómo avisar al encargado y al proveedor | Telegram, correo, ambos | Telegram, con correo opcional si hay secretos | El mensaje llega al instante. El bot solo envía avisos (un consolidado al encargado y uno por proveedor) y no recibe órdenes; tokens y contactos en GitHub Secrets. Si un aviso no se entrega, la ejecución termina con error |
| Con qué leer y calcular | Librería estándar, pandas | Librería estándar | No hay dependencias externas y las versiones quedan fijadas en el archivo del flujo; las validaciones se programan a mano |
