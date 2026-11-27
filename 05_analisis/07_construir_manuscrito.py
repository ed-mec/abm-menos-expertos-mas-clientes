# -*- coding: utf-8 -*-
"""Ensambla manuscrito.md y manuscrito.docx a partir de manuscrito_base.md.

Marcadores del texto base
  {{TAB:clave}}  inserta la tabla «clave» con su leyenda; el número se asigna por orden de aparición
  {{FIGn}}       inserta la figura n (archivo en 06_figuras); el número también sigue el orden de aparición
  [[T:clave]]    se reemplaza por «Tabla N»      [[Fn]] por «Figura N»      [[Fa]] y [[Fb]] por «Figuras A y B»

Las tablas que vienen de archivos CSV en inglés se adaptan para el lector: coma decimal, espacio como
separador de miles, proporciones en porcentaje y satisfacción en la escala de 1 a 5 (L = 1 + 4·S).
Las tablas completas (en las unidades originales del modelo) están en el suplemento (10_construir_suplemento.py).
Requisitos previos: 12_demo_simulacion.py todos  (genera 07_tablas/caso_*.csv)
"""
import os, re, subprocess, sys
import pandas as pd
from util_docx import formatear

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "02_modelo"))
from modelo_abm import a_likert, BASE   # noqa: E402

MAN = os.path.join(RAIZ, "01_manuscrito"); TAB = os.path.join(RAIZ, "07_tablas")
base = open(os.path.join(MAN, "manuscrito_base.md"), encoding="utf-8").read()

# ----------------------------------------------------------------------------- utilidades de formato
NUM = re.compile(r"[+-]?\d+\.\d+")


def a_es(s):
    """Formato español: 76,185 -> 76 185 (miles) y 0.675 -> 0,675 (decimales)."""
    s = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", " ", s)
    return re.sub(r"(?<=\d)\.(?=\d)", ",", s)


def cada_numero(texto, f):
    return NUM.sub(lambda m: f(float(m.group())), str(texto))


def pct(x):
    return f"{x * 100:.1f}"


def lik(x):
    return f"{a_likert(x):.2f}"


def lik_dif(x):
    return f"{4 * x:+.2f}"


def solo_media(texto, f):
    return f(float(re.match(r"\s*([-\d.]+)", str(texto)).group(1)))


def leer(nombre, quitar=("ε² (KW)",)):
    df = pd.read_csv(os.path.join(TAB, nombre), encoding="utf-8-sig")
    return df.drop(columns=[c for c in quitar if c in df.columns])


def md_tabla(df):
    return df.fillna("").astype(str).to_markdown(index=False)


SERVICIO = {"alta": "complejo", "baja": "simple"}


def adaptar(df, reglas, cols):
    """reglas: {métrica original: (nombre nuevo, función por número | 'media_pct')}"""
    df = df.copy()
    for i in df.index:
        m = df.at[i, df.columns[0]]
        if m in reglas:
            nuevo, f = reglas[m]
            for c in cols:
                v = df.at[i, c]
                if f == "media_pct":
                    df.at[i, c] = solo_media(v, pct)
                elif f is not None:
                    df.at[i, c] = cada_numero(v, f)
            df.at[i, df.columns[0]] = nuevo
    return df


def finalizar(df, cols_texto):
    df = df.copy()
    for c in cols_texto:
        df[c] = df[c].map(lambda v: a_es(str(v)))
    return df


# ----------------------------------------------------------------------------- tablas
def tabla_clientes():
    df = adaptar(leer("tabla_07_reducida.csv"), {
        "Demanda no atendida en el mes": ("Demanda no atendida en el mes (%)", pct),
        "Calidad recibida": ("Calidad recibida (índice de 0 a 1)", None),
        "Satisfacción": ("Satisfacción (escala de 1 a 5)", lik),
        "Tasa de recompra": ("Recompra (% de necesidades que terminan en compra)", pct),
        "Referencias por cliente-mes": ("Clientes que recomiendan en el mes (%)", pct),
        "Abandono de clientes por mes": ("Abandono de clientes por mes (%)", pct),
    }, ["A", "B", "C"])
    df = df.rename(columns={"Métrica": "Indicador", "Complejidad": "Servicio"})
    df["Servicio"] = df["Servicio"].map(SERVICIO)
    return finalizar(df, ["A", "B", "C"])


def tabla_proveedores():
    df = adaptar(leer("tabla_08.csv"), {
        "Utilización": ("Uso de la capacidad (%)", pct),
        "Proveedor-meses sobrecargados": ("Meses-proveedor con sobrecarga (%)", pct),
        "Proveedor-meses infrautilizados": ("Meses-proveedor con poco uso (%)", pct),
        "Proveedores con ingreso sostenible": ("Proveedores con ingreso sostenible (%)", pct),
        "Salidas por subutilización": ("Salidas por falta de clientes", None),
        "Ingresos de proveedores nuevos": ("Proveedores nuevos que entraron", None),
        "Tasa de acceso (ingresos/postulantes)": ("Postulantes que logran entrar (%)", pct),
        "Participación del 10% superior": ("Ingreso total que capta el 10 % de proveedores con más ingresos (%)", pct),
    }, ["A", "B", "C"])
    df = df.rename(columns={"Métrica": "Indicador", "Complejidad": "Servicio"})
    df["Servicio"] = df["Servicio"].map(SERVICIO)
    return finalizar(df, ["A", "B", "C"])


def tabla_org():
    df = adaptar(leer("tabla_09_reducida.csv"), {
        "Simulaciones sostenibles (criterios conjuntos)": ("Simulaciones que cumplen los seis criterios (%)", "media_pct"),
        "Crecimiento de clientes (final/inicial)": ("Crecimiento de clientes (veces la base inicial)", None),
    }, ["A", "B", "C"])
    df = df.rename(columns={"Métrica": "Indicador", "Complejidad": "Servicio"})
    df["Servicio"] = df["Servicio"].map(SERVICIO)
    return finalizar(df, ["A", "B", "C"])


def tabla_complejidad():
    df = leer("tabla_11_reducida.csv")
    cols = ["Diferencia (alta)", "Diferencia (baja)", "Diferencia de diferencias (alta − baja)", "IC 95%"]
    df = adaptar(df, {
        "Satisfacción": ("Satisfacción (puntos de la escala 1 a 5)", lik_dif),
        "Calidad recibida": ("Calidad recibida (índice de 0 a 1)", None),
    }, cols)
    df = df.rename(columns={"Métrica": "Indicador", "Comparación": "Comparación", "Diferencia (alta)": "Servicio complejo",
                            "Diferencia (baja)": "Servicio simple",
                            "Diferencia de diferencias (alta − baja)": "Diferencia de diferencias (complejo − simple)",
                            "IC 95%": "IC 95 %"})
    df["Comparación"] = df["Comparación"].str.replace(" - ", " − ")
    return finalizar(df, ["Servicio complejo", "Servicio simple", "Diferencia de diferencias (complejo − simple)", "IC 95 %"])


def tabla_marco():
    return pd.DataFrame([
        ["Los proveedores se ajustan a la demanda",
         "En una plataforma de tareas, la oferta de proveedores puede crecer cuando crece la demanda sin que los precios cambien mucho (Cullen y Farronato, 2021).",
         "La regla C abre posiciones solo cuando la demanda presiona a los proveedores que ya están."],
        ["La sobrecarga baja la calidad",
         "Con más carga de trabajo, los trabajadores aceleran el servicio, pero la sobrecarga sostenida deteriora la calidad (Kc y Terwiesch, 2009); la carga también modifica los tiempos de servicio en otros contextos (Delasay et al., 2019).",
         "Un castigo a la calidad cuando un proveedor recibe más solicitudes que su capacidad (forma supuesta, no estimada)."],
        ["La experiencia mejora el desempeño",
         "El desempeño mejora con la experiencia acumulada (Argote y Epple, 1990) y las organizaciones aprenden a ritmos distintos (Pisano et al., 2001).",
         "La calidad de cada proveedor sube con los servicios acumulados, cada vez más despacio (forma supuesta)."],
        ["Las recomendaciones traen clientes valiosos",
         "En un banco alemán, los clientes recomendados se quedaron más tiempo y valieron al menos 16 % más que clientes comparables no recomendados (Schmitt et al., 2011).",
         "Los clientes satisfechos recomiendan el servicio y así traen clientes nuevos; los parámetros no se calibran con ese caso."],
        ["Los modelos basados en agentes muestran efectos de conjunto",
         "Representan individuos que interactúan y permiten ver lo que resulta del conjunto (Macal y North, 2010); el protocolo ODD estandariza su descripción (Grimm et al., 2020).",
         "Es el método del estudio (sección 3)."],
    ], columns=["Idea", "Qué muestra la literatura", "Cómo entra al modelo"])


def tabla_likert():
    filas = [(0.0, "Nada satisfecho"),
             (0.3, "Ejemplo: casi un 2"),
             (BASE["sat_ref"], "Satisfacción mínima para que un cliente recomiende el servicio"),
             (0.55, "Por debajo de este valor aumenta el riesgo de que el cliente se vaya"),
             (BASE["sat_inicial"], "Satisfacción con la que empieza cada cliente"),
             (0.65, "Mínimo exigido en el criterio de sostenibilidad"),
             (1.0, "Totalmente satisfecho")]
    return pd.DataFrame([[f"{s:.2f}".replace(".", ","), f"{a_likert(s):.1f}".replace(".", ","), t] for s, t in filas],
                        columns=["Satisfacción en el modelo (0 a 1)", "Escala de 1 a 5", "Qué significa en el modelo"])


def caso(nombre):
    return pd.read_csv(os.path.join(TAB, f"caso_{nombre}.csv"), encoding="utf-8-sig", dtype=str)


def nota_caso(nombre):
    return "*Nota.* " + open(os.path.join(TAB, f"caso_{nombre}_nota.txt"), encoding="utf-8").read().strip()


LEYENDA_CASO = "«Caso» es el valor de esa simulación y «prom.» el promedio de todas las simulaciones guardadas del mismo escenario."
TABLAS = {
    "marco": ("Ideas de la literatura y su papel en el modelo.", tabla_marco(), None),
    "arq": ("Comparación de las tres reglas de entrada de proveedores.", leer("tabla_02.csv").map(lambda v: a_es(str(v)) if pd.notna(v) else v), None),
    "likert": ("Equivalencia entre la satisfacción del modelo (0 a 1) y la escala de 1 a 5, con valores que el modelo usa.", tabla_likert(), None),
    "clientes": ("Indicadores de clientes en el experimento principal: media (rango entre el percentil 5 y el 95); 100 simulaciones por celda.", tabla_clientes(), None),
    "proveedores": ("Indicadores de proveedores en el experimento principal: media (rango entre el percentil 5 y el 95); 100 simulaciones por celda.", tabla_proveedores(), None),
    "org": ("Indicadores de la organización en el experimento principal: media (rango entre el percentil 5 y el 95). Detalle completo en la Tabla S8.", tabla_org(), None),
    "caso1": ("Una simulación del experimento principal (semilla 1000, servicio complejo) frente al promedio de las 100 simulaciones del mismo escenario. " + LEYENDA_CASO, caso("principal"), nota_caso("principal")),
    "caso2": ("Una simulación del experimento de proporciones (semilla 2000, 5 % de proveedores iniciales, servicio complejo) frente al promedio de las 40 simulaciones del mismo escenario. " + LEYENDA_CASO, caso("proporcion"), nota_caso("proporcion")),
    "complejidad": ("Efecto de la complejidad: diferencias entre reglas en cada nivel y diferencia de diferencias (complejo − simple), con intervalo de confianza del 95 % (IC) calculado por remuestreo sobre diferencias emparejadas por semilla. * = IC que excluye el cero. Todos los indicadores en la Tabla S9.", tabla_complejidad(), None),
    "caso3": ("Una simulación del experimento de sensibilidad (semilla 3000, capacidad de 12 servicios al mes, servicio complejo) frente al promedio de las 20 simulaciones del mismo escenario. " + LEYENDA_CASO, caso("sensibilidad"), nota_caso("sensibilidad")),
}
# ----------------------------------------------------------------------------- tablas añadidas en la revisión (octubre de 2026)
def tabla_arq_breve():
    filas = [
        ["Acceso al entrenamiento", "Todo interesado que postula", "Solo para reemplazar salidas (núcleo fijo)", "Solo con presión de demanda: uso ≥ 80 %, demanda no atendida ≥ 5 % y margen ≥ 0; máximo 3 cupos al mes"],
        ["Selección de candidatos", "Ninguna (orden de llegada)", "Mayor competencia inicial", "Mayor competencia inicial"],
        ["Entrenamiento", "Corto (35 % del estándar)", "Estándar (3 meses simple; 8 complejo)", "Estándar (3 meses simple; 8 complejo)"],
        ["Umbral de certificación", "Bajo (0,25)", "Exigente (0,55)", "Exigente (0,55)"],
        ["Tamaño de la oferta", "Sin control", "Fijo", "Se ajusta a la demanda"],
    ]
    return pd.DataFrame(filas, columns=["Elemento", "A. Universal", "B. Núcleo fijo", "C. Condicionada"])


def tabla_criterios():
    filas = [
        ["Clientes", "C1. Demanda atendida", "Demanda no atendida ≤ 10 % al mes", "Nivel de servicio de 90 %; por encima, la red entra en la zona de sobrecarga del experimento de proporción"],
        ["Clientes", "C2. Satisfacción", "≥ 3,6 en la escala de 1 a 5 (0,65)", "Superior al punto en que aumenta el riesgo de abandono (3,2) y a la satisfacción inicial (3,4)"],
        ["Proveedores", "C3. Ingreso suficiente", "≥ 50 % de los proveedores con ingreso ≥ 480 u.m. al mes", "480 u.m. = 6 servicios, 1,5 veces el ingreso por debajo del cual el proveedor tiende a salir (320); se exige al proveedor típico (la mitad)"],
        ["Proveedores", "C4. Sin sobrecarga crónica", "≤ 25 % de meses-proveedor con más solicitudes que capacidad", "Se tolera sobrecarga ocasional (1 de cada 4 meses), no sostenida, por su efecto en la calidad y el desgaste"],
        ["Proveedores", "C5. Sin falta de clientes crónica", "≤ 20 % de meses-proveedor con uso < 35 %", "35 % es el uso por debajo del cual el modelo acumula presión de salida"],
        ["Organización", "C6. Margen positivo", "Margen operativo acumulado > 0", "La organización cubre sus costos de formación y de recomendaciones"],
    ]
    return pd.DataFrame(filas, columns=["Dimensión", "Criterio", "Umbral (meses 49 a 60)", "Justificación"])


def tabla_indicadores():
    d = pd.read_csv(os.path.join(TAB, "descriptivos_principal_completo.csv"))
    m = d.set_index(["metrica", "complejidad", "arquitectura"])["media"]
    pan = pd.read_csv(os.path.join(TAB, "panel_sostenibilidad_principal.csv")).set_index(["complejidad", "arquitectura"])["sostenible_conjunto"]
    filas = [("clientes_activos", "Clientes activos (mes 60)", lambda v: f"{v:.0f}"),
             ("demanda_no_atendida_mes", "Demanda no atendida (%)", lambda v: f"{100*v:.1f}"),
             ("calidad_recibida", "Calidad recibida (0 a 1)", lambda v: f"{v:.2f}"),
             ("satisfaccion", "Satisfacción (1 a 5)", lambda v: f"{a_likert(v):.2f}"),
             ("proveedores_activos", "Proveedores activos", lambda v: f"{v:.1f}"),
             ("utilizacion", "Uso de la capacidad (%)", lambda v: f"{100*v:.0f}"),
             ("ingreso_mediano", "Ingreso mediano (u.m./mes)", lambda v: f"{v:.0f}"),
             ("prop_gana_sostenible", "Proveedores con ingreso ≥ 480 u.m. (%)", lambda v: f"{100*v:.0f}"),
             ("tasa_sobrecarga", "Meses-proveedor sobrecargados (%)", lambda v: f"{100*v:.0f}"),
             ("salidas_subutilizacion", "Salidas por falta de clientes", lambda v: f"{v:.1f}"),
             ("gini_ingreso", "Gini del ingreso", lambda v: f"{v:.2f}"),
             ("margen_operativo", "Margen operativo (miles de u.m.)", lambda v: f"{v/1000:.1f}")]
    out = []
    for k, nom, f in filas:
        out.append([nom] + [f(m[(k, cx, a)]) for cx in ["baja", "alta"] for a in "ABC"])
    out.append(["Simulaciones sostenibles (%)"] + [f"{100*pan[(cx, a)]:.0f}" for cx in ["baja", "alta"] for a in "ABC"])
    df = pd.DataFrame(out, columns=["Indicador", "A simple", "B simple", "C simple", "A complejo", "B complejo", "C complejo"])
    return finalizar(df, df.columns[1:])


def tabla_descomp():
    d = pd.read_csv(os.path.join(TAB, "revision_descomposicion_A.csv"))
    d = d[d.complejidad == "alta"].set_index("variante")
    cols = [("A_original", "A original"), ("A_formacion", "A + entrenamiento estándar"), ("A_certificacion", "A + certificación 0,55"),
            ("A_igualada", "A igualada"), ("B", "B"), ("C", "C")]
    filas = [("proveedores_activos", "Proveedores activos", lambda v: f"{v:.1f}"),
             ("utilizacion", "Uso de la capacidad (%)", lambda v: f"{100*v:.0f}"),
             ("ingreso_mediano", "Ingreso mediano (u.m./mes)", lambda v: f"{v:.0f}"),
             ("salidas_subutilizacion", "Salidas por falta de clientes", lambda v: f"{v:.1f}"),
             ("gini_ingreso", "Gini del ingreso", lambda v: f"{v:.2f}"),
             ("calidad_recibida", "Calidad recibida (0 a 1)", lambda v: f"{v:.2f}"),
             ("satisfaccion", "Satisfacción (1 a 5)", lambda v: f"{a_likert(v):.2f}"),
             ("clientes_activos", "Clientes activos", lambda v: f"{v:.0f}"),
             ("margen_operativo", "Margen operativo (miles de u.m.)", lambda v: f"{v/1000:.1f}"),
             ("sostenible_conjunto", "Simulaciones sostenibles (%)", lambda v: f"{100*v:.0f}")]
    out = [[nom] + [f(d.at[c, k]) for c, _ in cols] for k, nom, f in filas]
    df = pd.DataFrame(out, columns=["Indicador"] + [n for _, n in cols])
    return finalizar(df, df.columns[1:])


def tabla_hipotesis():
    filas = [
        ["H1", "Respaldada en parte", "A tiene más proveedores y menos uso de la capacidad; menos clientes que C siempre, pero que B solo con servicio complejo"],
        ["H2", "Respaldada", "Ingreso mediano de 248 a 286 u.m. frente a 522 a 596; unas 49 salidas por falta de clientes frente a menos de 1; se mantiene al igualar la formación"],
        ["H3", "No respaldada con 12 proveedores; sí con 25", "Con 12, B queda por debajo de A (3,45 frente a 3,70); con 25 la supera (4,16 frente a 3,82)"],
        ["H4", "Respaldada", "Con 1 % a 2 % de proveedores, 78 % a 88 % de las simulaciones en sobrecarga"],
        ["H5", "Respaldada", "Escalón y meseta en B; saturación en C"],
        ["H6", "En parte", "C es la más sostenible, pero la regla explica solo 6 % de la inestabilidad de proveedores"],
        ["H7", "Respaldada", "79 % a 88 % del crecimiento llega por recomendaciones, sin conversión automática a proveedor"],
        ["H8", "No respaldada", "Gini de 0,27 a 0,37 en A frente a 0,10 en B"],
        ["H9", "Mixta", "Crece para B frente a A; para C frente a A solo en ingreso, clientes y margen"],
        ["H10", "No respaldada", "Las diferencias en satisfacción son mayores con servicio simple"],
    ]
    return pd.DataFrame(filas, columns=["Hipótesis", "Veredicto", "Evidencia principal"])


TABLAS.update({
    "arq": ("Las tres reglas de entrada. Las filas de entrenamiento y certificación muestran que A no difiere solo en la apertura.", tabla_arq_breve(), None),
    "criterios": ("Criterios de sostenibilidad operativa y económica: dimensión, umbral y justificación.", tabla_criterios(), None),
    "indicadores": ("Indicadores principales del experimento principal (media de 100 simulaciones por celda). Rangos y demás indicadores en las Tablas S7, S8 y S20.", tabla_indicadores(), None),
    "descomp": ("Descomposición de la regla A con servicio complejo (media de 100 simulaciones, mismas semillas). «A igualada» tiene el entrenamiento y la certificación de B y C. Servicio simple en la Tabla S22.", tabla_descomp(), None),
    "hipotesis": ("Veredicto sobre las diez hipótesis.", tabla_hipotesis(), None),
})

FIGCAP = {
    1: "Roles de las personas en el modelo y cómo pasan de uno a otro.",
    2: "Comparación de las tres reglas de entrada (A, B y C).",
    3: "Orden de los eventos de cada mes (igual en las tres reglas).",
    4: "Proveedores activos por mes (media y banda del 5 % al 95 % de las simulaciones).",
    5: "Clientes por proveedor y uso de la capacidad (media y banda del 5 % al 95 %; línea punteada: uso mínimo que exige la regla C).",
    6: "Espera promedio y demanda no atendida del mes (meses 49 a 60; diagramas de caja).",
    7: "Calidad del servicio recibido y satisfacción del cliente por mes (escala de 1 a 5).",
    8: "Ingreso mensual del proveedor (mediana y rango intercuartílico) y salidas de proveedores por causa.",
    9: "Zonas de operación (falta de clientes, equilibrio, sobrecarga) según la proporción inicial de proveedores.",
    10: "Indicadores frente a la proporción inicial de proveedores, servicio complejo (media ± IC 95 %).",
    11: "Distribución del ingreso de los proveedores (meses 49 a 60) y curva de Lorenz (servicio complejo). El Gini de la leyenda se calcula juntando los proveedores de las 10 simulaciones con registro detallado; por eso difiere algo del Gini promedio por simulación que se cita en el texto.",
    12: "Desempeño por regla y nivel de complejidad (media e IC 95 %).",
    13: "Reparto de la variación de cada indicador entre la regla de entrada, la complejidad, su combinación y el azar entre repeticiones (ANOVA de dos vías).",
}
FIGFILE = {1: "figura_01_arquitectura_conceptual", 2: "figura_02_comparacion_arquitecturas", 3: "figura_03_flujo_mensual",
           4: "figura_04_proveedores_activos", 5: "figura_05_clientes_por_proveedor_y_utilizacion", 6: "figura_06_espera_y_demanda_no_atendida",
           7: "figura_07_calidad_y_satisfaccion", 8: "figura_08_ingreso_mediano_y_desercion", 9: "figura_09_proporcion_y_zonas_de_operacion",
           10: "figura_10_proporcion_y_sostenibilidad", 11: "figura_11_distribucion_de_ingresos", 12: "figura_12_desempeno_por_complejidad",
           13: "figura_13_descomposicion_de_varianza"}

# ----------------------------------------------------------------------------- numeración por orden de aparición
orden_tab = re.findall(r"\{\{TAB:(\w+)\}\}", base)
orden_fig = [int(x) for x in re.findall(r"\{\{FIG(\d+)\}\}", base)]
assert len(set(orden_tab)) == len(orden_tab) and len(set(orden_fig)) == len(orden_fig), "marcador repetido"
assert set(orden_tab) <= set(TABLAS), set(orden_tab) - set(TABLAS)
assert set(orden_fig) <= set(FIGFILE), set(orden_fig) - set(FIGFILE)
num_tab = {k: i + 1 for i, k in enumerate(orden_tab)}
num_fig = {k: i + 1 for i, k in enumerate(orden_fig)}

txt = base
for k, (cap, df, nota) in TABLAS.items():
    if k not in num_tab:
        continue
    bloque = f"**Tabla {num_tab[k]}.** {cap}\n\n" + md_tabla(df) + "\n"
    if nota:
        bloque += "\n" + nota + "\n"
    txt = txt.replace("{{TAB:%s}}" % k, bloque)
for n in orden_fig:
    txt = txt.replace("{{FIG%d}}" % n, f"![**Figura {num_fig[n]}.** {FIGCAP[n]}](../06_figuras/{FIGFILE[n]}.png){{width=100%}}\n")
# referencias cruzadas (también dentro de las leyendas)
txt = re.sub(r"\[\[F(\d+)\]\] y \[\[F(\d+)\]\]", lambda m: f"Figuras {num_fig[int(m.group(1))]} y {num_fig[int(m.group(2))]}", txt)
txt = re.sub(r"\[\[F(\d+)\]\]", lambda m: f"Figura {num_fig[int(m.group(1))]}", txt)
txt = re.sub(r"\[\[T:(\w+)\]\]", lambda m: f"Tabla {num_tab[m.group(1)]}", txt)
assert "{{" not in txt and "[[" not in txt, re.findall(r"\{\{[^}]+\}\}|\[\[[^\]]+\]\]", txt)

open(os.path.join(MAN, "manuscrito.md"), "w", encoding="utf-8").write(txt)
subprocess.run(["pandoc", "manuscrito.md", "-o", "manuscrito.docx", "--from", "markdown+pipe_tables+yaml_metadata_block", "--resource-path", MAN], cwd=MAN, check=True)
formatear(os.path.join(MAN, "manuscrito.docx"))
palabras = len(re.findall(r"\w+", re.sub(r"^---.*?---", "", txt, flags=re.S)))
print(f"manuscrito.docx generado; {len(num_tab)} tablas, {len(num_fig)} figuras, ≈{palabras} palabras (incluye tablas y referencias)")
print("Orden de tablas:", {k: v for k, v in num_tab.items()})
print("Orden de figuras (clave -> número):", num_fig)
