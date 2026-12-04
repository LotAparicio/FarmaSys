# Misión 4: Los planos — Farmacia (Caso 19)

## 1. Diagrama de casos de uso

Los rectángulos son actores (personas o sistemas externos) y los óvalos son casos de uso.

```mermaid
flowchart LR
    GA["«sistema externo»<br/>Disparador programado (GitHub Actions)"]
    EQ["«persona»<br/>Integrante del equipo"]

    subgraph SIS[FarmaSys]
        CU1([CU1 Iniciar la revisión])
        CU2([CU2 Leer el inventario])
        CU3([CU3 Validar registros])
        CU4([CU4 Clasificar lotes])
        CU5([CU5 Avisar devoluciones])
        CU6([CU6 Enviar el reporte])
    end

    GM["«sistema externo»<br/>Gmail"]
    PR["«persona»<br/>Proveedor"]
    EN["«persona»<br/>Encargado de farmacia"]

    GA --- CU1
    EQ --- CU1
    CU1 -. incluye .-> CU2
    CU1 -. incluye .-> CU3
    CU1 -. incluye .-> CU4
    CU1 -. incluye .-> CU6
    CU5 -. extiende .-> CU1
    CU5 --- GM
    CU6 --- GM
    CU5 --- PR
    CU6 --- EN
```

## 2. Diagrama de clases

```mermaid
classDiagram
    direction TB
    class Revision {
        +date fecha
        +ejecutar() None
    }
    class Inventario {
        +str ruta
        +cargar_lotes() list
    }
    class Validador {
        +set claves_vistas
        +validar(registro, fila) object
    }
    class Lote {
        +str producto
        +str numero
        +date caducidad
        +str proveedor
        +str correo_proveedor
        +dias_restantes(fecha) int
        +clasificar(fecha) str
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
        +list errores
        +agregar_lote(lote, categoria) None
        +agregar_error(error) None
        +generar_texto() str
    }
    class Notificador {
        +str usuario
        -str contrasena
        +avisar_encargado(reporte) None
        -enviar(destinatario, asunto, texto) None
    }

    Revision --> Inventario : lee con
    Revision --> Validador : valida con
    Revision --> Reporte : llena
    Revision --> Notificador : avisa con
    Validador ..> Lote : crea
    Validador ..> ErrorRegistro : genera
    Reporte o-- Lote : agrupa
    Reporte o-- ErrorRegistro : contiene
    Notificador ..> Reporte : envía
    Revision --> EvaluadorCaducidades : clasifica con
    EvaluadorCaducidades ..> Lote : evalúa
```

## 3. Tabla de trazabilidad

Los pasos corresponden al diagrama de `6-flujo.md`.

| Requisito | Caso de uso | Clase | Paso del flujo |
| --- | --- | --- | --- |
| RF1 | CU1, CU2 | Revision, Inventario | Disparador, 1. Cargar inventario |
| RF2 | CU4 | Lote, EvaluadorCaducidades | 2. Tomar el siguiente registro, 5. Clasificar lote |
| RF3 | CU3 | Validador, ErrorRegistro | 3. Validar datos |
| RF4 | CU4 | Lote, EvaluadorCaducidades, Reporte | 4. Calcular días restantes, 5. Clasificar lote |
| RF5 | CU4, CU6 | Lote, EvaluadorCaducidades, Reporte, Notificador | 5. Clasificar lote, 6. Construir reporte, 7. Enviar reporte |
| RF6 | CU4 | Lote, EvaluadorCaducidades, Reporte | 5. Clasificar lote, 6. Construir reporte |
| RF7 | CU6 | Reporte, Notificador | 6. Construir reporte, 7. Enviar reporte |
| RNF1 | CU1 | Revision | Disparador |
| RNF2 | CU6 | Notificador | 6 y 7. Enviar reporte |
| RNF3 | CU1 | Revision | Del disparador al paso 7 |
