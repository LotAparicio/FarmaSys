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
    C -- No --> M[6. Construir reporte diario consolidado]
    M --> N[7. Enviar reporte al encargado mediante GitHub Secrets]
    N --> O([Fin])
```

## Pasos del flujo y trazabilidad con requisitos

| Paso | Qué hace | Manejo de excepciones / reglas | Requisito |
| --- | --- | --- | --- |
| **Disparador** | Inicia automáticamente cada mañana en `ubuntu-latest` mediante `schedule` (`cron`) o de forma manual con `workflow_dispatch` | Permite pasar `fecha_referencia` opcional en pruebas sin tocar el código | RF1, RNF1 |
| **1. Cargar inventario** | Lee los registros de `flujo/lotes.csv` usando codificación `utf-8-sig` y normalización de encabezados | Tolera archivos exportados desde Excel/Windows con BOM | RF1 |
| **2. Tomar siguiente registro** | Evalúa fila por fila cada registro del inventario | Mantiene cada lote independiente aunque pertenezca al mismo producto | RF2 |
| **3. Validar datos** | Verifica que `producto` y `lote` no estén vacíos, que `fecha_caducidad` cumpla `YYYY-MM-DD` y que `cantidad >= 0` y que el par producto-lote no se repita | Si un registro falla, lo anota en la sección de errores omitidos y continúa sin abortar | RF3 |
| **4. Calcular días restantes** | Calcula `(fecha_caducidad - fecha_referencia).days` | Usa `date.today()` en producción o `FECHA_REFERENCIA` en pruebas | RF4, RF5, RF6 |
| **5. Clasificar lote** | Asigna categoría: Vencido (`< 0`), Devolución (`0 a 30`), Promoción (`31 a 60`) o Vigente (`> 60`) | Cada lote se clasifica según su propia fecha de caducidad | RF2, RF4, RF5, RF6 |
| **6. Construir reporte** | Agrupa en texto claro devoluciones, promociones, vencidos y registros con error omitidos | Incluye producto, código de lote, fecha, días restantes y cantidad | RF5, RF6, RF7 |
| **7. Enviar reporte** | Imprime el reporte en el log de GitHub Actions y lo envía al encargado por Telegram o correo SMTP | Las credenciales se leen desde variables de entorno / GitHub Secrets, nunca en el código | RF7, RNF2 |

## Estado de construcción y operación

| Componente | Archivo / Ubicación | Estado |
| --- | --- | --- |
| Disparador y entorno en la nube | `.github/workflows/caducidades.yml` | Implementado (listo para ejecutar en GitHub Actions) |
| Datos de prueba con múltiples lotes y errores | `flujo/lotes.csv` | Implementado y validado |
| Lógica de validación, cálculo, clasificación y envío | `flujo/revisar_caducidades.py` | Implementado y probado en consola |
| Configuración de credenciales en la nube | `Settings → Secrets and variables → Actions` | Sin secretos en texto plano en el código (`RNF2` cumplido) |
| Evidencia en video (2 minutos) | Enlace en `README.md` | Pendiente de grabar tras prueba final en Actions |
