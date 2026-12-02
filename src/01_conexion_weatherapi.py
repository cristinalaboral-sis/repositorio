import os
import requests
from dotenv import load_dotenv

# 1. Leer las credenciales del archivo .env
load_dotenv()

WEATHERAPI_KEY = os.getenv("WEATHERAPI_KEY", "").strip()

# 2. Verificar las credenciales
if not WEATHERAPI_KEY:
    raise ValueError("Falta WEATHERAPI_KEY en el archivo .env")

print("Credenciales leídas correctamente.")

# 3. Definir la conexión con WeatherAPI
URL = "https://api.weatherapi.com/v1/history.json"

# 4. Definir las ubicaciones mediante coordenadas
ubicaciones = {
   "CABA": "-34.6037,-58.3816",
    "Cordoba": "-31.4201,-64.1888",
    "Mendoza": "-32.8895,-68.8458",
    "Mar del Plata": "-38.0055,-57.5426",
    "Pinamar": "-37.1079,-56.8610",
    "Carilo": "-37.1667,-56.9000"
}

# Fecha de consulta
fecha = "2025-01-01"

# 5. Consultar cada ubicación
for ciudad, coordenadas in ubicaciones.items():

    params = {
        "key": WEATHERAPI_KEY,
        "q": coordenadas,
        "dt": fecha,
        "lang": "es"
    }

    # 6. Validar la conexión con la API
    try:
        respuesta = requests.get(URL, params=params, timeout=30)

        print(f"\nUbicación solicitada: {ciudad}")
        print("Coordenadas enviadas:", coordenadas)

        respuesta.raise_for_status()

        datos = respuesta.json()

        print("Coordenadas devueltas:",
              datos["location"]["lat"],
              datos["location"]["lon"])

        # 7. Mostrar datos recibidos
        dia = datos["forecast"]["forecastday"][0]["day"]

        print("\n------------------------------")
        print("Conexión con WeatherAPI exitosa.")
        print("Ciudad:", datos["location"]["name"])
        print("Región:", datos["location"]["region"])
        print("País:", datos["location"]["country"])
        print("Fecha:", fecha)
        print("Temperatura promedio:", dia["avgtemp_c"], "°C")
        print("Temperatura máxima:", dia["maxtemp_c"], "°C")
        print("Temperatura mínima:", dia["mintemp_c"], "°C")
        print("Humedad promedio:", dia["avghumidity"], "%")
        print("Precipitación:", dia["totalprecip_mm"], "mm")

    except requests.exceptions.HTTPError:
        print(f"\nError HTTP para {ciudad}: {respuesta.status_code}")
        print("Detalle del error:", respuesta.text)

        if respuesta.status_code == 401:
            print("La API Key no fue autorizada.")
        elif respuesta.status_code == 403:
            print("La cuenta no tiene permiso para realizar esta consulta.")
        elif respuesta.status_code == 429:
            print("Se alcanzó el límite de consultas.")
        else:
            print("WeatherAPI rechazó la solicitud.")

    except requests.exceptions.RequestException:
        print(f"\nError de conexión para {ciudad}")

    except (KeyError, IndexError, TypeError):
        print(f"\nNo se encontraron los datos esperados para {ciudad}")


