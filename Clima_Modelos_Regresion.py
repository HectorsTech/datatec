# %% [markdown]
# # IN1002B: DESARROLLO DE PROYECTOS DE ANÁLISIS DE DATOS
# ## Reto Cambio Climático y Huella de Carbono · Capítulo 3: Modelos Estadísticos de Datos
# ### Equipo 6 · Green Skills | Fuente: World Bank DataBank (World Development Indicators)
#
# **Pregunta del reto:** ¿qué variables determinan el cambio climático y cuánto pesa cada una?
# **Variable respuesta:** emisiones de CO2 per cápita excluyendo LULUCF (`EN.GHG.CO2.PC.CE.AR5`, t CO2e/hab), año 2021.
# **Objetivo de este notebook:** construir, diagnosticar y optimizar un modelo de regresión lineal múltiple y usarlo para generar escenarios de decisión.
#
# ## Contenido
#
# 1. Leer archivos (`Clima_limpio.csv`)
# 2. Variables y tipo de modelo
# 3. Modelo inicial de regresión
# 4. Análisis de residuales
# 5. Correlación y potencia de la prueba
# 6. Optimización del modelo
# 7. Normalidad de los residuales
# 8. Escenarios de decisión
# 9. Archivos finales

# %%
# importamos librerías
import warnings
warnings.filterwarnings("ignore")

# %%
import numpy as np # librería para poder usar arreglos
import pandas as pd # librería para poder usar DataFrames (tablas)
import matplotlib.pyplot as plt # to plot
import seaborn as sns # to plot
import json
import os
from scipy import stats # estadística (pruebas de normalidad, Box-Cox, F no central)
import statsmodels.api as sm # regresión y diagnósticos
import statsmodels.formula.api as smf
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.stats.diagnostic import het_breuschpagan, lilliefors
from statsmodels.stats.stattools import durbin_watson

pd.set_option("display.max_columns", 30)
pd.set_option("display.width", 220)

CARPETA_FIG = "figuras_cap3_clima" # gráficas para el reporte (Capítulo 3)
os.makedirs(CARPETA_FIG, exist_ok=True)

NAVY, BLUE, ORANGE, GREEN = "#003366", "#2B5B84", "#D97706", "#15803D" # colores institucionales
ALPHA = 0.05
res = {}

def guardar(nombre):
    plt.savefig(os.path.join(CARPETA_FIG, nombre), dpi=170, bbox_inches="tight")

# Nombres descriptivos para títulos, ejes y tablas
NOMBRES = {"Intercept": "Constante", "log_pib_pc": "ln PIB per cápita", "renovable_pct": "Energía renovable (%)",
           "urbana_pct": "Población urbana (%)", "industria_pct": "Industria (% del PIB)",
           "log_poblacion": "ln Población total", "bosque_pct": "Superficie forestal (%)",
           "log_fosil_pct": "ln Energía no renovable (%)", "pib_pc": "PIB per cápita", "poblacion": "Población total",
           "log_co2_pc": "ln CO2 per cápita"}
UNIDADES = {"log_pib_pc": "ln(PIB per cápita, US$)", "renovable_pct": "Energía renovable (% del consumo final)",
            "urbana_pct": "Población urbana (% del total)", "industria_pct": "Industria (% del PIB)",
            "log_poblacion": "ln(población total)", "bosque_pct": "Superficie forestal (% del territorio)",
            "log_fosil_pct": "ln(energía no renovable, % del consumo final)"}

# %% [markdown]
# ## 1. Leer archivos

# %%
df = pd.read_csv("Clima_limpio.csv", encoding="utf-8-sig")
df["fosil_pct"] = 100 - df["renovable_pct"] # participación de energía no renovable
df["log_fosil_pct"] = np.log(df["fosil_pct"])
df["continente"] = pd.Categorical(df["continente"], ["Europa", "África", "América", "Asia", "Oceanía"])
n = len(df)
res["n"] = n

print(df.head())
print("")
print(df.shape)
print("")
print(round(df.describe(), 2).T)

# %% [markdown]
# ## 2. Variables y tipo de modelo

# %%
PRED6 = ["log_pib_pc", "renovable_pct", "urbana_pct", "industria_pct", "log_poblacion", "bosque_pct"]
F0 = "co2_pc ~ pib_pc + renovable_pct + urbana_pct + industria_pct + poblacion + bosque_pct" # escala original
F1 = "log_co2_pc ~ " + " + ".join(PRED6) # modelo inicial (log-log)

# Box-Cox de la respuesta original: lambda cercano a 0 respalda el logaritmo
lam = float(stats.boxcox_normmax(df["co2_pc"], method="mle"))
_, _, ci_lam = stats.boxcox(df["co2_pc"], alpha=0.05)
res["boxcox"] = dict(lam=lam, lo=float(ci_lam[0]), hi=float(ci_lam[1]))
print(f"Box-Cox: lambda = {lam:.3f}  (IC 95%: {ci_lam[0]:.3f} a {ci_lam[1]:.3f})")

# %%
def fit(f, data=df):
    return smf.ols(f, data).fit()

def ad_test(x):
    # Anderson-Darling con valor p ajustado (D'Agostino y Stephens, 1986)
    x = np.sort((x - x.mean()) / x.std(ddof=1))
    k = len(x)
    cdf = np.clip(stats.norm.cdf(x), 1e-300, 1 - 1e-16)
    i = np.arange(1, k + 1)
    a2 = -k - np.mean((2 * i - 1) * (np.log(cdf) + np.log(1 - cdf[::-1])))
    a = a2 * (1 + 0.75 / k + 2.25 / k ** 2)
    if a >= 0.6:
        p = np.exp(1.2937 - 5.709 * a + 0.0186 * a ** 2)
    elif a >= 0.34:
        p = np.exp(0.9177 - 4.279 * a - 1.38 * a ** 2)
    elif a >= 0.2:
        p = 1 - np.exp(-8.318 + 42.796 * a - 59.938 * a ** 2)
    else:
        p = 1 - np.exp(-13.436 + 101.14 * a - 223.73 * a ** 2)
    return float(a2), float(min(p, 1.0))

def normalidad(x):
    x = np.asarray(x)
    a2, pad = ad_test(x)
    sw, psw = stats.shapiro(x)
    ks, pks = lilliefors(x, dist="norm")
    jb = stats.jarque_bera(x)
    return dict(AD=a2, pAD=pad, SW=float(sw), pSW=float(psw), KS=float(ks), pKS=float(pks),
                JB=float(jb.statistic), pJB=float(jb.pvalue), asim=float(stats.skew(x)), curt=float(stats.kurtosis(x)))

def resumen(m, y):
    infl = m.get_influence()
    h = infl.hat_matrix_diag
    press = float(np.sum((m.resid / (1 - h)) ** 2))
    sst = float(np.sum((y - y.mean()) ** 2))
    rs = infl.resid_studentized_internal
    p = m.df_model + 1
    bp = het_breuschpagan(m.resid, m.model.exog)
    return dict(S=float(np.sqrt(m.mse_resid)), R2=100 * m.rsquared, R2adj=100 * m.rsquared_adj,
                R2pred=100 * (1 - press / sst), F=float(m.fvalue), pF=float(m.f_pvalue), k=int(m.df_model),
                gl=int(m.df_resid), AIC=float(m.aic), BIC=float(m.bic), DW=float(durbin_watson(m.resid)),
                BP=float(bp[0]), pBP=float(bp[1]),
                grandes=df.loc[np.abs(rs) > 2, "pais"].tolist(),
                palanca=df.loc[h > 3 * p / n, "pais"].tolist(),
                cook=df.loc[infl.cooks_distance[0] > 4 / n, "pais"].tolist()), rs, h, infl.cooks_distance[0]

def vifs(m):
    X = pd.DataFrame(m.model.exog, columns=m.model.exog_names)
    return {c: float(variance_inflation_factor(X.values, i)) for i, c in enumerate(X.columns) if c != "Intercept"}

def coef_tabla(m):
    v = vifs(m)
    ci = m.conf_int()
    return {c: dict(coef=float(m.params[c]), se=float(m.bse[c]), t=float(m.tvalues[c]), p=float(m.pvalues[c]),
                    lo=float(ci.loc[c, 0]), hi=float(ci.loc[c, 1]), vif=v.get(c)) for c in m.params.index}

def anova_tabla(m):
    t = sm.stats.anova_lm(m, typ=2)
    return {i: dict(gl=float(r.df), sc=float(r.sum_sq), F=None if np.isnan(r.F) else float(r.F),
                    p=None if np.isnan(r["PR(>F)"]) else float(r["PR(>F)"])) for i, r in t.iterrows()}

def poder_F(f2, u, v, alpha=ALPHA):
    lam = f2 * (u + v + 1) # parámetro de no centralidad (Cohen)
    return float(1 - stats.ncf.cdf(stats.f.ppf(1 - alpha, u, v), u, v, lam))

def n_requerido(f2, u, k_total, poder=0.8):
    for nn in range(k_total + 3, 100000):
        if poder_F(f2, u, nn - k_total - 1) >= poder:
            return nn

def poder_terminos(m, terms, formula_base):
    out = {}
    for t in terms:
        red = fit(formula_base.split("~")[0] + "~ " + " + ".join(x for x in terms if x != t))
        f2 = (m.rsquared - red.rsquared) / (1 - m.rsquared)
        out[t] = dict(f2=float(f2), dR2=100 * float(m.rsquared - red.rsquared),
                      poder=poder_F(f2, 1, int(m.df_resid)), poder_peq=poder_F(0.02, 1, int(m.df_resid)))
    return out

def guardar_modelo(nombre, m, y, terms=None, base=None):
    r, rs, h, cook = resumen(m, y)
    res[nombre] = dict(formula=m.model.formula, resumen=r, coef=coef_tabla(m), anova=anova_tabla(m),
                       normalidad=normalidad(rs), poder_global=poder_F(m.rsquared / (1 - m.rsquared),
                                                                       int(m.df_model), int(m.df_resid)),
                       f2=float(m.rsquared / (1 - m.rsquared)))
    if terms:
        res[nombre]["poder_terminos"] = poder_terminos(m, terms, base)
    return rs, h, cook

def tabla_coeficientes(nombre):
    t = pd.DataFrame(res[nombre]["coef"]).T
    t.index = [NOMBRES.get(i, i) for i in t.index]
    return round(t, 5)

def grafica_4en1(m, rs, titulo, eje_ajuste, archivo):
    fig, ax = plt.subplots(2, 2, figsize=(10.5, 7.2))
    (osm, osr), (sl, ic, _) = stats.probplot(rs, dist="norm")
    ax[0, 0].scatter(osr, osm, s=12, color=BLUE, alpha=.75)
    ax[0, 0].plot(sl * osm + ic, osm, color=ORANGE, lw=1.3)
    ticks = [1, 5, 10, 20, 50, 80, 90, 95, 99]
    ax[0, 0].set_yticks(stats.norm.ppf(np.array(ticks) / 100))
    ax[0, 0].set_yticklabels([str(t) for t in ticks])
    ax[0, 0].set_title('PROBABILIDAD NORMAL', fontweight='bold', fontsize=10)
    ax[0, 0].set_xlabel('Residuo estandarizado')
    ax[0, 0].set_ylabel('Porcentaje acumulado')
    ax[0, 1].scatter(m.fittedvalues, rs, s=12, color=BLUE, alpha=.75)
    ax[0, 1].axhline(0, color=ORANGE, lw=1.2)
    for lim in (-2, 2):
        ax[0, 1].axhline(lim, color='grey', linestyle='dashed', lw=1)
    for i in np.where(np.abs(rs) > 2.5)[0]:
        ax[0, 1].annotate(df["pais"].iloc[i], (m.fittedvalues.iloc[i], rs[i]), fontsize=7, xytext=(3, 2),
                          textcoords="offset points")
    ax[0, 1].set_title('RESIDUOS VS VALORES AJUSTADOS', fontweight='bold', fontsize=10)
    ax[0, 1].set_xlabel(eje_ajuste)
    ax[0, 1].set_ylabel('Residuo estandarizado')
    ax[1, 0].hist(rs, bins=20, color=BLUE, edgecolor='white')
    ax[1, 0].set_title('HISTOGRAMA DE RESIDUOS', fontweight='bold', fontsize=10)
    ax[1, 0].set_xlabel('Residuo estandarizado')
    ax[1, 0].set_ylabel('Número de economías')
    ax[1, 1].plot(np.arange(1, len(rs) + 1), rs, "o-", ms=3, lw=.6, color=BLUE)
    ax[1, 1].axhline(0, color=ORANGE, lw=1.2)
    ax[1, 1].set_title('RESIDUOS VS ORDEN DE LOS DATOS', fontweight='bold', fontsize=10)
    ax[1, 1].set_xlabel('Orden de observación (alfabético por código de país)')
    ax[1, 1].set_ylabel('Residuo estandarizado')
    for a in ax.ravel():
        a.grid(color='grey', linestyle='dashed', alpha=0.4)
    fig.suptitle(titulo, fontweight='bold', color=NAVY)
    plt.tight_layout()
    guardar(archivo)
    plt.show()

# %% [markdown]
# ## 3. Modelo inicial de regresión

# %%
# Referencia en escala original (M0)
m0 = fit(F0)
rs0, _, _ = guardar_modelo("M0", m0, df["co2_pc"])
print(m0.summary())

# %%
# Modelo inicial M1: seis variables candidatas en la escala recomendada en el Capítulo 2
m1 = fit(F1)
rs1, h1, cook1 = guardar_modelo("M1", m1, df["log_co2_pc"], PRED6, F1)
print(m1.summary())
print("")
print(tabla_coeficientes("M1"))

# %% [markdown]
# ## 4. Análisis de residuales

# %%
grafica_4en1(m0, rs0, "RESIDUOS DEL MODELO M0 (EMISIONES DE CO2 EN ESCALA ORIGINAL)",
             "Emisiones de CO2 ajustadas (t por habitante)", "01_residuos_M0.png")
grafica_4en1(m1, rs1, "RESIDUOS DEL MODELO INICIAL M1 (ln DE LAS EMISIONES DE CO2 PER CÁPITA)",
             "ln(CO2 per cápita) ajustado", "02_residuos_M1.png")

# %%
fig, ax = plt.subplots(2, 3, figsize=(12, 6.5))
for a, v in zip(ax.ravel(), PRED6):
    a.scatter(df[v], rs1, s=10, color=BLUE, alpha=.7)
    a.axhline(0, color='k', lw=1)
    low = sm.nonparametric.lowess(rs1, df[v], frac=.6)
    a.plot(low[:, 0], low[:, 1], color=ORANGE, lw=2)
    a.grid(color='grey', linestyle='dashed', alpha=0.4)
    a.set_title(NOMBRES[v].upper(), fontweight='bold', fontsize=9)
    a.set_xlabel(UNIDADES[v])
    a.set_ylabel('Residuo estandarizado')
fig.suptitle("RESIDUOS DEL MODELO INICIAL CONTRA CADA PREDICTOR (TENDENCIA LOWESS EN NARANJA)", color=NAVY, fontweight='bold')
plt.tight_layout()
guardar("03_residuos_vs_predictores_M1.png")
plt.show()

# %%
print("Durbin-Watson M1:", round(res["M1"]["resumen"]["DW"], 3))
print("Breusch-Pagan M1: chi2 =", round(res["M1"]["resumen"]["BP"], 2), "| valor p =", round(res["M1"]["resumen"]["pBP"], 4))
print("")
print("Residuo estandarizado |r| > 2:", res["M1"]["resumen"]["grandes"])
print("Palanca alta (h > 3p/n):", res["M1"]["resumen"]["palanca"])
print("D de Cook > 4/n:", res["M1"]["resumen"]["cook"])
print("D de Cook máxima:", round(cook1.max(), 3), "-", df["pais"].iloc[cook1.argmax()])

# %% [markdown]
# ## 5. Correlación y potencia de la prueba

# %%
cand = ["log_co2_pc", "log_pib_pc", "renovable_pct", "log_fosil_pct", "urbana_pct", "industria_pct",
        "log_poblacion", "bosque_pct"]
Cm = df[cand].corr()
res["corr"] = {c: dict(r=float(Cm.loc[c, "log_co2_pc"]), p=float(stats.pearsonr(df[c], df["log_co2_pc"])[1]))
               for c in cand[1:]}

# Correlación parcial: relación con la respuesta después de descontar a los demás predictores de M1
parc = {}
for v in PRED6:
    otros = [x for x in PRED6 if x != v]
    ry = fit("log_co2_pc ~ " + " + ".join(otros)).resid
    rx = fit(f"{v} ~ " + " + ".join(otros)).resid
    r, p = stats.pearsonr(rx, ry)
    parc[v] = dict(r=float(r), p=float(p))
res["parcial"] = parc

fig, ax = plt.subplots(1, 2, figsize=(13, 5.2), gridspec_kw=dict(width_ratios=[1.25, 1]))
lbl = [NOMBRES[c] for c in cand]
sns.heatmap(Cm, annot=True, fmt=".2f", cmap="RdBu_r", center=0, vmin=-1, vmax=1, ax=ax[0],
            mask=np.triu(np.ones_like(Cm, dtype=bool), 1), xticklabels=lbl, yticklabels=lbl, annot_kws={"size": 8})
ax[0].set_title('CORRELACIÓN DE PEARSON ENTRE VARIABLES', fontweight='bold')
pr = pd.DataFrame({"Simple": [res["corr"][v]["r"] for v in PRED6], "Parcial": [parc[v]["r"] for v in PRED6]},
                  index=[NOMBRES[v] for v in PRED6])
pr.plot.barh(ax=ax[1], color=[BLUE, ORANGE])
ax[1].axvline(0, color='black', lw=.8)
ax[1].grid(color='grey', linestyle='dashed', alpha=0.4)
ax[1].set_title('CORRELACIÓN CON EL ln DE LAS EMISIONES DE CO2', fontweight='bold')
ax[1].set_xlabel('Coeficiente de correlación (r)')
ax[1].invert_yaxis()
plt.tight_layout()
guardar("04_correlacion_simple_parcial.png")
plt.show()

# %%
k1 = int(m1.df_model)
res["n_req"] = dict(peq=n_requerido(0.02, 1, k1), med=n_requerido(0.15, 1, k1), gde=n_requerido(0.35, 1, k1), det80=None)
for f2 in np.arange(0.001, 0.2, 0.0005): # efecto mínimo detectable con potencia 0.80 y n = 185
    if poder_F(f2, 1, n - k1 - 1) >= 0.8:
        res["n_req"]["det80"] = float(f2)
        break

tabla_pot = pd.DataFrame({"r simple": {v: res["corr"][v]["r"] for v in PRED6}, "r parcial": {v: parc[v]["r"] for v in PRED6},
                          "VIF": {v: res["M1"]["coef"][v]["vif"] for v in PRED6},
                          "f2 parcial": {v: res["M1"]["poder_terminos"][v]["f2"] for v in PRED6},
                          "Potencia": {v: res["M1"]["poder_terminos"][v]["poder"] for v in PRED6}})
tabla_pot.index = [NOMBRES[v] for v in tabla_pot.index]
print(round(tabla_pot, 3))
print("")
print("Potencia de la prueba F global de M1:", round(res["M1"]["poder_global"], 4))
print("Tamaño de muestra requerido (potencia 0.80):", res["n_req"])

# %%
nn = np.arange(20, 801, 5)
plt.figure(figsize=(8.6, 4.3))
for f2, lab, col in [(0.02, "Efecto pequeño (f² = 0.02)", ORANGE), (0.15, "Efecto mediano (f² = 0.15)", BLUE),
                     (0.35, "Efecto grande (f² = 0.35)", NAVY)]:
    plt.plot(nn, [poder_F(f2, 1, max(k - k1 - 1, 1)) for k in nn], label=lab, color=col, lw=2)
plt.axhline(0.8, color='grey', linestyle='dashed', lw=1)
plt.axvline(n, color='grey', linestyle='dotted', lw=1.2)
plt.text(n + 8, 0.05, f"Muestra del reto: {n} economías", color='grey')
plt.ylim(0, 1.02)
plt.grid(color='grey', linestyle='dashed', alpha=0.4)
plt.title(f'POTENCIA PARA DETECTAR EL EFECTO DE UNA VARIABLE (α = 0.05; {k1} PREDICTORES)', fontweight='bold', fontsize=10)
plt.xlabel('Número de economías en la muestra')
plt.ylabel('Potencia de la prueba (1 - β)')
plt.legend(loc="lower right")
guardar("05_curvas_potencia.png")
plt.show()

# %% [markdown]
# ## 6. Optimización del modelo

# %%
# Paso 1. Eliminación hacia atrás (alfa = 0.05)
pasos = []
terms = PRED6.copy()
while True:
    m = fit("log_co2_pc ~ " + " + ".join(terms))
    pv = m.pvalues.drop("Intercept")
    peor = pv.idxmax()
    pasos.append(dict(modelo=" + ".join(NOMBRES[t] for t in terms), k=len(terms), R2adj=100 * m.rsquared_adj,
                      S=float(np.sqrt(m.mse_resid)), AIC=float(m.aic), peor=NOMBRES[peor], p=float(pv[peor]),
                      pSW=float(stats.shapiro(m.resid)[1])))
    if pv[peor] <= ALPHA:
        break
    terms.remove(peor)
res["backward"] = pasos
F2 = "log_co2_pc ~ " + " + ".join(terms)
m2 = fit(F2)
rs2, _, _ = guardar_modelo("M2", m2, df["log_co2_pc"], terms, F2)
print(round(pd.DataFrame(pasos), 4).to_string())

# %%
# Paso 2. Modificación de variable: participación NO renovable en logaritmo (elasticidad)
fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
for a, v, t in [(ax[0], "renovable_pct", "ENERGÍA RENOVABLE (ESCALA ORIGINAL)"),
                (ax[1], "log_fosil_pct", "ln ENERGÍA NO RENOVABLE (VARIABLE MODIFICADA)")]:
    otros = ["log_pib_pc", "industria_pct", "log_poblacion"]
    ry = fit("log_co2_pc ~ " + " + ".join(otros)).resid
    rx = fit(f"{v} ~ " + " + ".join(otros)).resid
    a.scatter(rx, ry, s=12, color=BLUE, alpha=.7)
    low = sm.nonparametric.lowess(ry, rx, frac=.5)
    a.plot(low[:, 0], low[:, 1], color=ORANGE, lw=2, label="Tendencia LOWESS")
    b = np.polyfit(rx, ry, 1)
    xs = np.linspace(rx.min(), rx.max(), 50)
    a.plot(xs, np.polyval(b, xs), color='k', lw=1.2, linestyle='dashed', label="Recta")
    a.grid(color='grey', linestyle='dashed', alpha=0.4)
    a.set_title(t, fontweight='bold', fontsize=10)
    a.set_xlabel(UNIDADES[v] + " (ajustada por los demás)")
    a.set_ylabel("ln(CO2 per cápita) (ajustado por los demás)")
    a.legend()
fig.suptitle("EFECTO PARCIAL DE LA MATRIZ ENERGÉTICA SOBRE LAS EMISIONES", color=NAVY, fontweight='bold')
plt.tight_layout()
guardar("06_regresion_parcial_renovables.png")
plt.show()

# %%
# M2b: misma selección de M2 con la variable modificada
TERMS2B = ["log_pib_pc", "log_fosil_pct", "industria_pct", "log_poblacion"]
F2B = "log_co2_pc ~ " + " + ".join(TERMS2B)
m2b = fit(F2B)
rs2b, _, _ = guardar_modelo("M2b", m2b, df["log_co2_pc"], TERMS2B, F2B)

def robusto(m):
    r = m.get_robustcov_results(cov_type="HC3") # errores estándar robustos a heterocedasticidad
    return {c: dict(se=float(s), p=float(p)) for c, s, p in zip(m.params.index, r.bse, r.pvalues)}

def sensibilidad(m, f):
    _, rs, _, ck = resumen(m, df[m.model.endog_names])
    excl = df["pais"][(np.abs(rs) > 2.5) | (ck > 4 / n)].tolist()
    ms = fit(f, df[~df["pais"].isin(excl)])
    return dict(excluidos=excl, n=int(ms.nobs), R2adj=100 * ms.rsquared_adj,
                coef={c: [float(ms.params[c]), float(ms.pvalues[c])] for c in ms.params.index})

for k, m_, f_ in [("M2", m2, F2), ("M2b", m2b, F2B)]:
    res[k]["robusto"] = robusto(m_)
    res[k]["sensibilidad"] = sensibilidad(m_, f_)
print(tabla_coeficientes("M2b"))
print("")
print("Normalidad M2b:", {k: round(v, 4) for k, v in res["M2b"]["normalidad"].items()})

# %%
# Paso 3. Modelo optimizado M3 (solo términos robustos)
TERMS3 = ["log_pib_pc", "log_fosil_pct", "industria_pct"]
F3 = "log_co2_pc ~ " + " + ".join(TERMS3)
m3 = fit(F3)
rs3, h3, cook3 = guardar_modelo("M3", m3, df["log_co2_pc"], TERMS3, F3)
res["M3"]["robusto"] = robusto(m3)
res["M3"]["beta_std"] = {t: float(m3.params[t] * df[t].std() / df["log_co2_pc"].std()) for t in TERMS3}
res["M3"]["contrib_R2"] = {t: float(m3.params[t] * df[t].cov(df["log_co2_pc"]) / df["log_co2_pc"].var() * 100)
                           for t in TERMS3}
print(m3.summary())
print("")
print(tabla_coeficientes("M3"))
print("")
print("Coeficientes estandarizados:", {NOMBRES[k]: round(v, 3) for k, v in res["M3"]["beta_std"].items()})
print("Aporte al R2 (pp):", {NOMBRES[k]: round(v, 2) for k, v in res["M3"]["contrib_R2"].items()})

# %%
grafica_4en1(m3, rs3, "RESIDUOS DEL MODELO OPTIMIZADO M3 (ln DE LAS EMISIONES DE CO2 PER CÁPITA)",
             "ln(CO2 per cápita) ajustado", "07_residuos_M3.png")

# %%
# Alternativas evaluadas sobre M3
alt = {"M3 + urbana": F3 + " + urbana_pct",
       "M3 + ln Pob.": F3 + " + log_poblacion",
       "M3 + continente": F3 + " + C(continente)",
       "M3 + ln PIB^2 (Kuznets)": F3 + " + I((log_pib_pc - 8.5)**2)",
       "M3 + ln PIB x ln No renov.": F3 + " + log_pib_pc:log_fosil_pct"}
mk = fit(alt["M3 + ln PIB^2 (Kuznets)"])
b1, b2 = mk.params["log_pib_pc"], mk.params["I((log_pib_pc - 8.5) ** 2)"]
res["kuznets_vertice_usd"] = float(np.exp(8.5 - b1 / (2 * b2)))
res["alt_robusto"] = {k: robusto(fit(f)) for k, f in alt.items()}

comp = {}
for k, f in [("M0 (escala original)", F0), ("M1 (inicial)", F1), ("M2 (hacia atrás)", F2),
             ("M2b (ln no renov.)", F2B), ("M3 (optimizado)", F3)] + list(alt.items()):
    mm = fit(f)
    y = df["co2_pc"] if k.startswith("M0") else df["log_co2_pc"]
    r, rs, _, _ = resumen(mm, y)
    comp[k] = dict(k=int(mm.df_model), R2=r["R2"], R2adj=r["R2adj"], R2pred=r["R2pred"], S=r["S"], AIC=r["AIC"],
                   BIC=r["BIC"], nosig=int((mm.pvalues.drop("Intercept") > ALPHA).sum()), pAD=ad_test(rs)[1],
                   pBP=r["pBP"], vifmax=max(vifs(mm).values()), pextra=None)
    if k.startswith("M3 +"):
        ft = mm.compare_f_test(m3)
        comp[k]["pextra"] = float(ft[1])
        comp[k]["coef_extra"] = {c: [float(mm.params[c]), float(mm.pvalues[c])] for c in mm.params.index
                                 if c not in m3.params.index}
res["comparacion"] = comp
print(round(pd.DataFrame(comp).T.drop(columns="coef_extra", errors="ignore"), 4).to_string())

# %%
# Robustez: sin observaciones influyentes y validación cruzada de 10 iteraciones
res["M3"]["sensibilidad"] = sensibilidad(m3, F3)
res["alt_sensibilidad"] = {k: sensibilidad(fit(f), f) for k, f in alt.items() if "continente" not in k}

rng = np.random.default_rng(310)
folds = np.array_split(rng.permutation(n), 10)
cv = {}
for k, f in [("M1", F1), ("M2", F2), ("M2b", F2B), ("M3", F3)]:
    err, err_t = [], []
    for te in folds:
        tr = np.setdiff1d(np.arange(n), te)
        mm = fit(f, df.iloc[tr])
        p = mm.predict(df.iloc[te])
        err.append(df["log_co2_pc"].iloc[te] - p)
        err_t.append(df["co2_pc"].iloc[te] - np.exp(p) * np.mean(np.exp(mm.resid)))
    e, et = np.concatenate(err), np.concatenate(err_t)
    cv[k] = dict(RMSE_log=float(np.sqrt(np.mean(e ** 2))), MAE_log=float(np.mean(np.abs(e))),
                 RMSE_t=float(np.sqrt(np.mean(et ** 2))), MAE_t=float(np.mean(np.abs(et))),
                 MdAPE=float(np.median(np.abs(et) / df["co2_pc"].values[np.concatenate(folds)]) * 100))
res["cv"] = cv
print("Sin influyentes:", res["M3"]["sensibilidad"]["n"], "economías | R2 ajustado =", round(res["M3"]["sensibilidad"]["R2adj"], 2))
print("")
print(round(pd.DataFrame(cv).T, 4))

# %%
fig, ax = plt.subplots(1, 2, figsize=(11.5, 4.6))
for j, cont in enumerate(df["continente"].cat.categories):
    s_ = df["continente"] == cont
    ax[0].scatter(m3.fittedvalues[s_], df["log_co2_pc"][s_], s=14, color=plt.cm.tab10(j), alpha=.8, label=cont)
lims = [df["log_co2_pc"].min() - .2, df["log_co2_pc"].max() + .2]
ax[0].plot(lims, lims, color='k', lw=1.2, linestyle='dashed')
for c in ["MEX", "QAT", "TKM", "TLS", "PRI", "USA", "CHN", "IND", "COD"]:
    i = df.index[df["codigo"] == c]
    if len(i):
        i = i[0]
        ax[0].annotate(c, (m3.fittedvalues[i], df["log_co2_pc"][i]), fontsize=7, xytext=(3, 2), textcoords="offset points")
ax[0].grid(color='grey', linestyle='dashed', alpha=0.4)
ax[0].legend(fontsize=7, loc="upper left")
ax[0].set_title(f'EMISIONES OBSERVADAS VS AJUSTADAS (R² = {m3.rsquared:.3f})', fontweight='bold', fontsize=10)
ax[0].set_xlabel('ln(CO2 per cápita) ajustado por el modelo')
ax[0].set_ylabel('ln(CO2 per cápita) observado')
p3 = len(m3.params)
ax[1].scatter(h3, rs3, s=14 + 600 * cook3, color=BLUE, alpha=.6)
ax[1].axhline(2, color='grey', linestyle='dashed')
ax[1].axhline(-2, color='grey', linestyle='dashed')
ax[1].axvline(3 * p3 / n, color=ORANGE, linestyle='dashed', label="Límite de palanca alta (3p/n)")
for i in np.where((np.abs(rs3) > 2.2) | (h3 > 3 * p3 / n))[0]:
    ax[1].annotate(df["codigo"].iloc[i], (h3[i], rs3[i]), fontsize=7, xytext=(3, 2), textcoords="offset points")
ax[1].grid(color='grey', linestyle='dashed', alpha=0.4)
ax[1].set_title('INFLUENCIA DE CADA PAÍS (TAMAÑO = D DE COOK)', fontweight='bold', fontsize=10)
ax[1].set_xlabel('Palanca (qué tan inusuales son sus predictores)')
ax[1].set_ylabel('Residuo estandarizado')
ax[1].legend()
plt.tight_layout()
guardar("08_ajuste_e_influencia_M3.png")
plt.show()

# %% [markdown]
# ## 7. Normalidad de los residuales

# %%
tabla_norm = pd.DataFrame({k: res[k]["normalidad"] for k in ["M0", "M1", "M2", "M2b", "M3"]}).T
print(round(tabla_norm, 4))

fig, ax = plt.subplots(1, 3, figsize=(13, 3.9))
for a, r, t in [(ax[0], rs0, "M0: ESCALA ORIGINAL"), (ax[1], rs1, "M1: MODELO INICIAL"), (ax[2], rs3, "M3: MODELO OPTIMIZADO")]:
    nn_ = normalidad(r)
    stats.probplot(r, dist="norm", plot=a)
    a.get_lines()[0].set(markersize=3, color=BLUE)
    a.get_lines()[1].set(color=ORANGE)
    a.grid(color='grey', linestyle='dashed', alpha=0.4)
    a.set_title(f"{t}\nAnderson-Darling = {nn_['AD']:.3f}, valor p = {nn_['pAD']:.3f}", fontweight='bold', fontsize=9)
    a.set_xlabel('Cuantiles teóricos de la normal')
    a.set_ylabel('Residuo estandarizado')
plt.tight_layout()
guardar("09_normalidad_residuos.png")
plt.show()

# %% [markdown]
# ## 8. Escenarios de decisión

# %%
smear = float(np.mean(np.exp(m3.resid))) # corrección de Duan para regresar a toneladas
res["smear"] = smear
mex = df[df["codigo"] == "MEX"].iloc[0]
pob_mex = float(mex["poblacion"])
base = dict(log_pib_pc=mex["log_pib_pc"], log_fosil_pct=np.log(100 - mex["renovable_pct"]), industria_pct=mex["industria_pct"])
res["mex"] = dict(co2=float(mex["co2_pc"]), pib=float(mex["pib_pc"]), ren=float(mex["renovable_pct"]),
                  ind=float(mex["industria_pct"]), urb=float(mex["urbana_pct"]), pob=pob_mex,
                  ajustado=float(np.exp(m3.predict(pd.DataFrame([base]))[0])))
b = m3.params
ren20 = float(100 - np.exp(base["log_fosil_pct"] - b["log_pib_pc"] * np.log(1.2) / b["log_fosil_pct"])) # renovables para crecer 20% sin emitir más
res["ren_compensa_20"] = ren20
res["ind_equiv_ren25"] = float(b["log_fosil_pct"] * (np.log(75) - base["log_fosil_pct"]) / b["industria_pct"])

def esc(ren=None, pib_f=1.0, ind=None):
    d = dict(base)
    if ren is not None:
        d["log_fosil_pct"] = np.log(100 - ren)
    d["log_pib_pc"] = base["log_pib_pc"] + np.log(pib_f)
    if ind is not None:
        d["industria_pct"] = ind
    return d

ESC = [("E0", "Base México 2021", esc()),
       ("E1", "Renovables 13% -> 25%", esc(ren=25)),
       ("E2", "Renovables 13% -> 35%", esc(ren=35)),
       ("E3", "Renovables 13% -> 50%", esc(ren=50)),
       ("E4", "Industria 32.0% -> 27.0% del PIB", esc(ind=mex["industria_pct"] - 5)),
       ("E5", "PIB pc +20% (crecimiento inercial)", esc(pib_f=1.2)),
       ("E6", f"PIB pc +20% y renovables {ren20:.1f}% (neutro)", esc(pib_f=1.2, ren=ren20)),
       ("E7", "PIB pc +20% y renovables 35%", esc(pib_f=1.2, ren=35)),
       ("E8", "Combinado: renov. 35% e industria -3 pp", esc(ren=35, ind=mex["industria_pct"] - 3))]
rows = []
y_obs = float(mex["co2_pc"])
for cod, desc, d in ESC:
    pr_ = m3.get_prediction(pd.DataFrame([d])).summary_frame(alpha=0.05).iloc[0]
    rows.append(dict(cod=cod, desc=desc, ln=float(pr_["mean"]), pred=float(np.exp(pr_["mean"])),
                     lo=float(np.exp(pr_["mean_ci_lower"])), hi=float(np.exp(pr_["mean_ci_upper"])),
                     plo=float(np.exp(pr_["obs_ci_lower"])), phi=float(np.exp(pr_["obs_ci_upper"]))))
E = pd.DataFrame(rows)
E["cambio_pct"] = (np.exp(E["ln"] - E["ln"].iloc[0]) - 1) * 100
E["co2_mex"] = y_obs * (1 + E["cambio_pct"] / 100)
E["mt_total"] = E["co2_mex"] * pob_mex / 1e6
E["mt_dif"] = E["mt_total"] - E["mt_total"].iloc[0]

# IC 95% del cambio respecto a la base (contraste entre dos predicciones del mismo modelo)
V = m3.cov_params().values
t_crit = stats.t.ppf(0.975, m3.df_resid)
x0 = np.r_[1, [base[t] for t in TERMS3]]
lo_c, hi_c = [], []
for cod, desc, d in ESC:
    c = np.r_[1, [d[t] for t in TERMS3]] - x0
    est, se = float(c @ m3.params.values), float(np.sqrt(c @ V @ c))
    lo_c.append((np.exp(est - t_crit * se) - 1) * 100)
    hi_c.append((np.exp(est + t_crit * se) - 1) * 100)
E["cambio_lo"] = lo_c
E["cambio_hi"] = hi_c
res["escenarios"] = E.to_dict("records")
print(round(E[["cod", "desc", "cambio_pct", "cambio_lo", "cambio_hi", "co2_mex", "mt_total", "mt_dif"]], 2).to_string(index=False))

# %%
plt.figure(figsize=(10, 4.9))
cols = [NAVY if abs(v) < 1e-9 else (GREEN if v < 0 else ORANGE) for v in E["cambio_pct"]]
plt.barh(E["cod"] + "  " + E["desc"], E["co2_mex"], color=cols)
for i, (v, c, mt) in enumerate(zip(E["co2_mex"], E["cambio_pct"], E["mt_dif"])):
    plt.text(v + 0.05, i, f"{v:.2f} t/hab  ({c:+.1f}%; {mt:+.1f} Mt)", va="center", fontsize=8)
plt.axvline(y_obs, color='grey', linestyle='dotted', lw=1)
plt.gca().invert_yaxis()
plt.xlim(0, E["co2_mex"].max() * 1.45)
plt.grid(color='grey', linestyle='dashed', alpha=0.4, axis='x')
plt.title('ESCENARIOS DE DECISIÓN PARA MÉXICO (VERDE = REDUCE, NARANJA = AUMENTA)', fontweight='bold', fontsize=10)
plt.xlabel('Emisiones de CO2 estimadas para México (t CO2e por habitante)')
guardar("10_escenarios_mexico.png")
plt.show()

# %%
plt.figure(figsize=(8.6, 4.3))
ren = np.linspace(0, 80, 161)
for f, col in [(1.0, NAVY), (1.2, ORANGE), (1.5, "#B91C1C")]:
    y = y_obs * np.exp(b["log_pib_pc"] * np.log(f) + b["log_fosil_pct"] * (np.log(100 - ren) - base["log_fosil_pct"]))
    plt.plot(ren, y, color=col, lw=2, label=f"PIB per cápita actual x {f:.1f}")
plt.axhline(y_obs, color='grey', linestyle='dotted')
plt.axvline(mex["renovable_pct"], color='grey', linestyle='dotted')
plt.grid(color='grey', linestyle='dashed', alpha=0.4)
plt.title('MÉXICO: EMISIONES SEGÚN ENERGÍA RENOVABLE Y CRECIMIENTO ECONÓMICO', fontweight='bold', fontsize=10)
plt.xlabel('Energía renovable (% del consumo final de energía)')
plt.ylabel('Emisiones de CO2 estimadas (t por habitante)')
plt.legend()
guardar("11_curvas_renovables_pib.png")
plt.show()

# %% [markdown]
# ## 9. Archivos finales

# %%
with pd.ExcelWriter("Clima_Modelos_Regresion.xlsx") as xw:
    cols = ["codigo", "pais", "continente", "co2_pc", "log_co2_pc", "pib_pc", "log_pib_pc", "renovable_pct",
            "fosil_pct", "log_fosil_pct", "urbana_pct", "industria_pct", "poblacion", "log_poblacion", "bosque_pct"]
    out = df[cols].copy()
    out["continente"] = out["continente"].astype(str)
    out["ajuste_M3"] = m3.fittedvalues
    out["resid_est_M3"] = rs3
    out["palanca_M3"] = h3
    out["cook_M3"] = cook3
    out.to_excel(xw, sheet_name="Datos_y_diagnosticos", index=False)
    for k in ["M0", "M1", "M2", "M2b", "M3"]:
        pd.DataFrame(res[k]["coef"]).T.to_excel(xw, sheet_name=f"Coef_{k}")
    pd.DataFrame(pasos).to_excel(xw, sheet_name="Eliminacion_atras", index=False)
    pd.DataFrame(comp).T.drop(columns="coef_extra", errors="ignore").to_excel(xw, sheet_name="Comparacion_modelos")
    E.to_excel(xw, sheet_name="Escenarios", index=False)

with open("resultados_cap3_clima.json", "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1, default=float)

print("Archivo 'Clima_Modelos_Regresion.xlsx' guardado")
print("Archivo 'resultados_cap3_clima.json' guardado")
print("")
print("Modelo final:", F3)
print(f"R2 ajustado = {res['M3']['resumen']['R2adj']:.2f}% | Anderson-Darling p = {res['M3']['normalidad']['pAD']:.3f}")
