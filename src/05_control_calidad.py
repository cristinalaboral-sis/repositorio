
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


def cargar_datos():
    """Lee y valida el archivo original sin modificarlo."""

    if not ARCHIVO.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {ARCHIVO}"
        )

    df = pd.read_csv(ARCHIVO)

    if df.empty:
        raise ValueError("El archivo no contiene registros.")

    columnas_requeridas = {
        "fecha",
        "ciudad_solicitada"
    }

    faltantes = columnas_requeridas - set(df.columns)

    if faltantes:
        raise ValueError(
            f"Faltan columnas requeridas: {faltantes}"
        )

    df["fecha"] = pd.to_datetime(
        df["fecha"],
        errors="coerce"
    )

    return df


def mostrar_dimensiones(df):
    """Muestra la cantidad de registros y columnas."""

    print("\n1. DIMENSIONES DEL DATASET")
    print(f"Cantidad de registros: {df.shape[0]}")
    print(f"Cantidad de columnas: {df.shape[1]}")


def revisar_tipos(df):
    """Muestra los tipos de datos."""

    print("\n2. TIPOS DE DATOS")
    print(df.dtypes)


def revisar_faltantes(df):
    """Calcula la cantidad y porcentaje de valores faltantes."""

    print("\n3. VALORES FALTANTES")

    faltantes = pd.DataFrame({
        "Cantidad": df.isnull().sum(),
        "Porcentaje": (
            df.isnull().mean() * 100
        ).round(2)
    })

    print(faltantes)


def revisar_duplicados(df):
    """Identifica filas duplicadas y claves repetidas."""

    print("\n4. REGISTROS DUPLICADOS")

    duplicados = df.duplicated().sum()

    duplicados_clave = df.duplicated(
        subset=["ciudad_solicitada", "fecha"]
    ).sum()

    print(
        f"Filas completamente duplicadas: {duplicados}"
    )

    print(
        f"Duplicados por localidad y fecha: {duplicados_clave}"
    )


def revisar_variables_numericas(df):
    """Muestra estadísticas de las variables numéricas."""

    print("\n5. RESUMEN DE VARIABLES NUMÉRICAS")

    columnas_numericas = df.select_dtypes(
        include="number"
    )

    if columnas_numericas.empty:
        print("No se encontraron variables numéricas.")
        return

    print(columnas_numericas.describe().round(2))


def revisar_inconsistencias(df):
    """Controla posibles valores fuera de los rangos esperados."""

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

        print(
            "Humedad fuera del rango 0-100:",
            humedad_invalida
        )

    if "precipitacion_mm" in df.columns:

        precipitacion_invalida = (
            df["precipitacion_mm"] < 0
        ).sum()

        print(
            "Precipitación negativa:",
            precipitacion_invalida
        )

    if "uv" in df.columns:

        uv_invalido = (
            df["uv"] < 0
        ).sum()

        print(
            "Índice UV negativo:",
            uv_invalido
        )

    if "probabilidad_lluvia" in df.columns:

        lluvia_invalida = (
            (df["probabilidad_lluvia"] < 0) |
            (df["probabilidad_lluvia"] > 100)
        ).sum()

        print(
            "Probabilidad de lluvia fuera de 0-100:",
            lluvia_invalida
        )


def revisar_fechas(df):
    """Revisa la validez y el período de las fechas."""

    print("\n7. REVISIÓN DE FECHAS")

    fechas_invalidas = df["fecha"].isna().sum()

    print("Fechas no reconocidas:", fechas_invalidas)

    print("Fecha inicial:", df["fecha"].min())
    print("Fecha final:", df["fecha"].max())


def main():
    """Ejecuta el control de calidad completo."""

    print("=" * 60)
    print("CONTROL DE CALIDAD - DATOS CLIMÁTICOS")
    print("=" * 60)

    df = cargar_datos()

    mostrar_dimensiones(df)
    revisar_tipos(df)
    revisar_faltantes(df)
    revisar_duplicados(df)
    revisar_variables_numericas(df)
    revisar_inconsistencias(df)
    revisar_fechas(df)

    print("\n" + "=" * 60)
    print("FIN DEL CONTROL DE CALIDAD")
    print("El archivo original no fue modificado.")
    print("=" * 60)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nError durante el control de calidad: {error}")
        raise
