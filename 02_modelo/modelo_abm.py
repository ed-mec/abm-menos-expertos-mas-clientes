# -*- coding: utf-8 -*-
"""
Modelo basado en agentes (ABM) de una organización de red con tres arquitecturas
de entrada de proveedores:  A = entrada universal, B = núcleo experto fijo,
C = entrada condicionada por competencia y sensible a la demanda.

Un paso = un mes.  Horizonte de referencia = 60 meses.
Todas las fuentes de aleatoriedad son matrices uniformes pre-generadas a partir de
la semilla (números aleatorios comunes): las tres arquitecturas comparten la misma
población, la misma secuencia de necesidades y las mismas decisiones estocásticas
por agente, de modo que solo difiere la regla de entrada (diseño emparejado).

Roles de persona (un único rol primario por persona y mes):
  0 Potencial | 1 Cliente | 2 Referente | 3 Aprendiz | 4 Proveedor experto | 5 Inactivo
Los proveedores expertos iniciales son agentes adicionales a la población de N
personas (identificador N + k).
"""
# =============================================================================
# GUÍA DE LECTURA DE ESTE ARCHIVO
# -----------------------------------------------------------------------------
# 1) BASE y COMPLEJIDAD  -> todos los parámetros del modelo (los «supuestos»).
# 2) simular(...)        -> una simulación completa: crea la población, repite 60 meses
#                           de 13 pasos y devuelve los resultados.
# 3) a_likert(...)       -> traduce la satisfacción del modelo (0-1) a la escala 1-5.
#
# Cómo se usa desde otro script o desde la consola de Python:
#     from modelo_abm import simular
#     o = simular("B", "alta", 1000)            # arquitectura B, servicio complejo, semilla 1000
#     o["resumen"]["utilizacion"]               # indicador final (últimos 12 meses)
#     o["serie"]["clientes"]                    # serie mensual de clientes (60 valores)
#     simular("A", "baja", 7, P={"cap_media": 12, "K0": 25})   # cambia parámetros solo en esta corrida
#
# Nada de lo que está en este archivo escribe archivos: solo calcula. Los experimentos
# (05_analisis/02_experimentos.py) llaman a simular() muchas veces y guardan los resultados.
# =============================================================================
import math
import numpy as np

# Cada persona tiene siempre UN rol. En el código el rol se guarda como un número (0 a 5).
ROLES = {0: "Potencial", 1: "Cliente", 2: "Referente", 3: "Aprendiz",
         4: "Proveedor experto", 5: "Inactivo"}
# Nombres de las tres arquitecturas de entrada de proveedores (A, B y C) para mostrar en tablas y figuras.
ARQ = {"A": "Entrada universal", "B": "Núcleo experto fijo",
       "C": "Condicionada por competencia"}

# ----------------------------------------------------------------------------
# Parámetros (diccionario completo en 03_documentacion/diccionario_parametros.csv)
# ----------------------------------------------------------------------------
# -----------------------------------------------------------------------------
# PARÁMETROS DE REFERENCIA. Son supuestos del modelo, no datos medidos.
# Para cambiar uno SOLO en una corrida, no edite este diccionario: pase P={"parametro": valor}
# a simular(). Para cambiarlo en todas las corridas sí se edita aquí (y hay que repetir los experimentos).
# El diccionario completo, con unidades y rangos probados, está en 03_documentacion/diccionario_parametros.csv
# -----------------------------------------------------------------------------
BASE = dict(
    # N: personas del mercado.  T: meses simulados.  K0: proveedores expertos iniciales (en B es también el tamaño
    # objetivo del núcleo).  MAXINIT: máximo de proveedores iniciales que el código soporta (permite barrer hasta 30 %).
    N=500, T=60, K0=12, MAXINIT=150,
    # Fracción de las N personas que empieza como cliente (35 % = 175 personas); el resto empieza como «potencial».
    frac_clientes_iniciales=0.35,
    # nivel_demanda: multiplica la frecuencia de necesidad de todos (sensibilidad: 0,7 / 1,0 / 1,4).
    # necesidad_media: probabilidad mensual media de necesitar el servicio.
    # necesidad_conc: NO se usa en el código final (la dispersión está fija en 0,19 en simular); se deja por compatibilidad.
    nivel_demanda=1.0, necesidad_media=0.35, necesidad_conc=6.0,
    # Probabilidad mensual de que un «potencial» se vuelva cliente sin que nadie lo recomiende (0,6 %).
    tasa_organica=0.006,
    # Capacidad mensual de cada proveedor = cap_media ± cap_rango al azar (de 6 a 10 servicios).
    cap_media=8, cap_rango=2,
    # precio: lo que paga el cliente por servicio.  tarifa: parte que retiene la plataforma (el proveedor recibe 80).
    # ingreso_min: ingreso mensual mínimo esperado (4 servicios × 80); mide la «brecha» que lleva a salir.
    # ingreso_sost: ingreso que se considera sostenible (6 servicios × 80).
    precio=100.0, tarifa=0.20, ingreso_min=320.0, ingreso_sost=480.0,
    # costo_entren_mes: lo que gasta la plataforma por aprendiz y mes.  recompensa_ref: crédito por cada recomendación convertida.
    costo_entren_mes=100.0, recompensa_ref=25.0,
    # prob_ref: probabilidad mensual de recomendar con satisfacción máxima.  conv_ref: probabilidad de que el recomendado
    # adopte el servicio.  sat_ref: satisfacción mínima (0,5 = 3 en la escala 1-5) para poder recomendar.
    # meses_sin_ref: meses sin recomendar para que un «referente» vuelva a ser «cliente».
    # reactivacion: probabilidad mensual de que un inactivo vuelva a ser potencial.
    prob_ref=0.10, conv_ref=0.5, sat_ref=0.5, meses_sin_ref=3, reactivacion=0.02,
    # interes: fracción de personas interesadas en ser proveedor.  tasa_postulacion: probabilidad mensual de que un interesado postule.
    interes=0.15, tasa_postulacion=0.15,
    # elección del cliente (idéntica en todos los escenarios)
    # Elección del proveedor por el cliente (igual en A, B y C): utilidad = alfa·reputación + beta·disponibilidad
    # − gamma·espera + delta·(es mi proveedor actual).  temp: «temperatura» (más baja = elige con más certeza al mejor).
    # olas: las solicitudes de un mes se reparten en 5 tandas para que no todos lleguen al mismo proveedor a la vez.
    alfa=3.0, beta=1.0, gamma=1.0, delta=1.5, temp=0.5, olas=5,
    # satisfacción
    # Satisfacción de un servicio = w1·calidad − w2·espera − w3·precio/disposición a pagar − err·déficit de calidad.
    # eta: velocidad de actualización (0,5 = mitad valor anterior, mitad valor nuevo).  sat_inicial: 0,6 (= 3,4 en la escala 1-5).
    w1=1.0, w2=0.35, w3=0.10, eta=0.5, sat_inicial=0.6,
    # cliente: churn
    # Riesgo mensual de que un cliente se vaya: base + parte por baja satisfacción + parte si abandonó una solicitud ese mes.
    churn_base=0.005, churn_sat=0.10, churn_abandono=0.25,
    # reputación
    # rho_rep: velocidad de actualización de la reputación del proveedor.  rep_nuevo: reputación con la que entra un proveedor nuevo.
    rho_rep=0.2, rep_nuevo=0.5,
    # entrenamiento y certificación
    # efect_entren: fracción de la brecha de competencia que cierra un entrenamiento completo.
    # frac_entren_A: en A el entrenamiento dura solo el 35 % del estándar.
    efect_entren=0.5, frac_entren_A=0.35,
    # Umbrales de certificación: bajo en A (0,25), exigente en B y C (0,55).  ruido_cert: ruido de la evaluación (±0,05).
    umbral_comp_A=0.25, umbral_comp=0.55, ruido_cert=0.10,
    # entrada condicionada (C)
    # Regla de la arquitectura C: abre cupos solo si el uso de la capacidad (media 3 meses) ≥ 0,80, la demanda no atendida ≥ 0,05
    # y el margen ≥ 0.  k_max_intake: máximo de cupos por mes.  espera_max_cert: meses que un certificado espera su ingreso.
    umbral_util_C=0.80, umbral_demanda_C=0.05, k_max_intake=3, espera_max_cert=6,
    # salida de proveedores
    # Salida de proveedores: un mes es «de poco uso» si el uso < 0,35 y «de sobrecarga» si la carga > 1,2.
    # h_sub, h_sob, h_base: riesgos mensuales máximos de salir por falta de clientes, por sobrecarga y por otras causas.
    # dur_ref: meses seguidos de racha para llegar al riesgo máximo.
    umbral_infrautil=0.35, umbral_sobrecarga=1.2,
    h_sub=0.25, h_sob=0.20, h_base=0.004, dur_ref=6,
    # competencia
    # Competencia inicial: proveedores expertos (media 0,70) y personas comunes (media 0,35). exp_inicial_prov: servicios de experiencia previos.
    comp_prov_media=0.70, comp_prov_sd=0.08, comp_pers_media=0.35, comp_pers_sd=0.12,
    exp_inicial_prov=80,
    # multiplicadores de sensibilidad
    # Multiplicadores usados solo en la sensibilidad: aprendizaje (lam), penalización por sobrecarga (kappa) y riesgos de salida.
    mult_lam=1.0, mult_kappa=1.0, mult_h_salida=1.0,
)

# Dos paquetes de parámetros que se suman a BASE según el nivel de complejidad del servicio:
#   T_req: meses de entrenamiento estándar     s_std: cuánto ayuda el protocolo estándar a la calidad
#   lam: peso de la experiencia en la calidad  kappa: castigo a la calidad por sobrecarga
#   err: peso del déficit de calidad en la satisfacción   q_req: calidad que el cliente espera
COMPLEJIDAD = {
    "baja": dict(T_req=3, s_std=0.5, lam=0.015, kappa=0.35, err=0.5, q_req=0.55),
    "alta": dict(T_req=8, s_std=0.0, lam=0.03, kappa=0.70, err=2.0, q_req=0.70),
}


# Genera números aleatorios con distribución Beta (valores entre 0 y 1) a partir de su media m y su desviación sd.
def _beta_ms(g, m, sd, size):
    v = sd ** 2
    k = m * (1 - m) / v - 1.0
    return g.beta(m * k, (1 - m) * k, size)


def a_likert(sat):
    """Traduce el índice de satisfacción del modelo (0 a 1) a una escala de Likert de 1 a 5: L = 1 + 4·S."""
    return 1.0 + 4.0 * sat


# Índice de Gini (0 = ingresos iguales, 1 = uno solo se queda con todo).
def gini(x):
    x = np.sort(np.asarray(x, dtype=float))
    if x.size == 0 or x.sum() <= 0:
        return np.nan
    n = x.size
    return float((2 * np.arange(1, n + 1) - n - 1).dot(x) / (n * x.sum()))


# -----------------------------------------------------------------------------
# UNA SIMULACIÓN COMPLETA
#   arq    : "A", "B" o "C" (regla de entrada de proveedores)
#   cx     : "baja" (servicio simple) o "alta" (servicio complejo)
#   semilla: entero; con la misma semilla se obtiene exactamente el mismo resultado
#   P      : diccionario opcional con parámetros que se cambian solo en esta corrida (p. ej. {"K0": 25})
#   registrar / registrar_trans: si True, además guarda el detalle proveedor-mes, los eventos de clientes y las
#            transiciones de rol (más lento y con más memoria; los experimentos lo usan solo en las primeras réplicas)
# Devuelve un diccionario con: resumen (indicadores finales), serie (60 meses) y, opcionalmente, los registros.
# -----------------------------------------------------------------------------
def simular(arq, cx, semilla, P=None, registrar=False, registrar_trans=False):
    """Ejecuta una simulación. Devuelve dict con resumen, serie de sistema y (opcional) logs."""
    # Se mezclan tres diccionarios; si un parámetro está repetido, gana el último: P > complejidad > BASE.
    p = {**BASE, **COMPLEJIDAD[cx], **(P or {})}
    # NP = tamaño de las tablas de agentes: las N personas más MAXINIT espacios extra para los proveedores iniciales.
    N, T, NP = p["N"], p["T"], p["N"] + p["MAXINIT"]
    # Parámetros efectivos tras aplicar los multiplicadores de sensibilidad (valen 1 en la referencia).
    lam = p["lam"] * p["mult_lam"]
    kappa = p["kappa"] * p["mult_kappa"]
    mh = p["mult_h_salida"]

    # ALEATORIEDAD CONTROLADA: de una sola semilla se crean 20 generadores independientes, uno por tipo de decisión
    # (necesidad, recompra, elección, abandono...). Así las tres arquitecturas usan EXACTAMENTE los mismos números
    # aleatorios: parten de la misma población y la misma demanda, y solo difiere la regla de entrada.
    ss = np.random.SeedSequence(int(semilla))
    G = [np.random.default_rng(s) for s in ss.spawn(20)]
    # Nombres de los generadores que se usan a continuación.
    (g_pop, g_need, g_rebuy, g_wave, g_choice, g_churn, g_ref, g_pick, g_org,
     g_apply, g_cert, g_exit, g_key, g_pop2) = G[:14]

    # ---------------- población (idéntica entre arquitecturas) ----------------
    # POBLACIÓN INICIAL (idéntica en A, B y C): cada persona recibe sus propias características al azar.
    # pn_base: frecuencia con que necesita el servicio (media 0,35, desviación 0,19).
    pn_base = _beta_ms(g_pop, p["necesidad_media"], 0.19, N)          # frecuencia base
    # Frecuencia final de necesidad = base × nivel de demanda, limitada a 0,95.
    p_need = np.clip(pn_base * p["nivel_demanda"], 0.0, 0.95)
    # c0: competencia inicial de la persona si algún día se entrena para ser proveedor.
    c0 = np.clip(_beta_ms(g_pop, p["comp_pers_media"], p["comp_pers_sd"], N), 0.01, 0.99)
    # wtp: disposición a pagar (entre 90 y 220 u.m.).
    wtp = g_pop.uniform(90, 220, N)
    # tol: meses de espera que tolera (0, 1 o 2 con probabilidades 30 %, 40 % y 30 %).
    tol = g_pop.choice([0, 1, 2], size=N, p=[0.3, 0.4, 0.3])
    # interes: True si la persona está interesada en ser proveedor.
    interes = g_pop.random(N) < p["interes"]
    # cap_pers: capacidad mensual que tendría si llegara a ser proveedor.
    cap_pers = np.maximum(1, np.round(p["cap_media"] + g_pop.uniform(-p["cap_rango"], p["cap_rango"], N))).astype(int)
    # rol inicial: 1 (cliente) para el 35 % y 0 (potencial) para el resto.
    rol = np.where(g_pop.random(N) < p["frac_clientes_iniciales"], 1, 0).astype(np.int8)
    # Proveedores expertos iniciales: competencia, capacidad y experiencia previa (se crean MAXINIT, se activan K0).
    comp_ini = np.clip(_beta_ms(g_pop2, p["comp_prov_media"], p["comp_prov_sd"], p["MAXINIT"]), 0.05, 0.99)
    cap_ini = np.maximum(1, np.round(p["cap_media"] + g_pop2.uniform(-p["cap_rango"], p["cap_rango"], p["MAXINIT"]))).astype(int)
    exp_ini = g_pop2.poisson(p["exp_inicial_prov"], p["MAXINIT"]).astype(float)

    # ---------------- matrices uniformes ----------------
    # MATRICES DE NÚMEROS ALEATORIOS: para cada mes y cada persona se pre-generan los «dados» de cada decisión.
    # Pre-generarlos garantiza que cada arquitectura use los mismos dados para la misma persona y el mismo mes.
    U = {k: g.random((T, N)) for k, g in dict(need=g_need, rebuy=g_rebuy, wave=g_wave, choice=g_choice,
                                                churn=g_churn, ref=g_ref, pick=g_pick, org=g_org,
                                                apply=g_apply, cert=g_cert, key=g_key, org2=G[14], react=G[15]).items()}
    # Dados de salida de proveedores (uno por proveedor y mes).
    U_exit = g_exit.random((T, NP))

    # ---------------- estado ----------------
    # ESTADO DE LAS PERSONAS (tablas de tamaño N, una posición por persona):
    # sat: satisfacción (0-1).  n_exp: servicios recibidos.  cur_prov: proveedor actual (-1 = ninguno).
    sat = np.where(rol == 1, p["sat_inicial"], 0.0)
    n_exp = np.zeros(N, dtype=int)
    cur_prov = -np.ones(N, dtype=int)
    # last_ref: mes de la última recomendación.  postulo: ya postuló a proveedor.
    last_ref = -99 * np.ones(N, dtype=int)
    postulo = np.zeros(N, dtype=bool)        # ha postulado a proveedor (intento consumido cuando aprueba/reprueba)
    # Aprendices: subestado 1 = en entrenamiento, 2 = certificado esperando ingreso. Se guardan inicio, duración y competencia lograda.
    subestado = np.zeros(N, dtype=np.int8)   # 1 en entrenamiento, 2 certificado esperando ingreso
    t_ini_ent = np.zeros(N, dtype=int)
    len_ent = np.zeros(N, dtype=int)
    comp_cert = np.zeros(N)
    t_cert = np.zeros(N, dtype=int)
    mes_postula = -np.ones(N, dtype=int)
    # n_post_total: cuenta las postulaciones.  ex_prov: personas que fueron proveedores (no vuelven como clientes).
    n_post_total = 0
    ex_prov = np.zeros(N, dtype=bool)     # personas que fueron proveedores (no se reactivan como clientes)

    # ESTADO DE LOS PROVEEDORES (tablas de tamaño NP): activo, capacidad, competencia, experiencia, reputación,
    # mes de ingreso/salida, causa de salida, ingreso acumulado y rachas de poco uso y de sobrecarga.
    activo = np.zeros(NP, dtype=bool)
    cap = np.zeros(NP, dtype=int)
    comp = np.zeros(NP)
    expv = np.zeros(NP)
    rep = np.zeros(NP)
    mes_ing = np.zeros(NP, dtype=int)
    mes_sal = -np.ones(NP, dtype=int)
    causa = np.array([""] * NP, dtype=object)
    cum_ing = np.zeros(NP)
    racha_sub = np.zeros(NP, dtype=int)
    racha_sob = np.zeros(NP, dtype=int)
    # Historial de los últimos 3 meses de ingreso y de carga (para el riesgo de salida).
    hist_ing = np.zeros((NP, 3))
    hist_load = np.zeros((NP, 3))
    # Activación de los K0 proveedores expertos iniciales (ocupan las posiciones N, N+1, ...).
    K0 = p["K0"]
    for k in range(K0):
        a = N + k
        activo[a] = True; cap[a] = cap_ini[k]; comp[a] = comp_ini[k]; expv[a] = exp_ini[k]
        rep[a] = comp_ini[k]; mes_ing[a] = 0
    # Servicios totales por proveedor, y acumuladores de ventanas de tiempo para los resúmenes finales.
    serv_tot_prov = np.zeros(NP)
    # acumuladores de ventanas
    w_last = np.zeros(NP); w_last_n = np.zeros(NP); w_last_serv = np.zeros(NP)
    w1_sum = np.zeros(NP); w1_n = np.zeros(NP); w2_sum = np.zeros(NP); w2_n = np.zeros(NP)

    # LISTA DE SOLICITUDES PENDIENTES (tres vectores paralelos): pc = cliente, pp = proveedor asignado (-1 = sin proveedor),
    # pa = meses que lleva esperando.
    pc = np.zeros(0, dtype=int); pp = np.zeros(0, dtype=int); pa = np.zeros(0, dtype=int)

    # contadores
    # Contadores acumulados (solicitudes, servicios, abandonos, recomendaciones, salidas por causa...).
    C = dict(sol=0, serv=0, aband=0, cancel=0, ref_hechas=0, ref_conv=0, org=0, cambios=0,
             ing_prov=0, sal_sub=0, sal_sob=0, sal_otra=0, ent_falla=0, ent_ok=0, compras=0, necesidades=0)
    # serie: una fila por mes con indicadores del sistema.  hist_*: historial usado por la regla C (utilización, demanda no atendida, margen).
    serie = []
    hist_util, hist_unserved, hist_wait, hist_margin, hist_excess = [], [], [], [], []
    prov_rows, cust_rows, trans_rows, entry_check = [], [], [], []
    q_sum_tot = 0.0; q_n_tot = 0.0; w_sum_tot = 0.0

    # tau: umbral de certificación (bajo en A, exigente en B y C).
    tau = p["umbral_comp_A"] if arq == "A" else p["umbral_comp"]
    T_req = p["T_req"]
    # COMPONENTES DE LA REGLA DE ENTRADA (experimento factorial de la revisión). Por defecto reproducen exactamente A, B y C;
    # se pueden cambiar uno a uno con P para separar sus efectos:
    #   gate      : control de la oferta: "A" libre, "B" núcleo fijo (K0), "C" condicionado a la demanda
    #   seleccion : "orden" (por orden de postulación) o "competencia" (mayor competencia inicial primero)
    #   entren    : "corto" (frac_entren_A del estándar) o "estandar"
    #   umbral    : umbral de certificación (0,25 en A; 0,55 en B y C)
    gate = p.get("gate", arq)
    seleccion = p.get("seleccion", "orden" if arq == "A" else "competencia")
    entren = p.get("entren", "corto" if arq == "A" else "estandar")
    if "umbral" in p:
        tau = p["umbral"]

    # Registra un cambio de rol (solo si registrar_trans=True).
    def log_t(t, i, old, new, causa_, cert=""):
        if registrar_trans:
            trans_rows.append((t, int(i), ROLES[int(old)], ROLES[int(new)], causa_,
                               float(comp_cert[i]) if i < N else np.nan,
                               float(len_ent[i]) if i < N else np.nan,
                               float(hist_util[-1]) if hist_util else np.nan,
                               float(hist_unserved[-1]) if hist_unserved else np.nan, cert))

    # =============================================================================
    # BUCLE PRINCIPAL: cada vuelta es un mes. Los 13 pasos coinciden con el protocolo ODD (03_documentacion/protocolo_ODD.md).
    # =============================================================================
    for t in range(1, T + 1):
        # ti: posición del mes en las matrices (empieza en 0).
        ti = t - 1
        act_ids = np.flatnonzero(activo)
        # ---------- 1. necesidades ----------
        # ---------- 1. NECESIDADES ---------- Solo clientes (1), referentes (2) y aprendices (3) generan demanda.
        demanda_mask = (rol == 1) | (rol == 2) | (rol == 3)
        need = demanda_mask & (U["need"][ti] < p_need)
        # ---------- 2. decisión de compra ----------
        # ---------- 2. DECISIÓN DE COMPRA ---------- Compra con 90 % si nunca ha comprado; si ya compró, con 25 % + 75 % × satisfacción.
        p_buy = np.where(n_exp == 0, 0.9, np.clip(0.25 + 0.75 * sat, 0, 1))
        compra = need & (U["rebuy"][ti] < p_buy)
        # tenia_exp: ¿ya había comprado antes de este mes? (sirve para medir la tasa de recompra).
        tenia_exp = n_exp > 0                      # experiencia previa al mes (para la tasa de recompra)
        C["necesidades"] += int(need.sum()); C["compras"] += int(compra.sum())
        nuevos = np.flatnonzero(compra)
        C["sol"] += nuevos.size
        # ---------- 3. elección por olas ----------
        # ---------- 3. ELECCIÓN DE PROVEEDOR POR OLAS ---------- Se juntan las solicitudes nuevas con las «huérfanas»
        # (cuyo proveedor salió); cada cliente elige proveedor con una regla softmax según la utilidad.
        huerf = np.flatnonzero(pp == -1)                         # solicitudes cuyo proveedor salió
        req_c = np.concatenate([pc[huerf], nuevos])
        req_age = np.concatenate([pa[huerf], np.zeros(nuevos.size, dtype=int)])
        keep = pp != -1
        pc, pp, pa = pc[keep], pp[keep], pa[keep]
        new_c = np.zeros(0, dtype=int); new_p = np.zeros(0, dtype=int); new_a = np.zeros(0, dtype=int)
        # Solo se elige proveedor si hay solicitudes por asignar.
        if req_c.size:
            # Si no queda ningún proveedor activo, la solicitud espera sin proveedor hasta que el cliente la abandone.
            if act_ids.size == 0:
                # sin proveedores: la solicitud espera (huérfana) hasta abandonar
                new_c, new_p, new_a = req_c, -np.ones(req_c.size, dtype=int), req_age
            else:
                # pend_cnt: solicitudes ya asignadas a cada proveedor (para calcular su espera esperada).
                pend_cnt = np.bincount(pp, minlength=NP).astype(float) if pp.size else np.zeros(NP)
                # Cada solicitud cae en una de las 5 olas; en cada ola se actualiza la carga para la siguiente.
                wave = np.minimum((U["wave"][ti][req_c] * p["olas"]).astype(int), p["olas"] - 1)
                chosen = np.zeros(req_c.size, dtype=int)
                cap_a = cap[act_ids].astype(float)
                rep_a = rep[act_ids]
                # Para cada ola: utilidad de cada proveedor, probabilidades softmax y elección con el «dado» U["choice"].
                for w in range(p["olas"]):
                    idx = np.flatnonzero(wave == w)
                    if idx.size == 0:
                        continue
                    # esp: espera esperada = solicitudes asignadas / capacidad.  disp: disponibilidad = lo que queda de capacidad (0 a 1).
                    esp = pend_cnt[act_ids] / cap_a
                    disp = np.clip(1.0 - esp, 0, 1)
                    # Utilidad base de cada proveedor: premia reputación y disponibilidad, castiga la espera.
                    base = p["alfa"] * rep_a + p["beta"] * disp - p["gamma"] * esp
                    u = np.tile(base, (idx.size, 1))
                    cur = cur_prov[req_c[idx]]
                    # Bono de continuidad: al proveedor actual del cliente se le suma delta.
                    u = u + p["delta"] * (act_ids[None, :] == cur[:, None])
                    # Softmax con temperatura: convierte utilidades en probabilidades (se resta el máximo por estabilidad numérica).
                    u = np.exp((u - u.max(axis=1, keepdims=True)) / p["temp"])
                    cs = np.cumsum(u, axis=1); cs /= cs[:, -1:]
                    # Elección: se cuenta cuántas probabilidades acumuladas quedan por debajo del dado de la persona.
                    sel = (cs < U["choice"][ti][req_c[idx]][:, None]).sum(axis=1)
                    sel = np.minimum(sel, act_ids.size - 1)
                    chosen[idx] = act_ids[sel]
                    pend_cnt += np.bincount(chosen[idx], minlength=NP)
                # cambio: cuántos clientes eligieron un proveedor distinto del actual (indicador de volatilidad de la elección).
                cambio = (cur_prov[req_c] >= 0) & (cur_prov[req_c] != chosen)
                C["cambios"] += int(cambio.sum())
                new_c, new_p, new_a = req_c, chosen, req_age
        pc = np.concatenate([pc, new_c]); pp = np.concatenate([pp, new_p]); pa = np.concatenate([pa, new_a])

        # ---------- 4. asignación y servicio ----------
        # ---------- 4. ASIGNACIÓN Y SERVICIO ---------- Cada proveedor atiende hasta su capacidad, primero la solicitud más antigua.
        en_juego = pc.size
        asignada = pp >= 0
        serv_j = np.zeros(NP); load_j = np.zeros(NP)
        # served_mask: True para las solicitudes atendidas este mes.  q_j: calidad efectiva de cada proveedor.
        served_mask = np.zeros(pc.size, dtype=bool)
        q_j = np.zeros(NP)
        if asignada.any():
            idxa = np.flatnonzero(asignada)
            cnt_j = np.bincount(pp[idxa], minlength=NP).astype(float)
            # Carga = solicitudes asignadas / capacidad (carga > 1 = sobrecarga).
            load_j = np.where(cap > 0, cnt_j / np.maximum(cap, 1), 0.0)
            # Se ordenan las solicitudes por proveedor y antigüedad (con desempate al azar) y se atienden las primeras «cap».
            order = np.lexsort((U["key"][ti][pc[idxa]], -pa[idxa], pp[idxa]))
            o = idxa[order]
            pr_sorted = pp[o]
            counts = np.bincount(pr_sorted, minlength=NP)
            starts = np.cumsum(counts) - counts
            rank = np.arange(o.size) - starts[pr_sorted]
            ok = rank < cap[pr_sorted]
            served_mask[o[ok]] = True
            serv_j = np.bincount(pp[served_mask], minlength=NP).astype(float)
            # calidad efectiva del mes (fórmula de la guía + estandarización)
            # CALIDAD EFECTIVA: competencia + protocolo estándar + experiencia (logarítmica) − castigo por sobrecarga, entre 0 y 1.
            q_j = np.clip(comp + p["s_std"] * (1 - comp) + lam * np.log1p(expv)
                          - kappa * np.maximum(0.0, load_j - 1.0), 0.0, 1.0)
        # Verificación interna: nadie atiende más que su capacidad.
        assert np.all(serv_j <= cap + 1e-9), "violación de capacidad"
        n_serv = int(served_mask.sum())
        C["serv"] += n_serv
        # eventos de clientes
        # Acumuladores de satisfacción de cada cliente en el mes.
        ev_sum = np.zeros(N); ev_cnt = np.zeros(N); abandono_mes = np.zeros(N, dtype=bool)
        wait_sum_mes = 0.0; q_sum_mes = 0.0
        if n_serv:
            # Clientes atendidos (sc), su proveedor (sp) y los meses que esperaron (sa).
            sc = pc[served_mask]; sp = pp[served_mask]; sa = pa[served_mask]
            q = q_j[sp]
            # Espera normalizada por la tolerancia del cliente.
            wn = sa / (tol[sc] + 1.0)
            # SATISFACCIÓN DEL SERVICIO (0-1): calidad − espera − precio relativo − déficit de calidad frente a lo esperado.
            # Para leerla en escala 1-5: 1 + 4·S (función a_likert).
            S = np.clip(p["w1"] * q - p["w2"] * wn - p["w3"] * np.minimum(1.5, p["precio"] / wtp[sc])
                        - p["err"] * np.maximum(0.0, p["q_req"] - q), 0.0, 1.0)
            ev_sum += np.bincount(sc, S, minlength=N); ev_cnt += np.bincount(sc, minlength=N)
            wait_sum_mes = float(sa.sum()); q_sum_mes = float(q.sum())
            q_sum_tot += q_sum_mes; q_n_tot += n_serv; w_sum_tot += wait_sum_mes
            # Se recuerda el último proveedor que atendió a cada cliente (para el bono de continuidad).
            last_serv_prov = np.full(N, -1); last_serv_prov[sc] = sp
        # no servidas: envejecen o abandonan
        # Solicitudes NO atendidas: envejecen un mes; si superan la tolerancia del cliente, se abandonan.
        ns = ~served_mask
        pc_ns, pp_ns, pa_ns = pc[ns], pp[ns], pa[ns] + 1
        aband = pa_ns > tol[pc_ns]
        n_ab = int(aband.sum())
        if n_ab:
            ab_c = pc_ns[aband]
            # Una solicitud abandonada cuenta como un evento con satisfacción 0.
            ev_cnt += np.bincount(ab_c, minlength=N)     # evento con S = 0
            abandono_mes[ab_c] = True
        C["aband"] += n_ab
        pc, pp, pa = pc_ns[~aband], pp_ns[~aband], pa_ns[~aband]
        # backlog: solicitudes que siguen esperando al terminar el mes.
        backlog = pc.size
        # actualizar satisfacción y proveedor actual
        # ACTUALIZACIÓN DE LA SATISFACCIÓN: quienes tuvieron algún evento mezclan su valor anterior con el del mes (eta).
        m = ev_cnt > 0
        if m.any():
            Sm = ev_sum[m] / ev_cnt[m]
            # el evento abandono aporta S=0: promedio ponderado ya incluido por conteo
            sat[m] = (1 - p["eta"]) * sat[m] + p["eta"] * Sm
            n_exp[m] += ev_cnt[m].astype(int)
            if n_serv:
                # El proveedor que atendió pasa a ser el «proveedor actual» del cliente.
                mm = m & (last_serv_prov >= 0)
                cur_prov[mm] = last_serv_prov[mm]

        # ---------- 5. reputación y experiencia ----------
        if n_serv:
            # ---------- 5. REPUTACIÓN Y EXPERIENCIA ---------- La reputación se mueve hacia la calidad entregada; la experiencia suma servicios.
            qsum_j = np.bincount(sp, q, minlength=NP)
            has = serv_j > 0
            rep[has] = (1 - p["rho_rep"]) * rep[has] + p["rho_rep"] * (qsum_j[has] / serv_j[has])
        expv += serv_j
        serv_tot_prov += serv_j
        # util_j: utilización del mes = servicios dados / capacidad.
        util_j = np.where(cap > 0, serv_j / np.maximum(cap, 1), 0.0)

        # ---------- 6. clientes: abandono del cliente (churn) ----------
        # ---------- 6. ABANDONO DE CLIENTES (CHURN) ---------- Riesgo base + por baja satisfacción + por haber abandonado una solicitud.
        cust = (rol == 1) | (rol == 2) | (rol == 3)
        h = np.clip(p["churn_base"] + p["churn_sat"] * np.maximum(0.0, (0.55 - sat) / 0.55)
                    + p["churn_abandono"] * abandono_mes, 0, 1)
        churn = cust & (U["churn"][ti] < h)
        C_ch = int(churn.sum())
        for i in np.flatnonzero(churn):
            log_t(t, i, rol[i], 5, "insatisfaccion/abandono")
            if rol[i] == 3:
                subestado[i] = 0
        # Los clientes que se van pasan a «inactivo» (5).
        rol[churn] = 5
        # (solicitudes pendientes de quien se fue se cancelan)
        # Las solicitudes pendientes de quien se fue se cancelan.
        if pc.size and churn.any():
            k = ~churn[pc]
            C["cancel"] += int((~k).sum())
            pc, pp, pa = pc[k], pp[k], pa[k]

        # ---------- 7. referencias ----------
        # ---------- 7. RECOMENDACIONES ---------- Probabilidad proporcional a cuánto supera la satisfacción el mínimo (sat_ref).
        activos_c = ((rol == 1) | (rol == 2)) & (n_exp > 0)
        p_ref = np.where(activos_c, p["prob_ref"] * np.maximum(0.0, (sat - p["sat_ref"]) / (1 - p["sat_ref"])), 0.0)
        refiere = activos_c & (U["ref"][ti] < p_ref)
        n_refs = int(refiere.sum())
        C["ref_hechas"] += n_refs
        conv_mes = 0
        if n_refs:
            pot = np.flatnonzero(rol == 0)
            if pot.size:
                k = min(n_refs, pot.size)
                # Cada recomendación apunta a un «potencial» elegido al azar; lo convierte en cliente con probabilidad conv_ref.
                elegidos = pot[np.argsort(U["pick"][ti][pot])[:k]]
                # cada referencia convierte con probabilidad conv_ref (uniforme por persona referida)
                conv = elegidos[U["org"][ti][elegidos] < p["conv_ref"]]
                for i in conv:
                    log_t(t, i, 0, 1, "referencia")
                rol[conv] = 1; sat[conv] = p["sat_inicial"]
                conv_mes = conv.size
                C["ref_conv"] += conv_mes
            for i in np.flatnonzero(refiere & (rol == 1)):
                log_t(t, i, 1, 2, "recomienda")
            # Quien recomienda pasa a «referente»; vuelve a «cliente» si pasan meses_sin_ref meses sin recomendar.
            rol[refiere & (rol == 1)] = 2
            last_ref[refiere] = t
        # Referentes que dejan de recomendar vuelven a ser clientes.
        vuelve = (rol == 2) & (t - last_ref > p["meses_sin_ref"])
        for i in np.flatnonzero(vuelve):
            log_t(t, i, 2, 1, "deja de referir")
        rol[vuelve] = 1
        # ---------- 8. adopción orgánica ----------
        # ---------- 8. ADOPCIÓN ORGÁNICA Y REACTIVACIÓN ---------- Algunos potenciales se vuelven clientes sin recomendación; algunos inactivos vuelven a ser potenciales.
        pot = np.flatnonzero(rol == 0)
        if pot.size:
            org = pot[U["org2"][ti][pot] < p["tasa_organica"]]
            for i in org:
                log_t(t, i, 0, 1, "adopcion organica")
            rol[org] = 1; sat[org] = p["sat_inicial"]
            C["org"] += org.size
        # reactivación de clientes inactivos (mercado finito con rotación; los ex-proveedores no vuelven)
        # Reactivación: los inactivos (excepto ex-proveedores) vuelven a «potencial» con probabilidad pequeña.
        inact = np.flatnonzero((rol == 5) & ~ex_prov)
        if inact.size:
            rea = inact[U["react"][ti][inact] < p["reactivacion"]]
            for i in rea:
                log_t(t, i, 5, 0, "reactivacion")
            rol[rea] = 0; sat[rea] = 0.0; n_exp[rea] = 0; cur_prov[rea] = -1
            C["react"] = C.get("react", 0) + rea.size

        # ---------- 9. proveedores: ingresos y salidas ----------
        # ---------- 9. INGRESOS Y SALIDA DE PROVEEDORES ---------- Ingreso del mes = servicios × 80 u.m.
        ing_j = serv_j * p["precio"] * (1 - p["tarifa"])
        cum_ing += ing_j
        hist_ing = np.column_stack([hist_ing[:, 1:], ing_j])
        hist_load = np.column_stack([hist_load[:, 1:], load_j])
        # Promedios de los últimos 3 meses de ingreso y carga.
        ing3 = hist_ing.mean(axis=1); load3 = hist_load.mean(axis=1)
        # Rachas: meses seguidos con poco uso (< 0,35) o con sobrecarga (> 1,2).
        racha_sub = np.where(activo & (util_j < p["umbral_infrautil"]), racha_sub + 1, 0)
        racha_sob = np.where(activo & (load_j > p["umbral_sobrecarga"]), racha_sob + 1, 0)
        ten = t - mes_ing
        # gap: qué tan por debajo del ingreso mínimo esperado está el proveedor (0 = sin brecha, 1 = sin ingresos).
        gap = np.maximum(0.0, (p["ingreso_min"] - ing3) / p["ingreso_min"])
        # Riesgo de salir por falta de clientes: crece con la brecha de ingresos y con la racha (solo tras 3 meses de antigüedad).
        p_sub = np.clip(mh * p["h_sub"] * gap * np.minimum(1.0, racha_sub / p["dur_ref"]) * (ten >= 3), 0, 1)
        # Riesgo de salir por sobrecarga: crece con la racha y con la carga de los últimos 3 meses.
        p_sob = np.clip(mh * p["h_sob"] * np.minimum(1.0, racha_sob / p["dur_ref"]) * np.minimum(1.0, np.maximum(0.0, load3 - 1.0)), 0, 1)
        # Riesgo de salir por otras causas (constante).
        p_bas = np.clip(mh * p["h_base"] * np.ones(NP), 0, 1)
        # Verificación interna: todas las probabilidades están entre 0 y 1.
        assert np.all((p_sub >= 0) & (p_sub <= 1) & (p_sob >= 0) & (p_sob <= 1) & (p_bas >= 0) & (p_bas <= 1))
        assert np.all((p_ref >= 0) & (p_ref <= 1)) and np.all((p_buy >= 0) & (p_buy <= 1)) and np.all((h >= 0) & (h <= 1))
        # Un solo «dado» por proveedor decide si sale y por qué causa (se prueban las causas en orden).
        u = U_exit[ti]
        sale_sub = activo & (u < p_sub)
        sale_sob = activo & ~sale_sub & (u < p_sub + p_sob)
        sale_otra = activo & ~sale_sub & ~sale_sob & (u < p_sub + p_sob + p_bas)
        sale = sale_sub | sale_sob | sale_otra
        C["sal_sub"] += int(sale_sub.sum()); C["sal_sob"] += int(sale_sob.sum()); C["sal_otra"] += int(sale_otra.sum())
        # Utilización de todo el sistema este mes (se usa en la regla C y en los resultados).
        util_sistema_mes = float(serv_j.sum() / max(1, cap[activo].sum()))
        # registro por proveedor-mes (antes de aplicar salida)
        # Detalle proveedor-mes (solo si registrar=True).
        if registrar:
            for a in np.flatnonzero(activo):
                prov_rows.append((t, int(a), int(mes_ing[a]), float(comp[a]), float(expv[a]),
                                  int(cap[a]), float(load_j[a] * cap[a]), float(serv_j[a]), float(util_j[a]),
                                  float(max(0.0, load_j[a] - 1.0)), float(q_j[a]), float(rep[a]),
                                  float(ing_j[a]), float(cum_ing[a]), int(sale[a]),
                                  ("subutilizacion" if sale_sub[a] else "sobrecarga" if sale_sob[a] else "otra" if sale_otra[a] else "")))
        # ventanas para resúmenes finales
        # Ventanas para los resúmenes: últimos 12 meses (indicadores de estado estable) y meses 25-36 vs 49-60 (movilidad de ingresos).
        if t > T - 12:
            w_last[activo] += ing_j[activo]; w_last_n[activo] += 1; w_last_serv[activo] += serv_j[activo]
        if 25 <= t <= 36:
            w1_sum[activo] += ing_j[activo]; w1_n[activo] += 1
        if t > T - 12:
            w2_sum[activo] += ing_j[activo]; w2_n[activo] += 1
        # Conteos del mes antes de aplicar las salidas.
        n_prov_pre = int(activo.sum())
        sobrecargados = int((activo & (load_j > 1.0)).sum())
        subutil = int((activo & (util_j < p["umbral_infrautil"])).sum())
        # Se aplican las salidas: el proveedor deja de estar activo y, si era una persona, pasa a «inactivo» (ex-proveedor).
        for a in np.flatnonzero(sale):
            cz = "subutilizacion" if sale_sub[a] else "sobrecarga" if sale_sob[a] else "otra"
            causa[a] = cz; mes_sal[a] = t; activo[a] = False
            if a < N:
                log_t(t, a, 4, 5, cz); rol[a] = 5; ex_prov[a] = True
            elif registrar_trans:
                trans_rows.append((t, int(a), ROLES[4], ROLES[5], cz, float(comp[a]), np.nan,
                                   float(hist_util[-1]) if hist_util else np.nan,
                                   float(hist_unserved[-1]) if hist_unserved else np.nan, ""))
        # Las solicitudes asignadas a quien salió quedan «huérfanas» (se reasignan el mes siguiente).
        if sale.any() and pp.size:
            pp = np.where(sale[np.maximum(pp, 0)] & (pp >= 0), -1, pp)     # solicitudes huérfanas

        # ---------- 10. aprendices ----------
        # ---------- 10. APRENDICES ---------- Quienes terminan su entrenamiento se evalúan: competencia lograda + ruido ≥ umbral.
        # Cada aprendiz en entrenamiento cuesta costo_entren_mes a la plataforma.
        en_ent = np.flatnonzero(subestado == 1)
        costo_ent = p["costo_entren_mes"] * en_ent.size
        for i in en_ent:
            if t - t_ini_ent[i] >= len_ent[i]:
                # Fracción del entrenamiento estándar que completó (en A es 0,35; en B y C, 1).
                prog = min(1.0, len_ent[i] / T_req)
                # Competencia certificada = competencia inicial + parte de la brecha que cierra el entrenamiento.
                comp_cert[i] = c0[i] + p["efect_entren"] * prog * (1 - c0[i])
                # Evaluación con ruido: aprueba si supera el umbral; si no, vuelve a ser cliente (y no puede postular de nuevo).
                score = comp_cert[i] + (U["cert"][ti][i] - 0.5) * p["ruido_cert"]
                if score >= tau:
                    subestado[i] = 2; t_cert[i] = t
                    if registrar_trans:
                        pass
                else:
                    subestado[i] = 0; postulo[i] = True; interes[i] = False
                    log_t(t, i, 3, 1, "no aprobo certificacion", "reprobado")
                    rol[i] = 1
                    C["ent_falla"] += 1
        # ---------- 11. gating de entrada (según arquitectura) ----------
        # ---------- 11. INGRESO DE CERTIFICADOS (aquí actúa la regla de cada arquitectura) ----------
        n_ent_train = int((subestado == 1).sum())
        n_wait = int((subestado == 2).sum())
        # métricas del mes para reglas C
        # Métricas del mes que usa la regla C: proporción de demanda sin atender y exceso de solicitudes.
        unserved_share = (backlog + n_ab) / max(1, en_juego) if en_juego else 0.0
        excess = backlog + n_ab
        margen_mes_parcial = None
        # ---- ingreso de certificados ----
        # Certificados que esperan entrar como proveedores.
        cert_ids = np.flatnonzero(subestado == 2)
        n_admit = 0
        if cert_ids.size:
            # CUPOS DE INGRESO según la arquitectura:  A = todos los certificados;  B = solo los que reponen salidas hasta K0;
            # C = solo si hay presión de demanda (uso ≥ 0,80, demanda no atendida ≥ 0,05 y margen ≥ 0).
            if gate == "A":
                permitidos = cert_ids.size
            elif gate == "B":
                permitidos = max(0, K0 - int(activo.sum()))
            else:
                permitidos = 0
                # Regla C: se miran las medias de los últimos 3 meses completos.
                if len(hist_util) >= 1:
                    u3 = float(np.mean(hist_util[-3:])); d3 = float(np.mean(hist_unserved[-3:]))
                    mg3 = float(np.mean(hist_margin[-3:])) if hist_margin else 0.0
                    cond_u = u3 >= p["umbral_util_C"]; cond_d = d3 >= p["umbral_demanda_C"]; cond_m = mg3 >= 0
                    if cond_u and cond_d and cond_m:
                        ex3 = float(np.mean(hist_excess[-3:]))
                        # Cupos de C = exceso de solicitudes / capacidad media, entre 1 y k_max_intake.
                        permitidos = int(np.clip(math.ceil(ex3 / p["cap_media"]), 1, p["k_max_intake"]))
            # Se admite primero a quien tiene mayor competencia certificada.
            orden = cert_ids[np.argsort(-comp_cert[cert_ids])]
            for i in orden:
                if n_admit >= permitidos:
                    break
                a = int(i)
                # El certificado se convierte en proveedor activo con experiencia 0 y reputación inicial rep_nuevo.
                activo[a] = True; cap[a] = cap_pers[i]; comp[a] = comp_cert[i]; expv[a] = 0.0
                rep[a] = p["rep_nuevo"]; mes_ing[a] = t; mes_sal[a] = -1; causa[a] = ""
                cum_ing[a] = 0.0; racha_sub[a] = 0; racha_sob[a] = 0; hist_ing[a] = 0; hist_load[a] = 0
                # cancelar solicitudes pendientes del ahora proveedor (deja de ser cliente)
                if pc.size:
                    # Al volverse proveedor deja de ser cliente: se cancelan sus solicitudes pendientes.
                    k = pc != i
                    C["cancel"] += int((~k).sum()); pc, pp, pa = pc[k], pp[k], pa[k]
                # rol 4 = proveedor experto.
                rol[i] = 4; subestado[i] = 0
                C["ing_prov"] += 1; n_admit += 1
                if registrar_trans:
                    hu = float(np.mean(hist_util[-3:])) if hist_util else np.nan
                    hd = float(np.mean(hist_unserved[-3:])) if hist_unserved else np.nan
                    log_t(t, i, 3, 4, "cumple condiciones de ingreso (%s)" % arq, "aprobado")
                    entry_check.append((arq, t, int(i), float(comp_cert[i]), tau, hu, hd,
                                        float(np.mean(hist_margin[-3:])) if hist_margin else np.nan))
            # espera excesiva
            # Si un certificado espera más de espera_max_cert meses sin cupo, vuelve a ser cliente.
            for i in np.flatnonzero(subestado == 2):
                if t - t_cert[i] >= p["espera_max_cert"]:
                    subestado[i] = 0; interes[i] = False; postulo[i] = True
                    log_t(t, i, 3, 1, "espera excesiva de ingreso", "aprobado")
                    rol[i] = 1
        # ---- nuevas postulaciones e ingreso a entrenamiento ----
        # ---------- 12. POSTULACIÓN Y ACEPTACIÓN A ENTRENAMIENTO (también depende de la arquitectura) ----------
        # Elegibles: clientes/referentes interesados que no han postulado todavía; postulan con probabilidad tasa_postulacion.
        elig = ((rol == 1) | (rol == 2)) & interes & (subestado == 0)
        nuevas_post = elig & ~postulo & (U["apply"][ti] < p["tasa_postulacion"])
        for i in np.flatnonzero(nuevas_post):
            postulo[i] = True; mes_postula[i] = t
        n_post_total += int(nuevas_post.sum())
        # Candidatos: quienes ya postularon y esperan ser aceptados.
        cand = np.flatnonzero(elig & postulo)
        n_ent_train = int((subestado == 1).sum()); n_wait = int((subestado == 2).sum())
        if gate == "A":
            # CUPOS DE ENTRENAMIENTO:  A = todos los candidatos;  B = vacantes bajo K0 (descontando aprendices y certificados);  C = según presión de demanda.
            slots = cand.size
        elif gate == "B":
            # B: vacantes = K0 − proveedores activos − aprendices − certificados en espera.
            slots = max(0, K0 - int(activo.sum()) - n_ent_train - n_wait)
        else:
            slots = 0
            if len(hist_util) >= 1:
                u3 = float(np.mean(hist_util[-3:])); d3 = float(np.mean(hist_unserved[-3:]))
                mg3 = float(np.mean(hist_margin[-3:])) if hist_margin else 0.0
                if u3 >= p["umbral_util_C"] and d3 >= p["umbral_demanda_C"] and mg3 >= 0:
                    ex3 = float(np.mean(hist_excess[-3:]))
                    # C: cupos necesarios según el exceso de solicitudes, menos los que ya están en el proceso.
                    need_s = int(np.clip(math.ceil(ex3 / p["cap_media"]), 1, p["k_max_intake"]))
                    slots = max(0, need_s - n_ent_train - n_wait)
        C["cand_mes"] = C.get("cand_mes", 0) + int(cand.size)
        # Se acepta a los candidatos: en A por orden de llegada (todos); en B y C, los de mayor competencia inicial hasta llenar los cupos.
        if slots > 0 and cand.size:
            if seleccion == "orden":
                # por orden de postulación (mes en que postuló y, a igualdad, identificador); en A entran todos
                sel = cand[np.lexsort((cand, mes_postula[cand]))][:slots]
            else:
                sel = cand[np.argsort(-c0[cand])][:slots]
            C["acept_mes"] = C.get("acept_mes", 0) + int(sel.size)
            # Duración del entrenamiento: 35 % del estándar en A; completo en B y C.
            largo = int(math.ceil(p["frac_entren_A"] * T_req)) if entren == "corto" else T_req
            for i in sel:
                old = rol[i]
                # rol 3 = aprendiz, en entrenamiento.
                rol[i] = 3; subestado[i] = 1; t_ini_ent[i] = t; len_ent[i] = largo
                log_t(t, i, old, 3, "aceptado en entrenamiento (%s)" % arq)

        # ---------- 12. economía de la plataforma ----------
        # ---------- 13. ECONOMÍA DE LA PLATAFORMA ---------- Ingreso = 20 % de los servicios; margen = ingreso − entrenamiento − recompensas.
        ingreso_plat = float(serv_j.sum() * p["precio"] * p["tarifa"])
        costo_ref = p["recompensa_ref"] * conv_mes
        margen = ingreso_plat - costo_ent - costo_ref
        # Se guardan las métricas del mes para que la regla C las use en los meses siguientes.
        hist_util.append(util_sistema_mes); hist_unserved.append(unserved_share)
        hist_wait.append(wait_sum_mes / max(1, n_serv)); hist_margin.append(margen); hist_excess.append(excess)

        # ---------- 13. registro del sistema ----------
        # REGISTRO DEL SISTEMA: una fila por mes con los indicadores principales (columnas definidas más abajo en «cols»).
        n_act_p = int(activo.sum())
        serie.append((t, int(((rol == 1) | (rol == 2) | (rol == 3)).sum()), int((rol == 2).sum()), int((rol == 3).sum()),
                      n_act_p, nuevos.size, n_serv, n_ab, backlog,
                      wait_sum_mes / max(1, n_serv), q_sum_mes / max(1, n_serv),
                      float(sat[(rol == 1) | (rol == 2)].mean()) if ((rol == 1) | (rol == 2)).any() else np.nan,
                      int((compra & tenia_exp).sum()), n_refs, conv_mes,
                      float(ing_j.sum()), int(sale.sum()), ingreso_plat, costo_ent, costo_ref, margen,
                      util_sistema_mes, sobrecargados, subutil, n_prov_pre, int(sale_sub.sum()), int(sale_sob.sum()),
                      n_admit, C_ch, int(cap[activo].sum()), en_juego, int((need & tenia_exp).sum())))
        # registro de clientes (solo eventos con necesidad)
        # Detalle de eventos de clientes (solo si registrar=True).
        if registrar:
            for i in np.flatnonzero(need):
                cust_rows.append((t, int(i), 1, int(cur_prov[i]), int(compra[i]), float(sat[i]),
                                  ROLES[int(rol[i])], int(n_exp[i])))
        if registrar and act_ids.size == 0 and False:
            pass

    # ---------------- verificaciones de conservación ----------------
    # VERIFICACIÓN DE CONSERVACIÓN: toda solicitud debe estar atendida, abandonada, cancelada o pendiente.
    pend_final = pc.size
    # requests = served + abandoned + cancelled + pending
    assert C["sol"] == C["serv"] + C["aband"] + C["cancel"] + pend_final, \
        f"conservación demanda: {C['sol']} vs {C['serv']}+{C['aband']}+{C['cancel']}+{pend_final}"

    # Nombres de las columnas de la serie mensual.
    cols = ["mes", "clientes", "referentes", "aprendices", "proveedores_activos", "solicitudes", "servicios",
            "abandonos", "cola_pendiente", "espera_prom", "calidad_prom", "satisfaccion_prom", "recompras",
            "referencias", "referencias_convertidas", "ingresos_proveedores", "salidas_proveedores",
            "ingresos_plataforma", "costo_entrenamiento", "costo_referencia", "margen_operativo",
            "utilizacion", "prov_sobrecargados", "prov_infrautilizados", "prov_pre_salida",
            "salidas_subutilizacion", "salidas_sobrecarga", "ingresos_nuevos_prov", "churn_clientes",
            "capacidad_total", "solicitudes_en_juego", "necesidades_exp"]
    S_ = np.array(serie, dtype=float)
    ser = {c: S_[:, i] for i, c in enumerate(cols)}

    # ---------------- resumen ----------------
    # RESUMEN DE LA SIMULACIÓN: los indicadores «finales» usan los últimos 12 meses (L).
    L = slice(T - 12, T)
    # Proveedores con al menos 3 meses activos en la ventana final y su ingreso medio mensual (inc_mean).
    act_last = np.flatnonzero(w_last_n >= 3)
    inc_mean = w_last[act_last] / w_last_n[act_last]
    srv = w_last_serv[act_last]
    sol_L = ser["solicitudes"][L].sum()
    serv_L = ser["servicios"][L].sum()
    ab_L = ser["abandonos"][L].sum()
    cap_L = ser["capacidad_total"][L].sum()
    n_act = ser["proveedores_activos"]
    # movilidad de ingresos
    # Movilidad de ingresos: correlación de Spearman entre el ingreso del año 3 y el del año 5.
    both = np.flatnonzero((w1_n >= 6) & (w2_n >= 6))
    if both.size >= 5:
        r1 = w1_sum[both] / w1_n[both]; r2 = w2_sum[both] / w2_n[both]
        from scipy.stats import spearmanr
        mob = float(spearmanr(r1, r2)[0]) if np.std(r1) > 0 and np.std(r2) > 0 else np.nan
    else:
        mob = np.nan
    # correlaciones competencia / ingreso / mes de ingreso
    # Correlación de Pearson segura (devuelve NaN si no hay datos suficientes o variación).
    def corr(x, y):
        if len(x) < 5 or np.std(x) == 0 or np.std(y) == 0:
            return np.nan
        return float(np.corrcoef(x, y)[0, 1])
    cur_comp = comp[act_last] + lam * np.log1p(expv[act_last])
    # top10: parte del ingreso que capta el 10 % de proveedores con más ingresos.  conc_cli: lo mismo para clientes atendidos.
    top10 = np.nan
    if inc_mean.size:
        k = max(1, int(math.ceil(0.10 * inc_mean.size)))
        top10 = float(np.sort(inc_mean)[::-1][:k].sum() / inc_mean.sum()) if inc_mean.sum() > 0 else np.nan
    conc_cli = np.nan
    if srv.size and srv.sum() > 0:
        k = max(1, int(math.ceil(0.10 * srv.size)))
        conc_cli = float(np.sort(srv)[::-1][:k].sum() / srv.sum())
    ingresados = int(C["ing_prov"])
    tenure = (T - mes_ing[act_last]).astype(float)
    tot_sal = C["sal_sub"] + C["sal_sob"] + C["sal_otra"]
    ing_tot_cli = int(ser["clientes"][-1])
    refs_conv_total = C["ref_conv"]
    crec_tot = max(1, (ser["clientes"][-1] - ser["clientes"][0]))
    # ganan_sost: proporción de proveedores con ingreso medio ≥ ingreso_sost (480 u.m.).
    ganan_sost = float(np.mean(inc_mean >= p["ingreso_sost"])) if inc_mean.size else np.nan
    # costo por cliente referido
    costo_ref_total = p["recompensa_ref"] * refs_conv_total
    # DICCIONARIO DE RESULTADOS. «satisfaccion» está en la escala 0-1 del modelo (use a_likert para 1-5);
    # «utilizacion» y «demanda_no_atendida_mes» son proporciones (multiplique por 100 para obtener %).
    resumen = dict(
        arquitectura=arq, complejidad=cx, semilla=int(semilla),
        # clientes
        clientes_activos=float(ser["clientes"][-1]),
        prop_atendida=float(serv_L / (serv_L + ab_L)) if (serv_L + ab_L) else np.nan,
        demanda_insatisfecha=float(ab_L / sol_L) if sol_L else np.nan,
        demanda_no_atendida_mes=float((ser["cola_pendiente"][L].sum() + ab_L) / max(1, ser["solicitudes_en_juego"][L].sum())),
        cola_prom=float(ser["cola_pendiente"][L].mean()),
        espera_prom_total=float(w_sum_tot / max(1, C["serv"])),
        calidad_prom_total=float(q_sum_tot / max(1, q_n_tot)),
        insatisfecha_total=float(C["aband"] / max(1, C["sol"])),
        candidatos_mes_suma=C.get("cand_mes", 0), aceptados_mes_suma=C.get("acept_mes", 0),
        reactivaciones=C.get("react", 0),
        espera_prom=float(np.nansum(ser["espera_prom"][L] * ser["servicios"][L]) / max(1, serv_L)),
        calidad_recibida=float(np.nansum(ser["calidad_prom"][L] * ser["servicios"][L]) / max(1, serv_L)),
        satisfaccion=float(np.nanmean(ser["satisfaccion_prom"][L])) if np.isfinite(ser["satisfaccion_prom"][L]).any() else np.nan,
        tasa_recompra=float(ser["recompras"][L].sum() / max(1, ser["necesidades_exp"][L].sum())),
        tasa_referencia=float(ser["referencias"][L].sum() / max(1, ser["clientes"][L].sum())),
        tasa_churn_cliente=float(ser["churn_clientes"][L].sum() / max(1, ser["clientes"][L].sum())),
        tasa_cambio_prov=float(C["cambios"] / max(1, C["sol"])),
        # proveedores
        proveedores_activos=float(n_act[-1]),
        clientes_por_proveedor=float(ser["clientes"][-1] / max(1, n_act[-1])),
        utilizacion=float(serv_L / cap_L) if cap_L else np.nan,
        tasa_sobrecarga=float(ser["prov_sobrecargados"][L].sum() / max(1, n_act[L].sum())),
        tasa_infrautilizacion=float(ser["prov_infrautilizados"][L].sum() / max(1, n_act[L].sum())),
        experiencia_acum=float(expv[activo].sum()),
        ingreso_medio=float(inc_mean.mean()) if inc_mean.size else np.nan,
        ingreso_mediano=float(np.median(inc_mean)) if inc_mean.size else np.nan,
        prop_gana_sostenible=ganan_sost,
        salidas_subutilizacion=C["sal_sub"], salidas_sobrecarga=C["sal_sob"], salidas_otra=C["sal_otra"],
        antiguedad_prom=float(tenure.mean()) if tenure.size else np.nan,
        # organización
        servicios_totales=float(ser["servicios"].sum()),
        ingresos_plataforma=float(ser["ingresos_plataforma"].sum()),
        gasto_entrenamiento=float(ser["costo_entrenamiento"].sum()),
        gasto_referencias=float(ser["costo_referencia"].sum()),
        margen_operativo=float(ser["margen_operativo"].sum()),
        crecimiento_clientes=float(ser["clientes"][-1] / max(1, ser["clientes"][0])),
        tasa_reemplazo=float(ingresados / max(1, K0)),
        estabilidad_prov=float(np.std(n_act[-24:]) / max(1e-9, np.mean(n_act[-24:]))),
        prop_crec_por_referencias=float(refs_conv_total / max(1, refs_conv_total + C["org"])),
        costo_por_referido=float(costo_ref_total / max(1, refs_conv_total)),
        referencias_hechas=C["ref_hechas"], referencias_convertidas=refs_conv_total,
        # distribucionales
        gini_ingreso=gini(inc_mean), top10_ingreso=top10, concentracion_clientes=conc_cli,
        movilidad_ingreso=mob,
        corr_comp_ingreso=corr(cur_comp, inc_mean),
        corr_ingreso_mes_ing=corr(mes_ing[act_last].astype(float), inc_mean),
        tasa_acceso=float(ingresados / max(1, n_post_total)),
        postulantes=n_post_total, ingresos_proveedores_nuevos=ingresados,
        # conservación
        sol_total=C["sol"], serv_total=C["serv"], aband_total=C["aband"], cancel_total=C["cancel"], pend_final=pend_final,
        necesidades=C["necesidades"], compras=C["compras"],
    )
    # Salida: resumen + serie mensual + estado final de personas y proveedores (+ registros si se pidieron).
    out = dict(resumen=resumen, serie=ser)
    out["cli_final"] = (rol.copy(), sat.copy(), n_exp.copy())
    out["prov_final"] = dict(activo=activo.copy(), mes_ing=mes_ing.copy(), mes_sal=mes_sal.copy(),
                             causa=causa.copy(), comp=comp.copy(), exp=expv.copy(), cum_ing=cum_ing.copy(),
                             cap=cap.copy(), rep=rep.copy(), serv=serv_tot_prov.copy())
    if registrar:
        out["prov_mes"] = prov_rows
        out["cli_ev"] = cust_rows
    if registrar_trans:
        out["trans"] = trans_rows
        out["entry_check"] = entry_check
    return out
