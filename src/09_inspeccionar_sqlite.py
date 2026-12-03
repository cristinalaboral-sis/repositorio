
from pathlib import Path
from sqlalchemy import create_engine, text


# 1. Configuración
BASE_DIR = Path(__file__).resolve().parents[1]

BASE_DATOS = (
    BASE_DIR
    / "data"
    / "database"
    / "clima_argentina.db"
)

NOMBRE_TABLA = "clima_historico"


def crear_conexion():
    """Verifica la base de datos y establece la conexión."""

    if not BASE_DATOS.exists():
        raise FileNotFoundError(
            f"No se encontró la base de datos: {BASE_DATOS}"
        )

    return create_engine(
        f"sqlite:///{BASE_DATOS}"
    )


def verificar_tabla(conexion):
    """Comprueba que exista la tabla esperada."""

    resultado = conexion.execute(
        text("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name = :nombre
        """),
        {"nombre": NOMBRE_TABLA}
    ).scalar_one_or_none()

    if resultado is None:
        raise ValueError(
            f"No existe la tabla {NOMBRE_TABLA}."
        )


def mostrar_cantidad_registros(conexion):
    """Muestra la cantidad total de registros."""

    cantidad = conexion.execute(
        text(f"SELECT COUNT(*) FROM {NOMBRE_TABLA}")
    ).scalar_one()

    print("\nCANTIDAD DE REGISTROS:")
    print(cantidad)

    return cantidad


def mostrar_columnas(conexion):
    """Muestra los nombres y tipos de las columnas."""

    columnas = conexion.execute(
        text(f"PRAGMA table_info({NOMBRE_TABLA})")
    ).fetchall()

    print("\nCOLUMNAS DE LA BASE DE DATOS:")

    for columna in columnas:
        print(columna[1], "-", columna[2])


def mostrar_primeros_registros(conexion):
    """Consulta los primeros diez registros."""

    registros = conexion.execute(
        text(f"""
            SELECT ciudad_solicitada, fecha,
                   temp_promedio, temp_max, temp_min
            FROM {NOMBRE_TABLA}
            ORDER BY ciudad_solicitada, fecha
            LIMIT 10
        """)
    ).fetchall()

    print("\nPRIMEROS 10 REGISTROS:")

    for registro in registros:
        print(registro)


def main():
    """Ejecuta la inspección de la base SQLite."""

    print("=" * 55)
    print("INSPECCIÓN DE BASE DE DATOS SQLITE")
    print("=" * 55)

    engine = crear_conexion()

    try:
        with engine.connect() as conexion:

            verificar_tabla(conexion)

            cantidad = mostrar_cantidad_registros(conexion)

            mostrar_columnas(conexion)
            mostrar_primeros_registros(conexion)

            print("\n" + "=" * 55)
            print("INSPECCIÓN FINALIZADA CORRECTAMENTE")
            print("Registros encontrados:", cantidad)
            print("La base de datos no fue modificada.")
            print("=" * 55)

    finally:
        engine.dispose()


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"\nError durante la inspección: {error}")
        raise

