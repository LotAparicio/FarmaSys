# Misión 6: Flujo del proceso — Farmacia (Caso 19)

## Diagrama del flujo automatizado

```mermaid
flowchart TD
    A([Disparador: cron diario o workflow_dispatch en GitHub Actions]) --> B[1. Cargar inventario desde flujo/lotes.csv]
    B --> C{¿Quedan registros por revisar?}
    C -- Sí --> D[2. Tomar el siguiente registro de lote]
    D --> E{3. ¿Datos válidos y lote no repetido?}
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
    C -- No --> M[6. Construir reportes: uno por proveedor y el consolidado del encargado]
    M --> N[7a. Enviar a cada proveedor solo sus lotes a devolver]
    N --> P[7b. Enviar al encargado el consolidado con el estado de cada aviso]
    P --> Q{8. ¿Se entregaron todos los avisos?}
    Q -- Sí --> O([Fin: ejecución en verde])
    Q -- No --> R([Fin con error, código 1: ejecución en rojo])
```

## Pasos del flujo y trazabilidad con requisitos

| Paso | Qué hace | Manejo de excepciones / reglas | Requisito |
| --- | --- | --- | --- |
| **Disparador** | Inicia automáticamente cada mañana en `ubuntu-24.04` mediante `schedule` (`cron` 13:00 UTC = 07:00 en Ciudad de México) o de forma manual con `workflow_dispatch` | En pruebas permite pasar `fecha_referencia` y `archivo_lotes` (por ejemplo `flujo/fronteras.csv`) sin tocar el código | RF1, RNF1 |
| **1. Cargar inventario** | Lee `flujo/lotes.csv`, la **única fuente de datos**. Detecta la codificación (UTF-8, con o sin BOM, o Windows/latin-1), el separador (`,` o `;`) y normaliza los encabezados | Si el archivo no existe o está vacío, lo informa en el reporte y la ejecución termina con error | RF1 |
| **2. Tomar siguiente registro** | Evalúa fila por fila cada registro del inventario | Mantiene cada lote independiente aunque pertenezca al mismo producto | RF2 |
| **3. Validar datos** | Verifica que `producto` y `lote` no estén vacíos, que `fecha_caducidad` sea `AAAA-MM-DD` o `DD/MM/AAAA`, que `cantidad` sea un entero `>= 0`, que no haya columnas de más y que el par producto-lote no se repita | Si un registro falla, lo anota en la sección de errores con su motivo y continúa sin abortar | RF3 |
| **4. Calcular días restantes** | Calcula `(fecha_caducidad - fecha_referencia).days` | Usa la fecha de hoy en la zona `America/Mexico_City` o `FECHA_REFERENCIA` en pruebas | RF4, RF5, RF6 |
| **5. Clasificar lote** | Asigna categoría: Vencido (`< 0`), Devolución (`0 a 30`), Promoción (`31 a 60`) o Vigente (`> 60`) | Cada lote se clasifica según su propia fecha de caducidad | RF2, RF4, RF5, RF6 |
| **6. Construir reportes** | Agrupa los lotes de devolución por proveedor y arma un aviso para cada uno; arma el consolidado del encargado con todas las secciones | Los lotes sin proveedor se señalan al encargado para que complete el dato | RF5, RF6, RF7 |
| **7a. Enviar a proveedores** | Envía a cada proveedor un mensaje **solo con sus lotes** (Telegram y, si hay secretos, correo) | En pruebas los contactos son ficticios y se leen de GitHub Secrets (`TELEGRAM_CHAT_PROVEEDOR`, `CORREO_PROVEEDOR_PRUEBA`) | RF5, RNF2 |
| **7b. Enviar al encargado** | Imprime el consolidado en el log y lo envía por Telegram o correo; incluye si cada aviso a proveedor se entregó | Mensajes largos se dividen en partes de menos de 4,096 caracteres (límite de Telegram) | RF7, RNF2 |
| **8. Verificar entrega** | Revisa el resultado real de cada envío | Si el reporte al encargado no llega por ningún canal, si falla algún aviso a proveedor o si no hubo inventario, termina con código 1 y GitHub Actions marca la ejecución en rojo | RF7 |

## Estado de construcción y operación

| Componente | Archivo / Ubicación | Estado |
| --- | --- | --- |
| Disparador y entorno en la nube | `.github/workflows/caducidades.yml` | Implementado y ejecutado en GitHub Actions |
| Inventario con proveedor, varios lotes por producto y un error | `flujo/lotes.csv` | Implementado y validado |
| Datos de prueba de fronteras y de 500 lotes | `flujo/fronteras.csv`, `flujo/lotes_500.csv` | Implementado y validado |
| Lógica de validación, clasificación, avisos a proveedor y encargado | `flujo/revisar_caducidades.py` | Implementado y probado |
| Credenciales en la nube | `Settings → Secrets and variables → Actions` | Sin secretos en texto plano en el código (`RNF2`) |
| Evidencia en video | Enlace en `README.md` | Grabado y enlazado |
