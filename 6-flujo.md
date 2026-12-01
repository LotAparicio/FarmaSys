# Misión 6: Flujo del proceso — Farmacia (Caso 19)

## Diagrama del flujo

```mermaid
flowchart TD
    A([Disparador: horario diario o botón de prueba]) --> B[1. Leer el inventario]
    B --> C{¿Quedan registros por revisar?}
    C -- Sí --> D[2. Tomar el siguiente registro]
    D --> E{3. ¿Es válido y no está repetido?}
    E -- No --> F[Anotar el error y su motivo]
    E -- Sí --> G[4. Calcular días restantes]
    G --> H{5. ¿Cuántos días quedan?}
    H -- Menos de 0 --> I[Vencido]
    H -- De 0 a 30 --> J[Devolución]
    H -- De 31 a 60 --> K[Promoción]
    H -- 61 o más --> L[Sin acción]
    F --> C
    I --> C
    J --> C
    K --> C
    L --> C
    C -- No --> M{6. ¿Hay lotes para devolución?}
    M -- Sí --> N[7. Enviar a cada proveedor sus lotes]
    M -- No --> O[8. Enviar el reporte al encargado]
    N --> O
    O --> P([Fin])
```

## Pasos

| Paso | Qué hace | Requisito |
| --- | --- | --- |
| Disparador | Inicia cada mañana en GitHub Actions; el botón sirve para pruebas | RF1, RNF1 |
| 1. Leer el inventario | Lee todos los registros del CSV | RF1 |
| 2. Tomar el siguiente registro | Revisa cada lote por separado | RF2 |
| 3. Validar | Aparta registros sin producto o lote, con fecha vacía o inválida, o repetidos | RF3 |
| 4. Calcular días | Resta la fecha de revisión a la fecha de caducidad | RF4, RF5, RF6 |
| 5. Clasificar | Asigna Vencido, Devolución, Promoción o Sin acción | RF4, RF5, RF6 |
| 6 y 7. Avisar a proveedores | Envía a cada proveedor solo sus lotes en devolución | RF5 |
| 8. Reporte final | Envía al encargado vencidos, devoluciones, promociones y errores | RF7 |

## Estado de construcción

| Parte | Estado |
| --- | --- |
| Disparador y paso 1 | Programados |
| Pasos 2 a 8 | Pendientes |
