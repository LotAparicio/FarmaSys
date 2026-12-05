# 💊 FarmaSys

![Revisión diaria de caducidades](https://github.com/LotAparicio/FarmaSys/actions/workflows/caducidades.yml/badge.svg)

**Control automático de lotes y caducidades para farmacias.**

| | |
| --- | --- |
| **Cliente** | Farmacia (control de lotes y caducidades) |
| **Proceso automatizado** | Revisión diaria de caducidades por lote: promoción (60 días), devolución a proveedor (30 días) y reporte al encargado |
| **Caso 19** | Kenia Guadalupe Hernández Torres · Tonatiuh Lot Aparicio García |
| **Video** | [Ver demostración (2 min)](https://drive.google.com/file/d/1L_JVyu-MuTZncMMVumfRVFjZh9bht3kn/view?usp=drive_link) |

## ¿Cómo funciona?

1. **Cada mañana** GitHub Actions ejecuta el proceso en la nube, sin intervención de nadie.
2. **Revisa cada lote** de `flujo/lotes.csv`, aunque un producto tenga varios, y aparta los registros con errores.
3. **Clasifica** cada lote: vencido, devolución (0 a 30 días), promoción (31 a 60 días) o vigente.
4. **Envía el reporte** al encargado por Telegram o correo, y permite interactuar con el bot de Telegram (menú, consulta de agenda y registro por foto respaldado en SQLite).

**Stack:** Python 3.12 · GitHub Actions · Telegram Bot · SQLite · Gemini

## 📂 Documentación

[Negocio](2-negocio.md) · [Requisitos](3-requisitos.md) · [Planos](4-planos.md) · [Herramientas](5-herramientas.md) · [Flujo](6-flujo.md) · [Calidad](7-calidad.md)
