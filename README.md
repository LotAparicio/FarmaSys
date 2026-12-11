# 💊 FarmaSys · integrador-caso-19

![Revisión diaria de caducidades](https://github.com/LotAparicio/integrador-caso-19/actions/workflows/caducidades.yml/badge.svg)

| | |
| --- | --- |
| **Cliente** | Farmacia (control de lotes y caducidades) |
| **Caso** | 19 · Kenia Guadalupe Hernández Torres · Tonatiuh Lot Aparicio García |
| **Proceso automatizado** | Cada mañana revisa cada lote: promoción (31 a 60 días), devolución (0 a 30 días, con aviso automático a cada proveedor) y vencidos; envía el consolidado al encargado |
| **Video** | [Ver demostración](https://drive.google.com/file/d/1L_JVyu-MuTZncMMVumfRVFjZh9bht3kn/view?usp=drive_link) |
| **Organización** | [Tablero Kanban](../../projects) · [Hitos (Revisión 1, Revisión 2, Entrega)](../../milestones?state=all) · [Issues](../../issues?q=is%3Aissue) · [Ejecuciones](../../actions) |

**Stack:** Python 3.12.16 (librería estándar) · GitHub Actions (`ubuntu-24.04`) · Telegram Bot API (solo envía avisos) · correo SMTP opcional

**Documentación:** [Negocio](2-negocio.md) · [Requisitos](3-requisitos.md) · [Planos](4-planos.md) · [Herramientas](5-herramientas.md) · [Flujo](6-flujo.md) · [Calidad](7-calidad.md)
