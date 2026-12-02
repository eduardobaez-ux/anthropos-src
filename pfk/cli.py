"""Línea de comandos.

  python -m pfk.cli importar "ATLETA SEGUIMIENTO"          # PFK de una carpeta → base local
  python -m pfk.cli informe "ATLETA SEGUIMIENTO" -o informes/ [--pdf] [--graficos]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from . import charts as C
from . import engine as E
from . import report as RP
from . import store
from .io_pfk import read_any, read_folder
from .model import Options
from .tracking import DEFAULT_PANEL, build_tracking


def _load(paths):
    evs, errs = [], []
    for p in map(Path, paths):
        if p.is_dir():
            a, b = read_folder(p)
            evs += a
            errs += b
        else:
            evs.append(read_any(p))
    for e in errs:
        print("  ✖", e)
    return evs


def cmd_importar(a):
    for ev in _load(a.rutas):
        p = store.save(ev)
        print(f"  ✔ {ev.name} · {ev.label} → {p.name}")
        for w in ev.warnings:
            print(f"     ! {w}")


def _reliability(evs, tol_level, sin_cmd=False):
    """Estudio test-retest del evaluador de la última evaluación (datos/evaluadores.json)."""
    from . import reliability as RL
    ev = store.find_evaluator(store.load_evaluators(), next((e.evaluator for e in reversed(evs) if e.evaluator), ""))
    cmd_on = not sin_cmd and (ev.get("cmd", True) if ev else True)
    st_ = store.active_study(ev)
    if not (st_ and cmd_on):
        return None, cmd_on
    res = RL.analyze(st_, tol_level=tol_level)
    return dict(res, label=RL.summary_label(ev, st_, res)), cmd_on


def cmd_informe(a):
    evs = _load(a.rutas)
    out = Path(a.salida)
    out.mkdir(parents=True, exist_ok=True)
    opt = Options(tol_level=a.tolerancia)
    groups = {}
    for e in evs:
        groups.setdefault(store.athlete_key(e.name), []).append(e)
    for key, g in groups.items():
        g.sort(key=lambda e: e.date)
        slug = key.replace(" ", "_")
        if len(g) >= 2:
            rel, cmd_on = _reliability(g, a.tolerancia, a.sin_cmd)
            T = build_tracking(g, opt, reliability=rel, cmd_on=cmd_on)
            html = RP.comparative_report(T, opt)
            f = out / f"seguimiento_{slug}.html"
            f.write_text(html, encoding="utf-8")
            print(f"  ✔ {f}")
            if a.pdf:
                print(f"  ✔ {RP.html_to_pdf(html, f.with_suffix('.pdf'))}")
            if a.graficos:
                gd = out / f"graficos_{slug}"
                gd.mkdir(exist_ok=True)
                cols = C.date_ramp(len(T.evals))
                pts = [dict(E.somatotype(e.V), label=e.label, color=c) for e, c in zip(T.evals, cols)
                       if E.somatotype(e.V)["ok"]]
                figs = {"seguimiento": C.tracking_panels(T, DEFAULT_PANEL), "composicion": C.composition_stack(T),
                        "pliegues": C.skinfold_dumbbell(T), "somatocarta": C.somatochart(pts),
                        "somatocarta_detalle": C.somatochart(pts, zoom=True),
                        "phantom": C.phantom_profile([(e.label, c, E.phantom(e.V)["rows"]) for e, c in zip(T.evals, cols)])}
                C.export_many(figs, gd)
                print(f"  ✔ gráficos en {gd}")
        for e in g:
            html = RP.individual_report(e, opt)
            f = out / f"evaluacion_{slug}_{e.date}.html"
            f.write_text(html, encoding="utf-8")
            print(f"  ✔ {f}")
            if a.pdf:
                RP.html_to_pdf(html, f.with_suffix(".pdf"))


def main():
    ap = argparse.ArgumentParser(prog="pfk", description="Anthropos")
    sp = ap.add_subparsers(required=True)
    p = sp.add_parser("importar", help="importar PFK (.xlsx) o JSON a la base local")
    p.add_argument("rutas", nargs="+")
    p.set_defaults(f=cmd_importar)
    p = sp.add_parser("informe", help="generar informes (HTML, PDF, gráficos)")
    p.add_argument("rutas", nargs="+")
    p.add_argument("-o", "--salida", default="informes")
    p.add_argument("--pdf", action="store_true")
    p.add_argument("--graficos", action="store_true", help="exportar cada gráfico en SVG, PNG y PDF")
    p.add_argument("--tolerancia", default="n2", choices=["n1", "n2"])
    p.add_argument("--sin-cmd", action="store_true", help="no interpretar los cambios con el cambio mínimo detectable")
    p.set_defaults(f=cmd_informe)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
