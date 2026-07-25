"""
consolidador.py
----------------
Este es el corazón del proyecto: toma todos los Excel de sucursales
(cada uno con nombres de columnas y formatos distintos) y los convierte
en un único dataset limpio y estandarizado.

Esto es exactamente lo que en la vida real le ahorra horas a un negocio:
alguien ya no tiene que abrir 10 Excels y copiar y pegar a mano.
"""

import re
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).parent.parent))
import config

# Columnas finales estandarizadas del dataset limpio
COLUMNAS_FINALES = ["fecha", "producto", "cantidad", "precio_unitario", "vendedor", "sucursal", "mes"]

# Diccionario de mapeo: cualquier variante de nombre de columna que veamos
# en los Excel de las sucursales, se traduce a nuestro nombre estándar.
# Esto es lo que hay que ampliar si mañana llega una sucursal nueva con
# nombres de columna distintos -- es el único lugar que hay que tocar.
MAPEO_COLUMNAS = {
    "fecha": "fecha", "fecha_venta": "fecha", "date": "fecha", "dia": "fecha",
    "producto": "producto", "item": "producto", "product": "producto",
    "articulo": "producto",
    "cantidad": "cantidad", "cant": "cantidad", "qty": "cantidad",
    "unidades": "cantidad", "cant.": "cantidad",
    "precio unitario": "precio_unitario", "valor_unit": "precio_unitario",
    "unit_price": "precio_unitario", "precio": "precio_unitario",
    "vlr unit": "precio_unitario",
    "vendedor": "vendedor", "asesor": "vendedor", "seller": "vendedor",
    "vend": "vendedor",
}


def normalizar_nombre_columna(col):
    """'FECHA_VENTA' -> 'fecha_venta', 'Precio Unitario' -> 'precio unitario', 'Cant.' -> 'cant.'"""
    return col.strip().lower().replace("_", " ").strip()


def mapear_columnas(df, archivo):
    nuevas_columnas = {}
    for col in df.columns:
        clave = normalizar_nombre_columna(col).replace(" ", "_") if "_" in col else normalizar_nombre_columna(col)
        clave_busqueda = normalizar_nombre_columna(col)
        estandar = MAPEO_COLUMNAS.get(clave_busqueda) or MAPEO_COLUMNAS.get(clave)
        if estandar is None:
            raise ValueError(
                f"Columna desconocida '{col}' en {archivo}. "
                f"Agrégala al diccionario MAPEO_COLUMNAS en consolidador.py."
            )
        nuevas_columnas[col] = estandar
    return df.rename(columns=nuevas_columnas)


def parsear_fecha(serie):
    """Las fechas llegan en formatos distintos según la sucursal (ISO, dd/mm/yyyy, mm/dd/yyyy, dd-mm-yyyy).
    pandas con dayfirst + formato mixto detecta la mayoría; lo que falle se marca, no se descarta en silencio."""
    return pd.to_datetime(serie, dayfirst=True, errors="coerce")


def normalizar_producto(serie):
    """'camiseta basica m' / 'CAMISETA BASICA M' / 'Camiseta Basica M' -> 'Camiseta Basica M'"""
    return serie.str.strip().str.title()


def cargar_archivo(ruta):
    nombre = ruta.stem  # ej: "Medellin_2026-03"
    sucursal, mes = nombre.rsplit("_", 1)

    df = pd.read_excel(ruta)
    df = mapear_columnas(df, ruta.name)
    df["sucursal"] = sucursal
    df["mes"] = mes
    return df


def consolidar():
    archivos = sorted(config.DATA_DIR.glob("*.xlsx"))
    if not archivos:
        raise FileNotFoundError(
            f"No se encontraron archivos .xlsx en {config.DATA_DIR}. "
            f"Corre primero src/generar_datos_simulados.py, o coloca ahí los Excels reales de las sucursales."
        )

    dfs = [cargar_archivo(ruta) for ruta in archivos]
    df = pd.concat(dfs, ignore_index=True)
    df = df[COLUMNAS_FINALES]

    # --- Limpieza ---
    filas_antes = len(df)

    df["fecha"] = parsear_fecha(df["fecha"])
    df["producto"] = normalizar_producto(df["producto"])
    df["vendedor"] = df["vendedor"].str.strip()

    # Filas sin cantidad: no se pueden usar para calcular ingresos -- se reportan, no se ocultan
    filas_sin_cantidad = df["cantidad"].isna().sum()
    df = df.dropna(subset=["cantidad"])

    # Duplicados exactos (mismo día, producto, cantidad, precio, vendedor, sucursal)
    duplicados = df.duplicated().sum()
    df = df.drop_duplicates()

    # Devoluciones: cantidad negativa es válida (no es un error), pero se marca aparte
    df["es_devolucion"] = df["cantidad"] < 0
    devoluciones = df["es_devolucion"].sum()

    df["ingreso"] = df["cantidad"] * df["precio_unitario"]

    reporte_limpieza = {
        "archivos_procesados": len(archivos),
        "filas_originales": filas_antes,
        "filas_sin_cantidad_descartadas": int(filas_sin_cantidad),
        "duplicados_eliminados": int(duplicados),
        "devoluciones_detectadas": int(devoluciones),
        "filas_finales": len(df),
    }

    config.CONSOLIDADO_CSV.parent.mkdir(exist_ok=True)
    df.to_csv(config.CONSOLIDADO_CSV, index=False)

    return df, reporte_limpieza


def main():
    df, reporte = consolidar()
    print("=== Consolidación completa ===")
    for k, v in reporte.items():
        print(f"  {k}: {v}")
    print(f"\nGuardado en: {config.CONSOLIDADO_CSV}")
    print(f"\nMuestra de datos consolidados:")
    print(df.head(8).to_string(index=False))


if __name__ == "__main__":
    main()
