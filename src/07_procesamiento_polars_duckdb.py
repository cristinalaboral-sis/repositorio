
import polars as pl
import duckdb
from pathlib import Path

# 1. Definir las rutas del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

archivo_original = RAW_DIR / "clima_historico_weatherapi.csv"

print("Iniciando procesamiento...")

# 2. Leer los datos originales con Polars
df = pl.read_csv(archivo_original, try_parse_dates=True)

print(f"Registros originales: {df.height}")

# 3. Preparar y transformar los datos
df = df.with_columns(
    pl.col("fecha").cast(pl.Date)
)

df = df.with_columns(
    pl.col("fecha").dt.year().alias("anio"),
    pl.col("fecha").dt.month().alias("mes"),
    (pl.col("temp_max") - pl.col("temp_min"))
    .round(2).alias("amplitud_termica")
)

# 4. Agregar la estación del año (hemisferio sur)
df = df.with_columns(
    pl.when(pl.col("mes").is_in([12, 1, 2]))
    .then(pl.lit("Verano"))
    .when(pl.col("mes").is_in([3, 4, 5]))
    .then(pl.lit("Otoño"))
    .when(pl.col("mes").is_in([6, 7, 8]))
    .then(pl.lit("Invierno"))
    .otherwise(pl.lit("Primavera"))
    .alias("estacion")
)

# 5. Consultar y resumir con DuckDB
conexion = duckdb.connect()
conexion.register("clima", df)

consulta = """
SELECT *
FROM clima
ORDER BY ciudad_solicitada, fecha
"""

df_procesado = conexion.execute(consulta).pl()

consulta_resumen = """
SELECT
    ciudad_solicitada,
    COUNT(*) AS cantidad_registros,
    ROUND(AVG(temp_promedio), 2) AS temperatura_promedio,
    ROUND(AVG(precipitacion_mm), 2) AS precipitacion_promedio,
    ROUND(AVG(viento_max_kph), 2) AS viento_promedio
FROM clima
GROUP BY ciudad_solicitada
ORDER BY ciudad_solicitada
"""

resumen = conexion.execute(consulta_resumen).pl()

# 6. Guardar los resultados procesados
df_procesado.write_parquet(
    PROCESSED_DIR / "clima_procesado.parquet"
)

df_procesado.write_csv(
    PROCESSED_DIR / "clima_procesado.csv"
)

resumen.write_csv(
    PROCESSED_DIR / "resumen_por_localidad.csv"
)

conexion.close()

# 7. Mostrar resultados
print("\nProcesamiento finalizado correctamente.")
print(f"Registros procesados: {df_procesado.height}")
print(f"Columnas finales: {df_procesado.width}")
print("\nResumen por localidad:")
print(resumen)

print(f"\nArchivos guardados en: {PROCESSED_DIR}")
