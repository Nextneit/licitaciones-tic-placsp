"""Fase 1: deduplicación, filtros de fecha/importe y candidatas temáticas."""
import collections
import csv
import json
import re
import unicodedata
from pathlib import Path

PUB_DATE = "2026-11-24"
LIMIT = 70000.0
NOW = "2026-12-03"
CLOSE_MIN = "2026-11-29"
CLOSE_MAX = "2027-02-24"  # 3 meses desde la publicación (24/11/2026)

KEYWORDS = ["web", "portal", "sede electronica", "software", "aplicacion", "app", "plataforma", "desarrollo",
            "programacion", "inteligencia artificial", "ia", "chatbot", "asistente virtual",
            "machine learning", "analisis de datos", "digitalizacion"]
CPV_PREFIXES = ("72", "48")


def norm(s):
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()


def _kw_regex(k):
    return re.compile(rf"(?<![a-z0-9]){re.escape(k)}(?:s|es)?(?![a-z0-9])")


KW_RE = {k: _kw_regex(k) for k in KEYWORDS}
IA_RE = re.compile(r"(?<![A-Za-z0-9])IA(?![A-Za-z0-9])")  # "IA" solo en mayúsculas


def keyword_hits(text):
    t = norm(text)
    hits = [k for k, rx in KW_RE.items() if k != "ia" and rx.search(t)]
    if IA_RE.search(text or ""):
        hits.append("ia")
    return hits


def is_perfil(medio):
    m = (medio or "").lower()
    return "perfil" in m or "pcpcm" in m


def group_versions(jsonl: Path):
    g = collections.defaultdict(list)
    for line in open(jsonl, encoding="utf-8"):
        r = json.loads(line)
        g[(r["folder_id"], r["organo_id"])].append(r)
    return g


def publication(versions):
    """Fecha del PRIMER DOC_CN (la más temprana entre todas las versiones y medios)."""
    cn = [(a["fecha"], a["medio"]) for v in versions for n in v["avisos"] if n["tipo"] == "DOC_CN"
          for a in n["fechas"] if a["fecha"]]
    if not cn:
        return None
    first = min(d for d, _ in cn)
    perfil = [d for d, m in cn if is_perfil(m)]
    return {"primera": first, "primera_perfil": min(perfil) if perfil else None,
            "todas": sorted({f"{d} ({m})" for d, m in cn})}


def latest(versions):
    vs = sorted(versions, key=lambda v: v["updated"] or "")
    return vs[-1], vs


def pick(vs_desc, getter):
    """Primer valor no vacío recorriendo las versiones de más reciente a más antigua."""
    for v in vs_desc:
        x = getter(v)
        if x:
            return x
    return None


def amount_eval(imp):
    """Evalúa un conjunto de importes. Devuelve (pasa_por_criterio dict)."""
    res = {}
    for k in ("sin_iva", "estimado", "con_iva"):
        v = imp.get(k)
        res[k] = None if v is None else v < LIMIT
    return res


def _has_amount(imp):
    return any((imp or {}).get(k) is not None for k in ("sin_iva", "estimado", "con_iva"))


def _unit_eval(name, imp, inherited=False):
    ev = amount_eval(imp)
    vals = [x for x in ev.values() if x is not None]
    base_missing = ev["sin_iva"] is None
    ok = any(vals)
    frontera = ok and not base_missing and not all(vals)
    motivo = ""
    if ok and base_missing:
        motivo = f"{name}: falta base sin IVA (usar importe del pliego); otros importes < 70.000"
    elif frontera:
        motivo = f"{name}: pasa {[k for k, x in ev.items() if x]} pero no {[k for k, x in ev.items() if x is False]}"
    if inherited and ok:
        motivo = (motivo + "; " if motivo else "") + f"{name}: sin importe propio, se usa el del contrato como cota"
    return {"unidad": name, "importes": imp, "importe_heredado": inherited, "ok": ok, "frontera": frontera,
            "pendiente_pliego": ok and base_missing, "motivo": motivo, "ev": ev}


def evaluate_amounts(proj, lots):
    """Sin lotes: evalúa el contrato. Con lotes: SOLO se evalúan los lotes (un lote sin importe propio hereda
    el del contrato como cota superior)."""
    cimp = proj.get("importes") or {}
    if not lots:
        if not _has_amount(cimp):
            return {"estado": "dudosa", "motivo": "sin importes en el XML", "lotes_eval": [], "frontera": False,
                    "pendiente_pliego": False}
        u = _unit_eval("contrato", cimp)
        return {"estado": "incluible" if u["ok"] else "no_cumple", "frontera": u["frontera"],
                "pendiente_pliego": u["pendiente_pliego"], "motivo": u["motivo"], "lotes_eval": []}
    units = []
    for l in lots:
        imp, inh = (l.get("importes"), False) if _has_amount(l.get("importes")) else (cimp, True)
        if not _has_amount(imp):
            units.append({"unidad": f"lote {l.get('lote_id')}", "importes": imp, "importe_heredado": False, "ok": False,
                          "frontera": False, "pendiente_pliego": False, "motivo": "", "ev": {}, "sin_importe": True})
            continue
        u = _unit_eval(f"lote {l.get('lote_id')}", imp, inh)
        units.append(u)
    for u, l in zip(units, lots):
        u["lote_id"], u["titulo"], u["cpv"] = l.get("lote_id"), l.get("titulo"), l.get("cpv") or []
    ok = [u for u in units if u["ok"]]
    if not ok and all(u.get("sin_importe") for u in units):
        return {"estado": "dudosa", "motivo": "sin importes en el XML", "lotes_eval": units, "frontera": False,
                "pendiente_pliego": False}
    return {"estado": "incluible" if ok else "no_cumple", "lotes_eval": units,
            "frontera": any(u["frontera"] for u in ok), "pendiente_pliego": any(u["pendiente_pliego"] for u in ok),
            "motivo": "; ".join(u["motivo"] for u in ok if u["motivo"])}


def closing_flags(cierre):
    d = cierre.get("fecha")
    if not d:
        return "no consta", "no consta", ""
    estado = "abierta" if d >= NOW else "cerrada"
    anom = []
    if d < CLOSE_MIN:
        anom.append("cierre anterior a 29/11/2026")
    if d > CLOSE_MAX:
        anom.append("cierre posterior a 3 meses")
    return estado, ("anómala" if anom else "normal"), "; ".join(anom)


def stage1(jsonl: Path):
    """Agrupa y aplica fecha + importe. Devuelve lista de expedientes y estadísticas."""
    groups = group_versions(jsonl)
    stats = collections.Counter()
    out = []
    for key, versions in groups.items():
        stats["expedientes_total"] += 1
        pub = publication(versions)
        if not pub:
            continue
        stats["con_DOC_CN"] += 1
        in_any = pub["primera"] == PUB_DATE
        in_perfil = pub["primera_perfil"] == PUB_DATE
        if not (in_any or in_perfil):
            continue
        last, vs = latest(versions)
        desc = list(reversed(vs))
        stats["publicadas_24_11"] += 1
        rec = {
            "folder_id": key[0], "organo_id": key[1], "organo": last["organo"], "entry_id": last["entry_id"],
            "link": last["link"], "fuentes": sorted({v["fuente"] for v in versions}),
            "n_versiones": len(versions), "ultima_actualizacion": last["updated"],
            "estado": last["estado"], "titulo": last["proyecto"].get("titulo"),
            "objeto": last["proyecto"].get("objeto"), "tipo_contrato": last["proyecto"].get("tipo_contrato"),
            "cpv": last["proyecto"].get("cpv") or [], "procedimiento": last["procedimiento"],
            "duracion": last["proyecto"].get("duracion"), "nuts": last["proyecto"].get("nuts"),
            "importes": last["proyecto"].get("importes"),
            "lotes": last["lotes"],
            "cierre": pick(desc, lambda v: v["cierre"] if v["cierre"].get("fecha") else None) or last["cierre"],
            "pcap": pick(desc, lambda v: v["pcap"]) or [], "ppt": pick(desc, lambda v: v["ppt"]) or [],
            "adicionales": pick(desc, lambda v: v["adicionales"]) or [],
            "fecha_publicacion": pub["primera"], "fecha_publicacion_perfil": pub["primera_perfil"],
            "fechas_DOC_CN": pub["todas"],
        }
        flags = []
        if not in_any or not in_perfil:
            flags.append(f"frontera_fecha: primer DOC_CN en cualquier medio={pub['primera']}, "
                         f"en perfil={pub['primera_perfil']}")
        rec["flags_fecha"] = flags
        rec["importe_eval"] = evaluate_amounts(last["proyecto"], last["lotes"])
        rec["abierta_03_12"], rec["cierre_anomalia"], rec["cierre_anomalia_motivo"] = closing_flags(rec["cierre"])
        out.append(rec)
    return out, stats


def all_cpvs(rec):
    s = list(rec["cpv"])
    for l in rec["lotes"]:
        s += l.get("cpv") or []
    return sorted(set(s))


def _theme(cpvs, text):
    cpv_hits = [c for c in cpvs if c.startswith(CPV_PREFIXES)]
    kw = keyword_hits(text)
    return cpv_hits, kw


def stage2(recs):
    """Candidatas temáticas entre las que cumplen fecha e importe. Con lotes, la temática se evalúa por lote
    (un lote sin CPV propio hereda los del contrato y su título)."""
    manual = json.loads(MANUAL.read_text(encoding="utf-8")) if MANUAL.exists() else {}
    cands = []
    for r in recs:
        key = f"{r['folder_id']}|{r['organo_id']}"
        extra = manual.get(key, {}).get("añadir")
        if r["importe_eval"]["estado"] != "incluible" and not extra:
            continue
        cpvs = all_cpvs(r)
        c_hits, c_kw = _theme(r["cpv"], r["titulo"] or "")
        r["cpv_todos"] = cpvs
        if r["lotes"]:
            any_theme = False
            for u in r["importe_eval"]["lotes_eval"]:
                own_cpv, own_kw = _theme(u["cpv"], u.get("titulo") or "")
                if u["cpv"] or own_kw:
                    hits, kw = own_cpv, own_kw
                else:  # lote sin datos propios: hereda los del contrato
                    hits, kw = c_hits, c_kw
                u["tema_ok"] = bool(hits or kw)
                u["activadores"] = [f"CPV:{c}" for c in hits] + [f"KW:{k}" for k in kw]
                any_theme |= u["tema_ok"]
            if not (any_theme or c_hits or c_kw) and not extra:
                continue
            acts = sorted({a for u in r["importe_eval"]["lotes_eval"] for a in u["activadores"]}
                          | {f"CPV:{c}" for c in c_hits} | {f"KW:{k}" for k in c_kw})
            r["activadores"] = acts
        else:
            if not (c_hits or c_kw) and not extra:
                continue
            r["activadores"] = [f"CPV:{c}" for c in c_hits] + [f"KW:{k}" for k in c_kw]
        if extra:
            r["activadores"] = r["activadores"] + [f"REVISIÓN:{extra}"]
        cands.append(r)
    return cands


# ---------------------------------------------------------------- clasificación
MANUAL = Path(__file__).with_name("clasificacion_manual.json")
IA_TERMS = {"ia", "inteligencia artificial", "chatbot", "asistente virtual", "machine learning"}
WEB_TERMS = {"web", "portal", "sede electronica"}
WEB_CPV = ("72413000", "72212224", "72415000", "72416000", "72418000")


def tipos_de(rec, text_hits):
    """Etiquetas web/software/IA y categoría principal (IA > web > software)."""
    t = set()
    kws = {a[3:] for a in rec["activadores"] if a.startswith("KW:")}
    if kws & IA_TERMS:
        t.add("IA")
    if kws & WEB_TERMS or any(c in WEB_CPV for c in rec["cpv_todos"]):
        t.add("web")
    t.add("software")
    principal = "IA" if "IA" in t else ("web" if "web" in t else "software")
    return sorted(t), principal


def classify(cands):
    manual = json.loads(MANUAL.read_text(encoding="utf-8")) if MANUAL.exists() else {}
    for r in cands:
        key = f"{r['folder_id']}|{r['organo_id']}"
        m = manual.get(key)
        if m:
            r["clasificacion"], r["motivo_clasificacion"] = m["decision"], m["motivo"]
            r["confianza"], r["origen_clasificacion"] = m.get("confianza", "alta"), "revisión manual"
            extra = set(m.get("tipos_extra", []))
        else:  # regla por defecto: CPV TIC => incluida; solo palabra clave => descartada
            has_cpv = any(a.startswith("CPV:") for a in r["activadores"])
            r["clasificacion"] = "INCLUIDA" if has_cpv else "DESCARTADA"
            r["motivo_clasificacion"] = ("regla por defecto: CPV TIC (sin revisión manual)" if has_cpv
                                         else "regla por defecto: solo palabra clave, sin CPV TIC (sin revisión manual)")
            r["confianza"], r["origen_clasificacion"] = "baja", "regla por defecto"
            extra = set()
        # Regla de lotes: un MISMO lote debe cumplir a la vez importe y temática (y, si hay revisión manual
        # por lote, estar entre los lotes de temática TIC aceptados).
        if r["lotes"]:
            ok_ids = (m or {}).get("lotes_incluidos")
            ok = [u for u in r["importe_eval"]["lotes_eval"]
                  if u["ok"] and u.get("tema_ok") and (ok_ids is None or str(u["lote_id"]) in map(str, ok_ids))]
            r["lotes_ok"] = ok
            if r["clasificacion"] != "DESCARTADA" and not ok:
                r["clasificacion"] = "DESCARTADA"
                r["motivo_clasificacion"] = ("Ningún lote cumple a la vez importe (< 70.000 €) y temática TIC. "
                                             + r["motivo_clasificacion"])
        else:
            r["lotes_ok"] = []
        tipos, principal = tipos_de(r, None)
        tipos = sorted((set(tipos) | extra) - set((m or {}).get("tipos_quitar", [])))
        if "IA" in extra:
            principal = "IA"
        r["tipos"], r["tipo_principal"] = tipos, principal
    return cands


CSV_COLS = ["expediente", "organo", "titulo", "enlace_placsp", "fecha_publicacion", "estado", "clasificacion",
            "motivo_clasificacion", "confianza", "tipos", "tipo_principal", "activadores", "cpv", "procedimiento",
            "base_sin_iva", "valor_estimado", "con_iva", "frontera", "motivo_frontera", "lotes_que_cumplen",
            "importe_pendiente_pliego", "duracion", "nuts", "cierre_fecha", "cierre_hora", "abierta_03_12_2026",
            "cierre_anomalo", "motivo_cierre_anomalo", "n_versiones", "fuentes", "flags_fecha", "url_pcap",
            "url_ppt", "urls_adicionales"]


def to_row(r):
    ie, imp = r["importe_eval"], r["importes"] or {}
    lotes_ok = r.get("lotes_ok") or []
    if r["lotes"]:
        frontera_imp = any(u["frontera"] for u in lotes_ok)
        motivos_imp = [u["motivo"] for u in lotes_ok if u["motivo"]]
        pend = any(u["pendiente_pliego"] for u in lotes_ok)
    else:
        frontera_imp, motivos_imp, pend = ie["frontera"], ([ie["motivo"]] if ie["motivo"] else []), ie.get("pendiente_pliego")
    frontera = frontera_imp or bool(r["flags_fecha"])
    motivos = motivos_imp + r["flags_fecha"]
    return {
        "expediente": r["folder_id"], "organo": r["organo"], "titulo": r["titulo"], "enlace_placsp": r["link"],
        "fecha_publicacion": r["fecha_publicacion"], "estado": r["estado"], "clasificacion": r["clasificacion"],
        "motivo_clasificacion": r["motivo_clasificacion"], "confianza": r["confianza"],
        "tipos": "|".join(r["tipos"]), "tipo_principal": r["tipo_principal"],
        "activadores": "|".join(r["activadores"]), "cpv": "|".join(r["cpv_todos"]),
        "procedimiento": r["procedimiento"] or "no consta",
        "base_sin_iva": imp.get("sin_iva") if imp.get("sin_iva") is not None else "no consta",
        "valor_estimado": imp.get("estimado") if imp.get("estimado") is not None else "no consta",
        "con_iva": imp.get("con_iva") if imp.get("con_iva") is not None else "no consta",
        "frontera": "sí" if frontera else "no", "motivo_frontera": " | ".join(motivos),
        "lotes_que_cumplen": ("|".join(f"lote {u['lote_id']}" for u in lotes_ok)
                              if r["clasificacion"] != "DESCARTADA" else ""),
        "importe_pendiente_pliego": "sí" if pend else "no",
        "duracion": r["duracion"] or "no consta", "nuts": r.get("nuts") or "no consta",
        "cierre_fecha": r["cierre"].get("fecha") or "no consta", "cierre_hora": r["cierre"].get("hora") or "no consta",
        "abierta_03_12_2026": r["abierta_03_12"], "cierre_anomalo": r["cierre_anomalia"],
        "motivo_cierre_anomalo": r["cierre_anomalia_motivo"], "n_versiones": r["n_versiones"],
        "fuentes": "|".join(r["fuentes"]), "flags_fecha": " | ".join(r["flags_fecha"]),
        "url_pcap": "|".join(d["uri"] for d in r["pcap"] if d["uri"]) or "no consta",
        "url_ppt": "|".join(d["uri"] for d in r["ppt"] if d["uri"]) or "no consta",
        "urls_adicionales": "|".join(d["uri"] for d in r["adicionales"] if d["uri"]) or "no consta",
    }


def write_csv(cands, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLS)
        w.writeheader()
        for r in cands:
            w.writerow(to_row(r))
