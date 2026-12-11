# Misión 3: Requisitos — Farmacia (Caso 19)

**Días restantes** = fecha de caducidad − fecha de revisión.

| Días restantes | Clasificación |
| --- | --- |
| Menos de 0 | Vencido |
| De 0 a 30 | Devolución |
| De 31 a 60 | Promoción |
| 61 o más | Vigente |

## Requisitos funcionales

Los ejemplos usan como fecha de revisión el **01/12/2026**. El inventario (`flujo/lotes.csv`) incluye la columna `proveedor`. En pruebas se usan proveedores y contactos **ficticios**; los contactos se guardan como secretos, no en el código.

| ID | Requisito | Se cumple si… | Prioridad |
| --- | --- | --- | --- |
| RF1 | El sistema inicia cada mañana por horario y lee todos los lotes del inventario (`flujo/lotes.csv`, única fuente de datos). | Con el inventario de prueba de 7 lotes en `flujo/lotes.csv`, la ejecución programada inicia sola y lee los 7 registros. | Debe |
| RF2 | El sistema evalúa por separado cada lote, aunque varios sean del mismo producto (restricción del caso). | Con un producto con 3 lotes que caducan el 21/12/2026, 15/01/2027 y 01/04/2027, quedan en Devolución, Promoción y Vigente | Debe |
| RF3 | El sistema aparta los registros con errores (sin producto o lote, fecha vacía o inválida, o producto y lote repetidos) y continúa con los demás. | Con los 7 registros de `flujo/lotes.csv` (6 válidos y 1 con `fecha-invalida`), clasifica los 6 válidos y reporta 1 error con su motivo. | Debe |
| RF4 | El sistema marca para promoción los lotes con 31 a 60 días restantes. | Con caducidades 31/12/2026, 01/01/2027, 30/01/2027 y 31/01/2027, marca solo el 01/01/2027 y el 30/01/2027. | Debe |
| RF5 | El sistema marca para devolución los lotes con 0 a 30 días restantes, los agrupa por proveedor y **envía a cada proveedor un reporte solo con sus lotes**. | Con caducidades 30/12/2026, 31/12/2026 y 01/01/2027, marca para devolución solo las dos primeras. Con lotes a devolver de dos proveedores ficticios, cada contacto de prueba recibe un aviso con sus lotes y ninguno ajeno. | Debe |
| RF6 | El sistema identifica los lotes vencidos para retirarlos de la venta. | Un lote con caducidad 30/11/2026 aparece como Vencido y no en Promoción ni en Devolución. | Debe |
| RF7 | El sistema envía al encargado un reporte consolidado con los lotes vencidos, en devolución, en promoción, los registros con errores y el estado del aviso a cada proveedor. Si un aviso no se entrega, la ejecución termina con error. | Al terminar la ejecución, el encargado recibe un mensaje (Telegram o correo) cuyas cantidades por sección coinciden con los datos de prueba. Sin canales configurados, la ejecución termina con código 1 (rojo en Actions). | Debe |

## Requisitos no funcionales

| ID | Requisito | Se cumple si… | Prioridad |
| --- | --- | --- | --- |
| RNF1 | Ejecución en la nube: el proceso no depende de las computadoras del equipo. | Con las computadoras del equipo apagadas, la ejecución programada termina y el reporte llega. | Debe |
| RNF2 | Seguridad: las contraseñas y claves se guardan en los secretos de la herramienta. | Una revisión de los archivos y del historial de commits encuentra 0 contraseñas o claves. | Debe |
| RNF3 | Rendimiento: el proceso responde a tiempo con el inventario completo. | Con 500 lotes de prueba, la ejecución en la nube dura menos de 5 minutos de inicio a fin, incluido el envío. | Debería |
