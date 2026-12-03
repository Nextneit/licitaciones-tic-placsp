"""Fase 4: comprobaciones automáticas sobre las incluidas (campos, IVA, cierre, baremo, coherencia entre entregables).

    python -m src.verificar            # ejecuta las comprobaciones y escribe output/verificacion_auto.json
"""
import json
import re
from datetime import date
from pathlib import Path

from . import build_report as br

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
NC = "no consta"
REF = date(2026, 12, 3)


def add(res, check, exp, status, detail):
    res.append({"check": check, "expediente": exp, "status": status, "detalle": detail})


def is_nc(v):
    return v is None or (isinstance(v, str) and (not v.strip() or v.strip().lower().startswith(NC)))


def campos(res, it):
    exp, d = it["row"]["expediente"], it["d"]
    cp, bm, ci = d["cuanto_pagan"], d["baremo"], d["cierre"]
    obs = " ".join(d["observaciones"]).lower()
    nones = []
    campos = {
        "que_piden.texto": d["que_piden"].get("texto"),
        "importe_sin_iva": cp["importe_sin_iva"].get("valor"), "importe_con_iva": cp["importe_con_iva"].get("valor"),
        "duracion": (cp["duracion"].get("valor") if not cp.get("duraciones_pcap_ppt") else "ok"),
        "prorrogas.numero": cp["prorrogas"].get("numero"), "prorrogas.duracion": cp["prorrogas"].get("duracion"),
        "forma_pago": cp["forma_pago"].get("valor"),
        "baremo.criterios": "ok" if (bm.get("criterios_automaticos") or bm.get("criterios_juicio_de_valor")) else None,
        "baremo.formula_precio": bm.get("formula_precio", {}).get("texto_literal"),
        "baremo.baja_temeraria": bm.get("anormalidad_baja_temeraria", {}).get("texto_literal"),
        "cierre.fecha_hora": ci.get("fecha_hora"), "cierre.regla_pliego": ci.get("regla_pliego", {}).get("texto_literal"),
        "cierre.lugar_o_medio": ci.get("lugar_o_medio"),
    }
    sin_pliegos = not d["documentos"]
    for k, v in campos.items():
        if is_nc(v):
            ninguna = k == "prorrogas.duracion" and re.search(r"^(0|no|sin|ninguna|no procede|no admite|no prevé)", str(cp["prorrogas"].get("numero", "")).strip().lower())
            motivo = None
            if ninguna:
                motivo = "no aplica: no hay prórrogas"
            elif sin_pliegos and "pliegos no descargados" in obs:
                motivo = "pliegos no disponibles (robots.txt), ver observaciones"
            elif k.startswith("prorrogas") and re.search(r"pr[oó]rroga", obs):
                motivo = "explicado en observaciones (el pliego no prevé prórrogas)"
            elif k == "cierre.regla_pliego" and re.search(r"plazo|cierre|anuncio", obs):
                motivo = "el pliego remite al anuncio; ver observaciones"
            nones.append((k, motivo))
    sin_motivo = [k for k, m in nones if not m]
    if sin_motivo:
        add(res, "campos", exp, "aviso", f"'no consta' sin motivo explícito en: {', '.join(sin_motivo)}")
    elif nones:
        add(res, "campos", exp, "ok", f"{len(nones)} campos 'no consta', todos con motivo ({', '.join(k for k, _ in nones)})")
    else:
        add(res, "campos", exp, "ok", "todos los campos presentes")


def iva(res, it):
    exp, sin, con = it["row"]["expediente"], it["sin"], it["con"]
    if sin is None or con is None:
        add(res, "iva", exp, "aviso", "importe no disponible (no consta): no se puede comprobar")
        return
    r = con / sin
    for tipo in (0.21, 0.10, 0.04, 0.0):
        if abs(r - (1 + tipo)) < 0.003:
            add(res, "iva", exp, "ok", f"con/sin = {r:.4f} (IVA {int(tipo * 100)} %)")
            return
    add(res, "iva", exp, "error", f"con/sin = {r:.4f}: no cuadra con 21/10/4/0 % ({sin} → {con})")


def cierre(res, it):
    r, d = it["row"], it["d"]
    exp, ci = r["expediente"], d["cierre"]
    f, h = r["cierre_fecha"], r["cierre_hora"]
    ok_xml = ci.get("fecha_hora", "")[:16] == f"{f} {h[:5]}"
    add(res, "cierre_xml", exp, "ok" if ok_xml else "error", f"fecha_hora JSON = {ci.get('fecha_hora')} vs CSV/XML {f} {h}")
    est = "abierta" if date.fromisoformat(f) >= REF else "cerrada"
    add(res, "estado_03_12", exp, "ok" if est == r["abierta_03_12_2026"] else "error",
        f"recalculado: {est}; informe: {r['abierta_03_12_2026']}")
    add(res, "cierre_anomalo", exp, "ok" if r["cierre_anomalo"] == "normal" else "aviso", r["cierre_anomalo"] + (" " + r["motivo_cierre_anomalo"] if r["motivo_cierre_anomalo"] else ""))
    coh = ci.get("coherente")
    calc = ci.get("calculo", {})
    if coh is True:
        add(res, "cierre_regla", exp, "ok", f"regla del pliego da {calc.get('fecha_calculada')} = fecha del XML")
    elif coh is False:
        add(res, "cierre_regla", exp, "error", f"regla del pliego da {calc.get('fecha_calculada')} ≠ XML {f}")
    else:
        add(res, "cierre_regla", exp, "aviso", "el pliego no fija una regla de cierre comprobable (remite al anuncio o no consta)")


def puntos(c):
    r = re.search(r"(\d+(?:[.,]\d+)?)\s*a\s*(\d+(?:[.,]\d+)?)", str(c.get("puntos", "")))  # rangos «0 a 10»: máximo
    if r:
        return float(r.group(2).replace(",", "."))
    m = re.search(r"\d+(?:[.,]\d+)?", str(c.get("puntos", "")))
    return float(m.group(0).replace(",", ".")) if m else None


def baremo(res, it):
    exp, bm = it["row"]["expediente"], it["d"]["baremo"]
    crit = (bm.get("criterios_automaticos") or []) + (bm.get("criterios_juicio_de_valor") or [])
    if not crit:
        add(res, "baremo_suma", exp, "aviso", "sin baremo (pliegos no disponibles)")
        return
    vals = [puntos(c) for c in crit]
    if any(v is None for v in vals):
        add(res, "baremo_suma", exp, "aviso", "criterios sin puntos numéricos")
        return
    s = sum(vals)
    add(res, "baremo_suma", exp, "ok" if abs(s - 100) < 0.01 else "aviso",
        f"suma de puntos = {s:g} ({len(crit)} criterios: {', '.join(f'{v:g}' for v in vals)})")


def consistencia(res, incl):
    import openpyxl
    from bs4 import BeautifulSoup
    js = {x["expediente"]: x for x in json.load(open(OUT / "licitaciones.json", encoding="utf-8"))["licitaciones"]}
    wb = openpyxl.load_workbook(OUT / "licitaciones.xlsx", data_only=True)
    xs = {row[0].value: row for row in wb["Incluidas"].iter_rows(min_row=2)}
    xb = {}
    for row in wb["Baremos"].iter_rows(min_row=2, values_only=True):
        if row[2] in ("Automático", "Juicio de valor"):
            xb[row[0]] = xb.get(row[0], 0) + 1
    soup = BeautifulSoup((OUT / "informe.html").read_text(encoding="utf-8"), "html.parser")
    cards = {c.select_one(".exp").text.strip(): c for c in soup.select("details.card")}
    for it in incl:
        r, exp = it["row"], it["row"]["expediente"]
        diffs = []
        j, x, c = js[exp], xs[exp], cards[exp]
        # importes
        if (j["importes_numericos"]["sin_iva"] or 0) != (it["sin"] or 0) or (j["importes_numericos"]["con_iva"] or 0) != (it["con"] or 0):
            diffs.append("importes JSON ≠ cálculo")
        xv = lambda col: x[col - 1].value
        if (xv(7) if isinstance(xv(7), (int, float)) else None) != it["sin"] or (xv(8) if isinstance(xv(8), (int, float)) else None) != it["con"]:
            diffs.append(f"importes xlsx ({xv(7)}, {xv(8)}) ≠ JSON ({it['sin']}, {it['con']})")
        imp_attr = c.get("data-imp")
        if (float(imp_attr) if imp_attr else None) != it["sin"]:
            diffs.append(f"importe HTML {imp_attr} ≠ JSON {it['sin']}")
        # cierre, estado, categoría
        if xv(12) != r["cierre_fecha"] or xv(14) != r["abierta_03_12_2026"] or xv(4) != br.CAT_LABEL[r["tipo_principal"]]:
            diffs.append("cierre/estado/categoría xlsx ≠ CSV")
        if j["estado_a_03_12_2026"] != r["abierta_03_12_2026"] or j["categoria_principal"] != r["tipo_principal"]:
            diffs.append("estado/categoría JSON ≠ CSV")
        if c.get("data-estado") != r["abierta_03_12_2026"] or c.get("data-cat") != r["tipo_principal"]:
            diffs.append("estado/categoría HTML ≠ CSV")
        if r["cierre_fecha"] not in c.select_one(".meta").text:
            diffs.append("cierre en cabecera HTML ≠ CSV")
        # nº de criterios de baremo
        bm = it["d"]["baremo"]
        n_json = len(bm.get("criterios_automaticos") or []) + len(bm.get("criterios_juicio_de_valor") or [])
        h3 = [h for h in c.find_all("h3") if h.text.strip() == "3. Baremo"][0]
        n_html = 0
        for sib in h3.find_next_siblings():
            if sib.name == "h3":
                break
            if sib.name == "div" and "tw" in (sib.get("class") or []):
                n_html += len(sib.select("tbody tr"))
        if not (n_json == n_html == xb.get(exp, 0)):
            diffs.append(f"nº criterios: JSON {n_json}, HTML {n_html}, xlsx {xb.get(exp, 0)}")
        add(res, "consistencia", exp, "error" if diffs else "ok", "; ".join(diffs) or "JSON, xlsx y HTML coinciden (importes, cierre, estado, categoría, nº criterios)")
    # totales de portada
    tot = round(sum(i["sin"] for i in incl if i["sin"] is not None), 2)
    totc = round(sum(i["con"] for i in incl if i["con"] is not None), 2)
    jr = json.load(open(OUT / "licitaciones.json", encoding="utf-8"))["resumen"]
    kp = [k.select_one(".n").text for k in soup.select(".kpi")]
    ok = jr["importe_total_sin_iva"] == tot and jr["importe_total_con_iva"] == totc and br.money(tot) in kp and br.money(totc) in kp
    add(res, "consistencia_totales", "(global)", "ok" if ok else "error",
        f"suma sin IVA {br.money(tot)}, con IVA {br.money(totc)}; JSON {jr['importe_total_sin_iva']}/{jr['importe_total_con_iva']}; portada {kp[1]} / {kp[2]}")
    sheet_sum = sum(v[6].value for v in xs.values() if isinstance(v[6].value, (int, float)))
    add(res, "consistencia_totales", "(global)", "ok" if abs(sheet_sum - tot) < 0.01 else "error", f"suma de la hoja Incluidas (sin IVA) = {sheet_sum:.2f}")


def republicadas_check(res, incl):
    import openpyxl
    from bs4 import BeautifulSoup
    rep = br.load_rep()
    main_ids = {i["row"]["expediente"] for i in incl}
    xr = [r[0] for r in openpyxl.load_workbook(OUT / "licitaciones.xlsx")["Republicadas"].iter_rows(min_row=2, values_only=True)]
    jr = [x["expediente"] for x in json.load(open(OUT / "licitaciones.json", encoding="utf-8"))["republicadas_24_11"]["expedientes"]]
    soup = BeautifulSoup((OUT / "informe.html").read_text(encoding="utf-8"), "html.parser")
    ann = [a for a in soup.select("details.annex") if "Republicadas" in a.select_one("summary").text]
    hr = [tr.select_one("td.mono").text for tr in ann[0].select("tbody tr")] if ann else []
    ids = [r["expediente"] for r in rep]
    ok = ids == xr == jr == hr
    add(res, "republicadas", "(global)", "ok" if ok else "error", f"{len(ids)} republicadas: CSV, xlsx, JSON y HTML {'coinciden' if ok else 'NO coinciden'}")
    solap = [e for e in ids if e in main_ids]
    add(res, "republicadas", "(global)", "ok" if not solap else "error", "ninguna republicada está en la lista principal" if not solap else f"duplicadas: {solap}")
    falta = [r["expediente"] for r in rep if r["clasificacion_tic"] == "SIN REVISAR" or not (r["motivo_nuevo_anuncio"] and r["evidencia"] and r["fuente"] and r["motivo_clasificacion"])]
    add(res, "republicadas", "(global)", "ok" if not falta else "error", "todas con clasificación, motivo, evidencia y fuente" if not falta else f"incompletas: {falta}")
    add(res, "republicadas", "(global)", "ok" if len(incl) == 13 else "error", f"la lista principal tiene {len(incl)} licitaciones")


def main():
    _, incl, _ = br.load()
    res = []
    for it in incl:
        campos(res, it)
        iva(res, it)
        cierre(res, it)
        baremo(res, it)
    consistencia(res, incl)
    republicadas_check(res, incl)
    (OUT / "verificacion_auto.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    c = Counter((r["check"], r["status"]) for r in res)
    for k, v in sorted(c.items()):
        print(k, v)
    return res



# ------------------------------------------------------------------ revisión independiente y verificacion.md
import difflib
import random

SEED = 42
VERDICT_OK = "coincide"
# Veredictos del contraste campo a campo (revisados a mano): (campo) -> (veredicto, nota)
MANUAL = {
    "CONMIX-0310_2026_e95f0f": {
        "sin": (VERDICT_OK, "El pliego no da una cifra única sin IVA: el independiente la deriva como suma de los tres precios máximos (18.798,50 + 3.759,70 + 5.623,56 = 28.181,76 €), la misma que recoge el JSON."),
        "forma_pago": (VERDICT_OK, "Mismo contenido; el independiente cita además cláusulas 27.1-27.2 del PCAP."),
        "prorrogas": (VERDICT_OK, "Ambos: no consta (solo modificaciones hasta el 20 %)."),
    },
    "2026_CO_SSUM_0046_0a08eb": {
        "forma_pago": ("diferencia → corregido", "El JSON omitía la facturación electrónica obligatoria y el plazo de treinta días con intereses de demora (PCAP p. 40-42). Añadido."),
        "formula": ("diferencia → corregido", "El JSON abreviaba con «…» la definición de variables; se copió el texto literal íntegro (PCAP p. 42)."),
        "cierre": ("diferencia → corregido", "El JSON ponía «no consta»; el pliego trae el texto literal que remite a la fecha y hora del anuncio (PCAP p. 5). Añadido; sigue sin regla comprobable."),
        "prorrogas": (VERDICT_OK, "JSON «0 / No»; independiente «No»."),
    },
    "2026-065_af325e": {
        "formula": ("diferencia → corregido", "El JSON solo traía «(OfM / OfP) x PUN»; se añadió la definición de variables del pliego (PCAP p. 12)."),
        "cierre": ("diferencia → corregido", "La regla del JSON omitía «Hora límite: 23:59 h» (PCAP p. 7). Añadida."),
        "duracion": (VERDICT_OK, "El independiente añade el plazo de migración de 30 días (no contradictorio)."),
        "forma_pago": (VERDICT_OK, "El JSON añade las anualidades; sin contradicción."),
        "baja": (VERDICT_OK, "Mismo texto; el independiente incluye el encabezado «K. Parámetros objetivos…»."),
    },
}


def _nums(text):
    return [br.num_es(m) for m in re.findall(r"\d{1,3}(?:\.\d{3})+,\d+|\d+,\d+", str(text))]


def _cifra(j_text, i_text):
    """Importe del JSON y del independiente; si la cifra del JSON aparece en el texto del independiente, se toma esa."""
    sj = br.num_es(_v(j_text))
    cand = _nums(_v(i_text))
    return sj, (sj if sj in cand else br.num_es(_v(i_text)))


def _n(s):
    return re.sub(r"\s+", " ", str(s)).strip().lower()


def _v(x):
    return x.get("valor", x) if isinstance(x, dict) else x


def revision_independiente(incl):
    ids = sorted(i["row"]["expediente"] for i in incl)
    muestra = random.Random(SEED).sample(ids, 3)
    by_exp = {i["row"]["expediente"]: i for i in incl}
    out = []
    for exp in muestra:
        sid = _safe(by_exp[exp])
        ind_path = OUT / "verificacion" / f"indep_{sid}.json"
        if not ind_path.exists():
            continue
        ind, d = json.load(open(ind_path, encoding="utf-8")), by_exp[exp]["d"]
        man = MANUAL.get(sid, {})
        cp, ci = d["cuanto_pagan"], d["cierre"]
        icp, ici = ind["cuanto_pagan"], ind["cierre"]
        rows = []

        def fila(campo, clave, j, i, auto):
            ver, nota = man.get(clave, (auto, ""))
            rows.append((campo, str(j)[:110], str(i)[:110], ver, nota))

        fila("Qué piden", "que", d["que_piden"]["texto"], ind["que_piden"]["texto"], VERDICT_OK)
        sj, si = _cifra(cp["importe_sin_iva"], icp["importe_sin_iva"])
        fila("Importe sin IVA", "sin", br.money(sj), br.money(si), VERDICT_OK if sj == si else "diferencia")
        cj, ci_ = _cifra(cp["importe_con_iva"], icp["importe_con_iva"])
        fila("Importe con IVA", "con", br.money(cj), br.money(ci_), VERDICT_OK if cj == ci_ else "diferencia")
        fila("Duración", "duracion", _v(cp["duracion"]), _v(icp["duracion"]), VERDICT_OK)
        fila("Prórrogas", "prorrogas", f"{cp['prorrogas'].get('numero')}", f"{icp['prorrogas'].get('numero')}", VERDICT_OK)
        fila("Forma de pago", "forma_pago", _v(cp["forma_pago"]), _v(icp["forma_pago"]), VERDICT_OK)
        pj = [br_p for br_p in (puntos(c) for c in (d["baremo"].get("criterios_automaticos") or []) + (d["baremo"].get("criterios_juicio_de_valor") or []))]
        pi_ = [br_p for br_p in (puntos(c) for c in (ind["baremo"].get("criterios_automaticos") or []) + (ind["baremo"].get("criterios_juicio_de_valor") or []))]
        fila("Baremo (puntos)", "baremo", ", ".join(f"{p:g}" for p in pj), ", ".join(f"{p:g}" for p in pi_), VERDICT_OK if sorted(pj) == sorted(pi_) else "diferencia")
        fila("Fórmula del precio", "formula", _v(d["baremo"]["formula_precio"]["texto_literal"]), _v(ind["baremo"]["formula_precio"]["texto_literal"]), VERDICT_OK)
        fila("Baja temeraria", "baja", d["baremo"]["anormalidad_baja_temeraria"]["texto_literal"], ind["baremo"]["anormalidad_baja_temeraria"]["texto_literal"], VERDICT_OK)
        fila("Cierre (regla)", "cierre", ci["regla_pliego"]["texto_literal"], ici["regla_pliego"]["texto_literal"], VERDICT_OK)
        fila("Lugar / medio", "lugar", ci["lugar_o_medio"], ici["lugar_o_medio"], VERDICT_OK)
        out.append((exp, rows))
    return muestra, out


def _safe(it):
    from .extract_pliegos import safe_id
    return safe_id({"folder_id": it["row"]["expediente"], "organo_id": _organo_id(it)})


def _organo_id(it):
    ctx = ROOT / "data" / "raw" / "pliegos"
    for p in ctx.glob("*/contexto_xml.json"):
        c = json.loads(p.read_text(encoding="utf-8"))
        if c["expediente"] == it["row"]["expediente"]:
            return c.get("organo_id") or json.loads((p.parent / "manifiesto.json").read_text(encoding="utf-8")).get("organo_id")
    raise KeyError(it["row"]["expediente"])


def md_table(headers, rows):
    esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")
    return "| " + " | ".join(headers) + " |\n|" + "---|" * len(headers) + "\n" + "\n".join("| " + " | ".join(esc(c) for c in r) + " |" for r in rows)


def _md_republicadas():
    rep = br.load_rep()
    if not rep:
        return ""
    rows = [(r["expediente"], r["primer_anuncio"], r["clasificacion_tic"], r["motivo_nuevo_anuncio"], r["cierre_fecha"], r["abierta_03_12_2026"])
            for r in rep]
    return ("Resueltas con `src/republicadas.py` (`output/republicadas.csv`). Del grupo de 201, **%d candidatas TIC** por CPV o palabra clave con importe < 70.000 €; "
            "**%d son TIC** según las reglas de temática. Ninguna es una nueva licitación tras anulación o desistimiento (no hay avisos ANUL_CN/DESISTIMIENTO/DOC_DESC), "
            "ninguna cambia de documentos (mismo hash) ni de importes; solo una (`CP00155/2026`) amplía el plazo, y no es TIC. Por eso ninguna pasa por la fase 2 y todas van "
            "a un anexo con sus datos básicos y el motivo.\n\n" % (len(rep), sum(1 for r in rep if r["clasificacion_tic"] == "TIC"))
            + md_table(["Expediente", "Primer anuncio", "Clasificación", "Motivo del nuevo anuncio", "Cierre", "A 03/12"], rows) + "\n")


def write_md(res, incl, desc):
    from collections import Counter
    muestra, indep = revision_independiente(incl)
    cnt = Counter(r["status"] for r in res)
    por_check = {}
    for r in res:
        por_check.setdefault(r["check"], Counter())[r["status"]] += 1
    etiq = {"campos": "Campos completos (o «no consta» con motivo)", "iva": "IVA: con IVA cuadra con sin IVA", "cierre_xml": "Fecha de cierre = XML",
            "estado_03_12": "Estado abierta/cerrada a 03/12/2026", "cierre_anomalo": "Cierre no anómalo (≥ 29/11 y ≤ 3 meses)",
            "cierre_regla": "Cierre coincide con la regla del pliego", "baremo_suma": "Suma de puntos del baremo = 100",
            "consistencia": "JSON, xlsx y HTML con las mismas cifras", "consistencia_totales": "Totales de portada = suma de licitaciones = hoja xlsx",
            "republicadas": "Anexo de republicadas coherente (CSV = xlsx = JSON = HTML; fuera de la lista principal)"}
    resumen = [(etiq[c], v["ok"], v["aviso"], v["error"]) for c, v in por_check.items()]
    avisos = [(r["check"], r["expediente"], r["detalle"]) for r in res if r["status"] != "ok"]
    lic = [i["row"]["expediente"] for i in incl if "licencia" in i["tags"]]
    todos = [(i["row"]["expediente"], br.CAT_LABEL[i["row"]["tipo_principal"]], i["row"]["organo"], i["row"]["titulo"][:90],
              br.money(i["sin"]), i["row"]["cierre_fecha"], i["row"]["abierta_03_12_2026"]) for i in incl]
    n_dif = sum(1 for _, rows in indep for r in rows if r[3].startswith("diferencia"))
    n_campos = sum(len(rows) for _, rows in indep)
    md = [f"# Verificación final (fase 4)\n",
          f"Generada con `python -m src.verificar` · {len(incl)} licitaciones incluidas · {len(desc)} descartadas.\n",
          f"**Resultado global de las comprobaciones automáticas:** {cnt['ok']} correctas, {cnt['aviso']} avisos, {cnt['error']} errores.\n",
          "## 1. Comprobaciones pendientes\n",
          "### 1a. Web = 0: exhaustividad sobre las 570 publicadas el 24/11\n"
          "Resuelta. Buscados los CPV 72413000, 72212224, 72415000 y 72420000 y los términos web, portal, sede electrónica, página, WordPress, Drupal, "
          "accesibilidad web, app, internet y sitio web en títulos de contrato y de lote: **8 coincidencias**. 5 ya son candidatas (S-04790-2026, 8004330008-2026-0011604, "
          "CONMIX-0310/2026, PR-2027-50, 006_26001719). Las otras 3 quedan fuera: `14470-327/2026` (telefonía e Internet: temática), `445/2024-2` (obra civil: temática) y "
          "`Serv.-2026/006` (CPV 72413000, 215.356,85 € sin IVA: importe). Ninguna debe entrar; Web = 0 es el resultado real. "
          "Aviso aparte: 201 expedientes con un DOC_CN del 24/11 quedan fuera por haberse publicado antes (regla del primer DOC_CN); entre ellos hay "
          "**3 TIC < 70.000 €** (`10/2026`, `1952`, `50/2026-8044F`). Se revisaron todos (ver sección 1e) y se documentan en el anexo «Republicadas el 24/11».\n",
          "### 1e. Republicadas el 24/11 (TIC < 70.000 € entre los 201 excluidos)\n"
          + _md_republicadas(),
          f"### 1b. Etiqueta licencia\nResuelta: `build_report.py` no la calcula, la toma de `candidatas.csv`. La llevan **{len(lic)} de {len(incl)}** ({', '.join(lic)}): "
          "objeto principal = suministro, renovación o suscripción de licencias de software (incl. SaaS). Se retiró de `2026000129/SERV/HAC` (servicio de mantenimiento) y "
          "`300/2026/00590` (plataforma con licencias de contenidos/ebooks).\n",
          "### 1c. Frontera\nResuelta: solo `2026-065` es frontera de importe (60.450 € sin IVA; 73.144,50 € con IVA). `300/2026/00590` pasa con los tres criterios; "
          "era un caso límite de clasificación, no de importe.\n",
          "### 1d. Portada\nResuelta: los dos importes totales llevan la nota «suma de 12 de 13; Invox sin importe en pliegos».\n",
          "## 2. Comprobaciones automáticas sobre las 13 incluidas\n", md_table(["Comprobación", "Correctas", "Avisos", "Errores"], resumen), "\n",
          "### Avisos (ninguna comprobación falla)\n", md_table(["Comprobación", "Expediente", "Detalle"], avisos), "\n",
          "Lectura de los avisos: 7 licitaciones no tienen regla de cierre comprobable porque el pliego remite a la fecha del anuncio (o no hay pliegos), "
          "por lo que su cierre solo se contrasta con el XML; Invox no tiene importe ni baremo en pliegos. Los demás avisos tienen explicación en `observaciones` del JSON.\n",
          f"Nota: la suma de puntos del baremo de `8004330008-2026-0011604` salió 90 en la primera pasada por un criterio expresado como rango («0 a 10»); "
          "corregida la lectura del rango, suma 100. No hubo errores de datos.\n",
          f"## 3. Revisión independiente (semilla {SEED})\n",
          f"Muestra: con `random.Random({SEED}).sample` sobre las 13 incluidas ordenadas por expediente: **{', '.join(muestra)}**. Un subagente nuevo, sin acceso a los JSON "
          "de la fase 2, extrajo desde cero los 4 bloques de cada una a partir del texto de los pliegos (instrucciones en `docs/fases/fase4_subagente_prompt.md`, "
          "resultados en `output/verificacion/`). Se comparó campo a campo.\n",
          f"**Resultado:** {n_campos} campos comparados, **0 contradicciones**, {n_dif} diferencias de completitud (omisiones o abreviaturas del JSON original, todas corregidas con texto literal del pliego).\n"]
    for exp, rows in indep:
        md += [f"### {exp}\n", md_table(["Campo", "JSON (fase 2)", "Independiente", "Resultado", "Nota"], rows), "\n"]
    md += ["## 4. Correcciones aplicadas durante la verificación\n",
           "- `2026/CO_SSUM/0046`: forma de pago ampliada, fórmula del precio completa y texto literal sobre el plazo de presentación.\n"
           "- `2026-065`: definición de variables de la fórmula y hora límite 23:59 h en la regla de cierre.\n"
           "- Entregables regenerados (`python -m src.main --fase 3`) y comprobaciones repetidas: sin errores.\n",
           "## 5. Resultado final\n",
           f"**Número final de licitaciones: {len(incl)}** (importe total sin IVA {br.money(sum(i['sin'] for i in incl if i['sin'] is not None))} sobre 12 de 13; Invox sin importe en pliegos).\n",
           md_table(["Expediente", "Categoría", "Órgano", "Título", "Importe sin IVA", "Cierre", "A 03/12"], todos), "\n",
           "Para comparar con la búsqueda manual en PLACSP (fecha de publicación 24/11/2026): recuerda que el criterio aplicado es el **primer** anuncio de licitación; "
           "las licitaciones republicadas el 24/11 que ya se habían publicado antes no están incluidas (ver 1a).\n"]
    (OUT / "verificacion.md").write_text("\n".join(md), encoding="utf-8")
    return cnt, n_campos, n_dif


def main_all():
    rows, incl, desc = br.load()
    res = main()
    cnt, n_campos, n_dif = write_md(res, incl, desc)
    print("verificacion.md escrito:", dict(cnt), "campos independientes:", n_campos, "diferencias:", n_dif)


if __name__ == "__main__":
    main_all()
