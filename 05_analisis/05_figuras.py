# -*- coding: utf-8 -*-
"""Genera las Figuras 1-12 y figuras suplementarias (PNG 300 dpi + SVG con texto editable)."""
import os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CRUD = os.path.join(RAIZ, "04_datos", "crudos"); LIMP = os.path.join(RAIZ, "04_datos", "limpios"); FIG = os.path.join(RAIZ, "06_figuras"); TAB = os.path.join(RAIZ, "07_tablas")
SUP = os.path.join(RAIZ, "08_suplementario")
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "svg.fonttype": "none", "axes.titlesize": 10, "axes.labelsize": 9, "legend.fontsize": 8, "figure.dpi": 100})
COL = {"A": "#E69F00", "B": "#0072B2", "C": "#009E73"}
LAB = {"A": "A. Entrada universal", "B": "B. Núcleo experto fijo", "C": "C. Condicionada"}
CXN = {"baja": "Servicio simple", "alta": "Servicio complejo"}
COMPLEJ = {"baja": "Simple", "alta": "Complejo"}


def likert(x):
    """Satisfacción del modelo (0 a 1) -> escala de 1 a 5 (L = 1 + 4·S)."""
    return 1.0 + 4.0 * x


ZONA_ES = {"Subutilización": "Falta de clientes", "Equilibrio": "Equilibrio", "Sobrecarga": "Sobrecarga"}


def guardar(fig, nombre, carpeta=FIG):
    fig.savefig(os.path.join(carpeta, nombre + ".png"), dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(os.path.join(carpeta, nombre + ".svg"), bbox_inches="tight", facecolor="white")
    plt.close(fig)


def caja(ax, x, y, w, h, txt, fc="#F2F2F2", ec="#444444", fs=8, bold=False, lw=1.1):
    p = FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.02,rounding_size=0.06", fc=fc, ec=ec, lw=lw)
    ax.add_patch(p)
    ax.text(x, y, txt, ha="center", va="center", fontsize=fs, fontweight="bold" if bold else "normal", wrap=True)


def flecha(ax, x1, y1, x2, y2, txt="", rad=0.0, color="#333333", fs=7, off=(0, 0.06), ls="-"):
    a = FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=11, lw=1.1, color=color, connectionstyle=f"arc3,rad={rad}", linestyle=ls)
    ax.add_patch(a)
    if txt:
        ax.text((x1 + x2) / 2 + off[0], (y1 + y2) / 2 + off[1], txt, ha="center", va="center", fontsize=fs, color=color,
                bbox=dict(fc="white", ec="none", pad=0.6))


# ------------------------------------------------------------------ Figuras conceptuales
def fig1():
    fig, ax = plt.subplots(figsize=(11, 5.6)); ax.set_xlim(0, 13); ax.set_ylim(-0.2, 6.6); ax.axis("off")
    caja(ax, 1.2, 3.2, 1.9, 0.9, "Persona\npotencial", "#EEEEEE", bold=True)
    caja(ax, 4.5, 3.2, 1.9, 0.9, "Cliente", "#DDEBF7", bold=True)
    caja(ax, 4.5, 5.4, 1.9, 0.9, "Referente", "#DDEBF7", bold=True)
    caja(ax, 7.9, 3.2, 1.9, 0.9, "Aprendiz", "#FFF2CC", bold=True)
    caja(ax, 11.4, 3.2, 2.0, 0.9, "Proveedor\nexperto", "#D9EAD3", bold=True)
    caja(ax, 7.9, 0.8, 1.9, 0.8, "Inactivo", "#F4CCCC", bold=True)
    flecha(ax, 2.2, 3.2, 3.5, 3.2, "", 0); ax.text(2.85, 3.5, "adopción\norgánica", ha="center", fontsize=7.5)
    flecha(ax, 4.3, 3.65, 4.3, 4.95, "", 0); ax.text(4.2, 4.3, "recomienda", ha="right", va="center", fontsize=7.5)
    flecha(ax, 4.7, 4.95, 4.7, 3.65, "", 0); ax.text(4.8, 4.3, "deja de\nreferir", ha="left", va="center", fontsize=7.5)
    flecha(ax, 3.5, 5.4, 1.3, 3.65, "", 0.25); ax.text(1.55, 5.0, "referencia\nconvertida", ha="center", fontsize=7.5)
    flecha(ax, 5.5, 3.2, 6.9, 3.2, "", 0); ax.text(6.2, 3.5, "postula y es\naceptado", ha="center", fontsize=7.5)
    flecha(ax, 8.9, 3.2, 10.4, 3.2, "", 0); ax.text(9.65, 3.5, "certificación\ny admisión", ha="center", fontsize=7.5)
    flecha(ax, 7.4, 2.75, 4.8, 2.75, "", -0.35, ls="--"); ax.text(6.15, 2.88, "no aprueba /\nespera excesiva", ha="center", va="center", fontsize=7)
    flecha(ax, 4.2, 2.75, 6.95, 1.05, "", 0.0); ax.text(4.6, 1.5, "abandono", ha="center", fontsize=7.5)
    flecha(ax, 7.9, 2.75, 7.9, 1.2, "", 0); ax.text(8.05, 2.0, "abandono", ha="left", fontsize=7.5)
    flecha(ax, 11.2, 2.75, 8.85, 1.0, "", 0.0); ax.text(10.6, 1.6, "salida", ha="center", fontsize=7.5)
    flecha(ax, 6.95, 0.6, 1.2, 2.75, "", -0.28, ls="--"); ax.text(2.4, 0.45, "reactivación\n(no aplica a ex-proveedores)", ha="center", fontsize=7.5)
    ax.text(11.4, 4.5, "Presta servicio con capacidad\nlimitada; acumula experiencia\ny reputación", ha="center", fontsize=7.5, color="#274E13")
    ax.text(6.5, 6.4, "Clientes, referentes y aprendices generan la demanda finita; los proveedores dejan de generarla como clientes.", ha="center", fontsize=8, color="#555555")
    guardar(fig, "figura_01_arquitectura_conceptual")


def fig2():
    fig, ax = plt.subplots(figsize=(11, 6.2)); ax.set_xlim(0, 12); ax.set_ylim(0, 7); ax.axis("off")
    cols = [("A", 2.0, "A. Entrada universal", ["Cliente interesado\npostula", "Aceptación inmediata\n(sin cupos ni selección)", "Entrenamiento mínimo\n(35% del estándar)", "Certificación baja\n(umbral 0.25)", "Ingreso inmediato\nal aprobar"],
             "Oferta = interés de los clientes\n(sin control de tamaño)"),
            ("B", 6.0, "B. Núcleo experto fijo", ["Vacante bajo el objetivo\n(reemplazo de salidas)", "Selección por mayor\ncompetencia inicial", "Entrenamiento estándar\n(3 / 8 meses)", "Certificación\n(umbral 0.55)", "Ingreso si hay cupo\nbajo el objetivo"],
             "Oferta ≈ objetivo fijo\n(no responde a la demanda)"),
            ("C", 10.0, "C. Entrada condicionada", ["Presión de demanda: uso de la capacidad ≥ 80 %\ny demanda no atendida ≥ 5 %\n(media de 3 meses) y margen ≥ 0", "Selección por mayor\ncompetencia inicial (≤3 cupos)", "Entrenamiento estándar\n(3 / 8 meses)", "Certificación\n(umbral 0.55)", "Ingreso solo si las\ncondiciones persisten"],
             "Oferta adaptativa a la presión\nde la demanda y a la competencia")]
    for k, x, tit, pasos, pie in cols:
        ax.text(x, 6.6, tit, ha="center", fontsize=10.5, fontweight="bold", color=COL[k])
        for i, t in enumerate(pasos):
            y = 5.6 - i * 1.05
            caja(ax, x, y, 3.3, 0.8, t, fc="white", ec=COL[k], fs=7.6, lw=1.6)
            if i < 4:
                flecha(ax, x, y - 0.42, x, y - 0.63, "", 0, color=COL[k])
        ax.text(x, 0.35, pie, ha="center", fontsize=8, style="italic", color="#333333")
    ax.text(6.0, -0.45, "Igual en las tres: misma población, elección de proveedor, política de recomendaciones, reglas de salida y orden de eventos.", ha="center", fontsize=8.5, color="#444444")
    guardar(fig, "figura_02_comparacion_arquitecturas")


def fig3():
    fig, ax = plt.subplots(figsize=(8.5, 8.5)); ax.set_xlim(0, 10); ax.set_ylim(0, 12); ax.axis("off")
    pasos = ["1. Necesidades y decisión de compra\n(frecuencia individual; compra creciente con la satisfacción)",
             "2. Elección de proveedor por olas\n(reputación, disponibilidad, espera esperada, continuidad)",
             "3. Servicio: hasta la capacidad; primero la solicitud más antigua;\nespera y abandono según tolerancia",
             "4. Calidad efectiva y satisfacción\n(competencia + estandarización + aprendizaje − penalización por sobrecarga)",
             "5. Reputación y experiencia de los proveedores",
             "6. Abandono de clientes (insatisfacción / solicitud abandonada)",
             "7. Recomendaciones, adopción orgánica y reactivación",
             "8. Ingresos y salida de proveedores\n(falta de clientes, sobrecarga, otras causas)",
             "9. Aprendices: entrenamiento, certificación y admisión\n(regla de la arquitectura A / B / C)",
             "10. Economía de la plataforma y registro de resultados"]
    for i, t in enumerate(pasos):
        y = 11.2 - i * 1.15
        fc = "#FFF2CC" if i == 8 else "#F2F2F2"
        caja(ax, 5, y, 8.6, 0.85, t, fc=fc, fs=8)
        if i < len(pasos) - 1:
            flecha(ax, 5, y - 0.44, 5, y - 0.72, "", 0)
    flecha(ax, 9.4, 0.9, 9.4, 11.1, "", -0.0, color="#888888", ls="--")
    ax.text(9.75, 6.0, "siguiente mes", rotation=90, va="center", fontsize=8, color="#666666")
    guardar(fig, "figura_03_flujo_mensual")


# ------------------------------------------------------------------ Series temporales
def banda(ax, df, y, cx, ylab=None, titulo=None):
    for a in "ABC":
        d = df[(df.arquitectura == a) & (df.complejidad == cx)]
        g = d.groupby("mes")[y]
        m = g.mean(); lo = g.quantile(0.05); hi = g.quantile(0.95)
        ax.plot(m.index, m.values, color=COL[a], lw=1.8, label=LAB[a])
        ax.fill_between(m.index, lo, hi, color=COL[a], alpha=0.15, lw=0)
    ax.set_xlabel("Mes")
    if ylab: ax.set_ylabel(ylab)
    if titulo: ax.set_title(titulo)


def series(sm):
    sm = sm.copy()
    sm["clientes_por_prov"] = sm.clientes / sm.proveedores_activos.clip(lower=1)
    sm["prop_sobrecarga"] = sm.prov_sobrecargados / sm.prov_pre_salida.clip(lower=1)
    sm["no_atendida"] = (sm.cola_pendiente + sm.abandonos) / sm.solicitudes_en_juego.clip(lower=1)
    # Fig 4
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.4), sharey=True)
    for ax, cx in zip(axs, ["baja", "alta"]):
        banda(ax, sm, "proveedores_activos", cx, "Proveedores activos" if cx == "baja" else None, CXN[cx])
    axs[0].legend(frameon=False); fig.tight_layout(); guardar(fig, "figura_04_proveedores_activos")
    # Fig 5
    fig, axs = plt.subplots(2, 2, figsize=(9, 6), sharex=True)
    for j, cx in enumerate(["baja", "alta"]):
        banda(axs[0, j], sm, "clientes_por_prov", cx, "Clientes por proveedor" if j == 0 else None, CXN[cx])
        banda(axs[1, j], sm, "utilizacion", cx, "Uso de la capacidad (servicios / capacidad)" if j == 0 else None)
        axs[1, j].axhline(0.8, color="#999999", ls=":", lw=1)
    axs[0, 0].legend(frameon=False); fig.tight_layout(); guardar(fig, "figura_05_clientes_por_proveedor_y_utilizacion")
    # Fig 7
    fig, axs = plt.subplots(2, 2, figsize=(9, 6), sharex=True)
    for j, cx in enumerate(["baja", "alta"]):
        banda(axs[0, j], sm, "calidad_prom", cx, "Calidad del servicio recibido" if j == 0 else None, CXN[cx])
        sm_l = sm.copy(); sm_l["satisfaccion_prom"] = likert(sm_l["satisfaccion_prom"])
        banda(axs[1, j], sm_l, "satisfaccion_prom", cx, "Satisfacción del cliente (escala 1 a 5)" if j == 0 else None)
    axs[0, 0].legend(frameon=False); fig.tight_layout(); guardar(fig, "figura_07_calidad_y_satisfaccion")
    # Suplementaria S1: sobrecarga, espera, entradas y salidas, margen
    fig, axs = plt.subplots(3, 2, figsize=(9, 8.5), sharex=True)
    for j, cx in enumerate(["baja", "alta"]):
        banda(axs[0, j], sm, "prop_sobrecarga", cx, "Proveedores sobrecargados (carga > 1)" if j == 0 else None, CXN[cx])
        banda(axs[1, j], sm, "espera_prom", cx, "Espera promedio (meses)" if j == 0 else None)
        banda(axs[2, j], sm, "margen_operativo", cx, "Margen operativo mensual (u.m.)" if j == 0 else None)
    axs[0, 0].legend(frameon=False); fig.tight_layout(); guardar(fig, "figura_S1_series_adicionales", SUP)
    fig, axs = plt.subplots(2, 2, figsize=(9, 5.8), sharex=True)
    for j, cx in enumerate(["baja", "alta"]):
        banda(axs[0, j], sm, "ingresos_nuevos_prov", cx, "Ingresos de proveedores por mes" if j == 0 else None, CXN[cx])
        banda(axs[1, j], sm, "salidas_proveedores", cx, "Salidas de proveedores por mes" if j == 0 else None)
    axs[0, 0].legend(frameon=False); fig.tight_layout(); guardar(fig, "figura_S2_ingresos_y_salidas_por_mes", SUP)


def fig6(res):
    fig, axs = plt.subplots(1, 2, figsize=(9.5, 3.8))
    for ax, (m, yl) in zip(axs, [("espera_prom", "Espera promedio (meses)"), ("demanda_no_atendida_mes", "Demanda no atendida en el mes\n(cola + abandonos) / solicitudes en juego")]):
        pos = 0; ticks = []; labs = []
        for cx in ["baja", "alta"]:
            for a in "ABC":
                x = res[(res.arquitectura == a) & (res.complejidad == cx)][m].dropna()
                bp = ax.boxplot(x, positions=[pos], widths=0.6, patch_artist=True, showfliers=False, medianprops=dict(color="black"))
                for b in bp["boxes"]: b.set(facecolor=COL[a], alpha=0.75)
                ticks.append(pos); labs.append(a); pos += 1
            pos += 0.8
        ax.set_xticks(ticks); ax.set_xticklabels(labs); ax.set_ylabel(yl)
        ax.text(1, ax.get_ylim()[1] * 0.97, "Servicio simple", ha="center", fontsize=9, fontweight="bold"); ax.text(5.8, ax.get_ylim()[1] * 0.97, "Servicio complejo", ha="center", fontsize=9, fontweight="bold")
    fig.tight_layout(); guardar(fig, "figura_06_espera_y_demanda_no_atendida")


def fig8(pm, res):
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.6))
    for ax, cx in zip(axs[:2], ["baja", "alta"]):
        for a in "ABC":
            d = pm[(pm.arquitectura == a) & (pm.complejidad == cx)]
            g = d.groupby("mes").ingreso_mes
            ax.plot(g.median().index, g.median().values, color=COL[a], lw=1.8, label=LAB[a])
            ax.fill_between(g.median().index, g.quantile(0.25), g.quantile(0.75), color=COL[a], alpha=0.13, lw=0)
        ax.axhline(320, color="#999999", ls=":", lw=1); ax.set_xlabel("Mes"); ax.set_title(CXN[cx] + " (mediana y rango intercuartílico)")
    axs[0].set_ylabel("Ingreso mensual del proveedor (u.m.)"); axs[0].legend(frameon=False)
    # deserción acumulada por causa (promedio por simulación)
    ax = axs[2]; w = 0.35; pos = 0; ticks = []; labs = []
    for cx in ["baja", "alta"]:
        for a in "ABC":
            d = res[(res.arquitectura == a) & (res.complejidad == cx)]
            v = [d.salidas_subutilizacion.mean(), d.salidas_sobrecarga.mean(), d.salidas_otra.mean()]
            b0 = 0
            for val, c_, lb in zip(v, ["#CC79A7", "#D55E00", "#999999"], ["Falta de clientes", "Sobrecarga", "Otra"]):
                ax.bar(pos, val, bottom=b0, color=c_, width=0.7, label=lb if (cx == "baja" and a == "A") else None); b0 += val
            ticks.append(pos); labs.append(a); pos += 1
        pos += 0.6
    ax.set_xticks(ticks); ax.set_xticklabels(labs); ax.set_ylabel("Salidas de proveedores en 60 meses\n(promedio por simulación)"); ax.legend(frameon=False)
    ax.set_title("Salidas por causa (simple | complejo)")
    fig.tight_layout(); guardar(fig, "figura_08_ingreso_mediano_y_desercion")


# ------------------------------------------------------------------ Proporción de proveedores
def fig9(pr):
    zonas = ["Subutilización", "Equilibrio", "Sobrecarga"]; colz = {"Falta de clientes": "#CC79A7", "Equilibrio": "#009E73", "Sobrecarga": "#D55E00"}
    fig, axs = plt.subplots(2, 3, figsize=(11, 6), sharey=True)
    props = sorted(pr.prop_inicial.unique())
    for i, cx in enumerate(["baja", "alta"]):
        for j, a in enumerate("ABC"):
            ax = axs[i, j]; d = pr[(pr.arquitectura == a) & (pr.complejidad == cx)]
            t = d.groupby("prop_inicial").zona.value_counts(normalize=True).unstack(fill_value=0).reindex(columns=zonas, fill_value=0)
            t = t.rename(columns=ZONA_ES)
            b0 = np.zeros(len(t))
            for z in [ZONA_ES[z_] for z_ in zonas]:
                ax.bar(range(len(t)), t[z].values * 100, bottom=b0, color=colz[z], label=z if (i == 0 and j == 0) else None, width=0.75); b0 += t[z].values * 100
            ax.set_xticks(range(len(t))); ax.set_xticklabels([f"{int(round(p*100))}%" for p in t.index])
            ax.set_title(f"{LAB[a]} · {CXN[cx].split()[-1]}", fontsize=9)
            if j == 0: ax.set_ylabel("% de simulaciones por zona")
            if i == 1: ax.set_xlabel("Proporción inicial de proveedores")
    axs[0, 0].legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.15), ncol=3)
    fig.tight_layout(); guardar(fig, "figura_09_proporcion_y_zonas_de_operacion")


def fig10(pr, cx="alta", nombre="figura_10_proporcion_y_sostenibilidad", carpeta=FIG):
    mets = [("satisfaccion", "Satisfacción del cliente (escala 1 a 5)"), ("ingreso_mediano", "Ingreso mediano del proveedor (u.m./mes)"),
            ("demanda_no_atendida_mes", "Demanda no atendida en el mes"), ("margen_operativo", "Margen operativo acumulado (u.m.)"),
            ("proveedores_activos", "Proveedores activos al final"), ("sostenible_conjunto", "Proporción de simulaciones sostenibles")]
    fig, axs = plt.subplots(2, 3, figsize=(12, 6.2))
    for ax, (m, yl) in zip(axs.ravel(), mets):
        for a in "ABC":
            d = pr[(pr.arquitectura == a) & (pr.complejidad == cx)].copy(); d[m] = d[m].astype(float)
            if m == "satisfaccion": d[m] = likert(d[m])
            g = d.groupby("prop_inicial")[m]
            mu = g.mean(); se = g.std() / np.sqrt(g.count())
            ax.errorbar(mu.index * 100, mu.values, yerr=1.96 * se.values, color=COL[a], marker="o", ms=4, lw=1.6, capsize=2, label=LAB[a])
        ax.set_xscale("log"); ax.set_xticks([1, 2, 5, 10, 20, 30]); ax.set_xticklabels(["1", "2", "5", "10", "20", "30"])
        ax.set_xlabel("Proporción inicial de proveedores (% de la población)"); ax.set_ylabel(yl)
    axs[0, 0].legend(frameon=False); fig.suptitle(CXN[cx] + " (media ± IC 95%)", y=1.0, fontsize=10)
    fig.tight_layout(); guardar(fig, nombre, carpeta)


# ------------------------------------------------------------------ Distribuciones de ingreso
def lorenz(x):
    x = np.sort(np.asarray(x)); c = np.cumsum(x); c = np.insert(c / c[-1], 0, 0)
    return np.linspace(0, 1, len(c)), c


def fig11(pm):
    pm = pm[pm.mes > 48]
    fig, axs = plt.subplots(1, 3, figsize=(12, 3.8))
    for k, cx in enumerate(["baja", "alta"]):
        ax = axs[k]; data = []
        for a in "ABC":
            d = pm[(pm.arquitectura == a) & (pm.complejidad == cx)]
            inc = d.groupby(["semilla", "id_agente"]).ingreso_mes.agg(["mean", "count"]); inc = inc[inc["count"] >= 3]["mean"]
            data.append(inc.values)
        vp = ax.violinplot(data, showmedians=True, widths=0.8)
        for b, a in zip(vp["bodies"], "ABC"): b.set_facecolor(COL[a]); b.set_alpha(0.65)
        ax.axhline(480, color="#999999", ls=":", lw=1); ax.text(3.45, 490, "sostenible", fontsize=7, color="#666", ha="right")
        ax.set_xticks([1, 2, 3]); ax.set_xticklabels(list("ABC")); ax.set_title(CXN[cx]); ax.set_ylabel("Ingreso mensual medio (meses 49-60)" if k == 0 else "")
    ax = axs[2]
    for a in "ABC":
        d = pm[(pm.arquitectura == a) & (pm.complejidad == "alta")]
        inc = d.groupby(["semilla", "id_agente"]).ingreso_mes.agg(["mean", "count"]); inc = inc[inc["count"] >= 3]["mean"].values
        xx, yy = lorenz(inc); gi = 1 - 2 * np.trapezoid(yy, xx)
        ax.plot(xx, yy, color=COL[a], lw=1.8, label=f"{a} (Gini {gi:.2f})")
    ax.plot([0, 1], [0, 1], color="#999999", ls="--", lw=1); ax.set_xlabel("Proporción acumulada de proveedores"); ax.set_ylabel("Proporción acumulada del ingreso")
    ax.set_title("Curva de Lorenz (servicio complejo)"); ax.legend(frameon=False)
    fig.tight_layout(); guardar(fig, "figura_11_distribucion_de_ingresos")


def fig12(res):
    mets = [("satisfaccion", "Satisfacción (escala 1 a 5)"), ("calidad_recibida", "Calidad recibida (índice 0 a 1)"), ("utilizacion", "Uso de la capacidad"),
            ("ingreso_mediano", "Ingreso mediano (u.m./mes)"), ("demanda_no_atendida_mes", "Demanda no atendida"), ("sostenible_conjunto", "Simulaciones sostenibles")]
    fig, axs = plt.subplots(2, 3, figsize=(11, 6))
    for ax, (m, yl) in zip(axs.ravel(), mets):
        for i, cx in enumerate(["baja", "alta"]):
            for j, a in enumerate("ABC"):
                x = res[(res.arquitectura == a) & (res.complejidad == cx)][m].astype(float)
                if m == "satisfaccion": x = likert(x)
                mu = x.mean(); ci = 1.96 * x.std() / np.sqrt(x.size)
                ax.bar(i * 4 + j, mu, yerr=ci, color=COL[a], alpha=0.85 if cx == "alta" else 0.55, capsize=2, width=0.85, hatch="" if cx == "alta" else "//", edgecolor="white")
        ax.set_xticks([1, 5]); ax.set_xticklabels(["Servicio simple", "Servicio complejo"]); ax.set_ylabel(yl)
        if m == "satisfaccion": ax.set_ylim(1, 5)
    from matplotlib.patches import Patch
    axs[0, 0].legend(handles=[Patch(color=COL[a], label=LAB[a]) for a in "ABC"], frameon=False, fontsize=7)
    fig.tight_layout(); guardar(fig, "figura_12_desempeno_por_complejidad")


def sensib(g, se):
    par = list(g.parametro.unique())
    fig, axs = plt.subplots(2, 1, figsize=(10, 9))
    for ax, (m, tit) in zip(axs, [("satisfaccion", "Satisfacción del cliente (escala 1 a 5)"), ("sostenible_conjunto", "Proporción de simulaciones sostenibles")]):
        for a, off in zip("ABC", [-0.25, 0, 0.25]):
            lo = []; hi = []; ba = []
            for p in par:
                d = g[(g.parametro == p) & (g.arquitectura == a)].set_index("nivel")[m]
                if m == "satisfaccion": d = likert(d)
                lo.append(d.get("bajo", np.nan)); hi.append(d.get("alto", np.nan)); ba.append(d.get("base", np.nan))
            y = np.arange(len(par)) + off
            ax.hlines(y, lo, hi, color=COL[a], lw=3, alpha=0.6)
            ax.plot(ba, y, "|", color="black", ms=8)
            ax.plot(lo, y, "o", color=COL[a], ms=4); ax.plot(hi, y, "s", color=COL[a], ms=4, label=LAB[a])
        ax.set_yticks(range(len(par))); ax.set_yticklabels([g[g.parametro == p].nombre_parametro.iloc[0] for p in par], fontsize=7.5); ax.invert_yaxis()
        ax.set_xlabel(tit + " (círculo: nivel bajo; cuadrado: nivel alto; marca negra: base)")
    axs[0].legend(frameon=False, loc="lower left"); fig.tight_layout(); guardar(fig, "figura_S3_sensibilidad_rango", SUP)


def main():
    os.makedirs(FIG, exist_ok=True); os.makedirs(SUP, exist_ok=True)
    fig1(); fig2(); fig3()
    sm = pd.read_csv(os.path.join(CRUD, "exp_principal_sistema_mes.csv"))
    res = pd.read_csv(os.path.join(LIMP, "exp_principal_resumen_limpio.csv"))
    series(sm); fig6(res)
    pm = pd.read_csv(os.path.join(CRUD, "exp_principal_proveedor_mes.csv.gz"))
    fig8(pm, res); fig11(pm); fig12(res)
    pr = pd.read_csv(os.path.join(LIMP, "exp_proporcion_resumen_limpio.csv"))
    fig9(pr); fig10(pr, "alta"); fig10(pr, "baja", "figura_S4_proporcion_y_sostenibilidad_complejidad_baja", SUP)
    gpath = os.path.join(TAB, "sensibilidad_medias.csv")
    if os.path.exists(gpath):
        sensib(pd.read_csv(gpath), None)
    print("figuras listas")


if __name__ == "__main__":
    main()
