# -*- coding: utf-8 -*-
"""
ENGLISH FIGURES FOR THE ENGLISH MANUSCRIPT
==========================================

Re-runs the figure code (05_figuras.py and 09_tablas_figuras_anova.py) and, just before each article figure is saved,
translates every text element (titles, axis labels, legends, tick labels, annotations) into English. Only the seven
figures used in the article are written, to 06_figuras/en/ (PNG 300 dpi + SVG). The Spanish figures are not touched.

Run from 05_analisis:   python 16_figuras_ingles.py
"""
import os
import re
import runpy
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.figure   # noqa: E402
import matplotlib.text     # noqa: E402

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, ".."))
SALIDA = os.path.join(RAIZ, "06_figuras", "en")
ARTICULO = {"figura_01_arquitectura_conceptual", "figura_04_proveedores_activos", "figura_05_clientes_por_proveedor_y_utilizacion",
            "figura_08_ingreso_mediano_y_desercion", "figura_09_proporcion_y_zonas_de_operacion", "figura_11_distribucion_de_ingresos",
            "figura_13_descomposicion_de_varianza",
            # supplementary figures (S1-S11 of the English supplementary material)
            "figura_S1_series_adicionales", "figura_S2_ingresos_y_salidas_por_mes", "figura_S3_sensibilidad_rango",
            "figura_S4_proporcion_y_sostenibilidad_complejidad_baja", "figura_S5_eta2_sensibilidad",
            "figura_02_comparacion_arquitecturas", "figura_03_flujo_mensual", "figura_06_espera_y_demanda_no_atendida",
            "figura_07_calidad_y_satisfaccion", "figura_10_proporcion_y_sostenibilidad", "figura_12_desempeno_por_complejidad"}

EXACTO = {
    # figure 1 (conceptual diagram)
    "Persona\npotencial": "Potential\ncustomer", "Cliente": "Customer", "Referente": "Referrer", "Aprendiz": "Apprentice",
    "Proveedor\nexperto": "Expert\nprovider", "Inactivo": "Inactive", "adopción\norgánica": "organic\nadoption",
    "recomienda": "recommends", "deja de\nreferir": "stops\nreferring", "referencia\nconvertida": "converted\nreferral",
    "postula y es\naceptado": "applies and is\naccepted", "certificación\ny admisión": "certification\nand admission",
    "no aprueba /\nespera excesiva": "fails /\nwaits too long", "abandono": "drops out", "salida": "exit",
    "reactivación\n(no aplica a ex-proveedores)": "reactivation\n(not for former providers)",
    "Presta servicio con capacidad\nlimitada; acumula experiencia\ny reputación": "Serves with limited\ncapacity; accumulates\nexperience and reputation",
    "Clientes, referentes y aprendices generan la demanda finita; los proveedores dejan de generarla como clientes.":
        "Customers, referrers and apprentices generate the finite demand; providers stop generating it as customers.",
    # series and panels
    "Mes": "Month", "Proveedores activos": "Active providers", "Clientes por proveedor": "Customers per provider",
    "Uso de la capacidad (servicios / capacidad)": "Capacity use (services / capacity)",
    "Servicio simple": "Simple service", "Servicio complejo": "Complex service",
    "Servicio simple (mediana y rango intercuartílico)": "Simple service (median and interquartile range)",
    "Servicio complejo (mediana y rango intercuartílico)": "Complex service (median and interquartile range)",
    "Ingreso mensual del proveedor (u.m.)": "Monthly provider income (m.u.)",
    "Salidas de proveedores en 60 meses\n(promedio por simulación)": "Provider exits over 60 months\n(mean per run)",
    "Salidas por causa (simple | complejo)": "Exits by cause (simple | complex)",
    "Falta de clientes": "Lack of customers", "Sobrecarga": "Overload", "Otra": "Other", "Equilibrio": "Balance",
    "% de simulaciones por zona": "% of runs by zone", "Proporción inicial de proveedores": "Initial share of providers",
    "Ingreso mensual medio (meses 49-60)": "Mean monthly income (months 49-60)", "sostenible": "sustainable",
    "Proporción acumulada de proveedores": "Cumulative share of providers", "Proporción acumulada del ingreso": "Cumulative share of income",
    "Curva de Lorenz (servicio complejo)": "Lorenz curve (complex service)",
    "A. Entrada universal": "A. Universal entry", "B. Núcleo experto fijo": "B. Fixed expert core", "C. Condicionada": "C. Conditioned entry",
    # figure 13
    "Satisfacción": "Satisfaction", "Calidad recibida": "Quality received", "Recompra": "Repurchase",
    "Clientes activos (mes 60)": "Active customers (month 60)", "Demanda no atendida": "Unserved demand",
    "Uso de la capacidad": "Capacity use", "Proveedores activos (mes 60)": "Active providers (month 60)",
    "Ingreso mediano del proveedor": "Median provider income", "Proveedores con ingreso sostenible": "Providers with sustainable income",
    "Gini del ingreso": "Income Gini", "Margen operativo": "Operating margin",
    "Inestabilidad del n.º de proveedores": "Instability of provider numbers",
    "Regla de entrada": "Entry rule", "Complejidad": "Complexity", "Combinación de ambas": "Interaction of both",
    "Azar entre repeticiones": "Chance across replications",
    "Porcentaje de la variación total explicado (ANOVA de dos vías, 600 simulaciones)": "Percentage of total variation explained (two-way ANOVA, 600 runs)",
}
EXACTO.update({
    # figure S7 (monthly flow)
    "1. Necesidades y decisión de compra\n(frecuencia individual; compra creciente con la satisfacción)": "1. Needs and purchase decision\n(individual frequency; purchase increases with satisfaction)",
    "2. Elección de proveedor por olas\n(reputación, disponibilidad, espera esperada, continuidad)": "2. Provider choice in waves\n(reputation, availability, expected waiting, continuity)",
    "3. Servicio: hasta la capacidad; primero la solicitud más antigua;\nespera y abandono según tolerancia": "3. Service up to capacity, oldest request first;\nwaiting and abandonment according to tolerance",
    "4. Calidad efectiva y satisfacción\n(competencia + estandarización + aprendizaje − penalización por sobrecarga)": "4. Effective quality and satisfaction\n(competence + standardization + learning − overload penalty)",
    "5. Reputación y experiencia de los proveedores": "5. Provider reputation and experience",
    "6. Abandono de clientes (insatisfacción / solicitud abandonada)": "6. Customer churn (dissatisfaction / abandoned request)",
    "7. Recomendaciones, adopción orgánica y reactivación": "7. Referrals, organic adoption and reactivation",
    "8. Ingresos y salida de proveedores\n(falta de clientes, sobrecarga, otras causas)": "8. Provider income and exit\n(lack of customers, overload, other causes)",
    "9. Aprendices: entrenamiento, certificación y admisión\n(regla de la arquitectura A / B / C)": "9. Apprentices: training, certification and admission\n(entry rule A / B / C)",
    "10. Economía de la plataforma y registro de resultados": "10. Platform economics and recording of results",
    "siguiente mes": "next month",
    # figure S6 (rule comparison)
    "C. Entrada condicionada": "C. Conditioned entry", "Cliente interesado\npostula": "Interested customer\napplies",
    "Aceptación inmediata\n(sin cupos ni selección)": "Immediate acceptance\n(no places, no selection)",
    "Entrenamiento mínimo\n(35% del estándar)": "Short training\n(35% of standard)", "Certificación baja\n(umbral 0.25)": "Low certification\n(threshold 0.25)",
    "Ingreso inmediato\nal aprobar": "Immediate entry\nupon passing", "Oferta = interés de los clientes\n(sin control de tamaño)": "Supply = customers' interest\n(no size control)",
    "Vacante bajo el objetivo\n(reemplazo de salidas)": "Vacancy below target\n(replacing exits)", "Selección por mayor\ncompetencia inicial": "Selection by highest\ninitial competence",
    "Entrenamiento estándar\n(3 / 8 meses)": "Standard training\n(3 / 8 months)", "Certificación\n(umbral 0.55)": "Certification\n(threshold 0.55)",
    "Ingreso si hay cupo\nbajo el objetivo": "Entry if a place\nis available below target", "Oferta ≈ objetivo fijo\n(no responde a la demanda)": "Supply ≈ fixed target\n(does not respond to demand)",
    "Presión de demanda: uso de la capacidad ≥ 80 %\ny demanda no atendida ≥ 5 %\n(media de 3 meses) y margen ≥ 0": "Demand pressure: capacity use ≥ 80%\nand unserved demand ≥ 5%\n(3-month mean) and margin ≥ 0",
    "Selección por mayor\ncompetencia inicial (≤3 cupos)": "Selection by highest\ninitial competence (≤ 3 places)", "Ingreso solo si las\ncondiciones persisten": "Entry only if the\nconditions persist",
    "Oferta adaptativa a la presión\nde la demanda y a la competencia": "Supply adapts to demand\npressure and competence",
    "Igual en las tres: misma población, elección de proveedor, política de recomendaciones, reglas de salida y orden de eventos.":
        "Common to all three: same population, provider choice, referral policy, exit rules and order of events.",
    # series and panels
    "Calidad del servicio recibido": "Quality of service received", "Calidad recibida (índice 0 a 1)": "Quality received (index 0 to 1)",
    "Satisfacción del cliente (escala 1 a 5)": "Customer satisfaction (1–5 scale)", "Satisfacción (escala 1 a 5)": "Satisfaction (1–5 scale)",
    "Espera promedio (meses)": "Mean waiting (months)", "Demanda no atendida en el mes": "Unserved demand in the month",
    "Demanda no atendida en el mes\n(cola + abandonos) / solicitudes en juego": "Unserved demand in the month\n(queue + abandonment) / requests in play",
    "Proveedores sobrecargados (carga > 1)": "Overloaded providers (load > 1)", "Margen operativo mensual (u.m.)": "Monthly operating margin (m.u.)",
    "Margen operativo acumulado (u.m.)": "Cumulative operating margin (m.u.)", "Ingresos de proveedores por mes": "Provider entries per month",
    "Salidas de proveedores por mes": "Provider exits per month", "Ingreso mediano (u.m./mes)": "Median income (m.u./month)",
    "Ingreso mediano del proveedor (u.m./mes)": "Median provider income (m.u./month)", "Proveedores activos al final": "Active providers at the end",
    "Simulaciones sostenibles": "Sustainable runs", "Proporción de simulaciones sostenibles": "Share of sustainable runs",
    "Proporción inicial de proveedores (% de la población)": "Initial share of providers (% of the population)",
    "Servicio complejo (media ± IC 95%)": "Complex service (mean ± 95% CI)", "Servicio simple (media ± IC 95%)": "Simple service (mean ± 95% CI)",
    # sensitivity (figures S3 and S5)
    "Nivel de demanda": "Demand level", "Tasa de crecimiento orgánico de clientes": "Organic customer growth rate",
    "Capacidad media del proveedor": "Mean provider capacity", "Efecto de aprendizaje (multiplicador)": "Learning effect (multiplier)",
    "Penalización por sobrecarga (multiplicador)": "Overload penalty (multiplier)", "Efectividad del entrenamiento": "Training effectiveness",
    "Umbral de competencia (B y C)": "Competence threshold (B and C)", "Umbral de demanda no atendida para abrir posiciones (C)": "Unserved-demand threshold for opening positions (C)",
    "Probabilidad de referencia": "Referral probability", "Interés en ser proveedor (adicional)": "Interest in becoming a provider (additional)",
    "Reputación inicial de nuevos proveedores (adicional)": "Initial reputation of new providers (additional)",
    "Proporción de simulaciones sostenibles (círculo: nivel bajo; cuadrado: nivel alto; marca negra: base)": "Share of sustainable runs (circle: low level; square: high level; black mark: base)",
    "Satisfacción del cliente (escala 1 a 5) (círculo: nivel bajo; cuadrado: nivel alto; marca negra: base)": "Customer satisfaction, 1–5 scale (circle: low level; square: high level; black mark: base)",
    "η² (% de la varianza entre niveles del parámetro)": "η² (% of variance across parameter levels)",
})

SUFIJOS = {" · simple": " · simple", " · complejo": " · complex"}
PENDIENTES = set()
YA_EN = set(EXACTO.values())


def traducir(s):
    if s in YA_EN or any(s.endswith(n) and s[: -len(n)] in YA_EN for n in SUFIJOS.values()):
        return s                                   # ya traducido (la misma figura se guarda en PNG y en SVG)
    if s in EXACTO:
        return EXACTO[s]
    for suf, nuevo in SUFIJOS.items():          # «A. Entrada universal · simple»
        if s.endswith(suf) and s[: -len(suf)] in EXACTO:
            return EXACTO[s[: -len(suf)]] + nuevo
    if re.fullmatch(r"[ABC] \(Gini [\d.]+\)|[\d.,%−\-+ ]*|[ABC]", s):   # números, letras de regla y leyendas de Gini
        return s
    PENDIENTES.add(s)
    return s


_original = matplotlib.figure.Figure.savefig


def guardar_en_ingles(self, fname, *args, **kwargs):
    nombre, ext = os.path.splitext(os.path.basename(str(fname)))
    if nombre not in ARTICULO:
        return
    self.canvas.draw()   # fija las etiquetas de los ejes antes de traducir
    for t in self.findobj(matplotlib.text.Text):
        txt = t.get_text()
        if txt.strip():
            t.set_text(traducir(txt))
    # las etiquetas fijadas con set_xticklabels/set_yticklabels se regeneran al dibujar: se fijan de nuevo traducidas
    for ax in self.axes:
        for eje in (ax.xaxis, ax.yaxis):
            etiquetas = [l.get_text() for l in eje.get_ticklabels()]
            nuevas = [traducir(s) if s.strip() else s for s in etiquetas]
            if nuevas != etiquetas:
                eje.set_ticks(eje.get_ticklocs())
                eje.set_ticklabels(nuevas)
    os.makedirs(SALIDA, exist_ok=True)
    _original(self, os.path.join(SALIDA, nombre + ext), *args, **kwargs)


if __name__ == "__main__":
    matplotlib.figure.Figure.savefig = guardar_en_ingles
    sys.path.insert(0, AQUI)
    os.chdir(AQUI)
    figs = runpy.run_path(os.path.join(AQUI, "05_figuras.py"), run_name="figuras")
    figs["main"]()
    runpy.run_path(os.path.join(AQUI, "09_tablas_figuras_anova.py"), run_name="anova")
    print("English figures in", SALIDA)
    if PENDIENTES:
        print("Texts left untranslated:", sorted(PENDIENTES))
