# -*- coding: utf-8 -*-
"""Genera Tablas 1-5 y los diccionarios de documentación (CSV)."""
import os, sys
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "02_modelo"))
from modelo_abm import BASE, COMPLEJIDAD
TAB = os.path.join(RAIZ, "07_tablas"); DOC = os.path.join(RAIZ, "03_documentacion")

t1 = pd.DataFrame([
    ["Cliente", "Persona que ha adoptado el servicio, genera necesidades y compra; puede evaluar, cambiar de proveedor y abandonar.",
     "Adopción orgánica o por referencia (Potencial → Cliente); reactivación tras inactividad.", "Abandono por insatisfacción o rotación (→ Inactivo); conversión en aprendiz.", "Frecuencia de necesidad, disposición a pagar, tolerancia a la espera, satisfacción, proveedor actual"],
    ["Referente", "Cliente satisfecho que recomienda el servicio a personas potenciales en los últimos 3 meses; no cambia su rol de consumo ni se convierte automáticamente en proveedor.",
     "Cliente que realiza una referencia (probabilidad creciente con la satisfacción).", "Deja de referir durante 3 meses (→ Cliente).", "Probabilidad de referencia, mes de la última referencia"],
    ["Aprendiz", "Cliente interesado y aceptado que atraviesa un entrenamiento y espera certificación e ingreso; sigue siendo consumidor mientras se entrena.",
     "Postulación de un cliente/referente interesado y aceptación según la arquitectura.", "Aprueba y entra como proveedor; reprueba o espera demasiado (→ Cliente); abandona (→ Inactivo).", "Competencia inicial, duración del entrenamiento, competencia certificada, estado (entrenando/certificado en espera)"],
    ["Proveedor experto", "Agente con competencia certificada (o inicial, en el núcleo) y capacidad mensual limitada que presta el servicio, acumula experiencia y reputación y percibe ingresos; deja de generar demanda como cliente.",
     "Certificación aprobada y admisión según la regla de entrada de la arquitectura.", "Salida por subutilización, sobrecarga u otra causa (→ Inactivo).", "Competencia, experiencia, capacidad, carga, utilización, calidad efectiva, reputación, ingreso, rachas de sobrecarga/subutilización"],
], columns=["Rol", "Definición operativa", "Entrada", "Salida", "Variables principales"])

t2 = pd.DataFrame([
    ["Regla de acceso a entrenamiento", "Todo cliente interesado que postula es aceptado de inmediato.", "Solo se acepta un número de aprendices igual a las vacantes hasta completar el objetivo fijo.", "Se aceptan aprendices solo si hay presión de demanda (utilización y demanda no atendida altas) y margen no negativo; máximo 3 cupos por mes."],
    ["Selección de candidatos", "Ninguna (orden de llegada).", "Mayor competencia inicial primero.", "Mayor competencia inicial primero."],
    ["Entrenamiento", "Mínimo (35% de las horas estándar).", "Estándar (3 meses en baja / 8 en alta complejidad).", "Estándar (3 meses en baja / 8 en alta complejidad)."],
    ["Umbral de certificación", "Bajo (0.25).", "0.55.", "0.55."],
    ["Condición de ingreso al certificarse", "Ninguna: entra al aprobar.", "Que haya un cupo por debajo del objetivo (reemplazo).", "Utilización ≥ 80%, demanda no atendida ≥ 5% (media de 3 meses) y margen operativo ≥ 0."],
    ["Tamaño de la oferta", "Determinado por el interés de los clientes; sin control.", "Fijo (objetivo = proveedores iniciales).", "Adaptativo a la presión de la demanda."],
    ["Elemento común a las tres", "Misma población, misma regla de elección del cliente, misma política de referencias, misma regla de salida y mismo orden de eventos.", "", ""],
], columns=["Dimensión", "A. Entrada universal", "B. Núcleo experto fijo", "C. Entrada condicionada por competencia y demanda"])

t3 = pd.DataFrame([
    ["Persona (cliente potencial)", "rol, frecuencia de necesidad, disposición a pagar, tolerancia a la espera (0–2 meses), competencia inicial, interés en ser proveedor, capacidad potencial", "Elige proveedor por utilidad (reputación, disponibilidad, espera esperada, continuidad); compra con probabilidad creciente con su satisfacción; actualiza satisfacción; abandona con riesgo creciente con la insatisfacción; refiere con probabilidad creciente con la satisfacción; puede postular"],
    ["Proveedor experto", "competencia, experiencia, capacidad, carga, utilización, calidad efectiva, reputación, ingreso, rachas de sobrecarga y subutilización, causa de salida", "Presta hasta su capacidad (atiende primero a la solicitud más antigua); calidad = competencia + estandarización + aprendizaje − penalización por sobrecarga; actualiza reputación; sale por subutilización, sobrecarga u otra causa"],
    ["Aprendiz", "mes de inicio, duración, competencia certificada, estado", "Completa el entrenamiento, se certifica (competencia + ruido ≥ umbral) y espera ingreso según la arquitectura"],
    ["Plataforma (organización)", "ingresos por tarifa, gasto en entrenamiento, gasto en referencias, margen", "Aplica la regla de entrada de la arquitectura; no altera precios ni asigna clientes"],
], columns=["Agente", "Variables de estado", "Reglas de comportamiento"])

DESC = {
    "N": ("Población de personas (clientes potenciales o activos)", "personas", "500", "Guía TPI (condiciones iniciales recomendadas)"),
    "T": ("Horizonte de simulación", "meses", "60", "Guía TPI (horizonte recomendado)"),
    "K0": ("Proveedores expertos iniciales (y objetivo del núcleo en B)", "proveedores", "5–150 (1%–30% de N)", "Guía TPI (5–25 según escenario); 12 como valor de referencia (2.4% de N); barrido en el experimento de proporción"),
    "MAXINIT": ("Máximo de proveedores iniciales soportados", "proveedores", "150", "Técnico (30% de N)"),
    "frac_clientes_iniciales": ("Fracción de la población que inicia como cliente", "proporción", "0.35 (resto: potenciales)", "Supuesto del modelo"),
    "nivel_demanda": ("Multiplicador de la frecuencia de necesidad", "razón", "0.7 / 1.0 / 1.4", "Supuesto del modelo; sensibilidad"),
    "necesidad_media": ("Probabilidad mensual media de necesidad por cliente (Beta acotada, sd 0.19)", "prob./mes", "0.35", "Supuesto del modelo"),
    "necesidad_conc": ("Concentración de la distribución de frecuencia (documentativo)", "—", "6", "Supuesto del modelo"),
    "tasa_organica": ("Adopción orgánica mensual de potenciales", "prob./mes", "0.002 / 0.006 / 0.015", "Supuesto del modelo; sensibilidad (crecimiento de clientes)"),
    "cap_media": ("Capacidad mensual media por proveedor (uniforme ± cap_rango)", "servicios/mes", "5 / 8 / 12", "Supuesto del modelo; sensibilidad"),
    "cap_rango": ("Semiamplitud de la capacidad", "servicios/mes", "2", "Supuesto del modelo"),
    "precio": ("Precio por servicio", "unidades monetarias", "100", "Supuesto del modelo (escala)"),
    "tarifa": ("Fracción del precio retenida por la plataforma", "proporción", "0.20", "Supuesto del modelo"),
    "ingreso_min": ("Ingreso mensual mínimo esperado por el proveedor", "u.m./mes", "320 (4 servicios)", "Supuesto del modelo"),
    "ingreso_sost": ("Ingreso mensual considerado sostenible", "u.m./mes", "480 (6 servicios)", "Supuesto del modelo"),
    "costo_entren_mes": ("Costo de entrenamiento por aprendiz-mes (pagado por la plataforma)", "u.m.", "100", "Supuesto del modelo"),
    "recompensa_ref": ("Crédito por referencia convertida", "u.m.", "25", "Supuesto del modelo"),
    "prob_ref": ("Probabilidad mensual de referencia a máxima satisfacción", "prob./mes", "0.03 / 0.10 / 0.25", "Supuesto del modelo; sensibilidad"),
    "conv_ref": ("Probabilidad de que una persona referida adopte el servicio", "proporción", "0.5", "Supuesto del modelo"),
    "sat_ref": ("Satisfacción mínima para referir", "0–1", "0.5", "Supuesto del modelo"),
    "meses_sin_ref": ("Meses sin referir para dejar de ser referente", "meses", "3", "Supuesto del modelo"),
    "reactivacion": ("Probabilidad mensual de que un cliente inactivo vuelva a ser potencial (ex-proveedores excluidos)", "prob./mes", "0.02", "Supuesto del modelo"),
    "interes": ("Fracción de personas interesadas en ser proveedor", "proporción", "0.05 / 0.15 / 0.30", "Supuesto del modelo; sensibilidad adicional"),
    "tasa_postulacion": ("Probabilidad mensual de que una persona interesada postule", "prob./mes", "0.15", "Supuesto del modelo"),
    "alfa": ("Peso de la reputación en la utilidad de elección", "—", "3.0", "Supuesto del modelo"),
    "beta": ("Peso de la disponibilidad en la utilidad de elección", "—", "1.0", "Supuesto del modelo"),
    "gamma": ("Peso de la espera esperada en la utilidad de elección", "—", "1.0", "Supuesto del modelo"),
    "delta": ("Bono de continuidad con el proveedor actual", "—", "0.5", "Supuesto del modelo"),
    "temp": ("Temperatura de la elección softmax", "—", "0.5", "Supuesto del modelo"),
    "olas": ("Olas de asignación dentro del mes", "olas", "5", "Técnico (evita apilamiento simultáneo)"),
    "w1": ("Peso de la calidad en la satisfacción", "—", "1.0", "Supuesto del modelo"),
    "w2": ("Peso de la espera normalizada en la satisfacción", "—", "0.35", "Supuesto del modelo"),
    "w3": ("Peso del precio normalizado en la satisfacción", "—", "0.10", "Supuesto del modelo"),
    "eta": ("Velocidad de actualización de la satisfacción", "—", "0.5", "Supuesto del modelo"),
    "sat_inicial": ("Satisfacción inicial", "0–1", "0.6", "Supuesto del modelo"),
    "churn_base": ("Riesgo mensual base de abandono del cliente", "prob./mes", "0.005", "Supuesto del modelo"),
    "churn_sat": ("Riesgo adicional máximo por insatisfacción", "prob./mes", "0.10", "Supuesto del modelo"),
    "churn_abandono": ("Riesgo adicional tras una solicitud abandonada", "prob./mes", "0.25", "Supuesto del modelo"),
    "rho_rep": ("Velocidad de actualización de la reputación", "—", "0.2", "Supuesto del modelo"),
    "rep_nuevo": ("Reputación inicial de nuevos proveedores", "0–1", "0.3 / 0.5 / 0.7", "Supuesto del modelo; sensibilidad adicional"),
    "efect_entren": ("Efectividad del entrenamiento (fracción de la brecha de competencia cerrada al completarlo)", "0–1", "0.3 / 0.5 / 0.8", "Supuesto del modelo; sensibilidad"),
    "frac_entren_A": ("Fracción del entrenamiento estándar aplicada en A", "proporción", "0.35", "Supuesto del modelo"),
    "umbral_comp_A": ("Umbral de certificación en A", "0–1", "0.25", "Supuesto del modelo"),
    "umbral_comp": ("Umbral de certificación en B y C", "0–1", "0.40 / 0.55 / 0.70", "Supuesto del modelo; sensibilidad"),
    "ruido_cert": ("Amplitud del ruido de la evaluación de certificación", "—", "0.10", "Supuesto del modelo"),
    "umbral_util_C": ("Utilización mínima (media 3 meses) para abrir posiciones en C", "proporción", "0.80", "Supuesto del modelo"),
    "umbral_demanda_C": ("Demanda no atendida mínima (media 3 meses) para abrir posiciones en C", "proporción", "0.02 / 0.05 / 0.10", "Supuesto del modelo; sensibilidad"),
    "k_max_intake": ("Máximo de cupos nuevos por mes en C", "cupos", "3", "Supuesto del modelo"),
    "espera_max_cert": ("Meses máximos que un certificado espera su ingreso", "meses", "6", "Supuesto del modelo"),
    "umbral_infrautil": ("Utilización por debajo de la cual el mes cuenta como subutilizado", "proporción", "0.35", "Supuesto del modelo"),
    "umbral_sobrecarga": ("Razón de carga por encima de la cual el mes cuenta como sobrecargado", "razón", "1.2", "Supuesto del modelo"),
    "h_sub": ("Riesgo mensual máximo de salida por subutilización", "prob./mes", "0.25", "Supuesto del modelo"),
    "h_sob": ("Riesgo mensual máximo de salida por sobrecarga", "prob./mes", "0.20", "Supuesto del modelo"),
    "h_base": ("Riesgo mensual base de salida por otras causas", "prob./mes", "0.004", "Supuesto del modelo"),
    "dur_ref": ("Meses de racha para alcanzar el riesgo máximo", "meses", "6", "Supuesto del modelo"),
    "comp_prov_media": ("Competencia media de los proveedores iniciales (Beta acotada)", "0–1", "0.70 (sd 0.08)", "Supuesto del modelo"),
    "comp_prov_sd": ("Desviación estándar de la competencia inicial de proveedores", "—", "0.08", "Supuesto del modelo"),
    "comp_pers_media": ("Competencia inicial media de las personas (Beta acotada)", "0–1", "0.35 (sd 0.12)", "Supuesto del modelo"),
    "comp_pers_sd": ("Desviación estándar de la competencia inicial de personas", "—", "0.12", "Supuesto del modelo"),
    "exp_inicial_prov": ("Experiencia inicial media de proveedores iniciales (Poisson)", "servicios", "80", "Supuesto del modelo"),
    "mult_lam": ("Multiplicador del efecto de aprendizaje", "razón", "0.5 / 1 / 2", "Supuesto del modelo; sensibilidad"),
    "mult_kappa": ("Multiplicador de la penalización por sobrecarga", "razón", "0.5 / 1 / 2", "Supuesto del modelo; sensibilidad"),
    "mult_h_salida": ("Multiplicador de los riesgos de salida de proveedores", "razón", "1 (8 en condición extrema)", "Supuesto del modelo; verificación"),
}
filas = [[k, *DESC[k], BASE[k]] for k in BASE]
t4 = pd.DataFrame(filas, columns=["Parámetro", "Descripción", "Unidad", "Valores probados", "Fuente y justificación", "Valor base"])
cx_rows = []
nom = {"T_req": ("Meses de entrenamiento estándar", "meses"), "s_std": ("Estandarización (calidad garantizada por el protocolo)", "0–1"),
       "lam": ("Efecto de aprendizaje λ (sobre ln(1+servicios))", "—"), "kappa": ("Penalización por sobrecarga κ", "—"),
       "err": ("Costo de los errores (peso del déficit de calidad en la satisfacción)", "—"), "q_req": ("Calidad esperada por el cliente", "0–1")}
for k, (d, u) in nom.items():
    cx_rows.append([k, d, u, f"baja: {COMPLEJIDAD['baja'][k]} / alta: {COMPLEJIDAD['alta'][k]}", "Supuesto del modelo (contraste de complejidad)", COMPLEJIDAD["alta"][k]])
t4 = pd.concat([t4, pd.DataFrame(cx_rows, columns=t4.columns)], ignore_index=True)

t5 = pd.DataFrame([
    ["Potencial → Cliente", "Adopción orgánica (prob. mensual) o referencia convertida", "Todas", "adopción orgánica / referencia"],
    ["Cliente → Referente", "Realiza una referencia (prob. creciente con satisfacción > 0.5)", "Todas", "recomienda"],
    ["Referente → Cliente", "3 meses sin referir", "Todas", "deja de referir"],
    ["Cliente/Referente → Aprendiz", "Interesado, postula y es aceptado. A: inmediato. B: vacantes bajo el objetivo, mejor competencia inicial. C: presión de demanda (util. ≥ 80% y demanda no atendida ≥ 5%, media 3 meses) y margen ≥ 0; hasta 3 cupos", "A, B, C (regla distinta)", "aceptado en entrenamiento"],
    ["Aprendiz → Proveedor experto", "Entrenamiento completo y certificación aprobada; A: sin condición adicional; B: cupo bajo el objetivo; C: mismas condiciones de demanda/utilización/margen que la admisión", "A, B, C (regla distinta)", "cumple condiciones de ingreso"],
    ["Aprendiz → Cliente", "No aprueba la certificación, o espera más de 6 meses sin ingresar (no vuelve a postular)", "A, B, C", "no aprobó certificación / espera excesiva"],
    ["Proveedor experto → Inactivo", "Salida por subutilización, sobrecarga u otra causa (probabilidades dependientes de brecha de ingresos y rachas)", "A, B, C (misma regla)", "subutilización / sobrecarga / otra"],
    ["Cliente/Referente/Aprendiz → Inactivo", "Abandono del cliente por insatisfacción o tras solicitud abandonada", "Todas", "insatisfacción/abandono"],
    ["Inactivo → Potencial", "Reactivación de clientes inactivos (los ex-proveedores no se reactivan)", "Todas", "reactivación"],
], columns=["Transición", "Condición", "Arquitecturas", "Causa registrada"])

bit = pd.read_csv(os.path.join(DOC, "bitacora_verificacion.csv"), encoding="utf-8-sig")
t6 = bit[["prueba", "nombre", "resultado_esperado", "resultado_observado", "error_identificado", "correccion", "estado_final"]].copy()
t6.columns = ["N.º", "Prueba", "Resultado esperado", "Resultado observado", "Error identificado", "Corrección", "Estado final"]

for n, t in enumerate([t1, t2, t3, t4, t5, t6], 1):
    t.to_csv(os.path.join(TAB, f"tabla_{n:02d}.csv"), index=False, encoding="utf-8-sig")
t4.to_csv(os.path.join(DOC, "diccionario_parametros.csv"), index=False, encoding="utf-8-sig")
t3.to_csv(os.path.join(DOC, "diccionario_agentes_variables.csv"), index=False, encoding="utf-8-sig")
t5.to_csv(os.path.join(DOC, "reglas_transicion_roles.csv"), index=False, encoding="utf-8-sig")
print("tablas 1-6 y diccionarios generados")
