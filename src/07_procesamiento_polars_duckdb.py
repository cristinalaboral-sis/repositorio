
import polars as pl
import duckdb
from pathlib import Path


# ==========================================
# 1. CONFIGURACIÓN DE RUTAS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

ARCHIVO_ORIGINAL = RAW_DIR / "clima_historico_weatherapi.csv"

ARCHIVO_PARQUET = PROCESSED_DIR / "clima_procesado.parquet"
ARCHIVO_CSV = PROCESSED_DIR / "clima_procesado.csv"
ARCHIVO_RESUMEN = PROCESSED_DIR / "resumen_por_localidad.csv"


# ==========================================
# 2. VALIDACIÓN DE DATOS
# ==========================================

def validar_datos(df):

    columnas_requeridas = [
        "fecha",
        "ciudad_solicitada",
        "temp_max",
        "temp_min",
        "temp_promedio",
        "precipitacion_mm",
        "viento_max_kph"
    ]

    columnas_faltantes = [
        columna
        for columna in columnas_requeridas
        if columna not in df.columns
    ]

    if columnas_faltantes:
        raise ValueError(
            f"Faltan columnas necesarias: {columnas_faltantes}"
        )

    if df.is_empty():
        raise ValueError("El archivo no contiene registros.")

    # Verificar fechas válidas

    fechas_invalidas = df.select(
        pl.col("fecha").is_null().sum()
    ).item()

    if fechas_invalidas > 0:
        raise ValueError(
            f"Se encontraron {fechas_invalidas} fechas nulas."
        )

    # Verificar localidades

    ciudades_invalidas = df.select(
        pl.col("ciudad_solicitada").is_null().sum()
    ).item()

    if ciudades_invalidas > 0:
        raise ValueError(
            f"Se encontraron {ciudades_invalidas} localidades nulas."
        )

    # Verificar temperaturas necesarias para la transformación

    temperaturas_invalidas = df.select(
        (
            pl.col("temp_max").is_null()
            | pl.col("temp_min").is_null()
        ).sum()
    ).item()

    if temperaturas_invalidas > 0:
        raise ValueError(
            f"Se encontraron {temperaturas_invalidas} registros "
            "sin temperatura máxima o mínima."
        )

    print("Validación de datos: correcta.")


# ==========================================
# 3. LECTURA DE DATOS
# ==========================================

def leer_datos():

    if not ARCHIVO_ORIGINAL.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {ARCHIVO_ORIGINAL}"
        )

    print("Leyendo datos originales...")

    df = pl.read_csv(
        ARCHIVO_ORIGINAL,
        try_parse_dates=True
    )

    if df.is_empty():
        raise ValueError("El archivo CSV está vacío.")

    print(f"Registros originales: {df.height}")

    validar_datos(df)

    return df


# ==========================================
# 4. TRANSFORMACIÓN DE DATOS
# ==========================================

def transformar_datos(df):

    df = df.with_columns(
        pl.col("fecha").cast(pl.Date, strict=False)
    )

    # Comprobar que la conversión de fechas no haya generado nulos

    fechas_invalidas = df.select(
        pl.col("fecha").is_null().sum()
    ).item()

    if fechas_invalidas > 0:
        raise ValueError(
            f"No se pudieron interpretar {fechas_invalidas} fechas."
        )

    df = df.with_columns(
        pl.col("fecha").dt.year().alias("anio"),
        pl.col("fecha").dt.month().alias("mes"),
        (
            pl.col("temp_max") - pl.col("temp_min")
        ).round(2).alias("amplitud_termica")
    )

    # Estaciones del año para el hemisferio sur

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

    print("\nTransformación de datos finalizada.")

    return df


# ==========================================
# 5. PROCESAMIENTO CON DUCKDB
# ==========================================

def procesar_con_duckdb(df):

    conexion = duckdb.connect()

    try:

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

    finally:
        conexion.close()

    if df_procesado.is_empty():
        raise ValueError("El procesamiento no generó registros.")

    if resumen.is_empty():
        raise ValueError("No se pudo generar el resumen por localidad.")

    print("\nProcesamiento con DuckDB finalizado.")

    return df_procesado, resumen


# ==========================================
# 6. GUARDADO DE RESULTADOS
# ==========================================

def guardar_resultados(df_procesado, resumen):

    PROCESSED_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    df_procesado.write_parquet(ARCHIVO_PARQUET)

    df_procesado.write_csv(ARCHIVO_CSV)

    resumen.write_csv(ARCHIVO_RESUMEN)

    archivos_generados = [
        ARCHIVO_PARQUET,
        ARCHIVO_CSV,
        ARCHIVO_RESUMEN
    ]

    for archivo in archivos_generados:

        if not archivo.exists() or archivo.stat().st_size == 0:
            raise IOError(
                f"No se pudo generar correctamente: {archivo}"
            )

    print("\nArchivos guardados correctamente.")

    for archivo in archivos_generados:
        print(archivo.name)


# ==========================================
# 7. FUNCIÓN PRINCIPAL
# ==========================================

def main():

    print("Iniciando procesamiento...")

    # Leer datos originales
    df = leer_datos()

    # Transformar datos
    df = transformar_datos(df)

    # Procesar con DuckDB
    df_procesado, resumen = procesar_con_duckdb(df)

    # Guardar resultados
    guardar_resultados(df_procesado, resumen)

    # Mostrar resultados
    print("\n================================")
    print("PROCESAMIENTO FINALIZADO")
    print("================================")

    print(f"Registros procesados: {df_procesado.height}")
    print(f"Columnas finales: {df_procesado.width}")

    print("\nResumen por localidad:")
    print(resumen)

    print(f"\nArchivos guardados en: {PROCESSED_DIR}")


# ==========================================
# 8. PUNTO DE ENTRADA
# ==========================================

if __name__ == "__main__":

    try:
        main()

    except Exception as error:
        print(f"\nError durante el procesamiento: {error}")
        raise
