
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# 1. Ubicación del archivo original
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parent.parent

ruta = ROOT_DIR / "data" / "raw" / "clima_historico_weatherapi.csv"

# --------------------------------------------------
# 2. Leer los datos sin modificar el archivo
# --------------------------------------------------

df = pd.read_csv(ruta, parse_dates=["fecha"])

print("=" * 60)
print("CONTROL DE CALIDAD - DATOS CLIMÁTICOS")
print("=" * 60)

print("\n1. DIMENSIONES DEL DATASET")
print(f"Cantidad de registros: {df.shape[0]}")
print(f"Cantidad de columnas: {df.shape[1]}")

# --------------------------------------------------
# 3. Tipos de datos
# --------------------------------------------------

print("\n2. TIPOS DE DATOS")
print(df.dtypes)

# --------------------------------------------------
# 4. Valores faltantes
# --------------------------------------------------

print("\n3. VALORES FALTANTES")

faltantes = pd.DataFrame({
    "Cantidad": df.isnull().sum(),
    "Porcentaje": (df.isnull().mean() * 100).round(2)
})

print(faltantes)

# --------------------------------------------------
# 5. Registros duplicados
# --------------------------------------------------

print("\n4. REGISTROS DUPLICADOS")

duplicados = df.duplicated().sum()

print(f"Filas completamente duplicadas: {duplicados}")

duplicados_clave = df.duplicated(
    subset=["ciudad_solicitada", "fecha"]
).sum()

print(f"Duplicados por localidad y fecha: {duplicados_clave}")

# --------------------------------------------------
# 6. Valores numéricos y rangos
# --------------------------------------------------

print("\n5. RESUMEN DE VARIABLES NUMÉRICAS")

columnas_numericas = df.select_dtypes(include="number")

print(columnas_numericas.describe().round(2))

# --------------------------------------------------
# 7. Revisión de posibles inconsistencias
# --------------------------------------------------

print("\n6. POSIBLES INCONSISTENCIAS")

if {"temp_min", "temp_max"}.issubset(df.columns):
    temp_inconsistentes = (
        df["temp_min"] > df["temp_max"]
    ).sum()

    print(
        "Temperatura mínima mayor que máxima:",
        temp_inconsistentes
    )

if "humedad_promedio" in df.columns:
    humedad_invalida = (
        (df["humedad_promedio"] < 0) |
        (df["humedad_promedio"] > 100)
    ).sum()

    print("Humedad fuera del rango 0-100:", humedad_invalida)

if "precipitacion_mm" in df.columns:
    precipitacion_invalida = (
        df["precipitacion_mm"] < 0
    ).sum()

    print("Precipitación negativa:", precipitacion_invalida)

if "uv" in df.columns:
    uv_invalido = (df["uv"] < 0).sum()

    print("Índice UV negativo:", uv_invalido)

if "probabilidad_lluvia" in df.columns:
    lluvia_invalida = (
        (df["probabilidad_lluvia"] < 0) |
        (df["probabilidad_lluvia"] > 100)
    ).sum()

    print("Probabilidad de lluvia fuera de 0-100:", lluvia_invalida)

# --------------------------------------------------
# 8. Fechas
# --------------------------------------------------

print("\n7. REVISIÓN DE FECHAS")

fechas = pd.to_datetime(df["fecha"], errors="coerce")

print("Fechas no reconocidas:", fechas.isna().sum())
print("Fecha inicial:", fechas.min())
print("Fecha final:", fechas.max())

# --------------------------------------------------
# 9. Resultado
# --------------------------------------------------

print("\n" + "=" * 60)
print("FIN DEL CONTROL DE CALIDAD")
print("El archivo original no fue modificado.")
print("=" * 60)
