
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
    mean_absolute_error,
    r2_score,
    root_mean_squared_error
)
from sqlalchemy import create_engine


# ==========================================
# 1. CONFIGURACIÓN DE RUTAS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

DB_DIR = BASE_DIR / "data" / "database"
DB_PATH = DB_DIR / "clima_argentina.db"

MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "modelo_temp_max.joblib"

REPORT_DIR = BASE_DIR / "reports"
METRICS_PATH = REPORT_DIR / "metricas_modelo.csv"


# ==========================================
# 2. VARIABLES DEL MODELO
# ==========================================

VARIABLES_LAG = [
    "temp_promedio",
    "temp_max",
    "temp_min",
    "humedad_promedio",
    "precipitacion_mm",
    "viento_max_kph",
    "uv",
    "probabilidad_lluvia"
]

VARIABLES_ACTUALES = [
    "temp_promedio",
    "temp_max",
    "temp_min",
    "humedad_promedio",
    "precipitacion_mm",
    "viento_max_kph",
    "uv",
    "probabilidad_lluvia"
]

CIUDADES = [
    "CABA",
    "Carilo",
    "Cordoba",
    "Mar del Plata",
    "Mendoza",
    "Pinamar"
]

ESTACIONES = [
    "Verano",
    "Otoño",
    "Invierno",
    "Primavera"
]


# ==========================================
# 3. CARGA DE DATOS
# ==========================================

def cargar_datos():

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró la base de datos: {DB_PATH}"
        )

    engine = create_engine(f"sqlite:///{DB_PATH}")

    try:
        query = """
        SELECT *
        FROM clima_historico
        ORDER BY ciudad_solicitada, fecha
        """

        df = pd.read_sql(query, engine)

    finally:
        engine.dispose()

    if df.empty:
        raise ValueError("La tabla clima_historico está vacía.")

    print("Datos leídos desde SQLite:", len(df))

    return df


# ==========================================
# 4. PREPARACIÓN DE LOS DATOS
# ==========================================

def preparar_datos(df):

    df = df.copy()

    df["fecha"] = pd.to_datetime(df["fecha"])

    df = df.sort_values(
        ["ciudad_solicitada", "fecha"]
    ).reset_index(drop=True)

    # Crear variable objetivo: temperatura máxima del día siguiente

    df["target_temp_max"] = (
        df.groupby("ciudad_solicitada")["temp_max"].shift(-1)
    )

    # Crear variables históricas de los últimos dos días

    for variable in VARIABLES_LAG:

        for desplazamiento in [1, 2]:

            nombre = f"{variable}_lag_{desplazamiento}"

            df[nombre] = (
                df.groupby("ciudad_solicitada")[variable]
                .shift(desplazamiento)
            )

    columnas_lag = [
        f"{variable}_lag_{desplazamiento}"
        for variable in VARIABLES_LAG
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
    print(df_modelo.groupby("ciudad_solicitada").size())

    if df_modelo.empty:
        raise ValueError("No hay registros suficientes para entrenar.")

    return df_modelo


# ==========================================
# 5. DEFINICIÓN DE VARIABLES
# ==========================================

def definir_variables(df_modelo):

    variables_historicas = [
        f"{variable}_lag_{desplazamiento}"
        for variable in VARIABLES_LAG
        for desplazamiento in [1, 2]
    ]

    variables_numericas = (
        VARIABLES_ACTUALES + variables_historicas
    )

    variables_categoricas = [
        "ciudad_solicitada",
        "estacion"
    ]

    if "mes" not in variables_numericas:
        variables_numericas.append("mes")

    X = df_modelo[
        variables_numericas + variables_categoricas
    ]

    y = df_modelo["target_temp_max"]

    print("\nVariables predictoras:", X.shape[1])
    print("Variable objetivo:", y.name)

    return X, y, variables_numericas, variables_categoricas


# ==========================================
# 6. SEPARACIÓN CRONOLÓGICA
# ==========================================

def separar_datos(df_modelo, variables_numericas, variables_categoricas):

    fechas = sorted(df_modelo["fecha"].unique())

    punto_corte = int(len(fechas) * 0.80)
    fecha_corte = fechas[punto_corte]

    train = df_modelo["fecha"] < fecha_corte
    test = df_modelo["fecha"] >= fecha_corte

    train_df = df_modelo.loc[train].sort_values(
        ["fecha", "ciudad_solicitada"]
    )

    test_df = df_modelo.loc[test].sort_values(
        ["fecha", "ciudad_solicitada"]
    )

    columnas = variables_numericas + variables_categoricas

    X_train = train_df[columnas]
    X_test = test_df[columnas]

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

    return X_train, X_test, y_train, y_test, train_df


# ==========================================
# 7. CREACIÓN DEL PIPELINE
# ==========================================

def crear_pipeline(variables_numericas, variables_categoricas):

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
                    categories=[CIUDADES, ESTACIONES],
                    handle_unknown="ignore",
                    drop="first"
                ),
                variables_categoricas
            )
        ]
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("regressor", RandomForestRegressor(random_state=42))
        ]
    )

    return pipeline


# ==========================================
# 8. VALIDACIÓN CRUZADA TEMPORAL
# ==========================================

def crear_validacion_temporal(X_train, y_train, train_df):

    X_train_cv = X_train.reset_index(drop=True)
    y_train_cv = y_train.reset_index(drop=True)

    fechas_train = train_df["fecha"].reset_index(drop=True)

    fechas_unicas = np.sort(fechas_train.unique())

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

    return X_train_cv, y_train_cv, cv_splits


# ==========================================
# 9. ENTRENAMIENTO DEL MODELO
# ==========================================

def entrenar_modelo(pipeline, X_train_cv, y_train_cv, cv_splits):

    param_grid = {
        "regressor__n_estimators": [50, 100, 200],
        "regressor__max_depth": [None, 10, 20],
        "regressor__min_samples_split": [2, 5]
    }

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

    return grid_search


# ==========================================
# 10. EVALUACIÓN DEL MODELO
# ==========================================

def evaluar_modelo(best_model, X_test, y_test):

    X_test_eval = X_test.reset_index(drop=True)
    y_test_eval = y_test.reset_index(drop=True)

    y_pred = best_model.predict(X_test_eval)

    r2 = r2_score(y_test_eval, y_pred)
    mae = mean_absolute_error(y_test_eval, y_pred)
    rmse = root_mean_squared_error(y_test_eval, y_pred)

    print("\n================================")
    print("RESULTADOS DEL MODELO")
    print("================================")

    print(f"\nR²:   {r2:.4f}")
    print(f"MAE:  {mae:.4f} °C")
    print(f"RMSE: {rmse:.4f} °C")

    return {
        "r2": r2,
        "mae": mae,
        "rmse": rmse,
        "registros_prueba": len(X_test_eval)
    }


# ==========================================
# 11. GUARDADO DE RESULTADOS
# ==========================================

def guardar_resultados(best_model, grid_search, metricas, registros_entrenamiento):

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    joblib.dump(best_model, MODEL_PATH)

    print("\nModelo guardado en:")
    print(MODEL_PATH)

    reporte = pd.DataFrame([{
        "modelo": "RandomForestRegressor",
        "r2": metricas["r2"],
        "mae": metricas["mae"],
        "rmse": metricas["rmse"],
        "mejores_parametros": str(grid_search.best_params_),
        "registros_entrenamiento": registros_entrenamiento,
        "registros_prueba": metricas["registros_prueba"]
    }])

    reporte.to_csv(METRICS_PATH, index=False)

    print("\nMétricas exportadas en:")
    print(METRICS_PATH)


# ==========================================
# 12. FUNCIÓN PRINCIPAL
# ==========================================

def main():

    # Cargar datos
    df = cargar_datos()

    # Preparar datos
    df_modelo = preparar_datos(df)

    # Definir variables
    X, y, variables_numericas, variables_categoricas = (
        definir_variables(df_modelo)
    )

    # Separar entrenamiento y prueba
    X_train, X_test, y_train, y_test, train_df = separar_datos(
        df_modelo,
        variables_numericas,
        variables_categoricas
    )

    # Crear pipeline
    pipeline = crear_pipeline(
        variables_numericas,
        variables_categoricas
    )

    # Crear validación temporal
    X_train_cv, y_train_cv, cv_splits = crear_validacion_temporal(
        X_train,
        y_train,
        train_df
    )

    # Entrenar modelo
    grid_search = entrenar_modelo(
        pipeline,
        X_train_cv,
        y_train_cv,
        cv_splits
    )

    best_model = grid_search.best_estimator_

    print("\nMejores hiperparámetros:")
    print(grid_search.best_params_)

    # Evaluar modelo
    metricas = evaluar_modelo(
        best_model,
        X_test,
        y_test
    )

    # Guardar resultados
    guardar_resultados(
        best_model,
        grid_search,
        metricas,
        len(X_train_cv)
    )

    print("\nEntrenamiento finalizado correctamente.")


# ==========================================
# 13. PUNTO DE ENTRADA
# ==========================================

if __name__ == "__main__":
    main()
