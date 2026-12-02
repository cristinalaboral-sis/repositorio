
import os
import time
import requests
import pandas as pd

from pathlib import Path
from datetime import date, timedelta
from dotenv import load_dotenv

# 1. Credenciales
ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

API_KEY = os.getenv("WEATHERAPI_KEY", "").strip()

if not API_KEY:
    raise ValueError("Falta WEATHERAPI_KEY en .env")

# 2. Archivo existente
archivo = ROOT_DIR / "data" / "raw" / "clima_historico_weatherapi.csv"

df = pd.read_csv(archivo, parse_dates=["fecha"])

# 3. Fechas faltantes de Mar del Plata
ciudad = "Mar del Plata"
coords = "-38.0055,-57.5426"

fechas = [
    date(2026, 11, 22) + timedelta(days=i)
    for i in range(9)
]

registros_nuevos = []

URL = "https://api.weatherapi.com/v1/history.json"

# 4. Consultar cada fecha individualmente
for fecha in fechas:

    fecha_txt = fecha.strftime("%Y-%m-%d")

    params = {
        "key": API_KEY,
        "q": coords,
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

            elemento = datos["forecast"]["forecastday"][0]
            dia = elemento["day"]

            registros_nuevos.append({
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
            })

            print(f"Recuperado: {fecha_txt}")
            break

        except requests.exceptions.RequestException as e:
            print(f"Intento {intento + 1} fallido: {fecha_txt}")
            print(e)

            if intento < 2:
                time.sleep(3)

    time.sleep(1)

# 5. Incorporar registros nuevos
if registros_nuevos:

    df_nuevos = pd.DataFrame(registros_nuevos)
    df_final = pd.concat([df, df_nuevos], ignore_index=True)

    df_final["fecha"] = pd.to_datetime(df_final["fecha"])

    df_final = df_final.drop_duplicates(
        subset=["ciudad_solicitada", "fecha"]
    )

    df_final = df_final.sort_values(
        ["ciudad_solicitada", "fecha"]
    )

    df_final.to_csv(
        archivo,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nRegistros recuperados:", len(registros_nuevos))
    print("Total actualizado:", len(df_final))

else:
    print("No se recuperaron registros nuevos.")
