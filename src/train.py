
import pandas as pd
from pathlib import Path
import numpy as np
import joblib

from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import TimeSeriesSplit, GridSearchCV
from sklearn.metrics import (
    mean_squared_error,
    mean_absolute_error,
    r2_score,
    root_mean_squared_error
)
from sqlalchemy import create_engine

# 1. Definir rutas
BASE_DIR = Path(__file__).resolve().parent.parent
DB_DIR = BASE_DIR / "data" / "database"
DB_PATH = DB_DIR / "clima_argentina.db"

# 2. Conectar con SQLite y leer los datos
engine = create_engine(f"sqlite:///{DB_PATH}")

query = """
SELECT *
FROM clima_historico
ORDER BY ciudad_solicitada, fecha
"""

df = pd.read_sql(query, engine)
engine.dispose()

print("Datos leídos desde SQLite:", len(df))

# 3. Preparar las fechas
df["fecha"] = pd.to_datetime(df["fecha"])
df = df.sort_values(
    ["ciudad_solicitada", "fecha"]
).reset_index(drop=True)

# 4. Crear el target: temperatura máxima del día siguiente
df["target_temp_max"] = (
    df.groupby("ciudad_solicitada")["temp_max"].shift(-1)
)

# 5. Crear variables históricas de los últimos dos días
variables_lag = [
    "temp_promedio",
    "temp_max",
    "temp_min",
    "humedad_promedio",
    "precipitacion_mm",
    "viento_max_kph",
    "uv",
    "probabilidad_lluvia"
]

for variable in variables_lag:
    for desplazamiento in [1, 2]:
        nombre = f"{variable}_lag_{desplazamiento}"

        df[nombre] = (
            df.groupby("ciudad_solicitada")[variable]
            .shift(desplazamiento)
        )

# 6. Eliminar registros sin información histórica o target
columnas_lag = [
    f"{variable}_lag_{desplazamiento}"
    for variable in variables_lag
    for desplazamiento in [1, 2]
]

df_modelo = df.dropna(
    subset=columnas_lag + ["target_temp_max"]
).copy()

print("\nPreparación de datos finalizada.")
print("Registros originales:", len(df))
print("Registros para el modelo:", len(df_modelo))
print("Registros descartados:", len(df) - len(df_modelo))

print("\nRegistros por localidad:")
print(
    df_modelo.groupby("ciudad_solicitada").size()
)


# 7. Definir variables predictoras (X) y objetivo (y)

variables_actuales = [
    "temp_promedio",
    "temp_max",
    "temp_min",
    "humedad_promedio",
    "precipitacion_mm",
    "viento_max_kph",
    "uv",
    "probabilidad_lluvia"
]

variables_historicas = [
    f"{variable}_lag_{desplazamiento}"
    for variable in variables_lag
    for desplazamiento in [1, 2]
]

variables_numericas = variables_actuales + variables_historicas

variables_categoricas = ["ciudad_solicitada", "estacion"]

if "mes" not in variables_numericas:
    variables_numericas.append("mes")

X = df_modelo[variables_numericas + variables_categoricas]
y = df_modelo["target_temp_max"]

print("\nVariables predictoras:", X.shape[1])
print("Variable objetivo:", y.name)

# 8. Separar entrenamiento y prueba cronológicamente

fechas = sorted(df_modelo["fecha"].unique())

punto_corte = int(len(fechas) * 0.80)
fecha_corte = fechas[punto_corte]

train = df_modelo["fecha"] < fecha_corte
test = df_modelo["fecha"] >= fecha_corte

# Ordenar por fecha y localidad
train_df = df_modelo.loc[train].sort_values(
    ["fecha", "ciudad_solicitada"]
)

test_df = df_modelo.loc[test].sort_values(
    ["fecha", "ciudad_solicitada"]
)

X_train = train_df[variables_numericas + variables_categoricas]
X_test = test_df[variables_numericas + variables_categoricas]

y_train = train_df["target_temp_max"]
y_test = test_df["target_temp_max"]

print("\nSeparación cronológica:")
print("Fecha de corte:", fecha_corte)
print("Entrenamiento:", len(X_train))
print("Prueba:", len(X_test))

print("\nPeríodo de entrenamiento:")
print(train_df["fecha"].min(), "a", train_df["fecha"].max())

print("\nPeríodo de prueba:")
print(test_df["fecha"].min(), "a", test_df["fecha"].max())


# 9. Definir categorías posibles conocidas

ciudades = [
    "CABA",
    "Carilo",
    "Cordoba",
    "Mar del Plata",
    "Mendoza",
    "Pinamar"
]

estaciones = [
    "Verano",
    "Otoño",
    "Invierno",
    "Primavera"
]

# 10. Preprocesamiento de variables

preprocessor = ColumnTransformer(
    transformers=[
        (
            "num",
            StandardScaler(),
            variables_numericas
        ),
        (
            "cat",
            OneHotEncoder(
                categories=[ciudades, estaciones],
                handle_unknown="ignore",
                drop="first"
            ),
            variables_categoricas
        )
    ]
)

# Pipeline
pipeline = Pipeline(
    steps=[
        ("preprocessor", preprocessor),
        ("regressor", RandomForestRegressor(random_state=42))
    ]
)

# Grilla de hiperparámetros
param_grid = {
    "regressor__n_estimators": [50, 100, 200],
    "regressor__max_depth": [None, 10, 20],
    "regressor__min_samples_split": [2, 5]
}

# 11. Validación cruzada temporal agrupada por fecha

# Preparar los datos de entrenamiento
X_train_cv = X_train.reset_index(drop=True)
y_train_cv = y_train.reset_index(drop=True)
fechas_train = train_df["fecha"].reset_index(drop=True)

# Obtener fechas únicas
fechas_unicas = np.sort(fechas_train.unique())

# Dividir las fechas, no las filas
tscv = TimeSeriesSplit(n_splits=5)

cv_splits = []

for indices_train, indices_validacion in tscv.split(fechas_unicas):

    fechas_entrenamiento = fechas_unicas[indices_train]
    fechas_validacion = fechas_unicas[indices_validacion]

    filas_train = np.flatnonzero(
        fechas_train.isin(fechas_entrenamiento)
    )

    filas_validacion = np.flatnonzero(
        fechas_train.isin(fechas_validacion)
    )

    cv_splits.append((filas_train, filas_validacion))

print("\nCantidad de divisiones temporales:", len(cv_splits))

# GridSearchCV
grid_search = GridSearchCV(
    estimator=pipeline,
    param_grid=param_grid,
    cv=cv_splits,
    scoring="neg_root_mean_squared_error",
    n_jobs=-1,
    verbose=1
)

print("\nEntrenando Random Forest y buscando los mejores parámetros...")

grid_search.fit(X_train_cv, y_train_cv)

# 12. Evaluación en el conjunto de prueba

best_model = grid_search.best_estimator_

X_test_eval = X_test.reset_index(drop=True)
y_test_eval = y_test.reset_index(drop=True)

y_pred = best_model.predict(X_test_eval)

r2 = r2_score(y_test_eval, y_pred)
mae = mean_absolute_error(y_test_eval, y_pred)
rmse = root_mean_squared_error(y_test_eval, y_pred)

print("\n================================")
print("RESULTADOS DEL MODELO")
print("================================")

print("Mejores hiperparámetros:")
print(grid_search.best_params_)

print(f"\nR²:   {r2:.4f}")
print(f"MAE:  {mae:.4f} °C")
print(f"RMSE: {rmse:.4f} °C")

# 13. Guardar el modelo entrenado

MODEL_DIR = BASE_DIR / "models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)

MODEL_PATH = MODEL_DIR / "modelo_temp_max.joblib"

joblib.dump(best_model, MODEL_PATH)

print("\nModelo guardado en:")
print(MODEL_PATH)

# 14. Exportar métricas

REPORT_DIR = BASE_DIR / "reports"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

metricas = pd.DataFrame([{
    "modelo": "RandomForestRegressor",
    "r2": r2,
    "mae": mae,
    "rmse": rmse,
    "mejores_parametros": str(grid_search.best_params_),
    "registros_entrenamiento": len(X_train_cv),
    "registros_prueba": len(X_test_eval)
}])

METRICS_PATH = REPORT_DIR / "metricas_modelo.csv"

metricas.to_csv(METRICS_PATH, index=False)

print("\nMétricas exportadas en:")
print(METRICS_PATH)

print("\nEntrenamiento finalizado correctamente.")
