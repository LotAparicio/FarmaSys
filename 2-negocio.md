# Misión 2: Modelo de negocio — Farmacia (Caso 19)

## Lienzo de modelo de negocio

| Bloque | Descripción |
| --- | --- |
| **Segmentos de clientes** | Pacientes y público general que compran medicamentos de patente, genéricos, OTC y cuidado personal; encargado o dueño de la farmacia y proveedores farmacéuticos. |
| **Propuesta de valor** | Evitar pérdidas económicas por medicamentos caducados y evitar dispensar productos vencidos mediante la revisión diaria automática de lotes, marcando promociones a 60 días y devoluciones a proveedor a 30 días. |
| **Canales** | Mostrador físico de la farmacia, hoja de control de lotes / inventario y correo electrónico o canal de aviso al encargado. |
| **Relación con clientes** | Atención directa y confiable en mostrador, precios promocionales transparentes en lotes próximos a vencer (60 días) y seguimiento oportuno con proveedores (30 días). |
| **Fuentes de ingreso** | Venta directa de medicamentos y productos de farmacia en mostrador, y recuperación de capital mediante devoluciones o notas de crédito con proveedores antes de caducar. |
| **Recursos clave** | Registro actualizado de lotes y fechas de caducidad, repositorio/flujo automatizado en la nube (Python + GitHub Actions), datos de catálogo/lotes y encargado de farmacia. |
| **Actividades clave** | Registrar cada lote con su fecha de caducidad al recibir mercancía, ejecutar la revisión diaria de caducidades, aplicar promociones a los 60 días, gestionar devoluciones a los 30 días y revisar el reporte diario. |
| **Socios clave** | Distribuidores y laboratorios/proveedores farmacéuticos (políticas de devolución o canje) y proveedor de correo/notificaciones. |
| **Estructura de costos** | Costo de adquisición de medicamentos (merma/caducidad si no se gestionan), tiempo operativo del personal en revisión de inventario, infraestructura gratuita/nube del flujo y envío de avisos. |

## Ahorro estimado de la automatización

* **Tiempo por operación:** Revisar manualmente un lote o registro de caducidad, contrastar fechas (60 y 30 días), clasificar lotes repetidos y redactar/enviar el reporte toma aproximadamente **3 minutos** por operación (o ~15 minutos diarios en un lote de 5 revisiones/muestras).
* **Operaciones por semana:** Supongamos **35 operaciones** de revisión/clasificación de lotes por semana (5 diarias × 7 días).
* **Tiempo ahorrado estimado:** `35 operaciones/semana × 3 min` = **105 minutos/semana** (~1.75 horas a la semana de trabajo repetitivo y propenso a errores de cálculo de fechas), además de reducir caducidades no detectadas a tiempo.
