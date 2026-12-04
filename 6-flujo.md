@'
# Misión 6: Flujo del proceso — Farmacia (Caso 19)

## Diagrama del flujo

```mermaid
flowchart TD
    A([Disparador: horario diario o botón de prueba]) --> B[1. Leer el inventario]
    B --> C{¿Quedan registros por revisar?}
    C -- Sí --> D[2. Tomar el siguiente registro]
    D --> E{3. ¿Producto, lote, fecha y cantidad válidos?}
    E -- No --> F[Anotar el error y continuar]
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
    C -- No --> M[6. Armar reporte diario]
    M --> N[7. Enviar reporte al encargado vía secretos]
    N --> O([Fin])
