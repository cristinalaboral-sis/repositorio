
import pandas as pd
from pathlib import Path

# --------------------------------------------------
# 1. Ubicación del archivo original
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parent.parent

ruta = ROOT_DIR / "data" / "raw" / "clima_historico_weatherapi.csv"

# --------------------------------------------------
# 2. Lectura de los datos
# --------------------------------------------------

df = pd.read_csv(ruta, parse_dates=["fecha"])

print("=" * 65)
print("ANÁLISIS DE VALORES EXTREMOS - DATOS CLIMÁTICOS")
print("=" * 65)

# --------------------------------------------------
# 3. Variables que vamos a analizar
# --------------------------------------------------

variables = [
    "temp_promedio",
    "temp_max",
    "temp_min",
    "humedad_promedio",
    "precipitacion_mm",
    "viento_max_kph",
    "uv",
    "probabilidad_lluvia"
]

# --------------------------------------------------
# 4. Cálculo del rango intercuartílico (IQR)
# --------------------------------------------------

resultados = []

for columna in variables:

    q1 = df[columna].quantile(0.25)
    q3 = df[columna].quantile(0.75)

    iqr = q3 - q1

    limite_inferior = q1 - 1.5 * iqr
    limite_superior = q3 + 1.5 * iqr

    extremos = (
        (df[columna] < limite_inferior) |
        (df[columna] > limite_superior)
    )

    cantidad = extremos.sum()
    porcentaje = cantidad / len(df) * 100

    resultados.append({
        "Variable": columna,
        "Q1": round(q1, 2),
        "Q3": round(q3, 2),
        "IQR": round(iqr, 2),
        "Límite inferior": round(limite_inferior, 2),
        "Límite superior": round(limite_superior, 2),
        "Valores extremos": cantidad,
        "Porcentaje (%)": round(porcentaje, 2)
    })

# --------------------------------------------------
# 5. Mostrar resultados
# --------------------------------------------------

tabla_extremos = pd.DataFrame(resultados)

print("\nRESULTADOS DEL ANÁLISIS IQR")
print(tabla_extremos.to_string(index=False))

# --------------------------------------------------
# 6. Distribución de extremos por localidad
# --------------------------------------------------

print("\nVALORES EXTREMOS POR LOCALIDAD")

for columna in variables:

    q1 = df[columna].quantile(0.25)
    q3 = df[columna].quantile(0.75)
    iqr = q3 - q1

    inferior = q1 - 1.5 * iqr
    superior = q3 + 1.5 * iqr

    extremos = df[
        (df[columna] < inferior) |
        (df[columna] > superior)
    ]

    print(f"\nVariable: {columna}")

    if extremos.empty:
        print("No se detectaron valores extremos.")
    else:
        print(
            extremos.groupby("ciudad_solicitada")
            .size()
            .to_string()
        )

# --------------------------------------------------
# 7. Cierre
# --------------------------------------------------

print("\n" + "=" * 65)
print("FIN DEL ANÁLISIS")
print("No se modificó el archivo original.")
print("=" * 65)
