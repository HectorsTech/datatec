import json
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR

NAVY = RGBColor(0x00, 0x33, 0x66)
BLUE = RGBColor(0x2B, 0x5B, 0x84)
LIGHT = RGBColor(0xF3, 0xF6, 0xFA)
ORANGE = RGBColor(0xD9, 0x77, 0x06)
GREEN = RGBColor(0x15, 0x80, 0x3D)
GRAY = RGBColor(0x55, 0x5F, 0x6B)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xB9, 0x1C, 0x1C)

FIG2, FIG3, FIGP = "figuras_cap2_clima/", "figuras_cap3_clima/", "figuras_presentacion/"
os.makedirs(FIGP, exist_ok=True)
res = json.load(open("resultados_cap3_clima.json", encoding="utf-8"))

# Gantt simplificado para la diapositiva del plan
act = [("A", 0, 3, 1), ("B", 3, 3, 1), ("C", 3, 3, 0), ("D", 6, 3, 0), ("E", 9, 1, 0), ("F", 10, 2, 1), ("G", 12, 2, 1),
       ("H", 14, 1, 2), ("I", 15, 1, 0), ("J", 16, 1, 2), ("K", 17, 1, 2), ("L", 18, 1, 2), ("M", 19, 2, 1), ("N", 21, 1, 0)]
colores = ["#003366", "#7FA7D1", "#D97706"]
fig, ax = plt.subplots(figsize=(7.2, 3.6))
for i, (a, s, d, r) in enumerate(act):
    ax.barh(i, d, left=s, color=colores[r], edgecolor="white")
for x, h in [(10, "H1 Charter"), (15, "H2 Base"), (19, "H3 Modelo"), (22, "H4 Reporte")]:
    ax.axvline(x, color="#B91C1C", ls="--", lw=1)
    ax.text(x, -1.1, h, ha="center", fontsize=8, color="#B91C1C", fontweight="bold")
ax.set_yticks(range(len(act)))
ax.set_yticklabels([a[0] for a in act])
ax.invert_yaxis()
ax.set_xticks([0, 3, 6, 9, 12, 14, 18, 21])
ax.set_xticklabels(["9 nov", "12", "15", "18", "21", "23", "27", "30 nov"])
ax.set_ylim(13.6, -1.6)
ax.grid(axis="x", color="lightgrey", ls="dashed")
for k, n in enumerate(["Héctor (Líder)", "Leonardo (Datos)", "Edgar (Validación)"]):
    ax.barh(0, 0, color=colores[k], label=n)
ax.legend(loc="lower left", fontsize=8, frameon=False, ncol=3, bbox_to_anchor=(0, -0.22))
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
plt.tight_layout()
plt.savefig(FIGP + "gantt.png", dpi=200)
plt.close()

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
W, H = prs.slide_width, prs.slide_height


def texto(slide, x, y, w, h, contenido, size=18, color=GRAY, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    lineas = contenido if isinstance(contenido, list) else [contenido]
    for i, l in enumerate(lineas):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        partes = l if isinstance(l, list) else [(l, bold, color)]
        for t, b, c in partes:
            r = p.add_run()
            r.text = t
            r.font.size = Pt(size)
            r.font.bold = b
            r.font.color.rgb = c
            r.font.name = "Calibri"
        p.alignment = align
        p.space_after = Pt(6)
    return tb


def caja(slide, x, y, w, h, fill=LIGHT, line=NAVY, forma=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(forma, x, y, w, h)
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    s.shadow.inherit = False
    if forma == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
    return s


def kpi(slide, x, y, w, valor, etiqueta, color=NAVY):
    caja(slide, x, y, w, Inches(1.35), fill=WHITE, line=color)
    texto(slide, x, y + Inches(0.08), w, Inches(0.7), valor, size=30, color=color, bold=True, align=PP_ALIGN.CENTER)
    texto(slide, x + Inches(0.1), y + Inches(0.75), w - Inches(0.2), Inches(0.55), etiqueta, size=12, color=GRAY,
          align=PP_ALIGN.CENTER)


num = [0]


def nueva(titulo, notas, subtitulo=None):
    num[0] += 1
    s = prs.slides.add_slide(BLANK)
    barra = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, Inches(1.0))
    barra.fill.solid()
    barra.fill.fore_color.rgb = NAVY
    barra.line.fill.background()
    texto(s, Inches(0.5), Inches(0.12), Inches(11.5), Inches(0.8), titulo, size=28, color=WHITE, bold=True,
          anchor=MSO_ANCHOR.MIDDLE)
    if subtitulo:
        texto(s, Inches(0.5), Inches(1.08), Inches(12.3), Inches(0.5), subtitulo, size=15, color=BLUE, bold=True)
    pie = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, H - Inches(0.35), W, Inches(0.35))
    pie.fill.solid()
    pie.fill.fore_color.rgb = LIGHT
    pie.line.fill.background()
    texto(s, Inches(0.5), H - Inches(0.36), Inches(9), Inches(0.35), "IN1002B · Equipo 6 · Green Skills", size=10,
          color=GRAY, anchor=MSO_ANCHOR.MIDDLE)
    texto(s, W - Inches(1.3), H - Inches(0.36), Inches(0.8), Inches(0.35), str(num[0]), size=10, color=GRAY,
          align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
    s.notes_slide.notes_text_frame.text = notas
    return s


def imagen(slide, ruta, x, y, w=None, h=None):
    return slide.shapes.add_picture(ruta, x, y, width=w, height=h)


m1, m3 = res["M1"], res["M3"]
E = {e["cod"]: e for e in res["escenarios"]}

# 1. Portada ------------------------------------------------------------------
num[0] += 1
s = prs.slides.add_slide(BLANK)
fondo = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
fondo.fill.solid()
fondo.fill.fore_color.rgb = NAVY
fondo.line.fill.background()
franja = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(5.05), W, Inches(0.08))
franja.fill.solid()
franja.fill.fore_color.rgb = ORANGE
franja.line.fill.background()
texto(s, Inches(0.8), Inches(0.7), Inches(11.5), Inches(0.5),
      "TECNOLÓGICO DE MONTERREY · IN1002B Desarrollo de Proyectos de Análisis de Datos", size=16,
      color=RGBColor(0xBF, 0xD3, 0xE8), bold=True)
texto(s, Inches(0.8), Inches(1.6), Inches(11.8), Inches(1.9),
      "¿Qué determina la huella de carbono de un país?", size=44, color=WHITE, bold=True)
texto(s, Inches(0.8), Inches(3.45), Inches(11.8), Inches(1.2),
      "Modelo de regresión lineal múltiple sobre las emisiones de CO2 per cápita de 185 economías (2021)",
      size=22, color=RGBColor(0xDD, 0xE6, 0xF0))
texto(s, Inches(0.8), Inches(5.35), Inches(8), Inches(1.6),
      ["Equipo 6 · Grupo 310 · Green Skills",
       "Héctor Roberto Hernández Jiménez · Leonardo Beguerisse Sandoval · Edgar Zúñiga García"],
      size=16, color=WHITE)
texto(s, Inches(0.8), Inches(6.45), Inches(11), Inches(0.5),
      "Profesores: Paola Cristina Núñez Corona y Enrique González Núñez · 30 de noviembre de 2026", size=13,
      color=RGBColor(0xBF, 0xD3, 0xE8))
s.notes_slide.notes_text_frame.text = ("(0:20) Presentación del equipo. En 10 minutos mostramos cómo pasamos de los "
                                       "datos del Banco Mundial a un modelo que dice qué variables pesan más en las "
                                       "emisiones de CO2 y qué decisiones las reducen.")

# 2. El reto ------------------------------------------------------------------
s = nueva("El reto y nuestra hipótesis",
          "(0:50) Pregunta del reto. Elegimos CO2 per cápita porque mide directo la huella y permite comparar países "
          "de cualquier tamaño. 2025 fue 1.44 °C más cálido que la era preindustrial y hay que reducir las emisiones "
          "a la mitad para 2030. Nuestra hipótesis: PIB y urbanización suben las emisiones, renovables las bajan.")
texto(s, Inches(0.6), Inches(1.35), Inches(6.2), Inches(1.4),
      [[("Pregunta: ", True, NAVY), ("¿qué variables determinan el cambio climático y cuánto pesa cada una?", False, GRAY)]],
      size=20)
texto(s, Inches(0.6), Inches(2.55), Inches(6.2), Inches(2.6),
      [[("Variable respuesta: ", True, NAVY), ("emisiones de CO2 per cápita (t/hab, sin uso de suelo), World Bank DataBank.", False, GRAY)],
       [("Por qué importa: ", True, NAVY), ("2025 fue 1.44 °C más cálido que 1850–1900; las emisiones deben bajar a la mitad para 2030 (OMM, 2026; ONU).", False, GRAY)],
       [("Objetivo: ", True, NAVY), ("un modelo con todas sus variables significativas (p < 0.05) que guíe a empresas y gobiernos.", False, GRAY)]],
      size=17)
caja(s, Inches(7.3), Inches(1.45), Inches(5.4), Inches(4.9))
texto(s, Inches(7.6), Inches(1.6), Inches(4.9), Inches(0.5), "Hipótesis de trabajo", size=20, color=NAVY, bold=True)
filas = [("PIB per cápita", "▲ sube", ORANGE), ("Población urbana", "▲ sube", ORANGE), ("Energía renovable", "▼ baja", GREEN),
         ("Industria (% del PIB)", "▲ moderado", ORANGE), ("Población y bosque", "≈ sin efecto", GRAY)]
for i, (v, e, c) in enumerate(filas):
    y = Inches(2.35 + 0.78 * i)
    texto(s, Inches(7.7), y, Inches(2.9), Inches(0.6), v, size=17, color=GRAY, bold=True)
    texto(s, Inches(10.5), y, Inches(2.0), Inches(0.6), e, size=17, color=c, bold=True)

# 3. Plan ---------------------------------------------------------------------
s = nueva("Plan del proyecto (Project Charter v2.0)",
          "(0:45) El proyecto duró 22 días naturales, del 9 al 30 de noviembre, con 25 días-actividad de esfuerzo. "
          "Cuatro hitos, todos cumplidos a tiempo. Con la retroalimentación del profesor corregimos el cronograma "
          "para cerrar el 30/11, homologamos roles y todo el análisis se hizo en Python. Costo: cero pesos.")
imagen(s, FIGP + "gantt.png", Inches(0.4), Inches(1.25), w=Inches(7.6))
kpi(s, Inches(8.4), Inches(1.4), Inches(2.2), "22 días", "09/11 → 30/11/2026")
kpi(s, Inches(10.8), Inches(1.4), Inches(2.2), "4 de 4", "hitos entregados a tiempo", GREEN)
kpi(s, Inches(8.4), Inches(3.0), Inches(2.2), "$0", "software libre y datos abiertos")
kpi(s, Inches(10.8), Inches(3.0), Inches(2.2), "5 · 5 · 4", "actividades por integrante")
texto(s, Inches(8.4), Inches(4.6), Inches(4.7), Inches(2.3),
      ["Ruta crítica: A → C → D → … → N",
       "Herramienta: Python (Jupyter)",
       "Riesgos clave: datos faltantes, multicolinealidad y normalidad → los tres controlados"],
      size=15)

# 4. Base de datos -----------------------------------------------------------
s = nueva("Base de datos: de 266 entidades a 185 economías confiables",
          "(0:55) DataBank traía regiones mezcladas con países, 2025 vacío y huecos. Elegimos 2021 como año de "
          "referencia, no inventamos la variable respuesta, quitamos la energía per cápita por 31% de faltantes y "
          "redundancia, y sacamos islas con CO2 imposible y el atípico de Palau. Quedaron 185 economías que cubren "
          "el 98.6% de la población mundial, con cero nulos y cada decisión documentada.")
pasos = [("266", "entidades en DataBank"), ("217", "sin agregados regionales"), ("203", "con dato de CO2"),
         ("190", "con todos los predictores"), ("186", "sin CO2 implausible"), ("185", "sin atípico extremo (Palau)")]
for i, (v, t) in enumerate(pasos):
    ancho = Inches(6.4 - 0.55 * i)
    x = Inches(0.6) + (Inches(6.4) - ancho) / 2
    c = caja(s, x, Inches(1.35 + 0.83 * i), ancho, Inches(0.72), fill=NAVY if i == 5 else BLUE, line=None)
    tf = c.text_frame
    tf.text = f"{v}  ·  {t}"
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    for r in tf.paragraphs[0].runs:
        r.font.size = Pt(15)
        r.font.bold = True
        r.font.color.rgb = WHITE
kpi(s, Inches(7.5), Inches(1.4), Inches(2.6), "98.6%", "de la población mundial cubierta")
kpi(s, Inches(10.3), Inches(1.4), Inches(2.6), "0 nulos", "en la base final", GREEN)
kpi(s, Inches(7.5), Inches(2.95), Inches(2.6), "217/217", "economías con decisión documentada")
kpi(s, Inches(10.3), Inches(2.95), Inches(2.6), "2021", "año más reciente con datos completos")
texto(s, Inches(7.5), Inches(4.55), Inches(5.4), Inches(2.4),
      ["• Logaritmos en CO2, PIB y población (asimetría 5.3 → −0.4)",
       "• Se excluyó el uso de energía per cápita: 31% de faltantes y r = 0.92 con el CO2",
       "• Correlaciones más fuertes: PIB (0.85), renovables (−0.73), urbanización (0.66)"], size=15)

# 5. Metodología ---------------------------------------------------------------
s = nueva("Metodología del análisis de datos",
          "(0:35) Seguimos seis fases, con las reglas de decisión fijadas antes de ver los resultados: alfa de 0.05, "
          "VIF menor a 5, potencia de 0.80 y residuales normales. Elegimos regresión log-log porque Box-Cox dio "
          "lambda cercano a cero y porque los coeficientes se leen como porcentajes: eso es lo que necesita quien decide.")
fases = [("1", "Variables y\ntipo de modelo", "Teoría + Box-Cox\n(λ = 0.14 → log)"),
         ("2", "Modelo\ninicial", "6 variables,\npruebas F y t"),
         ("3", "Residuales\ne influencia", "4 en 1, Durbin-Watson,\nBreusch-Pagan, Cook"),
         ("4", "Correlación\ny potencia", "r parcial, VIF,\nf² de Cohen"),
         ("5", "Optimización\ny normalidad", "Hacia atrás, HC3,\nAnderson-Darling, VC"),
         ("6", "Escenarios\nde decisión", "Predicción para\nMéxico con IC 95%")]
for i, (n, t, d) in enumerate(fases):
    x = Inches(0.45 + 2.1 * i)
    c = caja(s, x, Inches(1.6), Inches(1.9), Inches(1.6), fill=NAVY if i == 5 else LIGHT)
    texto(s, x, Inches(1.65), Inches(1.9), Inches(0.5), n, size=22, bold=True, color=WHITE if i == 5 else ORANGE,
          align=PP_ALIGN.CENTER)
    texto(s, x, Inches(2.15), Inches(1.9), Inches(1.0), t, size=15, bold=True, color=WHITE if i == 5 else NAVY,
          align=PP_ALIGN.CENTER)
    texto(s, x, Inches(3.35), Inches(1.9), Inches(1.0), d, size=12, color=GRAY, align=PP_ALIGN.CENTER)
    if i < 5:
        f = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, x + Inches(1.92), Inches(2.25), Inches(0.17), Inches(0.3))
        f.fill.solid()
        f.fill.fore_color.rgb = BLUE
        f.line.fill.background()
caja(s, Inches(0.45), Inches(4.75), Inches(12.4), Inches(1.95))
texto(s, Inches(0.75), Inches(4.85), Inches(12), Inches(1.8),
      [[("Modelo: ", True, NAVY), ("ln(CO2 pc) = β0 + β1·ln(PIB pc) + Σ βj·Xj + ε   (mínimos cuadrados, n = 185)", False, GRAY)],
       [("Criterios fijados de antemano: ", True, NAVY), ("α = 0.05 · VIF < 5 · potencia ≥ 0.80 · residuales normales · términos robustos (HC3 y sin influyentes)", False, GRAY)],
       [("Ventaja: ", True, NAVY), ("los coeficientes se leen como % de cambio en las emisiones (elasticidades).", False, GRAY)]],
      size=16)

# 6. Modelo inicial -------------------------------------------------------------
r1 = m1["resumen"]
s = nueva("Modelo inicial: explica 85% pero sobran variables",
          "(0:55) Con las seis variables el modelo explica el 85.9% y la prueba F es altamente significativa. Pero "
          "urbanización y bosque no son significativas, con p de 0.38 y 0.40. Los residuales están bien centrados y "
          "son independientes (Durbin-Watson 2.16), aunque la normalidad queda en el límite. Conclusión: hay que optimizar.")
imagen(s, FIG3 + "02_residuos_M1.png", Inches(6.9), Inches(1.2), h=Inches(4.25))
kpi(s, Inches(0.5), Inches(1.35), Inches(2.0), f"{r1['R2adj']:.1f}%", "R² ajustado")
kpi(s, Inches(2.65), Inches(1.35), Inches(2.0), f"{r1['F']:.0f}", "valor F (p < 0.001)")
kpi(s, Inches(4.8), Inches(1.35), Inches(1.9), f"{r1['DW']:.2f}", "Durbin-Watson")
filas = [("ln PIB per cápita", "+0.61", "< 0.001", True), ("Energía renovable", "−0.017", "< 0.001", True),
         ("Industria (% PIB)", "+0.021", "< 0.001", True), ("ln Población", "+0.047", "0.025", True),
         ("Población urbana", "+0.002", "0.376", False), ("Superficie forestal", "−0.001", "0.397", False)]
tabla = s.shapes.add_table(7, 3, Inches(0.5), Inches(2.95), Inches(6.2), Inches(3.4)).table
for j, h in enumerate(["Variable", "Coeficiente", "Valor p"]):
    tabla.cell(0, j).text = h
for i, (v, b, p, ok) in enumerate(filas, start=1):
    for j, t in enumerate([v, b, p]):
        cel = tabla.cell(i, j)
        cel.text = t
        cel.fill.solid()
        cel.fill.fore_color.rgb = WHITE if ok else RGBColor(0xFF, 0xF1, 0xE0)
for i in range(7):
    for j in range(3):
        cel = tabla.cell(i, j)
        for p in cel.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(14)
                r.font.bold = i == 0 or (i >= 5)
                r.font.color.rgb = WHITE if i == 0 else (ORANGE if i >= 5 else GRAY)
        if i == 0:
            cel.fill.solid()
            cel.fill.fore_color.rgb = NAVY
texto(s, Inches(6.9), Inches(5.55), Inches(6.0), Inches(1.4),
      ["Residuales centrados e independientes; normalidad en el límite (Shapiro-Wilk p = 0.047).",
       "2 de 6 variables no significativas → no cumple el objetivo SMART."], size=14)

# 7. Correlación y potencia ---------------------------------------------------
s = nueva("¿Por qué la urbanización deja de importar?",
          "(0:50) La urbanización tiene correlación de 0.66 con el CO2, pero al controlar por el PIB cae a 0.07: los "
          "países urbanos emiten más porque son más ricos. No hay multicolinealidad, todos los VIF son menores a 2.7. "
          "La potencia para urbanización y bosque es de solo 0.14 y para detectar efectos así de pequeños harían falta "
          "unos 400 países, más de los que existen. Son efectos sin relevancia práctica.")
imagen(s, FIG3 + "04_correlacion_simple_parcial.png", Inches(0.9), Inches(1.15), h=Inches(4.2))
kpi(s, Inches(0.6), Inches(5.55), Inches(3.0), "0.66 → 0.07", "urbanización: r simple vs. parcial", ORANGE)
kpi(s, Inches(3.8), Inches(5.55), Inches(2.8), "VIF < 2.7", "sin multicolinealidad", GREEN)
kpi(s, Inches(6.8), Inches(5.55), Inches(2.8), "Potencia 0.14", "urbana y bosque (efecto mínimo)", ORANGE)
kpi(s, Inches(9.8), Inches(5.55), Inches(3.0), "≈ 400 países", "necesarios para detectar f² = 0.02")

# 8. Optimización -------------------------------------------------------------
comp = res["comparacion"]
s = nueva("Optimización del modelo en tres pasos",
          "(1:00) Paso 1: eliminación hacia atrás, salen bosque y urbanización sin perder ajuste. Paso 2: cambiamos "
          "renovables por el logaritmo de la energía no renovable, porque el CO2 sale de la parte fósil; así el "
          "coeficiente es una elasticidad. Paso 3: exigimos que cada variable resista errores robustos y quitar países "
          "influyentes; la población no lo cumple y empeora la normalidad. Resultado: M3, con tres variables, la "
          "única versión que cumple todo.")
pasos = [("1", "Eliminación hacia atrás", "Salen bosque (p = 0.40) y urbanización (p = 0.33). El R² ajustado no baja."),
         ("2", "Modificar una variable", "Renovables → ln(100 − renovables): el CO2 depende de la fracción fósil."),
         ("3", "Exigir robustez", "La población aporta solo 0.4 pp de R² y rompe la normalidad → sale.")]
for i, (n, t, d) in enumerate(pasos):
    y = Inches(1.35 + 1.25 * i)
    c = caja(s, Inches(0.5), y, Inches(0.8), Inches(1.0), fill=NAVY, line=None, forma=MSO_SHAPE.OVAL)
    c.text_frame.text = n
    c.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
    c.text_frame.paragraphs[0].runs[0].font.size = Pt(24)
    c.text_frame.paragraphs[0].runs[0].font.bold = True
    texto(s, Inches(1.5), y - Inches(0.02), Inches(4.8), Inches(0.5), t, size=18, color=NAVY, bold=True)
    texto(s, Inches(1.5), y + Inches(0.42), Inches(4.8), Inches(0.8), d, size=14)
mods = [("M1 inicial", "M1 (inicial)", 6), ("M2 hacia atrás", "M2 (hacia atrás)", 4),
        ("M2b + variable nueva", "M2b (ln no renov.)", 4), ("M3 optimizado", "M3 (optimizado)", 3)]
tabla = s.shapes.add_table(5, 5, Inches(6.5), Inches(1.35), Inches(6.4), Inches(2.9)).table
for j, w in enumerate([2.4, 0.7, 1.0, 0.9, 1.4]):
    tabla.columns[j].width = Inches(w)
for j, h in enumerate(["Modelo", "Var.", "R² aj.", "No sig.", "p normalidad"]):
    tabla.cell(0, j).text = h
for i, (et, k, nv) in enumerate(mods, start=1):
    c = comp[k]
    vals = [et, str(nv), f"{c['R2adj']:.1f}%", str(c["nosig"]), f"{c['pAD']:.3f}"]
    for j, t in enumerate(vals):
        tabla.cell(i, j).text = t
for i in range(5):
    for j in range(5):
        cel = tabla.cell(i, j)
        cel.fill.solid()
        cel.fill.fore_color.rgb = NAVY if i == 0 else (RGBColor(0xEC, 0xFD, 0xF3) if i == 4 else WHITE)
        for p in cel.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(14)
                r.font.bold = i in (0, 4)
                r.font.color.rgb = WHITE if i == 0 else (GREEN if i == 4 else GRAY)
texto(s, Inches(6.5), Inches(4.75), Inches(6.4), Inches(2.2),
      ["M3 pierde solo 0.4 pp de R² ajustado frente a M1, con la mitad de variables.",
       "Es el único con: 100% de variables significativas, normalidad aceptada, VIF ≤ 1.43 y menor error en validación cruzada.",
       "Se probaron y descartaron: continente, curva de Kuznets e interacciones (no robustas)."], size=14)

# 9. Modelo final ---------------------------------------------------------------
r3 = m3["resumen"]
s = nueva("Modelo final: tres variables explican el 85% de las emisiones",
          "(1:10) Esta es la respuesta al reto. Ecuación final. Lectura: 10% más PIB per cápita se asocia con 6.1% "
          "más emisiones; bajar 10% la energía fósil las reduce 7.5%; cada punto de industria en el PIB las sube "
          "2.7%. El PIB aporta 56 de los 85 puntos del R², la matriz energética 24 y la industria 6. Todas con p "
          "menor a 0.001, potencia 1.0 y residuales normales.")
caja(s, Inches(0.5), Inches(1.3), Inches(12.35), Inches(0.85), fill=RGBColor(0xEC, 0xFD, 0xF3), line=GREEN)
texto(s, Inches(0.6), Inches(1.33), Inches(12.2), Inches(0.8),
      "ln(CO2 pc) = −8.46 + 0.62·ln(PIB pc) + 0.74·ln(100 − % renovables) + 0.026·(% industria)",
      size=22, color=NAVY, bold=True, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
efectos = [("+6.1%", "de CO2 por cada 10%\nmás de PIB per cápita", ORANGE),
           ("−7.5%", "de CO2 por cada 10%\nmenos de energía fósil", GREEN),
           ("+2.7%", "de CO2 por cada punto\nmás de industria en el PIB", ORANGE)]
for i, (v, t, c) in enumerate(efectos):
    x = Inches(0.5 + 2.75 * i)
    caja(s, x, Inches(2.45), Inches(2.55), Inches(1.9), fill=WHITE, line=c)
    texto(s, x, Inches(2.5), Inches(2.55), Inches(0.8), v, size=36, color=c, bold=True, align=PP_ALIGN.CENTER)
    texto(s, x, Inches(3.35), Inches(2.55), Inches(1.0), t, size=13, align=PP_ALIGN.CENTER)
texto(s, Inches(0.5), Inches(4.6), Inches(8), Inches(0.5), "¿Cuánto pesa cada variable? (puntos del R² = 85.3%)",
      size=16, color=NAVY, bold=True)
pesos = [("PIB per cápita", 55.6, NAVY), ("Matriz energética", 23.9, BLUE), ("Industria", 5.8, ORANGE)]
for i, (v, p, c) in enumerate(pesos):
    y = Inches(5.15 + 0.55 * i)
    texto(s, Inches(0.5), y, Inches(2.3), Inches(0.45), v, size=14, bold=True)
    b = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(2.8), y + Inches(0.06), Inches(5.0 * p / 55.6), Inches(0.36))
    b.fill.solid()
    b.fill.fore_color.rgb = c
    b.line.fill.background()
    texto(s, Inches(2.9 + 5.0 * p / 55.6), y, Inches(1.2), Inches(0.45), f"{p:.1f} pp", size=14, bold=True, color=c)
imagen(s, FIG3 + "07_residuos_M3.png", Inches(8.85), Inches(2.4), w=Inches(4.1))
texto(s, Inches(8.85), Inches(5.3), Inches(4.1), Inches(1.6),
      [f"R² aj. = {r3['R2adj']:.1f}% · R² pred. = {r3['R2pred']:.1f}%",
       "p < 0.001 en todo · potencia = 1.00",
       f"Normalidad: Anderson-Darling p = {m3['normalidad']['pAD']:.2f} ✓"], size=13, color=GREEN)

# 10. Escenarios --------------------------------------------------------------
s = nueva("Escenarios de decisión para México",
          "(1:10) Aplicamos el modelo a México: 3.55 toneladas por habitante y 453 millones de toneladas en 2021. "
          "Subir renovables de 13 a 35% reduce 19% las emisiones, 88 megatoneladas. Si el PIB crece 20% sin cambiar "
          "la energía, las emisiones suben 12%; pero con 25% de renovables el crecimiento es neutro y con 35% "
          "crecemos y bajamos emisiones. La combinación de renovables e industria logra −26%.")
imagen(s, FIG3 + "10_escenarios_mexico.png", Inches(0.35), Inches(1.25), w=Inches(8.2))
kpi(s, Inches(8.85), Inches(1.35), Inches(4.1), f"{E['E2']['cambio_pct']:.1f}%",
    f"renovables 13% → 35% ({E['E2']['mt_dif']:.0f} Mt de CO2 al año)", GREEN)
kpi(s, Inches(8.85), Inches(2.9), Inches(4.1), f"{res['ren_compensa_20']:.1f}%",
    "de renovables para crecer 20% sin emitir más", NAVY)
kpi(s, Inches(8.85), Inches(4.45), Inches(4.1), f"{E['E8']['cambio_pct']:.1f}%",
    "renovables 35% + industria −3 pp (combinado)", GREEN)
texto(s, Inches(0.5), Inches(5.6), Inches(8.1), Inches(1.4),
      ["Palanca principal: la matriz energética (es la que se puede decidir).",
       "Crecer no obliga a emitir más: la transición energética permite desacoplar."], size=15, color=NAVY, bold=True)

# 11. Conclusiones ------------------------------------------------------------
s = nueva("Conclusiones y recomendaciones",
          "(0:50) Respondimos la pregunta: PIB, matriz energética e industria explican el 85% de las diferencias entre "
          "países. La hipótesis se cumple en 4 de 5 partes; la urbanización no tiene efecto propio. Cumplimos los "
          "objetivos SMART. Recomendación: como no se quiere reducir el ingreso, hay que actuar sobre la energía y la "
          "eficiencia productiva. Limitación: son asociaciones entre países en 2021, no causalidad.")
col = [("Lo que encontramos", NAVY,
        ["3 variables explican el 85.3% de las emisiones per cápita",
         "PIB (56 pp) > matriz energética (24 pp) > industria (6 pp)",
         "Hipótesis confirmada en 4 de 5 partes: la urbanización no tiene efecto propio",
         "Objetivos SMART cumplidos: 100% de variables con p < 0.001"]),
       ("Qué recomendamos", GREEN,
        ["Gobiernos: llevar las renovables a ≥ 35% del consumo final",
         "Empresas: cada 10% menos de energía fósil ≈ 7.5% menos huella",
         "Crecer con transición energética para desacoplar emisiones",
         "Migrar a procesos menos intensivos en energía"]),
       ("Límites", ORANGE,
        ["Asociaciones entre países (2021), no causalidad",
         "Renovables incluye biomasa tradicional",
         "Excluye emisiones por uso de suelo",
         "Intervalo individual amplio (factor ≈ 2.8)"])]
for i, (t, c, items) in enumerate(col):
    x = Inches(0.5 + 4.2 * i)
    caja(s, x, Inches(1.35), Inches(3.95), Inches(5.4), fill=WHITE, line=c)
    franja = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, Inches(1.35), Inches(3.95), Inches(0.65))
    franja.fill.solid()
    franja.fill.fore_color.rgb = c
    franja.line.fill.background()
    texto(s, x, Inches(1.38), Inches(3.95), Inches(0.6), t, size=19, color=WHITE, bold=True, align=PP_ALIGN.CENTER,
          anchor=MSO_ANCHOR.MIDDLE)
    texto(s, x + Inches(0.2), Inches(2.2), Inches(3.55), Inches(4.4), ["• " + it for it in items], size=15)

# 12. Cierre ------------------------------------------------------------------
num[0] += 1
s = prs.slides.add_slide(BLANK)
fondo = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, W, H)
fondo.fill.solid()
fondo.fill.fore_color.rgb = NAVY
fondo.line.fill.background()
texto(s, Inches(0.8), Inches(2.3), Inches(11.7), Inches(1.2), "Gracias", size=54, color=WHITE, bold=True,
      align=PP_ALIGN.CENTER)
texto(s, Inches(0.8), Inches(3.6), Inches(11.7), Inches(1.0),
      "La huella de carbono depende del ingreso, pero se decide con la energía.", size=24,
      color=RGBColor(0xDD, 0xE6, 0xF0), align=PP_ALIGN.CENTER)
texto(s, Inches(0.8), Inches(5.6), Inches(11.7), Inches(0.6), "¿Preguntas? · Equipo 6 · Green Skills", size=16,
      color=RGBColor(0xBF, 0xD3, 0xE8), align=PP_ALIGN.CENTER)
s.notes_slide.notes_text_frame.text = "(0:10) Cierre y preguntas. Tiempo total estimado: 9 min 50 s."

salida = "Entregables completos/Entrega final/Presentacion_Equipo6_Green_Skills.pptx"
prs.save(salida)
print("ok", salida, num[0], "diapositivas")
