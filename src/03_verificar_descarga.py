import pandas as pd

# 1. Leer el archivo descargado
ruta = "data/raw/clima_historico_weatherapi.csv"
df = pd.read_csv(ruta, parse_dates=["fecha"])

# 2. Acotar el período hasta noviembre de 2026
df = df[df["fecha"] <= "2026-11-30"].copy()

# 3. Mostrar resultados
print("Total de registros:", len(df))
print("Última fecha:", df["fecha"].max())

# 4. Guardar el archivo definitivo
df.to_csv(
    "data/raw/clima_historico_weatherapi.csv",
    index=False,
    encoding="utf-8-sig"
)

print("Archivo actualizado correctamente.")
print("\nRegistros por localidad:")
print(df.groupby("ciudad_solicitada").size())

print("\nFechas por localidad:")
print(
    df.groupby("ciudad_solicitada")["fecha"]
      .agg(["min", "max", "count"])
)

print("\nDuplicados:")
print(
    df.duplicated(
        subset=["ciudad_solicitada", "fecha"]
    ).sum()
)