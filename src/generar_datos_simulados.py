"""
generar_datos_simulados.py
---------------------------
Genera Excels de ventas por sucursal, simulando el caos real de una pyme:
cada sucursal usa nombres de columnas distintos, algunos con espacios extra,
fechas en formatos diferentes, nombres de producto con mayúsculas inconsistentes,
y algunos datos faltantes o duplicados.

Esto NO es parte del "producto" que se vendería a un cliente real -- es solo
para tener datos realistas sobre los cuales demostrar el consolidador.
En un caso real, estos archivos ya existirían (los mandan las sucursales).
"""

import random
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

random.seed(42)

DATA_DIR = Path(__file__).parent.parent / "data" / "sucursales"
DATA_DIR.mkdir(parents=True, exist_ok=True)

PRODUCTOS = [
    ("Camiseta Basica M", 39900),
    ("Camiseta Basica L", 39900),
    ("Pantalon Jean Slim", 89900),
    ("Chaqueta Impermeable", 149900),
    ("Tenis Urbano", 119900),
    ("Gorra Deportiva", 24900),
]

VENDEDORES = ["Ana Torres", "Carlos Ruiz", "Maria Gomez", "Julian Perez", "Laura Diaz"]

# Cada sucursal tiene su propio "estilo" de Excel -- así llega en la vida real
SUCURSALES = {
    "Medellin":     {"fecha": "Fecha",        "producto": "Producto",    "cantidad": "Cantidad",   "precio": "Precio Unitario", "vendedor": "Vendedor",  "fmt_fecha": "%Y-%m-%d"},
    "Bogota":       {"fecha": "FECHA_VENTA",  "producto": "ITEM",        "cantidad": "CANT",       "precio": "VALOR_UNIT",      "vendedor": "ASESOR",    "fmt_fecha": "%d/%m/%Y"},
    "Cali":         {"fecha": "date",         "producto": "product",     "cantidad": "qty",        "precio": "unit_price",      "vendedor": "seller",    "fmt_fecha": "%m/%d/%Y"},
    "Barranquilla": {"fecha": "Fecha ",       "producto": "Producto ",   "cantidad": "Unidades",   "precio": "Precio",          "vendedor": "Vendedor",  "fmt_fecha": "%d-%m-%Y"},
    "Bucaramanga":  {"fecha": "Dia",          "producto": "Articulo",    "cantidad": "Cant.",      "precio": "Vlr Unit",        "vendedor": "Vend",      "fmt_fecha": "%Y-%m-%d"},
}

MESES = [
    ("2026-03-01", "2026-03-31", "2026-03"),
    ("2026-04-01", "2026-04-30", "2026-04"),
]


def variar_nombre_producto(nombre, sucursal):
    """Simula inconsistencias reales: mayúsculas distintas según quién digita."""
    if sucursal == "Cali":
        return nombre.lower()
    if sucursal == "Barranquilla":
        return nombre.upper()
    return nombre


def generar_filas(sucursal_nombre, fecha_ini, fecha_fin, n_filas):
    cfg = SUCURSALES[sucursal_nombre]
    ini = datetime.strptime(fecha_ini, "%Y-%m-%d")
    fin = datetime.strptime(fecha_fin, "%Y-%m-%d")
    dias_rango = (fin - ini).days

    filas = []
    for _ in range(n_filas):
        fecha = ini + timedelta(days=random.randint(0, dias_rango))
        producto, precio_base = random.choice(PRODUCTOS)
        producto = variar_nombre_producto(producto, sucursal_nombre)
        cantidad = random.randint(1, 6)
        # pequeña variación de precio (promociones, redondeo distinto por sucursal)
        precio = precio_base + random.choice([-2000, -1000, 0, 0, 0, 1000])
        vendedor = random.choice(VENDEDORES)

        filas.append({
            cfg["fecha"]: fecha.strftime(cfg["fmt_fecha"]),
            cfg["producto"]: producto,
            cfg["cantidad"]: cantidad,
            cfg["precio"]: precio,
            cfg["vendedor"]: vendedor,
        })

    df = pd.DataFrame(filas)

    # Ensuciar un poco los datos -- así llegan en la vida real
    # 1) Algunas filas con cantidad vacía (error de digitación)
    idx_nulos = df.sample(frac=0.02, random_state=1).index
    df.loc[idx_nulos, cfg["cantidad"]] = None

    # 2) Un par de filas duplicadas exactas
    if len(df) > 5:
        df = pd.concat([df, df.sample(n=2, random_state=2)], ignore_index=True)

    # 3) Una devolución ocasional (cantidad negativa) -- válido, no es un error
    idx_devol = df.sample(frac=0.015, random_state=3).index
    df.loc[idx_devol, cfg["cantidad"]] = df.loc[idx_devol, cfg["cantidad"]].apply(
        lambda x: -abs(x) if pd.notna(x) else x
    )

    return df


def main():
    archivos_creados = []
    for sucursal in SUCURSALES:
        for fecha_ini, fecha_fin, mes_tag in MESES:
            n_filas = random.randint(45, 70)
            df = generar_filas(sucursal, fecha_ini, fecha_fin, n_filas)
            nombre_archivo = f"{sucursal}_{mes_tag}.xlsx"
            ruta = DATA_DIR / nombre_archivo
            df.to_excel(ruta, index=False)
            archivos_creados.append(nombre_archivo)

    print(f"Generados {len(archivos_creados)} archivos en {DATA_DIR}:")
    for a in archivos_creados:
        print(f"  - {a}")


if __name__ == "__main__":
    main()
