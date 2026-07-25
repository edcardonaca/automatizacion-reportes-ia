"""
kpis.py
-------
Calcula las métricas de negocio a partir del dataset ya consolidado y limpio.
No conoce nada de Excel ni de IA -- solo recibe un DataFrame y devuelve números.
Esto lo hace fácil de probar y de reusar (ej. si mañana el reporte se quisiera
en otro formato, esta función no cambia).
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).parent.parent))
import config


def calcular_kpis(df: pd.DataFrame, mes_actual: str, mes_anterior: str) -> dict:
    ventas = df[~df["es_devolucion"]]  # las devoluciones no cuentan como venta para estos KPIs
    devoluciones = df[df["es_devolucion"]]

    df_actual = ventas[ventas["mes"] == mes_actual]
    df_previo = ventas[ventas["mes"] == mes_anterior]

    total_actual = df_actual["ingreso"].sum()
    total_previo = df_previo["ingreso"].sum()
    variacion_total = (total_actual - total_previo) / total_previo if total_previo else None

    # --- Por sucursal ---
    por_sucursal_actual = df_actual.groupby("sucursal")["ingreso"].sum()
    por_sucursal_previo = df_previo.groupby("sucursal")["ingreso"].sum()

    tabla_sucursales = pd.DataFrame({
        "ingreso_actual": por_sucursal_actual,
        "ingreso_previo": por_sucursal_previo,
    }).fillna(0)
    tabla_sucursales["variacion_pct"] = (
        (tabla_sucursales["ingreso_actual"] - tabla_sucursales["ingreso_previo"])
        / tabla_sucursales["ingreso_previo"].replace(0, pd.NA)
    )
    tabla_sucursales = tabla_sucursales.sort_values("ingreso_actual", ascending=False)

    # --- Alertas: sucursales con caída fuerte mes a mes ---
    alertas = tabla_sucursales[tabla_sucursales["variacion_pct"] <= config.UMBRAL_ALERTA_CAIDA]

    # --- Por producto (mes actual) ---
    tabla_productos = (
        df_actual.groupby("producto")
        .agg(unidades=("cantidad", "sum"), ingreso=("ingreso", "sum"))
        .sort_values("ingreso", ascending=False)
    )

    # --- Devoluciones del mes actual ---
    devoluciones_actual = devoluciones[devoluciones["mes"] == mes_actual]
    monto_devoluciones = (devoluciones_actual["cantidad"].abs() * devoluciones_actual["precio_unitario"]).sum()

    return {
        "mes_actual": mes_actual,
        "mes_anterior": mes_anterior,
        "total_actual": total_actual,
        "total_previo": total_previo,
        "variacion_total_pct": variacion_total,
        "tabla_sucursales": tabla_sucursales,
        "alertas": alertas,
        "tabla_productos": tabla_productos,
        "monto_devoluciones": monto_devoluciones,
        "num_devoluciones": len(devoluciones_actual),
    }


def main():
    df = pd.read_csv(config.CONSOLIDADO_CSV, parse_dates=["fecha"])
    kpis = calcular_kpis(df, config.MES_ACTUAL, config.MES_ANTERIOR)

    print(f"=== KPIs {kpis['mes_anterior']} -> {kpis['mes_actual']} ===\n")
    print(f"Ingreso total: ${kpis['total_actual']:,.0f} (mes anterior: ${kpis['total_previo']:,.0f})")
    if kpis["variacion_total_pct"] is not None:
        print(f"Variación total: {kpis['variacion_total_pct']:+.1%}")
    print(f"\n-- Por sucursal --\n{kpis['tabla_sucursales'].round(2)}")
    print(f"\n-- Alertas (caída > {abs(config.UMBRAL_ALERTA_CAIDA):.0%}) --")
    print(kpis["alertas"] if not kpis["alertas"].empty else "  Ninguna")
    print(f"\n-- Top productos --\n{kpis['tabla_productos'].round(0)}")
    print(f"\nDevoluciones del mes: {kpis['num_devoluciones']} (${kpis['monto_devoluciones']:,.0f})")


if __name__ == "__main__":
    main()
