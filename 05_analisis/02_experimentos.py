# -*- coding: utf-8 -*-
"""
EXPERIMENTOS DEL ARTÍCULO (principal, proporción de proveedores y sensibilidad)
================================================================================

Qué hace
--------
Ejecuta las simulaciones de cada experimento y guarda los resultados en archivos CSV.
Cada simulación es una llamada a `simular(arquitectura, complejidad, semilla, P)` del modelo (02_modelo/modelo_abm.py).

Los tres experimentos (con los valores por defecto del artículo)
----------------------------------------------------------------
  principal     3 arquitecturas x 2 complejidades x 100 réplicas            =   600 simulaciones  (semillas 1000-1099)
  proporcion    6 proporciones x 3 arquitecturas x 2 complejidades x 40     = 1 440 simulaciones  (semillas 2000-2039)
  sensibilidad  11 parámetros x 3 niveles x 3 arquitecturas x 20 réplicas   =   1 980 simulaciones  (semillas 3000-3019, complejidad alta)

Cómo se ejecuta (desde la carpeta 05_analisis)
----------------------------------------------
  python 02_experimentos.py principal                      # reproduce el experimento del artículo (tarda varios minutos)
  python 02_experimentos.py proporcion
  python 02_experimentos.py sensibilidad

Opciones (todas son opcionales; sin ellas se reproduce el artículo tal cual)
  --replicas N        réplicas por escenario (cambia el número total de simulaciones)
  --semilla0 N        primera semilla; la réplica k usa la semilla N + k (otra semilla = otra población y otra demanda)
  --arquitecturas A B C   solo estas arquitecturas
  --complejidad baja alta solo estos niveles de complejidad (en «sensibilidad» solo se usa uno; por defecto alta)
  --proporciones 0.05 0.10  solo estas proporciones iniciales de proveedores (solo «proporcion»)
  --parametros cap_media prob_ref   solo estos parámetros (solo «sensibilidad»)
  --registradas N     réplicas con registro detallado por proveedor/cliente y mes (solo «principal»; por defecto 10)
  --salida CARPETA    dónde guardar los CSV (por defecto 04_datos/crudos, que SOBRESCRIBE los datos del artículo)

Ejemplos
  python 02_experimentos.py principal --replicas 5 --salida ../04_datos/prueba      # prueba rápida: 5 x 6 = 30 simulaciones
  python 02_experimentos.py proporcion --replicas 10 --proporciones 0.05 0.30 --salida ../04_datos/prueba
  python 02_experimentos.py sensibilidad --replicas 3 --parametros cap_media --salida ../04_datos/prueba

Ojo: los scripts de análisis (03_..., 04_..., etc.) leen 04_datos/crudos. Si usa --salida, apúntelos a esa carpeta
o copie allí los archivos cuando quiera analizarlos.
"""
import argparse
import os
import sys
import time
import numpy as np
import pandas as pd

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(RAIZ, "02_modelo"))
from modelo_abm import simular, BASE, ROLES

# Carpeta donde se guardan los resultados. Puede cambiarse con --salida (ver main al final del archivo).
CRUD = os.path.join(RAIZ, "04_datos", "crudos")
ARQS = ["A", "B", "C"]          # A = entrada universal, B = núcleo fijo, C = entrada condicionada
CXS = ["baja", "alta"]          # complejidad del servicio: baja o alta (ver COMPLEJIDAD en el modelo)


def principal(n_rep=100, n_reg=10, semilla0=1000, archs=ARQS, cxs=CXS):
    """EXPERIMENTO PRINCIPAL: compara A, B y C en complejidad baja y alta.
    n_rep    réplicas por combinación (arquitectura x complejidad). Total = n_rep x len(archs) x len(cxs).
    n_reg    cuántas de esas réplicas guardan además el detalle mes a mes por proveedor y por cliente
             (pesa mucho; con las 10 primeras basta para las figuras de trayectorias).
    semilla0 semilla de la primera réplica; la réplica k usa semilla0 + k. A, B y C reciben las MISMAS semillas
             (misma población y misma demanda), así que las diferencias se deben solo a la regla de entrada."""
    res, ser, trans, provm, cliev, provf, clif = [], [], [], [], [], [], []
    t0 = time.time()
    for cx in cxs:
        for a in archs:
            for k in range(n_rep):
                sd = semilla0 + k
                reg = k < n_reg        # ¿esta réplica guarda el registro detallado?
                # ---- UNA SIMULACIÓN (60 meses) ----
                o = simular(a, cx, sd, registrar=reg, registrar_trans=True)
                # resumen: una fila de indicadores finales por simulación (es lo que usan los análisis estadísticos)
                r = o["resumen"]; r["replica"] = k; res.append(r)
                # serie: indicadores del sistema mes a mes (clientes, proveedores, uso de la capacidad, etc.)
                s = pd.DataFrame(o["serie"]); s.insert(0, "replica", k); s.insert(0, "semilla", sd)
                s.insert(0, "complejidad", cx); s.insert(0, "arquitectura", a); ser.append(s)
                for row in o["trans"]:
                    trans.append((a, cx, sd) + tuple(row))
                pf = o["prov_final"]; N = BASE["N"]
                # proveedores que alguna vez estuvieron activos: activos hoy o con mes de salida registrado
                ever = np.flatnonzero(pf["activo"] | (pf["mes_sal"] >= 0))
                for i in ever:
                    provf.append((a, cx, sd, int(i), "inicial" if i >= N else "ingresado", int(pf["mes_ing"][i]), int(pf["mes_sal"][i]),
                                  str(pf["causa"][i]), float(pf["comp"][i]), float(pf["exp"][i]), int(pf["cap"][i]),
                                  float(pf["rep"][i]), float(pf["serv"][i]), float(pf["cum_ing"][i]), bool(pf["activo"][i])))
                if reg:   # registro detallado (solo las primeras n_reg réplicas)
                    for row in o["prov_mes"]:
                        provm.append((a, cx, sd) + tuple(row))
                    for row in o["cli_ev"]:
                        cliev.append((a, cx, sd) + tuple(row))
                    rol, sat, nexp = o["cli_final"]
                    for i in range(N):
                        clif.append((a, cx, sd, i, ROLES[int(rol[i])], float(sat[i]), int(nexp[i])))
            print(cx, a, "ok", round(time.time() - t0, 1), "s", flush=True)   # avance por combinación
    # ---- GUARDADO ----
    os.makedirs(CRUD, exist_ok=True)
    pd.DataFrame(res).to_csv(os.path.join(CRUD, "exp_principal_resumen.csv"), index=False)
    pd.concat(ser).to_csv(os.path.join(CRUD, "exp_principal_sistema_mes.csv"), index=False)
    pd.DataFrame(trans, columns=["arquitectura", "complejidad", "semilla", "mes", "persona", "rol_origen", "rol_destino", "causa",
                                 "competencia_certificada", "meses_entrenamiento", "utilizacion_sistema_prev", "demanda_no_atendida_prev", "resultado_certificacion"]
                 ).to_csv(os.path.join(CRUD, "exp_principal_transiciones.csv.gz"), index=False, compression="gzip")
    pd.DataFrame(provf, columns=["arquitectura", "complejidad", "semilla", "id_agente", "origen", "mes_ingreso", "mes_salida", "causa_salida",
                                 "competencia_base", "experiencia_acum", "capacidad", "reputacion_final", "servicios_totales", "ingreso_acumulado", "activo_final"]
                 ).to_csv(os.path.join(CRUD, "exp_principal_proveedores_resumen.csv.gz"), index=False, compression="gzip")
    pd.DataFrame(provm, columns=["arquitectura", "complejidad", "semilla", "mes", "id_agente", "mes_ingreso", "competencia_base", "experiencia_acum",
                                 "capacidad", "demanda_asignada", "servicios", "utilizacion", "sobrecarga_exceso", "calidad", "reputacion", "ingreso_mes",
                                 "ingreso_acum", "sale_este_mes", "causa_salida"]
                 ).to_csv(os.path.join(CRUD, "exp_principal_proveedor_mes.csv.gz"), index=False, compression="gzip")
    pd.DataFrame(cliev, columns=["arquitectura", "complejidad", "semilla", "mes", "persona", "necesidad", "proveedor_actual", "compra", "satisfaccion",
                                 "rol_actual", "experiencias"]
                 ).to_csv(os.path.join(CRUD, "exp_principal_cliente_eventos.csv.gz"), index=False, compression="gzip")
    pd.DataFrame(clif, columns=["arquitectura", "complejidad", "semilla", "persona", "rol_final", "satisfaccion_final", "experiencias"]
                 ).to_csv(os.path.join(CRUD, "exp_principal_clientes_final.csv.gz"), index=False, compression="gzip")


PROPORCIONES = [0.01, 0.02, 0.05, 0.10, 0.20, 0.30]   # proporción inicial de personas que ya son proveedoras


def proporcion(n_rep=40, semilla0=2000, archs=ARQS, cxs=CXS, props=PROPORCIONES):
    """EXPERIMENTO DE PROPORCIÓN: ¿cuántos proveedores hay al empezar? Total = len(props) x len(archs) x len(cxs) x n_rep.
    Cambia el parámetro K0 (número inicial de proveedores) = proporción x N (N = tamaño de la población, en BASE)."""
    res = []; t0 = time.time()
    for cx in cxs:
        for a in archs:
            for pr in props:
                K0 = int(round(pr * BASE["N"]))   # proveedores iniciales
                for k in range(n_rep):
                    r = simular(a, cx, semilla0 + k, P=dict(K0=K0))["resumen"]
                    r["prop_inicial"] = pr; r["K0"] = K0; r["replica"] = k; res.append(r)
            print(cx, a, "ok", round(time.time() - t0, 1), "s", flush=True)
    os.makedirs(CRUD, exist_ok=True)
    pd.DataFrame(res).to_csv(os.path.join(CRUD, "exp_proporcion_resumen.csv"), index=False)


# Parámetros de la sensibilidad: clave del parámetro en BASE -> (nombre para el lector, [nivel bajo, nivel base, nivel alto]).
# El nivel «base» es el valor de BASE; los otros dos son las variaciones probadas.
SENS = {
    "nivel_demanda": ("Nivel de demanda", [0.7, 1.0, 1.4]),
    "tasa_organica": ("Tasa de crecimiento orgánico de clientes", [0.002, 0.006, 0.015]),
    "cap_media": ("Capacidad media del proveedor", [5, 8, 12]),
    "mult_lam": ("Efecto de aprendizaje (multiplicador)", [0.5, 1.0, 2.0]),
    "mult_kappa": ("Penalización por sobrecarga (multiplicador)", [0.5, 1.0, 2.0]),
    "efect_entren": ("Efectividad del entrenamiento", [0.3, 0.5, 0.8]),
    "umbral_comp": ("Umbral de competencia (B y C)", [0.40, 0.55, 0.70]),
    "umbral_demanda_C": ("Umbral de demanda no atendida para abrir posiciones (C)", [0.02, 0.05, 0.10]),
    "prob_ref": ("Probabilidad de referencia", [0.03, 0.10, 0.25]),
    "interes": ("Interés en ser proveedor (adicional)", [0.05, 0.15, 0.30]),
    "rep_nuevo": ("Reputación inicial de nuevos proveedores (adicional)", [0.3, 0.5, 0.7]),
}


def sensibilidad(n_rep=20, semilla0=3000, cx="alta", archs=ARQS, parametros=None):
    """EXPERIMENTO DE SENSIBILIDAD: mueve un parámetro a la vez (bajo/base/alto) y deja el resto igual.
    Total = len(parametros) x 3 niveles x len(archs) x n_rep. Todo en una sola complejidad (cx, por defecto alta)."""
    res = []; t0 = time.time()
    for par, (nom, niveles) in SENS.items():
        if parametros and par not in parametros:
            continue
        for j, v in enumerate(niveles):
            for a in archs:
                for k in range(n_rep):
                    r = simular(a, cx, semilla0 + k, P={par: v})["resumen"]   # P = parámetros que se cambian
                    r.update(parametro=par, nombre_parametro=nom, nivel=["bajo", "base", "alto"][j], valor=v, replica=k)
                    res.append(r)
        print(par, "ok", round(time.time() - t0, 1), "s", flush=True)
    os.makedirs(CRUD, exist_ok=True)
    pd.DataFrame(res).to_csv(os.path.join(CRUD, "exp_sensibilidad_resumen.csv"), index=False)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Ejecuta uno de los experimentos del artículo (ver el encabezado del archivo).")
    ap.add_argument("experimento", choices=["principal", "proporcion", "sensibilidad"])
    ap.add_argument("--replicas", type=int, help="réplicas por escenario (por defecto: 100 / 40 / 20 según el experimento)")
    ap.add_argument("--semilla0", type=int, help="primera semilla (por defecto: 1000 / 2000 / 3000)")
    ap.add_argument("--arquitecturas", nargs="+", choices=ARQS, default=ARQS)
    ap.add_argument("--complejidad", nargs="+", choices=CXS, default=None,
                    help="«principal» y «proporcion»: uno o dos niveles; «sensibilidad»: uno (por defecto alta)")
    ap.add_argument("--proporciones", nargs="+", type=float, default=PROPORCIONES, help="solo «proporcion»")
    ap.add_argument("--parametros", nargs="+", choices=list(SENS), default=None, help="solo «sensibilidad»")
    ap.add_argument("--registradas", type=int, default=10, help="solo «principal»: réplicas con registro detallado")
    ap.add_argument("--salida", default=None, help="carpeta de salida (por defecto 04_datos/crudos)")
    a = ap.parse_args()

    if a.salida:
        CRUD = os.path.abspath(a.salida)
    print("Resultados en:", CRUD, flush=True)

    # Solo se pasan los argumentos que el usuario indicó; los demás usan el valor por defecto de cada función.
    kw = {"archs": a.arquitecturas}
    if a.replicas is not None:
        kw["n_rep"] = a.replicas
    if a.semilla0 is not None:
        kw["semilla0"] = a.semilla0
    if a.experimento == "principal":
        kw.update(n_reg=a.registradas, cxs=a.complejidad or CXS)
        principal(**kw)
    elif a.experimento == "proporcion":
        kw.update(props=a.proporciones, cxs=a.complejidad or CXS)
        proporcion(**kw)
    else:
        kw.update(parametros=a.parametros, cx=(a.complejidad or ["alta"])[0])
        sensibilidad(**kw)
