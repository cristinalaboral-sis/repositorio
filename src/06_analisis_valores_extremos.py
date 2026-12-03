

import pandas as pd
from pathlib import Path


# 1. Configuración
ROOT_DIR = Path(__file__).resolve().parents[1]

ARCHIVO = (
    ROOT_DIR
    / "data"
    / "raw"
    / "clima_historico_weatherapi.csv"
)

VARIABLES = [
    "temp_promedio",
    "temp_max",
    "temp_min",
    "humedad_promedio",
    "precipitacion_mm",
    "viento_max_kph",
    "uv",
    "probabilidad_lluvia"
]

FACTOR_IQR = 1.5


def cargar_datos():
    """Lee y valida el archivo histórico."""

    if not ARCHIVO.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {ARCHIVO}"
        )

    df = pd.read_csv(ARCHIVO, parse_dates=["fecha"])

    if df.empty:
        raise ValueError("El archivo no contiene registros.")

    columnas_requeridas = {"ciudad_solicitada", *VARIABLES}
    faltantes = columnas_requeridas - set(df.columns)

    if faltantes:
        raise ValueError(
            f"Faltan columnas requeridas: {faltantes}"
        )

    for columna in VARIABLES:
        if not pd.api.types.is_numeric_dtype(df[columna]):
            raise TypeError(
                f"La columna {columna} debe ser numérica."
            )

        if df[columna].notna().sum() == 0:
            raise ValueError(
                f"La columna {columna} no contiene datos válidos."
            )

    return df


def calcular_extremos(serie):
    """Calcula los límites IQR e identifica valores extremos."""

    datos_validos = serie.dropna()

    q1 = datos_validos.quantile(0.25)
    q3 = datos_validos.quantile(0.75)

    iqr = q3 - q1

    limite_inferior = q1 - FACTOR_IQR * iqr
    limite_superior = q3 + FACTOR_IQR * iqr

    extremos = (
        (serie < limite_inferior) |
        (serie > limite_superior)
    )

    return {
        "Q1": q1,
        "Q3": q3,
        "IQR": iqr,
        "limite_inferior": limite_inferior,
        "limite_superior": limite_superior,
        "extremos": extremos
    }


def analizar_variables(df):
    """Calcula los valores extremos de cada variable."""

    resultados = []
    mascaras_extremos = {}

    for columna in VARIABLES:

        analisis = calcular_extremos(df[columna])

        cantidad = analisis["extremos"].sum()
        porcentaje = cantidad / len(df) * 100

        resultados.append({
            "Variable": columna,
            "Q1": round(analisis["Q1"], 2),
            "Q3": round(analisis["Q3"], 2),
            "IQR": round(analisis["IQR"], 2),
            "Límite inferior": round(
                analisis["limite_inferior"], 2
            ),
            "Límite superior": round(
                analisis["limite_superior"], 2
            ),
            "Valores extremos": cantidad,
            "Porcentaje (%)": round(porcentaje, 2)
        })

        mascaras_extremos[columna] = analisis["extremos"]

    return pd.DataFrame(resultados), mascaras_extremos


def mostrar_resultados(tabla):
    """Muestra la tabla general del análisis IQR."""

    print("\nRESULTADOS DEL ANÁLISIS IQR")
    print(tabla.to_string(index=False))


def analizar_por_localidad(df, mascaras_extremos):
    """Muestra la cantidad de valores extremos por localidad."""

    print("\nVALORES EXTREMOS POR LOCALIDAD")

    for columna in VARIABLES:

        extremos = df.loc[
            mascaras_extremos[columna],
            ["ciudad_solicitada", columna]
        ]

        print(f"\nVariable: {columna}")

        if extremos.empty:
            print("No se detectaron valores extremos.")
        else:
            distribucion = (
                extremos.groupby("ciudad_solicitada")
                .size()
            )

            print(distribucion.to_string())


def main():
    """Ejecuta el análisis de valores extremos."""

    print("=" * 65)
    print("ANÁLISIS DE VALORES EXTREMOS - DATOS CLIMÁTICOS")
    print("=" * 65)

    df = cargar_datos()

    print(f"\nRegistros analizados: {len(df)}")
    print(f"Variables analizadas: {len(VARIABLES)}")
    print(f"Factor IQR: {FACTOR_IQR}")

    tabla, mascaras_extremos = analizar_variables(df)

    mostrar_resultados(tabla)
    analizar_por_localidad(df, mascaras_extremos)

    print("\n" + "=" * 65)
    print("FIN DEL ANÁLISIS")
    print("No se modificó el archivo original.")
    print("=" * 65)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nError durante el análisis: {error}")
        raise
