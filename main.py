"""
main.py
-------
Orquesta el pipeline completo, de punta a punta:

    Excels de sucursales -> consolidar -> calcular KPIs -> resumen de IA
    -> generar reporte Excel -> enviar por correo

Uso:
    python main.py                  # corre todo, incluyendo envío de correo si hay credenciales
    python main.py --sin-correo     # genera el reporte pero no intenta enviar nada
"""

import argparse
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import config
from src.consolidador import consolidar
from src.enviar_correo import construir_correo, enviar
from src.generar_reporte import generar_reporte
from src.kpis import calcular_kpis
from src.resumen_ia import generar_resumen


def correr_pipeline(enviar_correo_flag: bool = True):
    print("1/5 · Consolidando archivos de sucursales...")
    df, reporte_limpieza = consolidar()
    print(f"     {reporte_limpieza}")

    print("2/5 · Calculando KPIs...")
    kpis = calcular_kpis(df, config.MES_ACTUAL, config.MES_ANTERIOR)
    print(f"     Ingreso total: ${kpis['total_actual']:,.0f}  "
          f"(variación {kpis['variacion_total_pct']:+.1%})" if kpis['variacion_total_pct'] is not None
          else f"     Ingreso total: ${kpis['total_actual']:,.0f}")

    print("3/5 · Generando resumen ejecutivo con IA...")
    resumen = generar_resumen(kpis)
    print("     Listo." if config.GEMINI_API_KEY else "     (modo respaldo, sin API key)")

    print("4/5 · Generando reporte Excel...")
    ruta = generar_reporte(kpis, resumen, config.REPORTE_PATH)
    print(f"     Guardado en {ruta}")

    print("5/5 · Enviando por correo...")
    if enviar_correo_flag:
        msg = construir_correo(kpis, resumen, ruta)
        enviar(msg)
    else:
        print("     Omitido (--sin-correo)")

    print("\nPipeline completo.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--sin-correo", action="store_true", help="No enviar el correo, solo generar el reporte")
    args = parser.parse_args()

    correr_pipeline(enviar_correo_flag=not args.sin_correo)
