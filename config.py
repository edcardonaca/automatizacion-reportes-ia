"""
config.py
---------
Configuración central del proyecto. Nunca pongas credenciales reales
directamente en este archivo -- se leen de variables de entorno para
que puedas subir este repo a GitHub sin exponer contraseñas ni API keys.

Cómo configurar las variables de entorno en Windows (PowerShell):
    $env:GEMINI_API_KEY = "tu-api-key-aqui"
    $env:EMAIL_REMITENTE   = "tu-correo@gmail.com"
    $env:EMAIL_APP_PASSWORD = "tu-app-password-de-16-digitos"

(Estas variables solo duran esa sesión de PowerShell. Para dejarlas
permanentes, usa un archivo .env -- ver README.md, sección "Configuración").
"""

import os
from pathlib import Path

# --- Rutas ---
BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data" / "sucursales"
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

REPORTE_PATH = OUTPUT_DIR / "reporte_ventas.xlsx"
CONSOLIDADO_CSV = OUTPUT_DIR / "ventas_consolidado.csv"

# --- IA (resumen ejecutivo) ---
# Gemini tiene un nivel gratis permanente -- consigue tu key en aistudio.google.com/apikey
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
# "gemini-flash-latest" es un alias que Google mantiene apuntando siempre al modelo
# Flash estable más reciente -- evita que el proyecto se rompa cada vez que Google
# renombra o retira una versión específica (pasó con 2.0 y 2.5 durante 2026).
GEMINI_MODEL = "gemini-flash-latest"

# --- Alertas de negocio ---
UMBRAL_ALERTA_CAIDA = -0.15  # avisa si una sucursal cae más de 15% mes a mes

# --- Correo ---
EMAIL_REMITENTE = os.environ.get("EMAIL_REMITENTE")
EMAIL_APP_PASSWORD = os.environ.get("EMAIL_APP_PASSWORD")
EMAIL_DESTINATARIOS = [
    # Agrega aquí los correos que deben recibir el reporte cada mes
    "gerencia@ejemplo.com",
]
EMAIL_SMTP_SERVER = "smtp.gmail.com"
EMAIL_SMTP_PORT = 587

# Mes que se está analizando y mes de comparación (para el cálculo de variación).
# En producción, esto se calcularía automáticamente según la fecha de hoy;
# aquí queda explícito para que el proyecto sea reproducible como demo.
MES_ACTUAL = "2026-04"
MES_ANTERIOR = "2026-03"
