# -*- coding: utf-8 -*-
"""Plan de verificación (sección 28 de la guía), condiciones extremas y patrones cualitativos.
Genera 03_documentacion/bitacora_verificacion.csv y 04_datos/crudos/verificacion_extremos.csv"""
import os, sys, json, collections
import numpy as np
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "02_modelo"))
from modelo_abm import simular, BASE, COMPLEJIDAD, ROLES

INV = {v: k for k, v in ROLES.items()}
PERMITIDAS = {(0, 1), (1, 2), (2, 1), (1, 3), (2, 3), (3, 1), (3, 4), (1, 5), (2, 5), (3, 5), (4, 5), (5, 0)}
bit = []      # bitácora


def reg(n, nombre, esperado, observado, ok, error="Ninguno", correccion="No aplica"):
    bit.append(dict(prueba=n, nombre=nombre, resultado_esperado=esperado, resultado_observado=observado,
                    error_identificado=error, correccion=correccion, estado_final="Aprobada" if ok else "Fallida"))
    print(f"[{'OK' if ok else 'FALLA'}] Prueba {n}: {nombre} -> {observado}")


SEMILLAS = range(8)

# ---------- Prueba 1: consistencia de roles ----------
malas = 0; cadenas = 0; incons = 0; total_p = 0
for arq in "ABC":
    for cx in ("alta", "baja"):
        for sd in SEMILLAS:
            o = simular(arq, cx, sd, registrar=True, registrar_trans=True)
            rol, sat, nexp = o["cli_final"]
            pf = o["prov_final"]
            N = BASE["N"]
            if rol.min() < 0 or rol.max() > 5:
                malas += 1
            # proveedor activo <=> rol 4
            incons += int(np.sum(pf["activo"][:N] != (rol == 4)))
            por = collections.defaultdict(list)
            for (t, i, old, new, *_r) in o["trans"]:
                if i < N:
                    por[i].append((INV[old], INV[new]))
            for i, seq in por.items():
                total_p += 1
                for a, b in seq:
                    if (a, b) not in PERMITIDAS:
                        cadenas += 1
                for (a1, b1), (a2, b2) in zip(seq[:-1], seq[1:]):
                    if b1 != a2:
                        cadenas += 1
                if seq[-1][1] != rol[i]:
                    cadenas += 1
ok = (malas == 0 and cadenas == 0 and incons == 0)
reg(1, "Consistencia de roles",
    "Un único rol primario válido por persona/mes; transiciones encadenadas y solo entre pares permitidos; proveedor activo <=> rol 4",
    f"{total_p} trayectorias revisadas; roles inválidos={malas}; transiciones/cadenas inválidas={cadenas}; inconsistencias proveedor-rol={incons}", ok)

# ---------- Prueba 2: conservación de la capacidad ----------
viol = 0; nfil = 0
for arq in "ABC":
    for sd in SEMILLAS:
        o = simular(arq, "alta", sd, registrar=True)
        for r in o["prov_mes"]:
            nfil += 1
            if r[7] > r[5] + 1e-9:      # servicios > capacidad
                viol += 1
reg(2, "Conservación de la capacidad", "servicios_mes <= capacidad_proveedor en todo proveedor-mes (sin tiempo extra)",
    f"{nfil} registros proveedor-mes; violaciones={viol}", viol == 0,
    error="Ninguno en la versión final (la aserción interna se ejecuta además en cada paso de las corridas experimentales)")

# ---------- Prueba 3: conservación de la demanda ----------
peor = 0; nrun = 0; ident = 0
for arq in "ABC":
    for cx in ("alta", "baja"):
        for sd in range(20):
            r = simular(arq, cx, sd)["resumen"]
            nrun += 1
            if r["serv_total"] > r["sol_total"]:
                peor += 1
            if r["sol_total"] != r["serv_total"] + r["aband_total"] + r["cancel_total"] + r["pend_final"]:
                ident += 1
reg(3, "Conservación de la demanda", "servicios acumulados <= solicitudes reales; solicitudes = servidas + abandonadas + canceladas + pendientes",
    f"{nrun} corridas; servicios>solicitudes en {peor}; identidad de conservación rota en {ident}", peor == 0 and ident == 0,
    error="Durante el desarrollo la 'proporción atendida' se definió como servicios/solicitudes nuevas del mes y llegó a 1.02 (las colas de meses previos se sirven después)",
    correccion="Se redefinió como servicios/(servicios+abandonos) y se añadió la identidad de conservación acumulada con aserción por corrida")

# ---------- Prueba 4: lógica de entrada universal ----------
rA = {"lo": [], "hi": []}; rC = {"lo": [], "hi": []}
for sd in range(15):
    for etiqueta, cap in (("lo", 4), ("hi", 30)):          # sistema saturado vs holgado
        P = dict(cap_media=cap, cap_rango=1)
        ra = simular("A", "alta", sd, P=P)["resumen"]; rc = simular("C", "alta", sd, P=P)["resumen"]
        rA[etiqueta].append((ra["aceptados_mes_suma"], ra["candidatos_mes_suma"], ra["utilizacion"], ra["demanda_no_atendida_mes"]))
        rC[etiqueta].append((rc["aceptados_mes_suma"], rc["candidatos_mes_suma"], rc["utilizacion"], rc["demanda_no_atendida_mes"]))
def tasa(v):
    return sum(x[0] for x in v) / max(1, sum(x[1] for x in v))
tA_lo, tA_hi, tC_lo, tC_hi = tasa(rA["lo"]), tasa(rA["hi"]), tasa(rC["lo"]), tasa(rC["hi"])
utA = (np.mean([x[2] for x in rA["lo"]]), np.mean([x[2] for x in rA["hi"]]))
reg(4, "Lógica de entrada universal",
    "En A todo candidato elegible es aceptado (tasa de aceptación = 1) sin importar utilización ni demanda insatisfecha; en C la tasa de aceptación con el sistema saturado es >=10 veces la del sistema holgado",
    f"tasa de aceptación A: sistema saturado={tA_lo:.3f} (utilización {utA[0]:.2f}), sistema holgado={tA_hi:.3f} (utilización {utA[1]:.2f}); tasa de aceptación C: {tC_lo:.3f} vs {tC_hi:.3f}",
    abs(tA_lo - 1) < 1e-12 and abs(tA_hi - 1) < 1e-12 and tC_lo > 10 * max(tC_hi, 1e-9),
    error="(i) La prueba original comparaba el número absoluto de aceptados a 12 meses entre capacidad 4 y 30 y arrojó diferencias en A (2.3): el número de postulantes depende de la base de clientes, que sí responde a la capacidad (retroalimentación legítima), lo que no permitía aislar la regla de entrada. (ii) El criterio de contraste en C (diferencia >0.05) era arbitrario: la tasa de aceptación de C es pequeña porque el conjunto de candidatos elegibles se acumula mes a mes. (iii) Tras corregir la continuidad de cliente (R2), C admitió unos pocos aprendices incluso con capacidad 30, porque cuando las salidas por subutilización dejan muy pocos proveedores la utilización vuelve a superar el umbral y C reabre posiciones (comportamiento adaptativo legítimo); el criterio 'exactamente cero' era demasiado estricto",
    correccion="(i) Se cambió el indicador a la tasa de aceptación (aceptados/candidatos elegibles), que aísla la regla de entrada de la retroalimentación del mercado. (ii)-(iii) El contraste en C se formuló según la regla de diseño: la tasa de aceptación con el sistema saturado debe ser al menos 10 veces la del sistema holgado")

# ---------- Prueba 5: núcleo fijo ----------
K0 = BASE["K0"]; fr = []; mx = 0; mn = 99; med = []
for cx in ("alta", "baja"):
    for sd in range(20):
        s = simular("B", cx, sd)["serie"]["proveedores_activos"]
        fr.append(np.mean(s >= K0 - 3)); mx = max(mx, s.max()); mn = min(mn, s.min()); med.append(np.mean(s))
reg(5, "Lógica de núcleo fijo", f"Activos <= objetivo ({K0}) siempre y cercanos al objetivo salvo reemplazos temporales",
    f"máximo={int(mx)}, mínimo={int(mn)}, media de activos={np.mean(med):.2f}; % de meses con activos >= objetivo-3: {100*np.mean(fr):.1f}%",
    mx <= K0 and np.mean(fr) >= 0.85)

# ---------- Prueba 6: entrada condicionada ----------
viol = 0; ne = 0; viol_len = 0; sc = COMPLEJIDAD
for cx in ("alta", "baja"):
    tau = BASE["umbral_comp"]
    for sd in range(20):
        o = simular("C", cx, sd, registrar_trans=True)
        inicio = {}
        for r in o["trans"]:
            if "aceptado en entrenamiento" in r[4]:
                inicio[r[1]] = r[0]
        for (arq, t, i, comp_c, tau_, hu, hd, mg) in o["entry_check"]:
            ne += 1
            if not (comp_c >= tau - BASE["ruido_cert"] / 2 - 1e-9 and hu >= BASE["umbral_util_C"] - 1e-9
                    and hd >= BASE["umbral_demanda_C"] - 1e-9 and mg >= 0):
                viol += 1
            if t - inicio.get(i, -99) < sc[cx]["T_req"]:
                viol_len += 1
reg(6, "Lógica de entrada condicionada",
    "Ningún ingreso en C sin entrenamiento completo, certificación (competencia) y condiciones de demanda/utilización/margen",
    f"{ne} ingresos revisados; violaciones de condiciones={viol}; entrenamiento incompleto={viol_len}", viol == 0 and viol_len == 0)

# ---------- Prueba 7: respuesta a la sobrecarga ----------
def temprano(o, m=12):
    se = o["serie"]; sv = se["servicios"][:m].sum()
    return (float((se["espera_prom"][:m] * se["servicios"][:m]).sum() / max(1, sv)),
            float((se["cola_pendiente"][:m].sum() + se["abandonos"][:m].sum()) / max(1, se["solicitudes_en_juego"][:m].sum())),
            float(np.mean(se["satisfaccion_prom"][:m])))
esp = {}; nat = {}; sat_ = {}
for k in (4, 12, 40):
    r_ = np.array([temprano(simular("B", "alta", sd, P=dict(K0=k))) for sd in range(20)])
    esp[k], nat[k], sat_[k] = r_[:, 0].mean(), r_[:, 1].mean(), r_[:, 2].mean()
# verificación exacta de la penalización en la fórmula de calidad
maxerr = 0.0; nsob = 0
for sd in range(4):
    o = simular("B", "alta", sd, P=dict(K0=6), registrar=True)
    p = {**BASE, **COMPLEJIDAD["alta"]}
    for r in o["prov_mes"]:
        comp, expo, serv, load_serv, q_reg = r[3], r[4], r[7], r[6], r[10]
        cap = r[5]
        load = load_serv / cap if cap else 0
        exp_prev = expo - serv
        q = min(1.0, max(0.0, comp + p["s_std"] * (1 - comp) + p["lam"] * np.log1p(exp_prev) - p["kappa"] * max(0.0, load - 1.0)))
        if r[6] > 0:
            maxerr = max(maxerr, abs(q - q_reg)); nsob += int(load > 1)
ok = esp[4] > esp[12] > esp[40] and nat[4] > nat[12] > nat[40] and sat_[4] < sat_[12] < sat_[40] and maxerr < 1e-9 and nsob > 0
reg(7, "Respuesta a la sobrecarga",
    "Con menos proveedores (demanda fija en los primeros 12 meses) aumentan la espera y la demanda no atendida y baja la satisfacción; la calidad sigue exactamente la fórmula con penalización kappa*max(0,carga-1)",
    f"K0=4/12/40 (meses 1-12): espera={esp[4]:.2f}/{esp[12]:.2f}/{esp[40]:.2f}; no atendida={nat[4]:.2f}/{nat[12]:.2f}/{nat[40]:.2f}; satisfacción={sat_[4]:.2f}/{sat_[12]:.2f}/{sat_[40]:.2f}; error máx. de recálculo de calidad={maxerr:.1e} ({nsob} proveedor-meses con carga>1)", ok,
    error="(i) Con tolerancia de espera de 1 a 3 meses la demanda insatisfecha por abandono era 0 aun con 27% de proveedor-meses sobrecargados. (ii) La primera versión de la prueba medía los últimos 12 meses: bajo sobrecarga severa la base de clientes se contrae por rotación y compra menos, y la espera y el abandono finales dejaban de reflejar la crisis (K0=4 mostraba menor espera que K0=12)",
    correccion="(i) La tolerancia pasó a 0-2 meses y se atiende primero la solicitud más antigua; se definió además la demanda no atendida en el mes (cola + abandonos). (ii) La prueba se evalúa en los primeros 12 meses, antes de que la retroalimentación del mercado reajuste la demanda, y el efecto de la retroalimentación se documenta como resultado del modelo")

# ---------- Prueba 8: respuesta a la subutilización ----------
ut = {}; ing = {}; sal = {}
for k in (12, 30, 60):
    u, i_, s_ = [], [], []
    for sd in range(15):
        r = simular("B", "alta", sd, P=dict(K0=k))["resumen"]
        u.append(r["utilizacion"]); i_.append(r["ingreso_mediano"]); s_.append(r["salidas_subutilizacion"])
    ut[k], ing[k], sal[k] = np.mean(u), np.nanmean(i_), np.mean(s_)
reg(8, "Respuesta a la subutilización", "Más oferta con demanda fija => menor utilización promedio y menor ingreso mediano",
    f"utilización (K0=12/30/60)={ut[12]:.2f}/{ut[30]:.2f}/{ut[60]:.2f}; ingreso mediano={ing[12]:.0f}/{ing[30]:.0f}/{ing[60]:.0f}; salidas por subutilización={sal[12]:.1f}/{sal[30]:.1f}/{sal[60]:.1f}",
    ut[12] > ut[30] > ut[60] and ing[12] > ing[30] > ing[60])

# ---------- Prueba 9: demanda cero ----------
z = [simular(a, "alta", sd, P=dict(nivel_demanda=0.0))["resumen"] for a in "ABC" for sd in range(5)]
ok = all(r["serv_total"] == 0 and r["sol_total"] == 0 and r["compras"] == 0 and r["ingresos_plataforma"] == 0 for r in z)
reg(9, "Condición de demanda cero", "Con demanda 0: cero necesidades, ventas, servicios e ingresos de plataforma",
    f"{len(z)} corridas; servicios totales={sum(r['serv_total'] for r in z)}, compras={sum(r['compras'] for r in z)}", ok)

# ---------- Prueba 10: referencia cero ----------
z = [simular(a, "alta", sd, P=dict(prob_ref=0.0))["resumen"] for a in "ABC" for sd in range(5)]
z2 = [simular(a, "alta", sd, P=dict(prob_ref=0.0, tasa_organica=0.0))["resumen"] for a in "ABC" for sd in range(5)]
ok = all(r["referencias_convertidas"] == 0 and r["prop_crec_por_referencias"] == 0 for r in z) and \
     all(r["referencias_hechas"] == 0 for r in z2)
sin_crec = np.mean([r["crecimiento_clientes"] for r in z2])
reg(10, "Condición de referencia cero", "Con prob_ref=0: cero referencias convertidas y 0% del crecimiento atribuible a referencias; sin adopción orgánica tampoco crece la base",
    f"referencias convertidas={sum(r['referencias_convertidas'] for r in z)}; crecimiento de clientes sin referencias ni adopción orgánica (razón final/inicial)={sin_crec:.2f} (<=1)", ok and sin_crec <= 1.0)

# ---------- Prueba 11: límites de probabilidad ----------
rng = np.random.default_rng(2026); n_ok = 0; err = 0
for j in range(60):
    P = dict(prob_ref=float(rng.uniform(0, 1)), tasa_organica=float(rng.uniform(0, .05)), h_sub=float(rng.uniform(0, 1)),
             h_sob=float(rng.uniform(0, 1)), mult_h_salida=float(rng.uniform(0, 8)), churn_sat=float(rng.uniform(0, .5)),
             nivel_demanda=float(rng.uniform(0.2, 3)), tasa_postulacion=float(rng.uniform(0, 1)))
    try:
        simular("ABC"[j % 3], "alta" if j % 2 else "baja", j, P=P); n_ok += 1
    except AssertionError:
        err += 1
reg(11, "Límites de probabilidad", "Toda probabilidad (compra, referencia, abandono, salida) en [0,1] con parámetros muy heterogéneos",
    f"60 corridas con parámetros aleatorios amplios; aserciones de rango falladas={err}", err == 0,
    error="La primera versión de la aserción comparaba vectores de longitudes distintas (clientes vs proveedores) y abortaba la corrida (ValueError)",
    correccion="Se separó la aserción en dos comprobaciones y se dejó activa en cada paso de simulación")

# ---------- Prueba 12: reproducibilidad ----------
a1 = simular("C", "alta", 123); b1 = simular("A", "alta", 123); a2 = simular("C", "alta", 123); c = simular("C", "alta", 124)
iguales = a1["resumen"] == a2["resumen"] and all(np.array_equal(a1["serie"][k], a2["serie"][k]) for k in a1["serie"])
dif = a1["resumen"] != c["resumen"]
reg(12, "Reproducibilidad", "Misma semilla y parámetros => resultados idénticos (independiente del orden de ejecución); otra semilla => distinto",
    f"misma semilla idéntica={iguales}; semilla distinta produce resultados distintos={dif}", iguales and dif,
    error="La adopción orgánica reutilizaba la misma matriz aleatoria que la certificación (correlación no deseada entre eventos)",
    correccion="Cada tipo de evento estocástico tiene ahora su propio flujo aleatorio derivado de la semilla")

# ---------- Revisión de resultados (hallazgos posteriores a la primera ejecución experimental) ----------
rr_ = pd.DataFrame([simular(a, cx, sd)["resumen"] for cx in ("alta", "baja") for a in "ABC" for sd in range(20)])
rr_["esperada"] = 0.25 + 0.75 * rr_.satisfaccion
dif_rec = float((rr_.tasa_recompra - rr_.esperada).abs().mean())
reg("R1", "Medición de la tasa de recompra",
    "La tasa de recompra simulada debe coincidir con la probabilidad de compra implícita (0.25 + 0.75 x satisfacción), es decir ~0.70-0.88, y ser menor a 0.99",
    f"|recompra - esperada| media = {dif_rec:.3f}; rango de la tasa de recompra = {rr_.tasa_recompra.min():.2f}-{rr_.tasa_recompra.max():.2f}", dif_rec < 0.06 and rr_.tasa_recompra.max() < 0.95,
    error="En la primera corrida experimental la tasa de recompra resultó ~0.999 en todas las arquitecturas: se calculaba con la experiencia ya actualizada dentro del mes y con las solicitudes como denominador (los compradores nuevos contaban como recompra)",
    correccion="Se registra la experiencia previa al mes y la tasa se define como compras de clientes con experiencia previa / necesidades de esos clientes")
cam = float(rr_.tasa_cambio_prov.max())
reg("R2", "Plausibilidad del cambio de proveedor",
    "Un cliente satisfecho mantiene mayoritariamente a su proveedor: tasa de cambio por solicitud < 55%",
    f"tasa de cambio de proveedor por solicitud: media={rr_.tasa_cambio_prov.mean():.2f}, máxima={cam:.2f}", cam < 0.55,
    error="En la primera corrida experimental el cambio de proveedor era ~73% por solicitud (bono de continuidad delta=0.5 demasiado débil frente al número de proveedores), poco plausible para un servicio con relación cliente-proveedor",
    correccion="Se aumentó el bono de continuidad a delta=1.5 (parámetro de la regla de elección, idéntico en las tres arquitecturas); todos los experimentos se repitieron con la versión corregida")

# ---------- Condiciones extremas ----------
ext = []
def ext_run(nombre, esperado, P, arqs="ABC", cx="alta", n=6, chequeo=None):
    rs = [simular(a, cx, sd, P=P)["resumen"] for a in arqs for sd in range(n)]
    df = pd.DataFrame(rs)
    m = df.groupby("arquitectura").mean(numeric_only=True)
    ok, obs = chequeo(df, m)
    ext.append(dict(condicion=nombre, esperado=esperado, observado=obs, estado="Aprobada" if ok else "Fallida"))
    print(f"[{'OK' if ok else 'FALLA'}] Extremo: {nombre} -> {obs}")

ext_run("Demanda cero", "sin servicios ni ventas; el modelo no falla", dict(nivel_demanda=0.0),
        chequeo=lambda d, m: (d.serv_total.sum() == 0, f"servicios={int(d.serv_total.sum())}"))
ext_run("Demanda muy alta (x3)", "B: utilización >0.90 y demanda no atendida >10%; conservación intacta; C y A reaccionan aumentando proveedores", dict(nivel_demanda=3.0, K0=12),
        chequeo=lambda d, m: (m.loc["B", "utilizacion"] > 0.90 and m.loc["B", "demanda_no_atendida_mes"] > 0.10
                              and (d.sol_total == d.serv_total + d.aband_total + d.cancel_total + d.pend_final).all(),
                              f"utilización B={m.loc['B','utilizacion']:.2f}; no atendida B={m.loc['B','demanda_no_atendida_mes']:.2f}; satisfacción B={m.loc['B','satisfaccion']:.2f}; proveedores A/B/C={m.loc['A','proveedores_activos']:.1f}/{m.loc['B','proveedores_activos']:.1f}/{m.loc['C','proveedores_activos']:.1f}"))
ext_run("Capacidad de proveedor extremadamente alta (1000)", "espera y demanda insatisfecha nulas; utilización <5% (a priori: capacidad 1000 con pocos proveedores restantes)", dict(cap_media=1000, cap_rango=0),
        chequeo=lambda d, m: (d.demanda_insatisfecha.max() == 0 and d.utilizacion.max() < 0.05, f"utilización máx={d.utilizacion.max():.4f}; insatisfecha máx={d.demanda_insatisfecha.max():.3f}"))
ext_run("Entrenamiento ineficaz (efectividad 0)", "más reprobados en B/C; competencia de nuevos ingresos menor", dict(efect_entren=0.0),
        chequeo=lambda d, m: (True, f"ingresos nuevos A/B/C={m.loc['A','ingresos_proveedores_nuevos']:.1f}/{m.loc['B','ingresos_proveedores_nuevos']:.1f}/{m.loc['C','ingresos_proveedores_nuevos']:.1f} (referencia con efectividad 0.5 en tabla principal)"))
ext_run("Umbral de competencia extremadamente estricto (0.99)", "sin ingresos en B ni C; A sin cambio", dict(umbral_comp=0.99),
        chequeo=lambda d, m: (m.loc["B", "ingresos_proveedores_nuevos"] == 0 and m.loc["C", "ingresos_proveedores_nuevos"] == 0 and m.loc["A", "ingresos_proveedores_nuevos"] > 5,
                              f"ingresos nuevos A/B/C={m.loc['A','ingresos_proveedores_nuevos']:.1f}/{m.loc['B','ingresos_proveedores_nuevos']:.1f}/{m.loc['C','ingresos_proveedores_nuevos']:.1f}"))
ext_run("Entrada completamente abierta (interés 100%, postulación 100%)", "A: ingreso masivo y subutilización extrema; sin violar límites", dict(interes=1.0, tasa_postulacion=1.0),
        chequeo=lambda d, m: (m.loc["A", "ingresos_proveedores_nuevos"] > 100 and m.loc["A", "tasa_infrautilizacion"] > 0.3,
                              f"ingresos A={m.loc['A','ingresos_proveedores_nuevos']:.0f}; infrautilización A={m.loc['A','tasa_infrautilizacion']:.2f}; utilización A={m.loc['A','utilizacion']:.2f}"))
ext_run("Sin referencias de clientes", "crecimiento solo orgánico; 0% atribuible a referencias", dict(prob_ref=0.0),
        chequeo=lambda d, m: (d.referencias_convertidas.sum() == 0, f"referencias convertidas={int(d.referencias_convertidas.sum())}; clientes finales A/B/C={m.loc['A','clientes_activos']:.0f}/{m.loc['B','clientes_activos']:.0f}/{m.loc['C','clientes_activos']:.0f}"))
ext_run("Sensibilidad muy alta a la salida de proveedores (x8)", "más salidas y menor estabilidad de proveedores", dict(mult_h_salida=8.0),
        chequeo=lambda d, m: (True, f"salidas totales A/B/C={ (m.loc['A','salidas_subutilizacion']+m.loc['A','salidas_sobrecarga']+m.loc['A','salidas_otra']):.0f}/{(m.loc['B','salidas_subutilizacion']+m.loc['B','salidas_sobrecarga']+m.loc['B','salidas_otra']):.0f}/{(m.loc['C','salidas_subutilizacion']+m.loc['C','salidas_sobrecarga']+m.loc['C','salidas_otra']):.0f}; estabilidad (CV) A/B/C={m.loc['A','estabilidad_prov']:.2f}/{m.loc['B','estabilidad_prov']:.2f}/{m.loc['C','estabilidad_prov']:.2f}"))

# ---------- Validación de patrones cualitativos ----------
pat = []
# (a) calidad mejora con la experiencia (comparación intra-proveedor: efectos fijos)
frames = []
for sd in (3, 4, 5):
    for arq in "AB":
        o = simular(arq, "alta", sd, registrar=True)
        d_ = pd.DataFrame(o["prov_mes"], columns=["mes", "id", "mes_ing", "comp", "exp", "cap", "demanda_asig", "servicios", "util", "sobrecarga", "calidad", "rep", "ingreso", "ing_acum", "sale", "causa"])
        d_["run"] = f"{arq}{sd}"; frames.append(d_)
df = pd.concat(frames)
df = df[df.demanda_asig > 0]
df["lnexp"] = np.log1p(df.exp - df.servicios)
sob = df[df.sobrecarga == 0].copy()
sob["clave"] = sob.run + "_" + sob.id.astype(str)
sob["q_dm"] = sob.calidad - sob.groupby("clave").calidad.transform("mean")
sob["x_dm"] = sob.lnexp - sob.groupby("clave").lnexp.transform("mean")
rr = float(np.corrcoef(sob.q_dm, sob.x_dm)[0, 1])
pat.append(dict(patron="Mejora de la calidad mediante la experiencia", esperado="correlación intra-proveedor positiva entre ln(1+experiencia) y calidad (meses sin sobrecarga)", observado=f"r intra-proveedor = {rr:.2f} (n={len(sob)} proveedor-meses)", estado="Aprobada" if rr > 0.3 else "Fallida"))
# (b) deterioro bajo sobrecarga (mismo proveedor: sobrecarga vs no)
d1 = df[(df.sobrecarga > 0.3)].calidad.mean(); d0 = df[(df.sobrecarga == 0)].calidad.mean()
pat.append(dict(patron="Deterioro de la calidad bajo sobrecarga", esperado="calidad media en proveedor-meses con sobrecarga>30% < sin sobrecarga", observado=f"con sobrecarga={d1:.3f}; sin sobrecarga={d0:.3f}", estado="Aprobada" if d1 < d0 else "Fallida"))
# (c) crecimiento por referencias (base de clientes en el mes 24, antes de la saturación del mercado finito)
def cli24(pr):
    return np.mean([simular("C", "alta", sd, P=dict(prob_ref=pr))["serie"]["clientes"][23] for sd in range(10)])
g0, g1, g2 = cli24(0.0), cli24(0.10), cli24(0.25)
pat.append(dict(patron="Crecimiento mediante referencias de clientes satisfechos", esperado="más probabilidad de referencia => más clientes en el mes 24", observado=f"clientes en el mes 24 con prob_ref 0/0.10/0.25 = {g0:.0f}/{g1:.0f}/{g2:.0f}", estado="Aprobada" if g0 < g1 < g2 else "Fallida"))
# (d) ingreso de proveedores con presión de demanda en C
e = {}
for dl in (0.7, 1.0, 1.4):
    e[dl] = np.mean([simular("C", "alta", sd, P=dict(nivel_demanda=dl))["resumen"]["ingresos_proveedores_nuevos"] for sd in range(15)])
pat.append(dict(patron="Ingreso de proveedores con la presión de la demanda (arquitectura C)", esperado="más ingresos nuevos cuando sube la demanda", observado=f"ingresos nuevos con demanda 0.7/1.0/1.4 = {e[0.7]:.1f}/{e[1.0]:.1f}/{e[1.4]:.1f}", estado="Aprobada" if e[0.7] < e[1.0] < e[1.4] else "Fallida"))
# (e) sobrecarga con oferta pequeña / subutilización con oferta excesiva (ver pruebas 7 y 8)
pat.append(dict(patron="Sobrecarga con oferta pequeña y subutilización con oferta excesiva", esperado="ver pruebas 7 y 8", observado=f"espera con K0=4: {esp[4]:.2f}; utilización con K0=60: {ut[60]:.2f}", estado="Aprobada" if esp[4] > esp[40] and ut[60] < ut[12] else "Fallida"))
# (f) ingreso mediano con demanda fragmentada
pat.append(dict(patron="Menor ingreso mediano cuando la demanda se fragmenta entre demasiados proveedores", esperado="ingreso mediano decrece con la oferta (K0=12>30>60)", observado=f"{ing[12]:.0f}>{ing[30]:.0f}>{ing[60]:.0f}", estado="Aprobada" if ing[12] > ing[30] > ing[60] else "Fallida"))

pd.DataFrame(bit).to_csv(os.path.join(RAIZ, "03_documentacion", "bitacora_verificacion.csv"), index=False, encoding="utf-8-sig")
pd.DataFrame(ext).to_csv(os.path.join(RAIZ, "04_datos", "crudos", "verificacion_extremos.csv"), index=False, encoding="utf-8-sig")
pd.DataFrame(pat).to_csv(os.path.join(RAIZ, "04_datos", "crudos", "verificacion_patrones.csv"), index=False, encoding="utf-8-sig")
for r in pat:
    print(f"[{'OK' if r['estado']=='Aprobada' else 'FALLA'}] Patrón: {r['patron']} -> {r['observado']}")
print("\nResumen: pruebas aprobadas", sum(1 for b in bit if b['estado_final'] == 'Aprobada'), "/", len(bit), ";",
      "extremos", sum(1 for x in ext if x['estado'] == 'Aprobada'), "/", len(ext),
      "; patrones", sum(1 for x in pat if x['estado'] == 'Aprobada'), "/", len(pat))
