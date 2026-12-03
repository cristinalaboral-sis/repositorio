
import polars as pl
from sqlalchemy import create_engine, text
from pathlib import Path


# ==========================================
# 1. CONFIGURACIÓN DE RUTAS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_DIR = BASE_DIR / "data" / "database"

ARCHIVO = PROCESSED_DIR / "clima_procesado.parquet"
BASE_DATOS = DB_DIR / "clima_argentina.db"

NOMBRE_TABLA = "clima_historico"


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
        "viento_max_kph",
        "estacion",
        "mes"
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
        raise ValueError(
            "El archivo Parquet no contiene registros."
        )

    print("Validación de datos: correcta.")


# ==========================================
# 3. LECTURA DE DATOS PROCESADOS
# ==========================================

def leer_datos():

    if not ARCHIVO.exists():
        raise FileNotFoundError(
            f"No se encontró el archivo: {ARCHIVO}"
        )

    print("Leyendo datos procesados...")

    df = pl.read_parquet(ARCHIVO)

    validar_datos(df)

    print(f"Registros preparados para SQLite: {df.height}")

    return df


# ==========================================
# 4. CONEXIÓN CON SQLITE
# ==========================================

def crear_conexion():

    DB_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    engine = create_engine(
        f"sqlite:///{BASE_DATOS}"
    )

    return engine


# ==========================================
# 5. GUARDADO EN SQLITE
# ==========================================

def guardar_datos(df, engine):

    print("\nGuardando registros en SQLite...")

    df.to_pandas().to_sql(
        NOMBRE_TABLA,
        con=engine,
        if_exists="replace",
        index=False
    )

    print("Persistencia finalizada.")


# ==========================================
# 6. VERIFICACIÓN DE LA PERSISTENCIA
# ==========================================

def verificar_carga(engine, cantidad_esperada):

    with engine.connect() as conexion:

        cantidad = conexion.execute(
            text(f"SELECT COUNT(*) FROM {NOMBRE_TABLA}")
        ).scalar_one()

        localidades = conexion.execute(
            text(f"""
                SELECT ciudad_solicitada, COUNT(*)
                FROM {NOMBRE_TABLA}
                GROUP BY ciudad_solicitada
                ORDER BY ciudad_solicitada
            """)
        ).fetchall()

    if cantidad != cantidad_esperada:
        raise ValueError(
            f"Cantidad incorrecta en SQLite. "
            f"Esperados: {cantidad_esperada}. "
            f"Guardados: {cantidad}."
        )

    if cantidad == 0:
        raise ValueError("La tabla SQLite quedó vacía.")

    print("\nVerificación de persistencia: correcta.")

    return cantidad, localidades


# ==========================================
# 7. FUNCIÓN PRINCIPAL
# ==========================================

def main():

    print("Iniciando carga en SQLite...")

    # Leer datos
    df = leer_datos()

    cantidad_esperada = df.height

    engine = crear_conexion()

    try:

        # Guardar datos
        guardar_datos(df, engine)

        # Verificar persistencia
        cantidad, localidades = verificar_carga(
            engine,
            cantidad_esperada
        )

        print("\n================================")
        print("CARGA FINALIZADA CORRECTAMENTE")
        print("================================")

        print(f"Registros guardados: {cantidad}")

        print("\nRegistros por localidad:")

        for ciudad, total in localidades:
            print(f"{ciudad}: {total}")

        print(f"\nBase de datos creada en: {BASE_DATOS}")

    finally:
        engine.dispose()


# ==========================================
# 8. PUNTO DE ENTRADA
# ==========================================

if __name__ == "__main__":

    try:
        main()

    except Exception as error:
        print(f"\nError durante la carga en SQLite: {error}")
        raise
