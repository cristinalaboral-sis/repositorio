
import joblib
import pandas as pd

from pathlib import Path
from sqlalchemy import create_engine, text

from sklearn.metrics import (
    mean_absolute_error,
    r2_score,
    root_mean_squared_error
)


# 1. Configuración
BASE_DIR = Path(__file__).resolve().parents[1]

DB_PATH = BASE_DIR / "data" / "database" / "clima_argentina.db"
MODEL_PATH = BASE_DIR / "models" / "modelo_temp_max.joblib"
REPORTS_DIR = BASE_DIR / "reports"

NOMBRE_TABLA = "clima_historico"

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

DESPLAZAMIENTOS = [1, 2]


def validar_archivos():
    """Comprueba que existan la base de datos y el modelo."""

    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró la base de datos: {DB_PATH}"
        )

    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"No se encontró el modelo: {MODEL_PATH}. "
            "Ejecutá train.py primero."
        )


def cargar_modelo():
    """Carga el modelo previamente entrenado."""

    modelo = joblib.load(MODEL_PATH)

    print("Modelo cargado exitosamente desde:", MODEL_PATH)

    return modelo


def cargar_datos():
    """Lee los registros desde SQLite."""

    engine = create_engine(f"sqlite:///{DB_PATH}")

    try:
        with engine.connect() as conexion:

            tabla = conexion.execute(
                text("""
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table'
                    AND name = :nombre
                """),
                {"nombre": NOMBRE_TABLA}
            ).scalar_one_or_none()

            if tabla is None:
                raise ValueError(
                    f"No existe la tabla {NOMBRE_TABLA}."
                )

            query = text("""
                SELECT *
                FROM clima_historico
                ORDER BY ciudad_solicitada, fecha
            """)

            df = pd.read_sql_query(query, conexion)

    finally:
        engine.dispose()

    if df.empty:
        raise ValueError(
            "La base de datos no contiene registros."
        )

    columnas_requeridas = {
        "fecha",
        "ciudad_solicitada",
        "temp_promedio",
        "temp_max",
        "temp_min",
        "humedad_promedio",
        "precipitacion_mm",
        "viento_max_kph",
        "uv",
        "probabilidad_lluvia",
        "mes",
        "estacion"
    }

    faltantes = columnas_requeridas - set(df.columns)

    if faltantes:
        raise ValueError(
            f"Faltan columnas necesarias: {faltantes}"
        )

    print("Datos leídos desde SQLite:", len(df))

    return df


def preparar_datos(df):
    """Genera el objetivo y las variables históricas."""

    df = df.copy()

    df["fecha"] = pd.to_datetime(
        df["fecha"],
        errors="coerce"
    )

    if df["fecha"].isna().any():
        raise ValueError(
            "Hay fechas inválidas en la base de datos."
        )

    df = df.sort_values(
        ["ciudad_solicitada", "fecha"]
    ).reset_index(drop=True)

    # Temperatura máxima del día siguiente
    df["target_temp_max"] = (
        df.groupby("ciudad_solicitada")["temp_max"].shift(-1)
    )

    # Variables históricas
    for variable in VARIABLES_LAG:

        for desplazamiento in DESPLAZAMIENTOS:

            nombre = f"{variable}_lag_{desplazamiento}"

            df[nombre] = (
                df.groupby("ciudad_solicitada")[variable]
                .shift(desplazamiento)
            )

    columnas_lag = [
        f"{variable}_lag_{desplazamiento}"
        for variable in VARIABLES_LAG
        for desplazamiento in DESPLAZAMIENTOS
    ]

    df_modelo = df.dropna(
        subset=columnas_lag + ["target_temp_max"]
    ).copy()

    if df_modelo.empty:
        raise ValueError(
            "No hay registros suficientes para generar el modelo."
        )

    print("\nPreparación de datos finalizada.")
    print("Registros originales:", len(df))
    print("Registros para evaluación:", len(df_modelo))
    print("Registros descartados:", len(df) - len(df_modelo))

    return df_modelo, columnas_lag


def separar_test(df_modelo):
    """Obtiene el conjunto de prueba con el corte cronológico del 80 %."""

    fechas = sorted(df_modelo["fecha"].unique())

    if len(fechas) < 2:
        raise ValueError(
            "No hay suficientes fechas para separar entrenamiento y prueba."
        )

    punto_corte = int(len(fechas) * 0.80)

    if punto_corte >= len(fechas):
        raise ValueError(
            "No se pudo determinar una fecha de corte válida."
        )

    fecha_corte = fechas[punto_corte]

    test_df = df_modelo.loc[
        df_modelo["fecha"] >= fecha_corte
    ].copy()

    if test_df.empty:
        raise ValueError(
            "El conjunto de prueba quedó vacío."
        )

    print("\nSeparación cronológica:")
    print("Fecha de corte:", fecha_corte)
    print("Registros de prueba:", len(test_df))

    return test_df


def calcular_metricas(y_real, y_estimado):
    """Calcula las métricas de evaluación."""

    return {
        "R2": r2_score(y_real, y_estimado),
        "MAE": mean_absolute_error(y_real, y_estimado),
        "RMSE": root_mean_squared_error(y_real, y_estimado)
    }


def evaluar_modelo(modelo, test_df, columnas_lag):
    """Compara Random Forest con el baseline de persistencia."""

    variables_actuales = VARIABLES_LAG

    variables_numericas = (
        variables_actuales + columnas_lag + ["mes"]
    )

    variables_categoricas = [
        "ciudad_solicitada",
        "estacion"
    ]

    columnas_modelo = (
        variables_numericas + variables_categoricas
    )

    faltantes = set(columnas_modelo) - set(test_df.columns)

    if faltantes:
        raise ValueError(
            f"Faltan variables para realizar predicciones: {faltantes}"
        )

    X_test = test_df[columnas_modelo]
    y_test = test_df["target_temp_max"]

    if X_test.empty or y_test.isna().any():
        raise ValueError(
            "El conjunto de evaluación contiene datos inválidos."
        )

    test_df = test_df.copy()

    test_df["pred_rf"] = modelo.predict(X_test)

    # Baseline: temperatura máxima del día actual
    test_df["pred_baseline"] = test_df["temp_max"]

    # Comparación general
    metricas_rf = calcular_metricas(
        y_test,
        test_df["pred_rf"]
    )

    metricas_base = calcular_metricas(
        y_test,
        test_df["pred_baseline"]
    )

    comparacion_general = pd.DataFrame([
        {
            "Modelo": "Random Forest Optimizado",
            **metricas_rf
        },
        {
            "Modelo": "Baseline (Persistencia / Temp Hoy)",
            **metricas_base
        }
    ])

    print("\n=======================================================")
    print("1. COMPARACIÓN GENERAL (RANDOM FOREST VS BASELINE)")
    print("=======================================================")

    print(
        comparacion_general.to_string(index=False)
    )

    return test_df, comparacion_general


def evaluar_por_localidad(test_df):
    """Calcula las métricas de cada localidad."""

    metricas_por_ciudad = []

    for ciudad, grupo in test_df.groupby("ciudad_solicitada"):

        m_rf = calcular_metricas(
            grupo["target_temp_max"],
            grupo["pred_rf"]
        )

        m_base = calcular_metricas(
            grupo["target_temp_max"],
            grupo["pred_baseline"]
        )

        if m_base["MAE"] > 0:
            mejora = (
                (m_base["MAE"] - m_rf["MAE"])
                / m_base["MAE"]
            ) * 100
        else:
            mejora = float("nan")

        metricas_por_ciudad.append({
            "Localidad": ciudad,
            "Registros Test": len(grupo),
            "R2 RF": round(m_rf["R2"], 4),
            "MAE RF (°C)": round(m_rf["MAE"], 4),
            "RMSE RF (°C)": round(m_rf["RMSE"], 4),
            "MAE Baseline (°C)": round(m_base["MAE"], 4),
            "Mejora MAE vs Base (%)": round(mejora, 2)
        })

    df_por_ciudad = pd.DataFrame(metricas_por_ciudad)

    if df_por_ciudad.empty:
        raise ValueError(
            "No se pudieron calcular métricas por localidad."
        )

    print("\n=======================================================")
    print("2. EVALUACIÓN DEL MODELO POR LOCALIDAD")
    print("=======================================================")

    print(df_por_ciudad.to_string(index=False))

    return df_por_ciudad


def guardar_reportes(comparacion_general, df_por_ciudad):
    """Guarda los resultados de la evaluación."""

    REPORTS_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    archivo_general = (
        REPORTS_DIR / "comparacion_baseline.csv"
    )

    archivo_localidades = (
        REPORTS_DIR / "evaluacion_por_localidad.csv"
    )

    comparacion_general.to_csv(
        archivo_general,
        index=False
    )

    df_por_ciudad.to_csv(
        archivo_localidades,
        index=False
    )

    for archivo in [archivo_general, archivo_localidades]:

        if not archivo.exists() or archivo.stat().st_size == 0:
            raise IOError(
                f"No se pudo verificar el reporte: {archivo}"
            )

    print("\nReportes guardados correctamente:")
    print(archivo_general)
    print(archivo_localidades)


def main():
    """Coordina la evaluación adicional del modelo."""

    print("=" * 60)
    print("EVALUACIÓN ADICIONAL DEL MODELO CLIMÁTICO")
    print("=" * 60)

    validar_archivos()

    modelo = cargar_modelo()

    df = cargar_datos()

    df_modelo, columnas_lag = preparar_datos(df)

    test_df = separar_test(df_modelo)

    test_df, comparacion_general = evaluar_modelo(
        modelo,
        test_df,
        columnas_lag
    )

    df_por_ciudad = evaluar_por_localidad(test_df)

    guardar_reportes(
        comparacion_general,
        df_por_ciudad
    )

    print("\nEvaluación adicional finalizada correctamente.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nError durante la evaluación: {error}")
        raise

