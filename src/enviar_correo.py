"""
enviar_correo.py
-----------------
Envía el reporte generado por correo, con el resumen ejecutivo de IA
en el cuerpo del mensaje (para que se lea sin ni siquiera abrir el adjunto)
y el Excel completo adjunto para quien quiera profundizar.

Usa Gmail vía SMTP con "App Password" (no tu contraseña normal -- Gmail
la bloquea para este uso). Cómo generar una App Password:
  1. Activa verificación en 2 pasos en tu cuenta de Google.
  2. Ve a myaccount.google.com/apppasswords
  3. Genera una para "Correo" / "Otro (nombre personalizado)".
  4. Usa esos 16 caracteres como EMAIL_APP_PASSWORD (variable de entorno).
"""

import smtplib
import sys
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))
import config


def construir_correo(kpis, resumen_ia_texto, ruta_adjunto):
    variacion = kpis["variacion_total_pct"]
    signo = "+" if variacion and variacion >= 0 else ""

    msg = MIMEMultipart()
    msg["From"] = config.EMAIL_REMITENTE
    msg["To"] = ", ".join(config.EMAIL_DESTINATARIOS)
    msg["Subject"] = f"Reporte de ventas {kpis['mes_actual']} — variación {signo}{variacion:.1%}" if variacion is not None \
        else f"Reporte de ventas {kpis['mes_actual']}"

    cuerpo = f"""Hola,

Adjunto el reporte de ventas de {kpis['mes_actual']}.

RESUMEN EJECUTIVO:

{resumen_ia_texto.strip()}

Puedes ver el detalle completo (por sucursal y por producto) en el Excel adjunto.

Este correo se generó automáticamente.
"""
    msg.attach(MIMEText(cuerpo, "plain", "utf-8"))

    with open(ruta_adjunto, "rb") as f:
        adjunto = MIMEApplication(f.read(), _subtype="xlsx")
        adjunto.add_header("Content-Disposition", "attachment", filename=Path(ruta_adjunto).name)
        msg.attach(adjunto)

    return msg


def enviar(msg):
    if not config.EMAIL_REMITENTE or not config.EMAIL_APP_PASSWORD:
        print(
            "[enviar_correo] No hay EMAIL_REMITENTE / EMAIL_APP_PASSWORD configurados -- "
            "no se envía nada. Configura las variables de entorno para activar el envío real."
        )
        return False

    with smtplib.SMTP(config.EMAIL_SMTP_SERVER, config.EMAIL_SMTP_PORT) as server:
        server.starttls()
        server.login(config.EMAIL_REMITENTE, config.EMAIL_APP_PASSWORD)
        server.send_message(msg)

    print(f"Correo enviado a: {', '.join(config.EMAIL_DESTINATARIOS)}")
    return True


def main():
    import pandas as pd
    from kpis import calcular_kpis
    from resumen_ia import generar_resumen

    df = pd.read_csv(config.CONSOLIDADO_CSV, parse_dates=["fecha"])
    kpis = calcular_kpis(df, config.MES_ACTUAL, config.MES_ANTERIOR)
    resumen = generar_resumen(kpis)

    if not config.REPORTE_PATH.exists():
        print("No se encontró el reporte. Corre primero generar_reporte.py.")
        return

    msg = construir_correo(kpis, resumen, config.REPORTE_PATH)
    enviar(msg)


if __name__ == "__main__":
    main()
