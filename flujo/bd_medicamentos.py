import csv
import sqlite3
from datetime import datetime
from pathlib import Path

RUTA_DB_DEFAULT = Path(__file__).resolve().parent / "farmasys.db"
RUTA_CSV_DEFAULT = Path(__file__).resolve().parent / "lotes.csv"


def conectar(ruta_db: Path = RUTA_DB_DEFAULT) -> sqlite3.Connection:
    conn = sqlite3.connect(ruta_db)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def inicializar_bd(ruta_db: Path = RUTA_DB_DEFAULT) -> None:
    with conectar(ruta_db) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS medicamentos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                producto TEXT NOT NULL,
                principio_activo TEXT DEFAULT '',
                presentacion TEXT DEFAULT '',
                codigo_barras TEXT DEFAULT '',
                proveedor TEXT DEFAULT '',
                lote TEXT NOT NULL,
                fecha_caducidad TEXT NOT NULL,
                cantidad INTEGER NOT NULL CHECK (cantidad >= 0),
                estado TEXT NOT NULL DEFAULT 'ACTIVO',
                origen_registro TEXT NOT NULL DEFAULT 'MANUAL',
                actualizado_en TEXT NOT NULL,
                UNIQUE(producto, lote, fecha_caducidad)
            );

            CREATE TABLE IF NOT EXISTS movimientos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                medicamento_id INTEGER NOT NULL,
                tipo_accion TEXT NOT NULL,
                detalle TEXT DEFAULT '',
                fecha_registro TEXT NOT NULL,
                FOREIGN KEY (medicamento_id) REFERENCES medicamentos(id) ON DELETE CASCADE
            );
            """
        )

        columnas_existentes = {
            fila["name"] for fila in conn.execute("PRAGMA table_info(medicamentos);").fetchall()
        }
        migraciones = {
            "codigo_barras": "ALTER TABLE medicamentos ADD COLUMN codigo_barras TEXT DEFAULT '';",
            "proveedor": "ALTER TABLE medicamentos ADD COLUMN proveedor TEXT DEFAULT '';",
        }
        for col, sql in migraciones.items():
            if col not in columnas_existentes:
                conn.execute(sql)


def guardar_medicamento(
    producto: str,
    lote: str,
    fecha_caducidad: str,
    cantidad: int,
    principio_activo: str = "",
    presentacion: str = "",
    codigo_barras: str = "",
    proveedor: str = "",
    origen_registro: str = "MANUAL",
    ruta_db: Path = RUTA_DB_DEFAULT,
    sobrescribir: bool = False,
) -> int:
    inicializar_bd(ruta_db)
    producto = producto.strip()
    lote = lote.strip()
    fecha_cad_iso = datetime.strptime(fecha_caducidad.strip(), "%Y-%m-%d").date().isoformat()
    cantidad = int(cantidad)
    if not producto or not lote or cantidad < 0:
        raise ValueError("Datos inválidos: revisa producto, lote o cantidad.")

    ahora = datetime.now().isoformat(timespec="seconds")

    with conectar(ruta_db) as conn:
        if not sobrescribir:
            existente = conn.execute(
                """
                SELECT id FROM medicamentos
                WHERE estado = 'ACTIVO'
                  AND LOWER(TRIM(producto)) = LOWER(TRIM(?))
                  AND LOWER(TRIM(lote)) = LOWER(TRIM(?))
                """,
                (producto, lote),
            ).fetchone()
            if existente:
                raise ValueError(f"Producto y lote repetidos ({producto} / {lote})")

        conn.execute(
            """
            INSERT INTO medicamentos (
                producto, principio_activo, presentacion, codigo_barras,
                proveedor, lote, fecha_caducidad, cantidad,
                estado, origen_registro, actualizado_en
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'ACTIVO', ?, ?)
            ON CONFLICT(producto, lote, fecha_caducidad) DO UPDATE SET
                principio_activo = COALESCE(NULLIF(excluded.principio_activo, ''), medicamentos.principio_activo),
                presentacion = COALESCE(NULLIF(excluded.presentacion, ''), medicamentos.presentacion),
                codigo_barras = COALESCE(NULLIF(excluded.codigo_barras, ''), medicamentos.codigo_barras),
                proveedor = COALESCE(NULLIF(excluded.proveedor, ''), medicamentos.proveedor),
                cantidad = excluded.cantidad,
                origen_registro = excluded.origen_registro,
                actualizado_en = excluded.actualizado_en
            """,
            (
                producto,
                principio_activo.strip(),
                presentacion.strip(),
                codigo_barras.strip(),
                proveedor.strip(),
                lote,
                fecha_cad_iso,
                cantidad,
                origen_registro.strip().upper() or "MANUAL",
                ahora,
            ),
        )
        fila = conn.execute(
            """
            SELECT id FROM medicamentos
            WHERE producto = ? AND lote = ? AND fecha_caducidad = ?
            """,
            (producto, lote, fecha_cad_iso),
        ).fetchone()
        med_id = int(fila["id"])

        conn.execute(
            """
            INSERT INTO movimientos (medicamento_id, tipo_accion, detalle, fecha_registro)
            VALUES (?, 'ALTA_O_ACTUALIZACION', ?, ?)
            """,
            (med_id, f"Cant={cantidad} | Prov={proveedor or '-'} | Origen={origen_registro}", ahora),
        )
        return med_id


def importar_csv(ruta_csv: Path = RUTA_CSV_DEFAULT, ruta_db: Path = RUTA_DB_DEFAULT) -> dict:
    inicializar_bd(ruta_db)
    importados = 0
    errores = []

    with ruta_csv.open(mode="r", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        for num_fila, fila in enumerate(lector, start=2):
            limpia = {(k or "").strip().lower(): (v or "").strip() for k, v in fila.items()}
            try:
                guardar_medicamento(
                    producto=limpia.get("producto", ""),
                    principio_activo=limpia.get("principio_activo", ""),
                    presentacion=limpia.get("presentacion", ""),
                    codigo_barras=limpia.get("codigo_barras", ""),
                    proveedor=limpia.get("proveedor", ""),
                    lote=limpia.get("lote", ""),
                    fecha_caducidad=limpia.get("fecha_caducidad", ""),
                    cantidad=int(limpia.get("cantidad", "")),
                    origen_registro="CSV",
                    ruta_db=ruta_db,
                )
                importados += 1
            except Exception as err:
                errores.append(f"Fila {num_fila}: {err}")

    return {"importados": importados, "errores": errores}


def obtener_lotes_activos(ruta_db: Path = RUTA_DB_DEFAULT) -> list[dict]:
    inicializar_bd(ruta_db)
    with conectar(ruta_db) as conn:
        filas = conn.execute(
            """
            SELECT id, producto, principio_activo, presentacion, codigo_barras,
                   proveedor, lote, fecha_caducidad, cantidad, estado, origen_registro
            FROM medicamentos
            WHERE estado = 'ACTIVO'
            ORDER BY fecha_caducidad ASC, producto ASC
            """
        ).fetchall()
    return [dict(f) for f in filas]


if __name__ == "__main__":
    res = importar_csv()
    print("Importación CSV:", res)
    print("Total lotes activos en BD:", len(obtener_lotes_activos()))
