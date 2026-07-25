"""
generar_reporte.py
-------------------
Arma el archivo Excel final que recibe el cliente: una hoja de resumen
ejecutivo (con el texto generado por IA) y una hoja de datos con tablas
y un gráfico de ventas por sucursal.
"""

import re
import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.rich_text import CellRichText, TextBlock
from openpyxl.cell.text import InlineFont
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

sys.path.append(str(Path(__file__).parent.parent))
import config

FUENTE = "Arial"
COLOR_TITULO = "1F3864"
COLOR_HEADER_FILL = "1F3864"
COLOR_HEADER_FONT = "FFFFFF"
COLOR_ALERTA = "C00000"
FORMATO_MONEDA = '$#,##0'
FORMATO_PCT = '0.0%;[RED]-0.0%'


def _texto_a_rich_text(texto, fuente_base=FUENTE, tamano=11):
    """Convierte '**negrita**' de Markdown en negrita REAL de Excel (no asteriscos literales).

    Gemini/Claude devuelven el resumen en Markdown, pero Excel no lo interpreta --
    esto separa el texto en fragmentos normales y en negrita, y arma un CellRichText
    para que se vea exactamente como se ve el bold en el chat.
    """
    partes = re.split(r"\*\*(.+?)\*\*", texto)  # separa en [normal, negrita, normal, negrita, ...]
    bloques = []
    for i, parte in enumerate(partes):
        if not parte:
            continue
        if i % 2 == 1:  # posiciones impares = lo que estaba entre **...**
            bloques.append(TextBlock(InlineFont(rFont=fuente_base, sz=tamano, b=True), parte))
        else:
            bloques.append(TextBlock(InlineFont(rFont=fuente_base, sz=tamano), parte))
    return CellRichText(bloques) if bloques else texto


def _estilo_titulo(celda, texto, size=16):
    celda.value = texto
    celda.font = Font(name=FUENTE, size=size, bold=True, color=COLOR_TITULO)


def _estilo_header_fila(ws, fila, n_columnas):
    for col in range(1, n_columnas + 1):
        celda = ws.cell(row=fila, column=col)
        celda.font = Font(name=FUENTE, bold=True, color=COLOR_HEADER_FONT)
        celda.fill = PatternFill("solid", fgColor=COLOR_HEADER_FILL)
        celda.alignment = Alignment(horizontal="center")


def _autoajustar_columnas(ws, ancho_max=40):
    for col_cells in ws.columns:
        longitud = max((len(str(c.value)) for c in col_cells if c.value is not None), default=8)
        col_letra = get_column_letter(col_cells[0].column)
        ws.column_dimensions[col_letra].width = min(longitud + 3, ancho_max)


def _hoja_resumen(wb, kpis, resumen_ia_texto):
    ws = wb.active
    ws.title = "Resumen Ejecutivo"

    _estilo_titulo(ws["B2"], f"Reporte de Ventas — {kpis['mes_actual']}", size=18)
    ws["B3"] = f"Comparado contra {kpis['mes_anterior']}"
    ws["B3"].font = Font(name=FUENTE, size=11, italic=True, color="595959")

    # --- KPIs destacados ---
    kpis_destacados = [
        ("Ingreso total", kpis["total_actual"], FORMATO_MONEDA),
        ("Mes anterior", kpis["total_previo"], FORMATO_MONEDA),
        ("Variación", kpis["variacion_total_pct"], FORMATO_PCT),
        ("Devoluciones ($)", kpis["monto_devoluciones"], FORMATO_MONEDA),
    ]
    fila = 5
    for etiqueta, valor, fmt in kpis_destacados:
        ws.cell(row=fila, column=2, value=etiqueta).font = Font(name=FUENTE, bold=True)
        celda_valor = ws.cell(row=fila, column=3, value=valor)
        celda_valor.number_format = fmt
        celda_valor.font = Font(name=FUENTE, size=12,
                                 color=COLOR_ALERTA if (etiqueta == "Variación" and valor is not None and valor < 0) else "000000")
        fila += 1

    # --- Resumen ejecutivo (texto de IA) ---
    fila += 1
    ws.cell(row=fila, column=2, value="Resumen ejecutivo").font = Font(name=FUENTE, bold=True, size=13, color=COLOR_TITULO)
    fila += 1
    fila_inicio_texto = fila
    for parrafo in resumen_ia_texto.strip().split("\n\n"):
        valor = _texto_a_rich_text(parrafo.strip())
        celda = ws.cell(row=fila, column=2)
        celda.value = valor
        celda.alignment = Alignment(wrap_text=True, vertical="top")
        if not isinstance(valor, CellRichText):
            celda.font = Font(name=FUENTE, size=11)
        ws.merge_cells(start_row=fila, start_column=2, end_row=fila, end_column=7)
        ws.row_dimensions[fila].height = 45
        fila += 1

    # --- Alertas ---
    fila += 1
    if not kpis["alertas"].empty:
        ws.cell(row=fila, column=2, value="⚠ Sucursales en alerta (caída fuerte)").font = Font(
            name=FUENTE, bold=True, size=12, color=COLOR_ALERTA
        )
        fila += 1
        for sucursal, datos in kpis["alertas"].iterrows():
            ws.cell(row=fila, column=2, value=f"  • {sucursal}: {datos['variacion_pct']:+.1%}").font = Font(
                name=FUENTE, color=COLOR_ALERTA
            )
            fila += 1

    ws.column_dimensions["A"].width = 2
    ws.column_dimensions["B"].width = 22
    for col in "CDEFG":
        ws.column_dimensions[col].width = 14


def _hoja_datos(wb, kpis):
    ws = wb.create_sheet("Detalle por Sucursal")

    tabla = kpis["tabla_sucursales"].reset_index()
    tabla.columns = ["Sucursal", "Ingreso Actual", "Ingreso Anterior", "Variación %"]

    ws.append(list(tabla.columns))
    _estilo_header_fila(ws, 1, len(tabla.columns))
    for _, fila_datos in tabla.iterrows():
        ws.append(list(fila_datos))

    for fila_idx in range(2, len(tabla) + 2):
        ws.cell(row=fila_idx, column=2).number_format = FORMATO_MONEDA
        ws.cell(row=fila_idx, column=3).number_format = FORMATO_MONEDA
        ws.cell(row=fila_idx, column=4).number_format = FORMATO_PCT

    _autoajustar_columnas(ws)

    # --- Gráfico de barras: ingreso actual por sucursal ---
    chart = BarChart()
    chart.title = "Ingreso por sucursal"
    chart.y_axis.title = "Ingreso ($)"
    chart.style = 10
    datos_ref = Reference(ws, min_col=2, min_row=1, max_row=len(tabla) + 1)
    categorias_ref = Reference(ws, min_col=1, min_row=2, max_row=len(tabla) + 1)
    chart.add_data(datos_ref, titles_from_data=True)
    chart.set_categories(categorias_ref)
    chart.width, chart.height = 18, 10
    ws.add_chart(chart, f"F2")

    return ws


def _hoja_productos(wb, kpis):
    ws = wb.create_sheet("Detalle por Producto")
    tabla = kpis["tabla_productos"].reset_index()
    tabla.columns = ["Producto", "Unidades", "Ingreso"]

    ws.append(list(tabla.columns))
    _estilo_header_fila(ws, 1, len(tabla.columns))
    for _, fila_datos in tabla.iterrows():
        ws.append(list(fila_datos))

    for fila_idx in range(2, len(tabla) + 2):
        ws.cell(row=fila_idx, column=3).number_format = FORMATO_MONEDA

    _autoajustar_columnas(ws)
    return ws


def generar_reporte(kpis, resumen_ia_texto, ruta_salida):
    wb = Workbook()
    _hoja_resumen(wb, kpis, resumen_ia_texto)
    _hoja_datos(wb, kpis)
    _hoja_productos(wb, kpis)
    wb.save(ruta_salida)
    return ruta_salida


def main():
    from kpis import calcular_kpis
    from resumen_ia import generar_resumen

    df = pd.read_csv(config.CONSOLIDADO_CSV, parse_dates=["fecha"])
    kpis = calcular_kpis(df, config.MES_ACTUAL, config.MES_ANTERIOR)
    resumen = generar_resumen(kpis)

    ruta = generar_reporte(kpis, resumen, config.REPORTE_PATH)
    print(f"Reporte generado en: {ruta}")


if __name__ == "__main__":
    main()
