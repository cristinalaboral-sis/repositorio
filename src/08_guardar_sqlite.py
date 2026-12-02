import polars as pl
from sqlalchemy import create_engine, text
from pathlib import Path

# 1. Definir rutas
BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_DIR = BASE_DIR / "data" / "database"

DB_DIR.mkdir(parents=True, exist_ok=True)

archivo = PROCESSED_DIR / "clima_procesado.parquet"
base_datos = DB_DIR / "clima_argentina.db"

print("Iniciando carga en SQLite...")

# 2. Leer los datos procesados
df = pl.read_parquet(archivo)

# 3. Crear conexión con SQLite
engine = create_engine(f"sqlite:///{base_datos}")

# 4. Guardar los registros en la base de datos
# Se utiliza una tabla llamada clima_historico
df.to_pandas().to_sql(
    "clima_historico",
    con=engine,
    if_exists="replace",
    index=False
)

# 5. Verificar la carga
with engine.connect() as conexion:
    cantidad = conexion.execute(
        text("SELECT COUNT(*) FROM clima_historico")
    ).scalar_one()

    localidades = conexion.execute(
        text("""
            SELECT ciudad_solicitada, COUNT(*)
            FROM clima_historico
            GROUP BY ciudad_solicitada
            ORDER BY ciudad_solicitada
        """)
    ).fetchall()

print("\nCarga finalizada correctamente.")
print(f"Registros guardados: {cantidad}")
print("\nRegistros por localidad:")

for ciudad, total in localidades:
    print(f"{ciudad}: {total}")

print(f"\nBase de datos creada en: {base_datos}")

engine.dispose()
