# Misión 4: Los planos — Farmacia (Caso 19)

> **Alcance corregido tras el dictamen del 8/12/2026.** El caso exige avisar al **proveedor** de los lotes que debe recibir en devolución (guía, p. 7). Por eso el proveedor aparece ahora como actor y receptor del reporte (CU6) y en el diagrama de clases (`Proveedor`, `ReporteDevolucion`). El registro por fotografía se modela como **extensión opcional**, separada del proceso diario obligatorio, que corre solo por horario y no necesita que nadie escriba al bot.

## 1. Diagrama de casos de uso

Los rectángulos son actores (personas o sistemas externos) y los óvalos son casos de uso. Las flechas punteadas «incluye» son pasos obligatorios de CU1; las flechas «extiende» marcan la funcionalidad opcional.

```mermaid
flowchart LR
    GA["«sistema externo»<br/>Disparador programado (GitHub Actions)"]
    EQ["«persona»<br/>Integrante del equipo"]

    subgraph SIS[FarmaSys]
        CU1([CU1 Iniciar la revisión diaria])
        CU2([CU2 Leer el inventario])
        CU3([CU3 Validar registros])
        CU4([CU4 Clasificar lotes])
        CU5([CU5 Enviar reporte consolidado al encargado])
        CU6([CU6 Enviar reporte de devolución a cada proveedor])
        CU7([CU7 Registrar lote por fotografía])
    end

    TG["«sistema externo»<br/>Telegram o correo SMTP"]
    EN["«persona»<br/>Encargado de farmacia"]
    PR["«persona / empresa»<br/>Proveedor"]
    IA["«sistema externo»<br/>Servicio de lectura de imagen (Gemini)"]

    GA --- CU1
    EQ --- CU1
    CU1 -. incluye .-> CU2
    CU1 -. incluye .-> CU3
    CU1 -. incluye .-> CU4
    CU1 -. incluye .-> CU5
    CU1 -. incluye .-> CU6
    CU5 --- TG
    CU5 --- EN
    CU6 --- TG
    CU6 --- PR
    EN --- CU7
    CU7 --- IA
    CU7 -. extiende .-> CU2
```

| Caso de uso | Actor principal | Descripción breve |
| --- | --- | --- |
| CU1 Iniciar la revisión diaria | Disparador programado (o integrante con `workflow_dispatch` en pruebas) | Arranca el proceso cada mañana sin intervención humana. |
| CU2 Leer el inventario | Sistema | Carga los lotes del inventario, incluida la columna `proveedor`. |
| CU3 Validar registros | Sistema | Aparta registros con datos faltantes, fechas inválidas o lotes repetidos, y continúa. |
| CU4 Clasificar lotes | Sistema | Clasifica cada lote por separado en Vencido, Devolución, Promoción o Vigente. |
| CU5 Enviar reporte consolidado | Encargado de farmacia (receptor) | Envía el reporte completo de todas las categorías y errores. |
| CU6 Enviar reporte de devolución | Proveedor (receptor) | Agrupa por proveedor los lotes de 0 a 30 días y le envía solo los suyos. En pruebas se usan contactos ficticios. |
| CU7 Registrar lote por fotografía (extensión) | Encargado de farmacia | Opcional y fuera del proceso diario. El encargado envía la foto de un empaque, el sistema propone los datos y, al confirmar, guarda el lote. No dispara ni condiciona CU1. |

## 2. Diagrama de clases

```mermaid
classDiagram
    direction TB
    class Revision {
        +date fecha
        +ejecutar() int
    }
    class Inventario {
        +str ruta
        +cargar_lotes() list~Lote~
    }
    class Validador {
        +set claves_vistas
        +validar(registro, fila) Lote
    }
    class Lote {
        +str producto
        +str numero
        +date caducidad
        +int cantidad
        +str proveedor
        +dias_restantes(fecha) int
    }
    class EvaluadorCaducidades {
        +int umbral_promocion = 60
        +int umbral_devolucion = 30
        +clasificar_lote(Lote lote, date fecha) str
    }
    class ErrorRegistro {
        +int fila
        +str motivo
    }
    class Reporte {
        +date fecha
        +list vencidos
        +list devoluciones
        +list promociones
        +list vigentes
        +list errores
        +agregar_lote(lote, categoria) None
        +agregar_error(error) None
        +devoluciones_por_proveedor() dict
        +generar_texto() str
    }
    class Proveedor {
        +str nombre
        +str canal
        -str contacto
    }
    class ReporteDevolucion {
        +date fecha
        +Proveedor proveedor
        +list lotes
        +generar_texto() str
    }
    class Notificador {
        -str credenciales
        +avisar_encargado(Reporte reporte) bool
        +avisar_proveedor(ReporteDevolucion reporte) bool
        -enviar(destino, texto) bool
    }
    class BotRegistroFoto {
        <<extensión opcional>>
        +escuchar() None
        +procesar_foto(foto) dict
        +confirmar_y_guardar(borrador) int
    }

    Revision --> Inventario : lee con
    Revision --> Validador : valida con
    Revision --> EvaluadorCaducidades : clasifica con
    Revision --> Reporte : llena
    Revision --> Notificador : avisa con
    Validador ..> Lote : crea
    Validador ..> ErrorRegistro : genera
    EvaluadorCaducidades ..> Lote : evalúa
    Reporte o-- Lote : agrupa
    Reporte o-- ErrorRegistro : contiene
    Reporte ..> ReporteDevolucion : genera uno por proveedor
    ReporteDevolucion --> Proveedor : dirigido a
    ReporteDevolucion o-- Lote : incluye
    Lote --> Proveedor : surtido por
    Notificador ..> Reporte : envía al encargado
    Notificador ..> ReporteDevolucion : envía al proveedor
    BotRegistroFoto ..> Inventario : agrega lotes a
```

Notas del diagrama:

- **Una sola regla de clasificación.** Solo `EvaluadorCaducidades.clasificar_lote()` decide la categoría; `Lote` ya no tiene un método `clasificar` duplicado. `Lote` solo calcula sus días restantes.
- **Sin tokens públicos.** `Notificador` guarda las credenciales como atributo privado (`-credenciales`), leído de GitHub Secrets (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `SMTP_*`). Ya no expone `token` ni `chat_id` como atributos públicos.
- **El contacto del proveedor es privado** (`-contacto`). En las pruebas se usan proveedores y contactos ficticios, también guardados como secretos, nunca en el CSV ni en el código.
- **`Revision.ejecutar()` devuelve un código de salida.** Termina con error (distinto de 0) si ningún canal entrega el reporte, para que GitHub Actions no marque éxito sin aviso (hallazgo H3).
- **`BotRegistroFoto` es una extensión opcional.** No participa en la revisión diaria, que solo envía avisos. Para que una alta por foto llegue al reporte del día siguiente, el bot debe escribir en la **misma fuente de inventario** que lee `Inventario` (hallazgo H2).

## 3. Tabla de trazabilidad

Los pasos corresponden al diagrama de `6-flujo.md`.

| Requisito | Caso de uso | Clase | Paso del flujo |
| --- | --- | --- | --- |
| RF1 | CU1, CU2 | Revision, Inventario | Disparador, 1. Cargar inventario |
| RF2 | CU4 | Lote, EvaluadorCaducidades | 2. Tomar el siguiente registro, 5. Clasificar lote |
| RF3 | CU3 | Validador, ErrorRegistro | 3. Validar datos |
| RF4 | CU4 | Lote, EvaluadorCaducidades, Reporte | 4. Calcular días restantes, 5. Clasificar lote, 6. Construir reporte |
| RF5 | CU4, CU6 | Lote, EvaluadorCaducidades, Reporte, ReporteDevolucion, Proveedor, Notificador | 5. Clasificar lote, 6. Construir reportes, 7. Enviar reportes |
| RF6 | CU4, CU5 | Lote, EvaluadorCaducidades, Reporte, Notificador | 5. Clasificar lote, 6. Construir reportes, 7. Enviar reportes |
| RF7 | CU5, CU6 | Reporte, ReporteDevolucion, Notificador | 6. Construir reportes, 7. Enviar reportes |
| RNF1 | CU1 | Revision | Disparador |
| RNF2 | CU1, CU5, CU6 | Revision, Notificador, Proveedor | Disparador, 7. Enviar reportes |
| RNF3 | CU1 | Revision | Del disparador al paso 7 |
| Extensión (sin RF obligatorio) | CU7 | BotRegistroFoto, Inventario | Fuera del flujo diario; alimenta el paso 1 del día siguiente |
