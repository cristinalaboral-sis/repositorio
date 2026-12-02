
import os
import requests
import pandas as pd

from pathlib import Path
from datetime import date, timedelta
from dotenv import load_dotenv

# --------------------------------------------------
# 1. Leer credenciales
# --------------------------------------------------

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

WEATHERAPI_KEY = os.getenv("WEATHERAPI_KEY", "").strip()

if not WEATHERAPI_KEY:
    raise ValueError("Falta WEATHERAPI_KEY en el archivo .env")

print("Credenciales leídas correctamente.")

# --------------------------------------------------
# 2. Configurar API y ubicaciones
# --------------------------------------------------

URL = "https://api.weatherapi.com/v1/history.json"

ubicaciones = {
    "CABA": "-34.6037,-58.3816",
    "Cordoba": "-31.4201,-64.1888",
    "Mendoza": "-32.8895,-68.8458",
    "Mar del Plata": "-38.0055,-57.5426",
    "Pinamar": "-37.1079,-56.8610",
    "Carilo": "-37.1667,-56.9000"
}

# Período histórico
fecha_inicio = date(2025, 1, 1)
fecha_fin = date.today() - timedelta(days=1)

print(f"Desde: {fecha_inicio}")
print(f"Hasta: {fecha_fin}")

# --------------------------------------------------
# 3. Consultar la API por períodos de hasta 30 días
# --------------------------------------------------

registros = []

for ciudad, coords in ubicaciones.items():

    print(f"\nConsultando: {ciudad}")

    inicio = fecha_inicio

    while inicio <= fecha_fin:

        # WeatherAPI admite hasta 30 días de diferencia
        fin = min(inicio + timedelta(days=29), fecha_fin)

        params = {
            "key": WEATHERAPI_KEY,
            "q": coords,
            "dt": inicio.strftime("%Y-%m-%d"),
            "end_dt": fin.strftime("%Y-%m-%d"),
            "lang": "es"
        }

        try:
            respuesta = requests.get(
                URL,
                params=params,
                timeout=30
            )

            respuesta.raise_for_status()
            datos = respuesta.json()

            dias = datos["forecast"]["forecastday"]

            for elemento in dias:

                dia = elemento["day"]

                registros.append({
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

            print(f"  Período descargado: {inicio} a {fin}")

        except requests.exceptions.HTTPError as e:
            print(f"  Error HTTP en {ciudad}: {e}")
            print("  Respuesta:", respuesta.text[:500])

        except requests.exceptions.RequestException as e:
            print(f"  Error de conexión en {ciudad}: {e}")

        except (KeyError, TypeError, ValueError) as e:
            print(f"  Error al procesar datos de {ciudad}: {e}")

        inicio = fin + timedelta(days=1)

# --------------------------------------------------
# 4. Crear DataFrame
# --------------------------------------------------

df_clima = pd.DataFrame(registros)

if df_clima.empty:
    raise ValueError("No se obtuvieron registros. Revisá la conexión y el plan.")

df_clima["fecha"] = pd.to_datetime(df_clima["fecha"])

df_clima = df_clima.drop_duplicates(
    subset=["ciudad_solicitada", "fecha"]
)

df_clima = df_clima.sort_values(
    ["ciudad_solicitada", "fecha"]
).reset_index(drop=True)

# --------------------------------------------------
# 5. Guardar archivo CSV
# --------------------------------------------------

carpeta_salida = ROOT_DIR / "data" / "raw"
carpeta_salida.mkdir(parents=True, exist_ok=True)

archivo_salida = carpeta_salida / "clima_historico_weatherapi.csv"

df_clima.to_csv(
    archivo_salida,
    index=False,
    encoding="utf-8-sig"
)

print("\n----------------------------------")
print("DESCARGA FINALIZADA")
print("----------------------------------")
print("Total de registros:", len(df_clima))
print("Cantidad de localidades:", df_clima["ciudad_solicitada"].nunique())
print("Primera fecha:", df_clima["fecha"].min())
print("Última fecha:", df_clima["fecha"].max())
print("Archivo guardado en:", archivo_salida)

print("\nPrimeros registros:")
print(df_clima.head())
