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

Versiones fijadas en `.github/workflows/caducidades.yml`. No hay `requirements.txt` porque el script solo usa la librería estándar de Python.

| Pieza | Tipo | Versión exacta | Qué hace en mi proyecto | Qué otra opción descarté y por qué |
| --- | --- | --- | --- | --- |
| Python | Lenguaje de programación | 3.13.6 | Lee el CSV, valida, clasifica y arma el reporte | JavaScript: lo dominamos menos |
| csv | Librería | Incluida en Python 3.13.6 | Lee `flujo/lotes.csv` | pandas: es una dependencia extra para una lectura sencilla |
| datetime | Librería | Incluida en Python 3.13.6 | Convierte fechas y calcula los días restantes | pandas: no se necesita para restar fechas |
| pathlib | Librería | Incluida en Python 3.13.6 | Arma la ruta del archivo de lotes | os.path: es menos claro |
| os | Librería | Incluida en Python 3.13.6 | Lee los secretos y la fecha de prueba desde variables de entorno | Escribirlos en el código: expondría credenciales |
| urllib | Librería | Incluida en Python 3.13.6 | Envía el reporte a la API de Telegram | requests: es una dependencia extra |
| smtplib | Librería | Incluida en Python 3.13.6 | Envía el reporte por correo (opcional) | API de Gmail: requiere más configuración |
| email | Librería | Incluida en Python 3.13.6 | Arma el asunto y el contenido del correo | Texto armado a mano: es fácil equivocar el formato |
| GitHub Actions | Servicio o API | Ejecutor: PENDIENTE (ver "Current runner version" en una ejecución) | Inicia el proceso cada mañana y lo ejecuta en la nube | Make: sus créditos son limitados |
| ubuntu-24.04 | Servicio o API | 24.04 | Máquina en la nube donde corre el script | ubuntu-latest: su versión cambia sin avisar |
| actions/checkout | Librería | v7.0.1 | Copia el repositorio al ejecutor | Comandos de git a mano: más código que mantener |
| actions/setup-python | Librería | v7.1.0 | Instala la versión fijada de Python | Python preinstalado: su versión puede cambiar |
| Telegram Bot API | Servicio o API | PENDIENTE (ver core.telegram.org/bots/api) | Entrega el reporte al encargado; el bot solo envía | Correo como único canal: la lectura es más lenta |
| Gmail SMTP | Servicio o API | Sin número de versión (smtp.gmail.com, puerto 587 con STARTTLS) | Entrega el reporte por correo si hay secretos configurados | Solo Telegram: se deja el correo como respaldo |
| YAML | Formato de datos | 1.2 | Describe el horario y los pasos del flujo | Configuración manual: GitHub Actions usa YAML |
| CSV | Formato de datos | RFC 4180 | Guarda el inventario de lotes | Google Sheets: requiere credenciales |
| Markdown | Formato de datos | GitHub Flavored Markdown | Documenta el proyecto | Word: no se lee igual en GitHub |
| Mermaid | Formato de datos | PENDIENTE (ver versión en la vista previa de GitHub) | Dibuja los diagramas del proyecto | Imágenes: son más difíciles de actualizar |

## 3. Decisiones de diseño

| Decisión | Opciones | Elegimos | Consecuencia |
| --- | --- | --- | --- |
| Dónde guardar el inventario | CSV, Google Sheets, SQLite | CSV en el repositorio | No requiere credenciales y queda versionado; solo debe tener datos inventados y los cambios al inventario se suben con un commit |
| Cómo avisar al encargado | Telegram, correo, ambos | Telegram, con correo opcional si hay secretos | El mensaje llega al instante; el bot solo envía y nunca recibe órdenes; el token va en GitHub Secrets y, sin secretos, el reporte solo queda en el registro de la ejecución |
| Con qué leer y calcular | Librería estándar, pandas | Librería estándar | No hay dependencias externas y las versiones quedan fijadas en el archivo del flujo; las validaciones se programan a mano |
