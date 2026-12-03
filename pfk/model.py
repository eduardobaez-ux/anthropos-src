"""Evaluación antropométrica: datos, réplicas y resultados calculados."""
from __future__ import annotations

import datetime as dt
import hashlib
from dataclasses import dataclass, field

from . import engine as E
from .variables import ALL_KEYS, VAR, tol_of


def _num(v):
    try:
        f = float(str(v).replace(",", "."))
        return f if f > 0 else None
    except (TypeError, ValueError):
        return None


@dataclass
class Options:
    tol_level: str = "n2"        # n1 | n2  (tolerancias ISAK)
    adjust: bool = False         # ajustar las 5 masas al peso bruto
    conv: str = "siri"           # siri | brozek
    sup: str = "cres"            # sitio «suprailíaco» de Yuhasz/Faulkner
    pop: str = "deportista"      # deportista | general | infantil
    ethnicity: str = ""          # Lee et al.


@dataclass
class Evaluation:
    name: str = ""
    sex: str = ""                # "M" | "F"
    date: dt.date | None = None
    birth: dt.date | None = None
    age_cell: float | None = None
    activity: str = ""
    evaluator: str = ""
    isak_level: str = ""
    equipment: list = field(default_factory=list)
    M: dict = field(default_factory=dict)   # clave -> [m1, m2, m3]
    source: str = ""
    notes: str = ""
    warnings: list = field(default_factory=list)
    date_cell: dt.date | None = None
    protocol: str = ""           # id del protocolo de medición ("" = PFK completa / inferido)
    uid: str = ""
    # niños y jóvenes: tallas de los padres biológicos (cm) y si fueron medidas o informadas
    talla_madre: float | None = None
    talla_padre: float | None = None
    origen_madre: str = ""       # «medida» | «informada»
    origen_padre: str = ""
    # clasificación libre (posición, nivel competitivo, categoría, campos propios); la disciplina va en activity
    clas: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.uid:
            # mismo id que versiones anteriores para archivos importados; único para los creados en la app
            base = f"{self.name}|{self.date}|{self.source}" + ("" if self.source else f"|{dt.datetime.now().isoformat()}")
            self.uid = hashlib.sha1(base.encode()).hexdigest()[:10]

    # ------------------------------------------------------------ derivados
    @property
    def age(self):
        a = E.age_of(self.birth, self.date)
        return a if a is not None else self.age_cell

    @property
    def V(self):
        return {k: E.final_value(self.M.get(k)) for k in ALL_KEYS}

    @property
    def id(self):
        return self.uid

    @property
    def label(self):
        return self.date.strftime("%d-%m-%Y") if self.date else (self.source or "sin fecha")

    def replicates(self, tol_level="n2"):
        return {k: E.replicate(self.M.get(k) or [], tol_of(k, tol_level)) for k in ALL_KEYS}

    # ------------------------------------------------------------ control de calidad
    def validate(self):
        """Marca valores implausibles (|z Phantom| > 4) y ausencias que bloquean cálculos."""
        def warn(msg):
            if msg not in self.warnings:
                self.warnings.append(msg)

        ph = E.phantom(self.V)
        if ph["ok"]:
            for r in ph["rows"]:
                if abs(r["z"]) > 4 and VAR[r["key"]].group != "pl":
                    warn(
                        f"{r['name']}: {r['v']:.1f} {r['unit']} da z Phantom = {r['z']:.1f}; "
                        "valor poco plausible, revisa si está bien anotado.")
        if not self.sex:
            warn("Falta el sexo: no se calculan Kerr ni las ecuaciones.")
        # solo se avisa de los análisis que el protocolo promete
        from . import protocols as PR
        prot = PR.get(self.protocol) if self.protocol else None
        measured = {k for k, v in self.V.items() if v is not None}
        wanted = prot.analyses() if prot else ["kerr"]
        for aid in wanted:
            a = PR.ANALYSIS[aid]
            if a.section not in ("kerr", "soma"):
                continue
            miss = [k for k in a.needs if k not in measured]
            if miss:
                warn(f"{a.name} incompleto; faltan: " + ", ".join(VAR[k].name.lower() for k in miss) + ".")

    @property
    def measured(self):
        return [k for k, v in self.V.items() if v is not None]

    def protocol_obj(self):
        """Protocolo declarado o, si no hay, el integrado más pequeño que cubre lo medido."""
        from . import protocols as PR
        return (PR.get(self.protocol) if self.protocol else None) or PR.infer(self.measured)

    # ------------------------------------------------------------ cálculo
    def compute(self, opt: Options | None = None):
        opt = opt or Options()
        V = self.V
        K = E.kerr(V, self.sex, self.age, ajustar=opt.adjust)
        S = E.somatotype(V)
        P = E.phantom(V)
        I = E.indices(V, K, S)
        Q = E.two_comp(V, self.sex, self.age, pop=opt.pop, sup=opt.sup, conv=opt.conv)
        L = E.lee_smm(V, self.sex, self.age, opt.ethnicity)
        F = E.four_comp(V, self.sex, opt.sup)
        return {"V": V, "K": K, "S": S, "P": P, "I": I, "Q": Q, "L": L, "F": F,
                "R": self.replicates(opt.tol_level)}

    # ------------------------------------------------------------ serialización
    def to_dict(self):
        return {"app": "pfk-python", "version": 1, "name": self.name, "sex": self.sex,
                "date": self.date.isoformat() if self.date else None,
                "birth": self.birth.isoformat() if self.birth else None,
                "age_cell": self.age_cell, "activity": self.activity, "evaluator": self.evaluator,
                "isak_level": self.isak_level, "equipment": self.equipment, "M": self.M,
                "source": self.source, "notes": self.notes, "warnings": self.warnings,
                "date_cell": self.date_cell.isoformat() if self.date_cell else None,
                "protocol": self.protocol, "uid": self.uid,
                "talla_madre": self.talla_madre, "talla_padre": self.talla_padre,
                "origen_madre": self.origen_madre, "origen_padre": self.origen_padre,
                "clasificacion": {k: v for k, v in (self.clas or {}).items() if str(v or "").strip()}}

    @classmethod
    def from_dict(cls, o):
        if "M" not in o:
            raise ValueError("el JSON no contiene medidas (clave «M»)")
        # compatibilidad con el JSON de la calculadora HTML
        info = o.get("info") or {}
        d = lambda s: dt.date.fromisoformat(s) if s else None  # noqa: E731
        ev = cls(
            name=o.get("name") or info.get("iNombre", ""),
            sex=o.get("sex") or info.get("iSexo", ""),
            date=d(o.get("date") or info.get("iFecha")),
            birth=d(o.get("birth") or info.get("iNac")),
            age_cell=o.get("age_cell") or (float(info["iEdad"]) if info.get("iEdad") else None),
            activity=o.get("activity") or info.get("iAct", ""),
            evaluator=o.get("evaluator") or info.get("iEval", ""),
            isak_level=o.get("isak_level") or info.get("iNivel", ""),
            equipment=o.get("equipment") or ([info["iEquipo"]] if info.get("iEquipo") else []),
            M={k: (list(v) + [None] * 3)[:3] for k, v in o["M"].items() if k in VAR},
            source=o.get("source", "") or o.get("src", ""), notes=o.get("notes", ""),
            date_cell=d(o.get("date_cell")), protocol=o.get("protocol") or info.get("iProt", ""),
            uid=o.get("uid") or o.get("id", ""), warnings=list(o.get("warnings") or o.get("warn") or []),
            talla_madre=_num(o.get("talla_madre", info.get("iTMadre"))),
            talla_padre=_num(o.get("talla_padre", info.get("iTPadre"))),
            origen_madre=o.get("origen_madre") or info.get("iTMadreO", ""),
            origen_padre=o.get("origen_padre") or info.get("iTPadreO", ""),
            clas={str(k): str(v).strip() for k, v in (o.get("clasificacion") or info.get("clas") or {}).items()
                  if str(v or "").strip()})
        ev.validate()
        return ev
