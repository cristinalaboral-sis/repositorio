
from pathlib import Path
from sqlalchemy import create_engine, text

# Ruta del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "data" / "database"
base_datos = DB_DIR / "clima_argentina.db"

# Conexión a SQLite
engine = create_engine(f"sqlite:///{base_datos}")

with engine.connect() as conexion:

    # Consultar columnas de la tabla
    columnas = conexion.execute(
        text("PRAGMA table_info(clima_historico)")
    ).fetchall()

    print("COLUMNAS DE LA BASE DE DATOS:")
    for columna in columnas:
        print(columna[1], "-", columna[2])

    # Consultar los primeros registros
    registros = conexion.execute(
        text("""
            SELECT ciudad_solicitada, fecha,
                   temp_promedio, temp_max, temp_min
            FROM clima_historico
            ORDER BY ciudad_solicitada, fecha
            LIMIT 10
        """)
    ).fetchall()

    print("\nPRIMEROS 10 REGISTROS:")
    for registro in registros:
        print(registro)

engine.dispose()
