# -*- coding: utf-8 -*-
"""Construye 08_suplementario/material_suplementario.docx (y .md): ODD, tablas completas S1-S26, verificación y figuras S1-S11.
Partes F y G añadidas en la revisión de octubre de 2026 (material trasladado del artículo y análisis de la revisión)."""
import os, re, subprocess
import pandas as pd
from util_docx import formatear

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TAB = os.path.join(RAIZ, "07_tablas"); DOC = os.path.join(RAIZ, "03_documentacion"); SUP = os.path.join(RAIZ, "08_suplementario"); CRUD = os.path.join(RAIZ, "04_datos", "crudos")


def csv(path):
    return pd.read_csv(path, encoding="utf-8-sig")


def md(df):
    return df.fillna("").astype(str).to_markdown(index=False)


def tabla(n, cap, df):
    return f"**Tabla S{n}.** {cap}\n\n{md(df)}\n\n"


crit = pd.DataFrame([
    ["C1 Demanda atendida", "Demanda no atendida en el mes ≤ 10 %"],
    ["C2 Satisfacción", "Satisfacción media de clientes activos ≥ 0,65"],
    ["C3 Ingreso sostenible", "≥ 50 % de los proveedores con ingreso mensual medio ≥ 480 u.m. (6 servicios/mes)"],
    ["C4 Sin sobrecarga crónica", "≤ 25 % de los proveedor-meses con carga > 1"],
    ["C5 Sin infrautilización crónica", "≤ 20 % de los proveedor-meses con utilización < 0,35"],
    ["C6 Margen positivo", "Margen operativo acumulado > 0"]], columns=["Criterio", "Regla (últimos 12 meses, meses 49–60)"])

odd = open(os.path.join(DOC, "protocolo_ODD.md"), encoding="utf-8").read()
odd = re.sub(r"^(#+) ", lambda m: "#" + m.group(1) + " ", odd, flags=re.M)   # baja un nivel los encabezados

partes = []
partes.append('---\ntitle: "Material suplementario"\nsubtitle: "Menos expertos, más clientes: un modelo basado en agentes de organizaciones de red sostenibles"\nlang: es-CO\n---\n')
partes.append("""Este archivo reúne los detalles exactos que no caben en el artículo: la descripción completa del modelo (protocolo ODD y diccionarios), la verificación, las tablas completas de resultados, los ANOVA y pruebas post hoc, y las figuras suplementarias. Todos los resultados provienen de la implementación en Python (`02_modelo/modelo_abm.py`) con las semillas indicadas en el artículo (1000–1099, 2000–2039 y 3000–3019); los parámetros son supuestos del modelo, no valores calibrados con datos empíricos. **Unidades:** en este suplemento la satisfacción del cliente aparece en la escala del modelo (0 a 1); en el artículo se muestra en una escala de 1 a 5 (Likert = 1 + 4 × satisfacción; 0,5 equivale a 3,0 y 0,3 a 2,2), de modo que las diferencias entre grupos se multiplican por 4. Los datos crudos y los scripts están en el paquete .zip (`04_datos/`, `05_analisis/`) y las 180 comparaciones post hoc completas en `07_tablas/posthoc_games_howell_6celdas.csv` y `posthoc_tukey_6celdas.csv`.

| Parte | Contenido |
|:--|:--|
| A | Protocolo ODD y Tablas S1–S5 (roles, agentes, parámetros, transiciones, criterios de sostenibilidad) |
| B | Verificación: bitácora completa (Tabla S6), condiciones extremas y patrones cualitativos |
| C | Resultados completos: Tablas S7–S11 |
| D | ANOVA y pruebas post hoc: Tablas S12–S15 |
| E | Figuras suplementarias S1–S5 |
| F | Tablas y figuras trasladadas del artículo en la revisión (Tablas S16–S21, Figuras S6–S11) |
| G | Análisis de la revisión: descomposición de A, ANOVA con bloques, bootstrap, estabilidad del η² y robustez de umbrales (Tablas S22–S26) |
""")

partes.append("# Parte A. Descripción del modelo\n\n" + odd + "\n\n")
partes.append("## A.2 Tablas descriptivas\n\n")
partes.append(tabla(1, "Roles del modelo: definición operativa, entradas, salidas y variables.", csv(os.path.join(TAB, "tabla_01.csv"))))
partes.append(tabla(2, "Agentes, variables de estado y reglas de comportamiento.", csv(os.path.join(TAB, "tabla_03.csv"))))
partes.append(tabla(3, "Diccionario completo de parámetros. Todos son supuestos del modelo; \"valores probados\" indica los niveles usados en la sensibilidad o en los experimentos.", csv(os.path.join(DOC, "diccionario_parametros.csv"))))
partes.append(tabla(4, "Reglas de transición entre roles.", csv(os.path.join(TAB, "tabla_05.csv"))))
partes.append(tabla(5, "Criterios operativos de sostenibilidad, definidos a priori. Como C3 exige una utilización de al menos 75 % y C4 limita la sobrecarga, el criterio conjunto solo se cumple en una banda estrecha de utilización (≈ 75–85 %); por eso se informa también cada criterio por separado (`07_tablas/panel_sostenibilidad_principal.csv`).", crit))

bit = csv(os.path.join(DOC, "bitacora_verificacion.csv"))
bit.columns = ["N.º", "Prueba", "Resultado esperado", "Resultado observado", "Error identificado", "Corrección", "Estado final"]
partes.append("# Parte B. Verificación\n\nLa verificación comprueba que el código implementa lo descrito; no valida el modelo con datos empíricos. Las pruebas 1 a 12 son las prescritas; R1 y R2 surgieron de la revisión de resultados de la primera ejecución experimental, tras la cual se repitieron todos los experimentos.\n\n")
partes.append(tabla(6, "Bitácora de verificación completa (12 pruebas prescritas y 2 adicionales).", bit))
ext = csv(os.path.join(CRUD, "verificacion_extremos.csv")); ext.columns = ["Condición extrema", "Resultado esperado", "Resultado observado", "Estado"]
partes.append("**Tabla S6b.** Condiciones extremas.\n\n" + md(ext) + "\n\n")
pat = csv(os.path.join(CRUD, "verificacion_patrones.csv")); pat.columns = ["Patrón cualitativo", "Resultado esperado", "Resultado observado", "Estado"]
partes.append("**Tabla S6c.** Validación de patrones cualitativos.\n\n" + md(pat) + "\n\n")

partes.append("# Parte C. Resultados completos del experimento principal, la proporción y la sensibilidad\n\n")
partes.append(tabla(7, "Indicadores de clientes (completo): media (percentil 5–percentil 95) por arquitectura; 100 simulaciones por celda; ε² de Kruskal-Wallis.", csv(os.path.join(TAB, "tabla_07.csv"))))
partes.append(tabla(8, "Indicadores de la organización (completo): media (percentil 5–percentil 95); 100 simulaciones por celda; ε² de Kruskal-Wallis.", csv(os.path.join(TAB, "tabla_09.csv"))))
partes.append(tabla(9, "Efecto de la complejidad (completo): diferencias entre arquitecturas en cada nivel y diferencia de diferencias (alta − baja), con IC 95 % bootstrap sobre diferencias emparejadas por semilla. * = IC que excluye el cero.", csv(os.path.join(TAB, "tabla_11.csv"))))
partes.append(tabla(10, "Barrido de la proporción inicial de proveedores (media de 40 simulaciones por celda). Zona dominante = zona con mayor porcentaje de simulaciones.", csv(os.path.join(TAB, "tabla_10.csv"))))
partes.append(tabla(11, "Sensibilidad (complejidad alta; 20 simulaciones por nivel). Diferencias medias emparejadas entre arquitecturas para los niveles bajo / base / alto. † = IC 95 % bootstrap que excluye el cero. * = parámetro adicional a los nueve de la guía.", csv(os.path.join(TAB, "tabla_12.csv"))))

partes.append("# Parte D. ANOVA y pruebas post hoc\n\n")
partes.append(tabla(12, "ANOVA de dos vías (arquitectura × complejidad, sumas de cuadrados de tipo II) sobre las 600 simulaciones del experimento principal: estadístico F (η² = % de la varianza total), varianza residual y valores p de las pruebas de supuestos (Shapiro-Wilk sobre los residuos; Levene entre las seis celdas). Todos los términos tienen p < 0,001 salvo: efecto de la complejidad sobre la demanda no atendida (p = 0,73), el ingreso mediano (p = 0,63) y la inestabilidad de proveedores (p = 0,036), y la interacción en la utilización (p = 0,002).", csv(os.path.join(TAB, "tabla_13.csv"))))
partes.append(tabla(13, "Comparaciones post hoc de Games-Howell (diferencia de medias; varianzas desiguales) para nueve comparaciones planificadas. *** p < 0,001; ** p < 0,01; * p < 0,05; ns = no significativa. Las 180 comparaciones completas, con intervalos de confianza y las de Tukey HSD, están en los archivos CSV indicados al inicio.", csv(os.path.join(TAB, "tabla_14.csv"))))
partes.append(tabla(14, "ANOVA de dos vías (arquitectura × proporción inicial de proveedores) en el barrido de proporciones: porcentaje de la varianza total atribuible a cada término.", csv(os.path.join(TAB, "tabla_15.csv"))))
partes.append(tabla(15, "Sensibilidad: porcentaje de la varianza (η²) explicado por cada parámetro en un ANOVA de una vía sobre sus tres niveles, por arquitectura (A, B, C), para la satisfacción y el ingreso mediano. Ordenado por el mayor η² en satisfacción.", csv(os.path.join(TAB, "tabla_16.csv"))))

figs = [("figura_S1_series_adicionales", "Figura S1. Series adicionales por mes: proveedores sobrecargados, espera promedio y margen operativo."),
        ("figura_S2_ingresos_y_salidas_por_mes", "Figura S2. Ingresos y salidas de proveedores por mes."),
        ("figura_S3_sensibilidad_rango", "Figura S3. Rango de respuesta en la sensibilidad (satisfacción y proporción de simulaciones sostenibles)."),
        ("figura_S4_proporcion_y_sostenibilidad_complejidad_baja", "Figura S4. Indicadores frente a la proporción inicial de proveedores, complejidad baja."),
        ("figura_S5_eta2_sensibilidad", "Figura S5. Fracción de la varianza (η²) explicada por cada parámetro en la sensibilidad.")]
partes.append("# Parte E. Figuras suplementarias\n\n")
for f, c in figs:
    partes.append(f"![{c}]({f}.png){{width=100%}}\n\n")

# ----------------------------------------------------------------------------- Parte F: material trasladado del artículo (revisión)
def es(x, d=2):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


partes.append("# Parte F. Material trasladado del artículo\n\nPara cumplir el límite de 8 000 palabras, estas tablas y figuras salieron del artículo en la revisión de octubre de 2026. En las tablas de esta parte la satisfacción ya está en la escala de 1 a 5.\n\n")
for n, (nombre, cap) in zip((16, 17, 18), [("principal", "Una simulación del experimento principal (semilla 1000, servicio complejo) frente al promedio de las 100 simulaciones del mismo escenario."),
                                          ("proporcion", "Una simulación del experimento de proporciones (semilla 2000, 5 % de proveedores iniciales, servicio complejo) frente al promedio de las 40 simulaciones del mismo escenario."),
                                          ("sensibilidad", "Una simulación del experimento de sensibilidad (semilla 3000, capacidad de 12 servicios al mes, servicio complejo) frente al promedio de las 20 simulaciones del mismo escenario.")]):
    nota = open(os.path.join(TAB, f"caso_{nombre}_nota.txt"), encoding="utf-8").read().strip()
    partes.append(tabla(n, cap + " «Caso» es el valor de esa simulación y «prom.» el promedio del escenario. " + nota, csv(os.path.join(TAB, f"caso_{nombre}.csv"))))
lik = pd.DataFrame([["0,00", "1,0", "Nada satisfecho"], ["0,30", "2,2", "Ejemplo"], ["0,50", "3,0", "Satisfacción mínima para recomendar"],
                    ["0,55", "3,2", "Por debajo aumenta el riesgo de abandono"], ["0,60", "3,4", "Satisfacción inicial de cada cliente"],
                    ["0,65", "3,6", "Mínimo del criterio C2"], ["1,00", "5,0", "Totalmente satisfecho"]],
                   columns=["Satisfacción en el modelo (0 a 1)", "Escala de 1 a 5 (1 + 4 × S)", "Significado en el modelo"])
partes.append(tabla(19, "Equivalencia entre la satisfacción del modelo y la escala de 1 a 5.", lik))
partes.append(tabla(20, "Indicadores de proveedores (completo): media (percentil 5–percentil 95); 100 simulaciones por celda; ε² de Kruskal-Wallis.", csv(os.path.join(TAB, "tabla_08.csv"))))
marco = pd.DataFrame([
    ["Los proveedores se ajustan a la demanda", "Cullen y Farronato (2021)", "C abre posiciones solo con presión de demanda"],
    ["La sobrecarga baja la calidad", "Kc y Terwiesch (2009); Delasay et al. (2019)", "Castigo a la calidad con sobrecarga (forma supuesta)"],
    ["La experiencia mejora el desempeño", "Argote y Epple (1990); Pisano et al. (2001)", "Calidad creciente con la experiencia, cada vez más despacio"],
    ["La congestión reduce el valor de la plataforma", "Bernstein et al. (2021); Katsamakas y Sanchez-Cartas (2025); Arnosti et al. (2021)", "Sobreoferta: menos clientes por proveedor"],
    ["El ingreso determina la permanencia del proveedor", "Allon et al. (2023); Wood et al. (2019)", "Salida por brecha de ingreso, falta de clientes o sobrecarga"],
    ["Las recomendaciones traen clientes valiosos", "Schmitt et al. (2011)", "Clientes satisfechos recomiendan"]],
    columns=["Idea", "Fuente", "Cómo entra al modelo"])
partes.append(tabla(21, "Correspondencia entre la literatura y los componentes del modelo.", marco))
figsF = [("figura_02_comparacion_arquitecturas", "Figura S6. Comparación de las tres reglas de entrada (A, B y C)."),
         ("figura_03_flujo_mensual", "Figura S7. Orden de los eventos de cada mes (igual en las tres reglas)."),
         ("figura_06_espera_y_demanda_no_atendida", "Figura S8. Espera promedio y demanda no atendida del mes (meses 49 a 60)."),
         ("figura_07_calidad_y_satisfaccion", "Figura S9. Calidad recibida y satisfacción del cliente por mes (escala de 1 a 5)."),
         ("figura_10_proporcion_y_sostenibilidad", "Figura S10. Indicadores frente a la proporción inicial de proveedores, servicio complejo (media ± IC 95 %)."),
         ("figura_12_desempeno_por_complejidad", "Figura S11. Desempeño por regla y nivel de complejidad (media e IC 95 %).")]
for f, c in figsF:
    partes.append(f"![{c}](../06_figuras/{f}.png){{width=100%}}\n\n")

# ----------------------------------------------------------------------------- Parte G: análisis de la revisión
partes.append("# Parte G. Análisis añadidos en la revisión\n\nGenerados con `05_analisis/14_analisis_revision.py`. La descomposición de A usa 600 simulaciones nuevas con las semillas del experimento principal (1000–1099).\n\n")
dec = csv(os.path.join(TAB, "revision_descomposicion_A.csv"))
nombres = {"A_original": "A original", "A_formacion": "A + entrenamiento estándar", "A_certificacion": "A + certificación 0,55", "A_igualada": "A igualada", "B": "B", "C": "C"}
dec["variante"] = dec["variante"].map(nombres); dec["complejidad"] = dec["complejidad"].map({"alta": "complejo", "baja": "simple"})
dec["satisfaccion"] = 1 + 4 * dec["satisfaccion"]
for c in ["utilizacion", "demanda_no_atendida_mes", "sostenible_conjunto"]:
    dec[c] = 100 * dec[c]
dec = dec.rename(columns={"complejidad": "Servicio", "variante": "Variante", "proveedores_activos": "Proveedores", "utilizacion": "Uso (%)",
                          "ingreso_mediano": "Ingreso mediano", "salidas_subutilizacion": "Salidas por falta de clientes", "gini_ingreso": "Gini",
                          "calidad_recibida": "Calidad", "satisfaccion": "Satisfacción (1-5)", "clientes_activos": "Clientes",
                          "demanda_no_atendida_mes": "Demanda no atendida (%)", "margen_operativo": "Margen", "sostenible_conjunto": "Sostenibles (%)"})
for c in dec.columns[2:]:
    dec[c] = dec[c].map(lambda v: es(v, 2 if abs(v) < 10 else 1 if abs(v) < 1000 else 0))
partes.append(tabla(22, "Descomposición de la regla A: entrenamiento estándar (frac_entren_A = 1), certificación exigente (umbral 0,55) y ambos («A igualada»); B y C del experimento principal. Media de 100 simulaciones.", dec))
an = csv(os.path.join(TAB, "revision_anova_bloques.csv"))
cols = ["metrica", "eta2_regla_sin_bloque", "eta2_complejidad_sin_bloque", "eta2_interaccion_sin_bloque", "eta2_semilla", "eta2_residuo_sin_bloque",
        "eta2_residuo_con_bloque", "eta2parcial_regla_con_bloque", "corr_AB_alta", "corr_AC_alta", "corr_BC_alta"]
an = an[cols].copy()
for c in cols[1:]:
    an[c] = an[c].map(lambda v: es(v, 3))
an.columns = ["Indicador", "η² regla", "η² complejidad", "η² interacción", "η² semilla (bloque)", "η² residuo sin bloque", "η² residuo con bloque",
              "η² parcial regla (con bloque)", "r(A,B) misma semilla", "r(A,C)", "r(B,C)"]
partes.append(tabla(23, "ANOVA de dos vías con y sin la semilla como bloque (600 simulaciones). En un diseño balanceado los η² de los factores no cambian; el bloque reduce el residuo. Las correlaciones entre reglas dentro de la misma semilla (servicio complejo) miden el emparejamiento.", an))
bo = csv(os.path.join(TAB, "revision_bootstrap_eta2.csv"))
bo = bo.assign(**{"IC 95 %": bo.apply(lambda r: f"{es(r.eta2_regla_IC95_inf, 3)} a {es(r.eta2_regla_IC95_sup, 3)}", axis=1)})[["metrica", "IC 95 %"]]
bo.columns = ["Indicador", "IC 95 % del η² de la regla (1 000 remuestreos de semillas)"]
partes.append(tabla(24, "Intervalos bootstrap del η² de la regla, remuestreando semillas completas (las tres reglas y las dos complejidades de cada semilla viajan juntas).", bo))
st = csv(os.path.join(TAB, "revision_estabilidad_eta2.csv"))
for c in ["min", "10%", "50%", "90%", "max"]:
    st[c] = st[c].map(lambda v: es(v, 2))
st = st.rename(columns={"experimento": "Experimento", "metrica": "Indicador", "count": "Configuraciones", "min": "Mínimo", "50%": "Mediana", "max": "Máximo", "10%": "P10", "90%": "P90"})
partes.append(tabla(25, "Estabilidad del η² de la regla entre configuraciones: 33 del experimento de sensibilidad (parámetro × nivel) y 12 del de proporción (complejidad × proporción).", st))
ru = csv(os.path.join(TAB, "revision_robustez_umbrales_resumen.csv"))
for c in ru.columns[2:]:
    ru[c] = ru[c].map(lambda v: es(100 * v, 0))
ru["complejidad"] = ru["complejidad"].map({"alta": "complejo", "baja": "simple"})
ru.columns = ["Servicio", "Combinaciones", "C ≥ A (% de combinaciones)", "C ≥ B (%)", "C > B (%)", "A mín. (%)", "A máx. (%)", "B mín. (%)", "B máx. (%)", "C mín. (%)", "C máx. (%)"]
partes.append(tabla(26, "Robustez de los umbrales: 3⁵ = 243 combinaciones de los umbrales C1 (5, 10, 15 %), C2 (0,60, 0,65, 0,70), C3 (40, 50, 60 %), C4 (15, 25, 35 %) y C5 (10, 20, 30 %); porcentaje de simulaciones que cumplen los seis criterios.", ru))
uno = csv(os.path.join(TAB, "revision_umbrales_uno_a_uno.csv"))
for c in uno.columns[2:]:
    uno[c] = uno[c].map(lambda v: es(100 * v, 0))
uno["valor"] = uno["valor"].map(lambda v: es(v, 2))
partes.append("**Tabla S26b.** Porcentaje de simulaciones sostenibles al mover un solo umbral (los demás en su valor de referencia).\n\n" + md(uno) + "\n\n")

txt = "\n".join(partes)
open(os.path.join(SUP, "material_suplementario.md"), "w", encoding="utf-8").write(txt)
subprocess.run(["pandoc", "material_suplementario.md", "-o", "material_suplementario.docx", "--from", "markdown+pipe_tables+yaml_metadata_block", "--resource-path", SUP], cwd=SUP, check=True)
formatear(os.path.join(SUP, "material_suplementario.docx"), horizontal=True)
print("material_suplementario.docx generado")
