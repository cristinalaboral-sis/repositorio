

import os
import time
import requests
import pandas as pd

from pathlib import Path
from datetime import date
from dotenv import load_dotenv


# 1. Configuración
ROOT_DIR = Path(__file__).resolve().parents[1]
ARCHIVO = ROOT_DIR / "data" / "raw" / "clima_historico_weatherapi.csv"
URL = "https://api.weatherapi.com/v1/history.json"

# Coordenadas de las localidades del proyecto
LOCALIDADES = {
    "CABA": "-34.6037,-58.3816",
    "Carilo": "-37.1667,-56.9",
    "Cordoba": "-31.4201,-64.1888",
    "Mar del Plata": "-38.0055,-57.5426",
    "Mendoza": "-32.8895,-68.8458",
    "Pinamar": "-37.1079,-56.8614"
}


def cargar_api_key():
    """Carga y valida la clave de acceso a WeatherAPI."""
    load_dotenv(ROOT_DIR / ".env")

    api_key = os.getenv("WEATHERAPI_KEY", "").strip()

    if not api_key:
        raise ValueError("Falta WEATHERAPI_KEY en el archivo .env")

    return api_key


def cargar_datos():
    """Lee y valida el archivo histórico."""
    if not ARCHIVO.exists():
        raise FileNotFoundError(f"No se encontró el archivo: {ARCHIVO}")

    df = pd.read_csv(ARCHIVO, parse_dates=["fecha"])

    if df.empty:
        raise ValueError("El archivo histórico no contiene registros.")

    columnas = {"fecha", "ciudad_solicitada"}

    faltantes = columnas - set(df.columns)

    if faltantes:
        raise ValueError(f"Faltan columnas requeridas: {faltantes}")

    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce")

    if df["fecha"].isna().any():
        raise ValueError("Hay fechas vacías o inválidas en el archivo.")

    df["ciudad_solicitada"] = (
        df["ciudad_solicitada"].astype(str).str.strip()
    )

    return df


def detectar_fechas_faltantes(df):
    """Detecta automáticamente los días faltantes por localidad."""
    fecha_inicio = df["fecha"].min().date()
    fecha_fin = df["fecha"].max().date()

    periodo = pd.date_range(
        start=fecha_inicio,
        end=fecha_fin,
        freq="D"
    ).date

    faltantes_por_localidad = {}

    localidades_presentes = df["ciudad_solicitada"].dropna().unique()

    for ciudad in localidades_presentes:

        if ciudad not in LOCALIDADES:
            print(f"Localidad sin coordenadas configuradas: {ciudad}")
            continue

        fechas_existentes = set(
            df.loc[
                df["ciudad_solicitada"] == ciudad,
                "fecha"
            ].dt.date
        )

        fechas_faltantes = [
            fecha for fecha in periodo
            if fecha not in fechas_existentes
        ]

        if fechas_faltantes:
            faltantes_por_localidad[ciudad] = fechas_faltantes

    return faltantes_por_localidad


def consultar_fecha(ciudad, coordenadas, fecha, api_key):
    """Consulta WeatherAPI y devuelve el registro recuperado."""
    fecha_txt = fecha.strftime("%Y-%m-%d")

    params = {
        "key": api_key,
        "q": coordenadas,
        "dt": fecha_txt,
        "lang": "es"
    }

    for intento in range(3):

        try:
            respuesta = requests.get(
                URL,
                params=params,
                timeout=45
            )

            respuesta.raise_for_status()
            datos = respuesta.json()

            if "error" in datos:
                raise ValueError(datos["error"].get("message", "Error de WeatherAPI"))

            elemento = datos["forecast"]["forecastday"][0]
            dia = elemento["day"]

            registro = {
                "ciudad_solicitada": ciudad,
                "ciudad_api": datos["location"]["name"],
                "region_api": datos["location"]["region"],
                "pais_api": datos["location"]["country"],
                "latitud": datos["location"]["lat"],
                "longitud": datos["location"]["lon"],
                "fecha": elemento["date"],
                "temp_promedio": dia.get("avgtemp_c"),
                "temp_max": dia.get("maxtemp_c"),
                "temp_min": dia.get("mintemp_c"),
                "humedad_promedio": dia.get("avghumidity"),
                "precipitacion_mm": dia.get("totalprecip_mm"),
                "viento_max_kph": dia.get("maxwind_kph"),
                "uv": dia.get("uv"),
                "probabilidad_lluvia": dia.get("daily_chance_of_rain")
            }

            print(f"Recuperado: {ciudad} - {fecha_txt}")
            return registro

        except (
            requests.exceptions.RequestException,
            KeyError,
            IndexError,
            TypeError,
            ValueError
        ) as error:

            print(
                f"Intento {intento + 1} fallido: "
                f"{ciudad} - {fecha_txt}"
            )
            print(error)

            if intento < 2:
                time.sleep(3)

    print(f"No se pudo recuperar: {ciudad} - {fecha_txt}")
    return None


def recuperar_registros(faltantes_por_localidad, api_key):
    """Recupera los registros faltantes mediante la API."""
    registros_nuevos = []

    for ciudad, fechas in faltantes_por_localidad.items():

        coordenadas = LOCALIDADES[ciudad]

        print(f"\nConsultando {ciudad}: {len(fechas)} fechas faltantes")

        for fecha in fechas:

            registro = consultar_fecha(
                ciudad,
                coordenadas,
                fecha,
                api_key
            )

            if registro is not None:
                registros_nuevos.append(registro)

            time.sleep(1)

    return registros_nuevos


def actualizar_archivo(df, registros_nuevos):
    """Incorpora los registros y evita duplicados."""
    if not registros_nuevos:
        print("\nNo se recuperaron registros nuevos.")
        return

    df_nuevos = pd.DataFrame(registros_nuevos)

    df_final = pd.concat(
        [df, df_nuevos],
        ignore_index=True
    )

    df_final["fecha"] = pd.to_datetime(df_final["fecha"])

    df_final = df_final.drop_duplicates(
        subset=["ciudad_solicitada", "fecha"]
    )

    df_final = df_final.sort_values(
        ["ciudad_solicitada", "fecha"]
    )

    df_final.to_csv(
        ARCHIVO,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nActualización finalizada.")
    print("Registros recuperados:", len(registros_nuevos))
    print("Total actualizado:", len(df_final))


def main():
    """Coordina la recuperación de fechas faltantes."""
    print("Iniciando detección de registros faltantes...")

    api_key = cargar_api_key()
    df = cargar_datos()

    print("Registros existentes:", len(df))

    faltantes = detectar_fechas_faltantes(df)

    if not faltantes:
        print("\nNo se detectaron fechas faltantes.")
        return

    total_faltantes = sum(
        len(fechas) for fechas in faltantes.values()
    )

    print("\nFechas faltantes detectadas:")

    for ciudad, fechas in faltantes.items():
        print(f"{ciudad}: {len(fechas)}")

    print("Total de fechas pendientes:", total_faltantes)

    registros_nuevos = recuperar_registros(
        faltantes,
        api_key
    )

    actualizar_archivo(df, registros_nuevos)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nError durante la recuperación: {error}")
        raise
pyth