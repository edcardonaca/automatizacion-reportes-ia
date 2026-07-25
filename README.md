# Consolidador de Reportes de Ventas con Resumen Ejecutivo por IA

## El problema que resuelve

Una cadena con varias sucursales recibe cada mes un Excel de ventas **por sucursal**, y cada
uno llega con nombres de columnas distintos, formatos de fecha diferentes, y errores de
digitación (mayúsculas inconsistentes, campos vacíos, duplicados). Alguien del equipo
pierde horas cada mes uniendo todo a mano en un solo archivo antes de poder sacar
cualquier conclusión.

Este proyecto automatiza todo ese proceso, y va un paso más allá: no solo consolida y
calcula los KPIs, sino que **genera un resumen ejecutivo en lenguaje natural** con IA,
explicando qué pasó, qué sucursales necesitan atención, y qué hacer al respecto —
listo para leer en el celular sin abrir Excel.

## Pipeline

```
Excels de sucursales (formatos distintos)
        │
        ▼
① consolidador.py    → limpia, estandariza columnas, detecta duplicados y devoluciones
        │
        ▼
② kpis.py            → ingreso total, por sucursal, por producto, variación mes a mes, alertas
        │
        ▼
③ resumen_ia.py       → Claude redacta el resumen ejecutivo a partir de los KPIs
        │
        ▼
④ generar_reporte.py  → arma el Excel final: resumen + tablas + gráfico
        │
        ▼
⑤ enviar_correo.py    → lo manda por email, con el resumen en el cuerpo y el Excel adjunto
```

Todo se orquesta desde `main.py`.

## Por qué este proyecto importa (más allá del código)

- **El 80% del valor real está en el consolidador**, no en la IA. Cualquiera puede pedirle
  un resumen a un LLM; el trabajo difícil y el que de verdad ahorra tiempo es
  transformar 5 Excels inconsistentes en un solo dataset confiable.
- **La capa de IA es el diferenciador de precio**: convierte un reporte de números en
  algo que se lee y se entiende sin análisis adicional — eso es lo que separa una
  automatización básica de un producto que un negocio paga con gusto.
- **El envío automático lo convierte en servicio recurrente**, no en un entregable de una
  sola vez — la base de un modelo de ingresos mensual como freelancer.

## Resultados de este mes (datos simulados)

- Ingreso total: **$74,475,400** (-9.4% vs. mes anterior)
- Alertas: **Bucaramanga (-24.8%)** y **Cali (-21.1%)** — caída fuerte que amerita revisión
- Producto con mayor ingreso: **Chaqueta Impermeable**
- Devoluciones del mes: 5 unidades, $1,279,100

## Estructura del repositorio

```
├── data/sucursales/          # Excels de entrada (simulados para esta demo)
├── src/
│   ├── generar_datos_simulados.py  # crea los Excels de prueba (solo para la demo)
│   ├── consolidador.py             # limpia y une todos los Excel
│   ├── kpis.py                     # calcula las métricas de negocio
│   ├── resumen_ia.py               # genera el resumen ejecutivo con Claude
│   ├── generar_reporte.py          # arma el Excel final con gráfico
│   └── enviar_correo.py            # envía el reporte por email
├── output/                   # reporte_ventas.xlsx y ventas_consolidado.csv generados
├── config.py                 # configuración central (lee credenciales de variables de entorno)
├── main.py                   # orquesta el pipeline completo
└── requirements.txt
```

## Cómo correrlo

```bash
pip install -r requirements.txt
python src/generar_datos_simulados.py   # solo para la demo -- en un caso real ya existirían los Excels
python main.py --sin-correo             # corre todo el pipeline sin enviar email
```

## Configuración para el envío real (correo + IA)

Ninguna credencial va en el código — se leen de variables de entorno para poder subir
este repo a GitHub sin exponer nada.

**PowerShell (Windows):**
```powershell
$env:ANTHROPIC_API_KEY = "tu-api-key"
$env:EMAIL_REMITENTE   = "tu-correo@gmail.com"
$env:EMAIL_APP_PASSWORD = "tu-app-password-de-16-digitos"
```

- La API key de Anthropic se obtiene en [console.anthropic.com](https://console.anthropic.com).
- Gmail requiere una "App Password" (no tu contraseña normal) — se genera en
  `myaccount.google.com/apppasswords` con verificación en 2 pasos activada.
- Edita `EMAIL_DESTINATARIOS` en `config.py` con los correos que deben recibir el reporte.

Con las variables configuradas:
```bash
python main.py
```

## Cómo se automatizaría en producción (que corra solo, cada mes)

- **Windows:** Programador de tareas → nueva tarea → ejecutar `python main.py` el día 1
  de cada mes.
- **Alternativa multiplataforma:** la librería `schedule` de Python, o un cron job si se
  despliega en un servidor/VPS.

## Cómo se vendería como servicio freelance

- **Diagnóstico gratuito (20 min):** revisar cómo el cliente arma sus reportes hoy y
  cuánto tiempo le toma.
- **Entrega:** este mismo pipeline adaptado a sus Excels reales y sus destinatarios.
- **Modelo de precio sugerido:** cobro único por la implementación + tarifa mensual de
  mantenimiento (por si cambian columnas, agregan una sucursal, etc.) — esto es lo que
  lo convierte en ingreso recurrente, no en un solo pago.

## Limitaciones y siguientes pasos

- El consolidador requiere que las columnas de una sucursal nueva se agreguen al
  diccionario `MAPEO_COLUMNAS` en `consolidador.py` — no es 100% "mágico" para
  cualquier formato desconocido, y eso es intencional: es mejor que falle explícito a
  que adivine mal.
- El umbral de alerta (`UMBRAL_ALERTA_CAIDA` en `config.py`) es un valor fijo (15%) —
  en un caso real se ajustaría según la variabilidad histórica de cada negocio.
- Próximo paso natural: guardar el histórico de cada corrida para poder graficar
  tendencias de varios meses, no solo mes vs. mes anterior.
