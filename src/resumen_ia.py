"""
resumen_ia.py
-------------
Toma los KPIs ya calculados y le pide a Gemini que redacte un resumen
ejecutivo en lenguaje natural -- esto es lo que diferencia este proyecto
de un automatizador genérico de Excel: el reporte se explica solo.

Si no hay una GEMINI_API_KEY configurada (ej. para hacer una demo rápida
o antes de crear la cuenta), se genera un resumen de respaldo basado en
plantillas, para que el pipeline nunca se rompa por falta de la key.
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).parent.parent))
import config


PROMPT_SISTEMA = """Eres un analista de datos senior escribiendo el resumen ejecutivo mensual \
de ventas para la gerencia de una cadena de tiendas de ropa. Tu audiencia no es técnica: \
no le interesan los detalles del cálculo, le interesa qué pasó y qué debería hacer al respecto.

Reglas:
- Máximo 4 párrafos cortos.
- Empieza con el número más importante (ingreso total y su variación).
- Menciona explícitamente cualquier alerta de caída fuerte, nombrando la sucursal.
- Cierra con 1-2 recomendaciones concretas y accionables, no genéricas.
- Tono profesional pero directo, en español. Nada de relleno tipo "es importante destacar que"."""


def construir_prompt_usuario(kpis: dict) -> str:
    tabla_suc = kpis["tabla_sucursales"].round(2).to_string()
    tabla_prod = kpis["tabla_productos"].round(0).to_string()
    alertas = kpis["alertas"].round(2).to_string() if not kpis["alertas"].empty else "Ninguna"

    return f"""Periodo analizado: {kpis['mes_anterior']} -> {kpis['mes_actual']}

INGRESO TOTAL: ${kpis['total_actual']:,.0f} (mes anterior: ${kpis['total_previo']:,.0f})
VARIACIÓN TOTAL: {kpis['variacion_total_pct']:+.1%}

VENTAS POR SUCURSAL (ingreso_actual, ingreso_previo, variacion_pct):
{tabla_suc}

SUCURSALES EN ALERTA (caída mayor a {abs(config.UMBRAL_ALERTA_CAIDA):.0%}):
{alertas}

VENTAS POR PRODUCTO (unidades, ingreso):
{tabla_prod}

DEVOLUCIONES: {kpis['num_devoluciones']} unidades, ${kpis['monto_devoluciones']:,.0f}

Redacta el resumen ejecutivo de este mes."""


def generar_resumen_respaldo(kpis: dict) -> str:
    """Resumen de plantilla, sin IA -- se usa si no hay API key configurada."""
    variacion = kpis["variacion_total_pct"]
    direccion = "creció" if variacion and variacion > 0 else "cayó"

    texto = (
        f"[Resumen generado sin IA -- configura ANTHROPIC_API_KEY para el resumen completo]\n\n"
        f"En {kpis['mes_actual']}, el ingreso total {direccion} un {abs(variacion):.1%} frente a "
        f"{kpis['mes_anterior']}, pasando de ${kpis['total_previo']:,.0f} a ${kpis['total_actual']:,.0f}.\n\n"
    )

    if not kpis["alertas"].empty:
        nombres = ", ".join(kpis["alertas"].index.tolist())
        texto += f"Sucursales con caída fuerte que requieren revisión: {nombres}.\n\n"
    else:
        texto += "Ninguna sucursal presenta una caída fuerte este mes.\n\n"

    top_producto = kpis["tabla_productos"].index[0]
    texto += f"El producto con mayor ingreso fue '{top_producto}'."
    return texto


def generar_resumen(kpis: dict) -> str:
    if not config.GEMINI_API_KEY:
        return generar_resumen_respaldo(kpis)

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=config.GEMINI_API_KEY)
    respuesta = client.models.generate_content(
        model=config.GEMINI_MODEL,
        contents=construir_prompt_usuario(kpis),
        config=types.GenerateContentConfig(
            system_instruction=PROMPT_SISTEMA,
            max_output_tokens=3000,
        ),
    )
    return respuesta.text


def main():
    from kpis import calcular_kpis

    df = pd.read_csv(config.CONSOLIDADO_CSV, parse_dates=["fecha"])
    kpis = calcular_kpis(df, config.MES_ACTUAL, config.MES_ANTERIOR)
    resumen = generar_resumen(kpis)
    print("=== Resumen ejecutivo ===\n")
    print(resumen)


if __name__ == "__main__":
    main()
