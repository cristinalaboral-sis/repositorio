import joblib
from sklearn.metrics import (
    mean_absolute_error,
    r2_score,
    root_mean_squared_error
    
)
import pandas as pd
from pathlib import Path
from sqlalchemy import create_engine


# 1. Definir rutas del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "database" / "clima_argentina.db"
MODEL_PATH = BASE_DIR / "models" / "modelo_temp_max.joblib"
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
if not DB_PATH.exists():
    raise FileNotFoundError(
        f"No se encontró la base de datos en {DB_PATH}"
    )

# 2. Cargar modelo previamente entrenado
if not MODEL_PATH.exists():
    raise FileNotFoundError(f"No se encontró el modelo entrenado en {MODEL_PATH}. Ejecutá train.py primero.")

modelo = joblib.load(MODEL_PATH)
print("Modelo cargado exitosamente desde:", MODEL_PATH)

# 3. Leer datos desde SQLite
engine = create_engine(f"sqlite:///{DB_PATH}")
query = """
SELECT *
FROM clima_historico
ORDER BY ciudad_solicitada, fecha
"""
df = pd.read_sql(query, engine)
engine.dispose()

# 4. Preparar variables, target y lags (idéntico a train.py)
df["fecha"] = pd.to_datetime(df["fecha"])
df = df.sort_values(["ciudad_solicitada", "fecha"]).reset_index(drop=True)

df["target_temp_max"] = df.groupby("ciudad_solicitada")["temp_max"].shift(-1)

variables_lag = [
    "temp_promedio", "temp_max", "temp_min", "humedad_promedio",
    "precipitacion_mm", "viento_max_kph", "uv", "probabilidad_lluvia"
]

for variable in variables_lag:
    for desplazamiento in [1, 2]:
        df[f"{variable}_lag_{desplazamiento}"] = (
            df.groupby("ciudad_solicitada")[variable].shift(desplazamiento)
        )

columnas_lag = [
    f"{variable}_lag_{desplazamiento}"
    for variable in variables_lag
    for desplazamiento in [1, 2]
]

df_modelo = df.dropna(subset=columnas_lag + ["target_temp_max"]).copy()

# 5. Filtrar el conjunto de prueba cronológico (mismo corte de train.py)
fechas = sorted(df_modelo["fecha"].unique())
punto_corte = int(len(fechas) * 0.80)
fecha_corte = fechas[punto_corte]

test_df = df_modelo.loc[df_modelo["fecha"] >= fecha_corte].copy()

# 6. Generar predicciones del modelo y del baseline (persistencia: temp_max de hoy)
variables_actuales = variables_lag
variables_historicas = columnas_lag
variables_numericas = variables_actuales + variables_historicas + ["mes"]
variables_categoricas = ["ciudad_solicitada", "estacion"]

X_test = test_df[variables_numericas + variables_categoricas]
y_test = test_df["target_temp_max"]

test_df["pred_rf"] = modelo.predict(X_test)
test_df["pred_baseline"] = test_df["temp_max"]  # Baseline ingenuo: mañana hará lo mismo que hoy

# 7. Comparación general: Random Forest vs Baseline
def calcular_metricas(y_real, y_estimado):
    return {
        "R2": r2_score(y_real, y_estimado),
        "MAE": mean_absolute_error(y_real, y_estimado),
        "RMSE": root_mean_squared_error(y_real, y_estimado)
    }

metricas_rf = calcular_metricas(test_df["target_temp_max"], test_df["pred_rf"])
metricas_base = calcular_metricas(test_df["target_temp_max"], test_df["pred_baseline"])

df_comparacion_general = pd.DataFrame([
    {"Modelo": "Random Forest Optimizado", **metricas_rf},
    {"Modelo": "Baseline (Persistencia / Temp Hoy)", **metricas_base}
])

print("\n=======================================================")
print("1. COMPARACIÓN GENERAL (RANDOM FOREST VS BASELINE)")
print("=======================================================")
print(df_comparacion_general.to_string(index=False))

# 8. Evaluación por localidad
metricas_por_ciudad = []

for ciudad, grupo in test_df.groupby("ciudad_solicitada"):
    m_rf = calcular_metricas(grupo["target_temp_max"], grupo["pred_rf"])
    m_base = calcular_metricas(grupo["target_temp_max"], grupo["pred_baseline"])
    
    metricas_por_ciudad.append({
        "Localidad": ciudad,
        "Registros Test": len(grupo),
        "R2 RF": round(m_rf["R2"], 4),
        "MAE RF (°C)": round(m_rf["MAE"], 4),
        "RMSE RF (°C)": round(m_rf["RMSE"], 4),
        "MAE Baseline (°C)": round(m_base["MAE"], 4),
        "Mejora MAE vs Base (%)": round(((m_base["MAE"] - m_rf["MAE"]) / m_base["MAE"]) * 100, 2)
    })

df_por_ciudad = pd.DataFrame(metricas_por_ciudad)

print("\n=======================================================")
print("2. EVALUACIÓN DEL MODELO POR LOCALIDAD")
print("=======================================================")
print(df_por_ciudad.to_string(index=False))

# 9. Exportar reportes para la entrega
df_comparacion_general.to_csv(REPORTS_DIR / "comparacion_baseline.csv", index=False)
df_por_ciudad.to_csv(REPORTS_DIR / "evaluacion_por_localidad.csv", index=False)

print(f"\nReportes guardados en la carpeta: {REPORTS_DIR}")
