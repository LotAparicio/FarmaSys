# Misión 6: Flujo del proceso — Farmacia (Caso 19)

## Diagrama del flujo automatizado

```mermaid
flowchart TD
    A([Disparador: cron diario o workflow_dispatch en GitHub Actions]) --> B[1. Cargar inventario desde flujo/lotes.csv]
    B --> C{¿Quedan registros por revisar?}
    C -- Sí --> D[2. Tomar el siguiente registro de lote]
    D --> E{3. ¿Producto, lote, fecha y cantidad válidos?}
    E -- No --> F[Registrar error con motivo y continuar]
    E -- Sí --> G[4. Calcular días restantes contra fecha de referencia]
    G --> H{5. ¿Cuántos días restantes tiene el lote?}
    H -- Menos de 0 --> I[Clasificar como Vencido]
    H -- De 0 a 30 --> J[Clasificar para Devolución a proveedor]
    H -- De 31 a 60 --> K[Clasificar para Promoción]
    H -- 61 o más --> L[Clasificar como Vigente]
    F --> C
    I --> C
    J --> C
    K --> C
    L --> C
    C -- No --> M[6. Construir reporte diario consolidado]
    M --> N[7. Enviar reporte al encargado mediante GitHub Secrets]
    N --> O([Fin])


