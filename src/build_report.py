"""Fase 3: genera los entregables a partir de output/candidatas.csv y output/fase2/*.json.

    output/informe.html        página autocontenida (sin CDN), claro/oscuro, imprimible
    output/licitaciones.xlsx   hojas Incluidas, Baremos y Descartadas
    output/licitaciones.json   todos los datos de las incluidas, con sus citas

No se escribe ningún dato a mano: todo sale de los CSV/JSON de las fases anteriores.
"""
import csv
import glob
import html
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
NC = "no consta"
CAT_ORDER = ["IA", "web", "software"]
CAT_LABEL = {"IA": "IA", "web": "Web", "software": "Software"}
REF_DATE = "2026-12-03"

FUENTE = ("Datos abiertos de la Plataforma de Contratación del Sector Público (sindicación 643 y 1044) "
          "y pliegos PCAP/PPT enlazados en ellos")


# ------------------------------------------------------------------ carga de datos
def esc(s):
    return html.escape(str(s), quote=True)


def num_es(text):
    """Primer importe de un texto, en formato español (60.450,00) o con punto decimal (11570.24)."""
    if text is None:
        return None
    m = re.search(r"\d{1,3}(?:\.\d{3})+,\d+|\d+,\d+|\d+\.\d{1,2}(?!\d)|\d+", str(text))
    if not m:
        return None
    t = m.group(0)
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    return float(t)


def importe_incluido(text, row, n_lotes_json):
    """Importe de lo efectivamente incluido: si solo cumple un lote de varios, el de ese lote."""
    if text is None or str(text).lower().startswith(NC):
        return None
    ids = [x.replace("lote", "").strip() for x in (row["lotes_que_cumplen"] or "").split("|") if x]
    if len(ids) == 1 and n_lotes_json > 1:
        m = re.search(rf"lote\s*{re.escape(ids[0])}\s*:\s*([\d.,]+)", str(text), re.I)
        if m:
            return num_es(m.group(1))
    return num_es(text)


def clean_doc(doc):
    s = re.sub(r"\b\d{2}_(?:PCAP|PPT|ADICIONAL)\.txt\b", "", str(doc))
    s = re.sub(r"\(\s*\)", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    if s.startswith("(") and s.endswith(")") and s.count("(") == 1:
        s = s[1:-1]
    return s or str(doc)


def load():
    rows = list(csv.DictReader(open(OUT / "candidatas.csv", encoding="utf-8-sig")))
    by_exp = {}
    for f in sorted(glob.glob(str(OUT / "fase2" / "*.json"))):
        d = json.load(open(f, encoding="utf-8"))
        by_exp[d["expediente"].split(" ")[0]] = d
    incl, desc = [], []
    for r in rows:
        if r["clasificacion"] == "INCLUIDA":
            d = by_exp[r["expediente"]]
            cp = d["cuanto_pagan"]
            sin = importe_incluido(cp["importe_sin_iva"]["valor"], r, len(d["lotes"]))
            con = importe_incluido(cp["importe_con_iva"]["valor"], r, len(d["lotes"]))
            sin_pliego = sin
            incl.append({"row": r, "d": d, "sin": sin, "con": con,
                         "sin_pliego": sin_pliego, "tags": tags_of(r, d)})
        elif r["clasificacion"] == "DESCARTADA":
            desc.append(r)
    incl.sort(key=lambda x: (CAT_ORDER.index(x["row"]["tipo_principal"]), -(x["sin"] or 0)))
    return rows, incl, desc


def load_rep():
    """Republicadas el 24/11 (anexo): solo las que tienen en_anexo = sí."""
    path = OUT / "republicadas.csv"
    if not path.exists():
        return []
    return [r for r in csv.DictReader(open(path, encoding="utf-8-sig")) if r["en_anexo"] == "sí"]


def tags_of(r, d):
    tags = []
    if "licencia" in r["tipos"].split("|"):
        tags.append("licencia")
    if r["frontera"] == "sí":
        tags.append("frontera")
    cp = d["cuanto_pagan"]
    if d["discrepancias_xml_pliego"] or cp.get("duraciones_pcap_ppt") or cp.get("importes_xml") or not d["documentos"]:
        tags.append("incidencias")
    return tags


# ------------------------------------------------------------------ utilidades HTML
def money(v):
    return NC if v is None else f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " €"


def cite(c):
    if not c:
        return ""
    if isinstance(c, list):
        return " ".join(cite(x) for x in c)
    doc = clean_doc(c.get("documento", ""))
    if c.get("pagina") not in (None, ""):
        txt = f"{doc}, p. {c['pagina']}"
    elif c.get("ruta"):
        txt = f"{doc}, {c['ruta']}"
    else:
        txt = doc
    return f'<span class="cite">[{esc(txt)}]</span>'


def text(v):
    """Texto que nunca queda vacío."""
    if v is None or (isinstance(v, str) and (not v.strip() or v.strip().lower() in ("null", "none"))):
        return f'<span class="nc">{NC}</span>'
    s = str(v)
    if s.strip().lower().startswith(NC):
        return f'<span class="nc">{esc(s)}</span>'
    return esc(s)


def val(v):
    """Renderiza cualquier valor de los JSON (texto, {valor, cita}, dict, lista)."""
    if isinstance(v, dict):
        if "valor" in v:
            extra = {k: x for k, x in v.items() if k not in ("valor", "cita")}
            out = text(v["valor"]) + (" " + cite(v.get("cita")) if v.get("cita") else "")
            if extra:
                out += '<div class="sub">' + dl(extra) + "</div>"
            return out
        return dl(v)
    if isinstance(v, list):
        if not v:
            return f'<span class="nc">{NC}</span>'
        return "<ul>" + "".join(f"<li>{val(x)}</li>" for x in v) + "</ul>"
    return text(v)


def dl(d):
    items = []
    for k, v in d.items():
        if k in ("cita",):
            continue
        label = esc(str(k).replace("_", " "))
        items.append(f"<dt>{label}</dt><dd>{val(v)}" + (cite(d.get("cita")) if k == next(iter(d)) and d.get("cita") else "") + "</dd>")
    return '<dl class="kv">' + "".join(items) + "</dl>"


def cap(t):
    t = str(t).strip()
    return t[:1].upper() + t[1:]


def doc_name(fichero):
    """Nombre del fichero seguido de ' · '; vacío si es solo el nombre interno NN_ROL.txt."""
    f = str(fichero).strip()
    if not f or re.fullmatch(r"\d\d_(?:PCAP|PPT|ADICIONAL)\.txt", f):
        return ""
    return esc(clean_doc(f)) + " · "


def badge(label, kind=""):
    return f'<span class="badge {kind}">{esc(label)}</span>'


# ------------------------------------------------------------------ SVG
def bar_chart(items, title, fmt, width=520):
    """items: [(etiqueta, valor, clase)]. Barras horizontales en SVG inline."""
    if not items:
        return ""
    row_h, label_w, pad = 28, 150, 6
    vmax = max(v for _, v, _ in items) or 1
    h = row_h * len(items) + 8
    bar_w = width - label_w - 90
    parts = [f'<svg class="chart" viewBox="0 0 {width} {h}" role="img" aria-label="{esc(title)}">',
             f"<title>{esc(title)}</title>"]
    for i, (lab, v, cls) in enumerate(items):
        y = 4 + i * row_h
        w = max(2, bar_w * v / vmax)
        short = lab if len(lab) <= 22 else lab[:21] + "…"
        parts.append(f'<text x="0" y="{y + 17}" class="ax">{esc(short)}</text>')
        parts.append(f'<rect x="{label_w}" y="{y + 3}" width="{w:.1f}" height="{row_h - 10}" rx="4" class="bar {cls}"/>')
        parts.append(f'<text x="{label_w + w + pad}" y="{y + 17}" class="ax val">{esc(fmt(v))}</text>')
    parts.append("</svg>")
    return "".join(parts)


# ------------------------------------------------------------------ tarjeta
def card(it, idx):
    r, d, cp = it["row"], it["d"], it["d"]["cuanto_pagan"]
    cat = r["tipo_principal"]
    cerrada = r["abierta_03_12_2026"] == "cerrada"
    sin_docs = not d["documentos"]
    badges = [badge(CAT_LABEL[cat], f"cat-{cat}")]
    for t in r["tipos"].split("|"):
        if t not in (cat, "software") or (t == "software" and cat != "software"):
            badges.append(badge(CAT_LABEL.get(t, t.capitalize()), "soft"))
    if "licencia" in it["tags"] and "Licencia" not in "".join(badges):
        badges.append(badge("Licencia", "tag-lic"))
    if "frontera" in it["tags"]:
        badges.append(badge("Frontera", "tag-fr"))
    if cerrada:
        badges.append(badge("Cerrada", "tag-closed"))
    if sin_docs:
        badges.append(badge("Sin pliegos", "tag-warn"))
    if "incidencias" in it["tags"]:
        badges.append(badge("Incidencias", "tag-warn"))

    # --- datos básicos
    basics = [
        ("Expediente", esc(r["expediente"])), ("Título completo", text(r["titulo"])), ("Órgano de contratación", text(r["organo"])),
        ("Enlace PLACSP", f'<a href="{esc(r["enlace_placsp"])}" target="_blank" rel="noopener">Ver ficha en PLACSP</a>'),
        ("Procedimiento (código XML)", text(r["procedimiento"])), ("CPV", text(r["cpv"].replace("|", ", "))),
        ("Publicación (primer DOC_CN)", esc(r["fecha_publicacion"])),
        ("Presupuesto base sin IVA (XML)", text(money(num_es(r["base_sin_iva"]) if r["base_sin_iva"] != NC else None))),
        ("Valor estimado (XML)", text(money(num_es(r["valor_estimado"]) if r["valor_estimado"] != NC else None))),
        ("Estado a 03/12/2026", esc(r["abierta_03_12_2026"])),
        ("Clasificación", text(d["clasificacion"]["motivo"]) + " " + cite(d["clasificacion"].get("cita"))),
    ]
    if r["lotes_que_cumplen"]:
        basics.append(("Lotes que cumplen", esc(r["lotes_que_cumplen"].replace("|", ", "))))
    if r["frontera"] == "sí":
        basics.append(("Frontera", text(r["motivo_frontera"])))
    basics_html = '<dl class="kv grid">' + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in basics) + "</dl>"

    # --- 1. qué piden
    qp = d["que_piden"]
    que = f'<p>{text(qp.get("texto"))} {cite(qp.get("citas"))}</p>'

    # --- 2. cuánto pagan
    rows2 = [("Importe sin IVA", val(cp["importe_sin_iva"])), ("Importe con IVA", val(cp["importe_con_iva"]))]
    dd = cp.get("duraciones_pcap_ppt")
    if dd:
        rows2.append(("Duración", badge("PCAP ≠ PPT", "tag-warn") +
                      "<ul><li><strong>PCAP:</strong> " + val(dd["PCAP"]) + "</li><li><strong>PPT:</strong> " + val(dd["PPT"]) + "</li></ul>"))
    else:
        rows2.append(("Duración", val(cp["duracion"])))
    pr = cp["prorrogas"]
    rows2.append(("Prórrogas", f'{text(pr.get("numero"))} · duración: {text(pr.get("duracion"))} ' + cite(pr.get("cita"))))
    rows2.append(("Forma de pago", val(cp["forma_pago"])))
    known = {"importe_sin_iva", "importe_con_iva", "duracion", "duraciones_pcap_ppt", "prorrogas", "forma_pago"}
    for k, v in cp.items():
        if k not in known:
            rows2.append((k.replace("_", " ").capitalize(), val(v)))
    pagan = '<dl class="kv grid">' + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in rows2) + "</dl>"
    lotes = ""
    if d["lotes"]:
        lotes = '<h4>Lotes</h4><div class="lots">' + "".join(
            f'<div class="lot"><strong>Lote {esc(l.get("lote", l.get("lote_id", "")))}'
            f'{(": " + esc(l["titulo"])) if l.get("titulo") else ""}</strong>'
            + dl({k: v for k, v in l.items() if k not in ("lote", "lote_id", "titulo")}) + "</div>"
            for l in d["lotes"]) + "</div>"

    # --- 3. baremo
    bm = d["baremo"]

    def tabla(lista, titulo):
        if not lista:
            return ""
        trs = "".join(
            f'<tr><td>{text(c.get("criterio"))}</td><td class="num">{text(c.get("puntos"))}</td>'
            f'<td>{text(c.get("como_se_calcula"))} {cite(c.get("cita"))}</td></tr>' for c in lista)
        return (f"<h4>{titulo}</h4><div class=\"tw\"><table><thead><tr><th>Criterio</th><th>Puntos</th>"
                f"<th>Cómo se calcula</th></tr></thead><tbody>{trs}</tbody></table></div>")

    fp = bm.get("formula_precio", {})
    fuente_fp = f' <span class="cite">[{esc(fp["fuente"])}]</span>' if fp.get("fuente") else ""
    formula = (f'<div class="callout formula"><div class="lab">Fórmula del precio</div>'
               f'<div class="mono">{text(fp.get("texto_literal"))}</div>{cite(fp.get("cita"))}{fuente_fp}</div>')
    bt = bm.get("anormalidad_baja_temeraria", {})
    baja = ('<div class="callout baja"><div class="lab">Baja temeraria / ofertas anormalmente bajas</div>'
            f'<div class="mono">{text(bt.get("texto_literal"))}</div>'
            f'<div class="sub">Umbral: {text(bt.get("umbral"))} · Método: {text(bt.get("metodo"))}'
            + (f' · <strong>{esc(bt["nota"])}</strong>' if bt.get("nota") else "") + f'</div>{cite(bt.get("cita"))}</div>')
    if not bm.get("criterios_automaticos") and not bm.get("criterios_juicio_de_valor"):
        baremo = f'<p class="nc">Baremo: {NC} (pliegos no disponibles).</p>'
    else:
        baremo = (tabla(bm.get("criterios_automaticos"), "Criterios automáticos") +
                  tabla(bm.get("criterios_juicio_de_valor"), "Criterios de juicio de valor"))
    baremo += formula + baja

    # --- 4. cierre
    ci = d["cierre"]
    rp = ci.get("regla_pliego", {})
    coh = {True: badge("Plazo coherente con el XML", "ok"), False: badge("Plazo incoherente con el XML", "tag-warn"),
           None: badge("Plazo no comprobable (el pliego no fija regla)", "soft")}[ci.get("coherente")]
    calc = ci.get("calculo", {})
    cierre_rows = [("Fecha y hora (XML)", text(ci.get("fecha_hora")) + ' <span class="cite">[XML, cierre]</span>'),
                   ("Regla del pliego", text(rp.get("texto_literal")) + " " + cite(rp.get("cita"))),
                   ("Coherencia", coh + (f' <span class="sub">fecha calculada: {esc(calc["fecha_calculada"])}'
                                         + (f' · festivos: {esc("; ".join(calc["festivos_aplicados"]))}' if calc.get("festivos_aplicados") else "")
                                         + "</span>" if calc.get("fecha_calculada") else "")),
                   ("Lugar o medio de presentación", text(ci.get("lugar_o_medio")) + " " + cite(ci.get("cita_lugar")))]
    if r["cierre_anomalo"] == "anómala":
        cierre_rows.append(("Aviso", text(r["motivo_cierre_anomalo"])))
    cierre = '<dl class="kv grid">' + "".join(f"<dt>{k}</dt><dd>{v}</dd>" for k, v in cierre_rows) + "</dl>"

    disc = ""
    if d["discrepancias_xml_pliego"]:
        trs = "".join(f'<tr><td>{text(x.get("campo"))}</td><td>{text(x.get("valor_xml"))}</td>'
                      f'<td>{text(x.get("valor_pliego"))} {cite(x.get("cita"))}</td></tr>' for x in d["discrepancias_xml_pliego"])
        disc = ('<h3>Discrepancias XML ↔ pliego</h3><div class="tw"><table><thead><tr><th>Campo</th><th>XML</th>'
                f'<th>Pliego</th></tr></thead><tbody>{trs}</tbody></table></div>')
    obs = ""
    if d["observaciones"]:
        obs = '<h3>Observaciones</h3><ul class="obs">' + "".join(f"<li>{text(o)}</li>" for o in d["observaciones"]) + "</ul>"
    docs = ""
    if d["documentos"]:
        docs = ('<h3>Documentos analizados</h3><ul class="docs">' + "".join(
            f'<li>{esc(x.get("rol"))} · {doc_name(x.get("fichero", ""))}'
            f'{"leído" if x.get("estado") == "leido" else esc(x.get("estado", NC))}'
            f'{(" · " + str(x["paginas"]) + " pág.") if x.get("paginas") else ""}</li>' for x in d["documentos"]) + "</ul>")

    haystack = " ".join([r["expediente"], r["organo"], r["titulo"], r["cpv"], str(qp.get("texto"))]).lower()
    imp_attr = "" if it["sin"] is None else f"{it['sin']:.2f}"
    head_imp = money(it["sin"]) + " sin IVA" if it["sin"] is not None else f"importe {NC}"
    return f'''<details class="card" data-cat="{esc(cat)}" data-imp="{imp_attr}" data-estado="{esc(r["abierta_03_12_2026"])}" data-tags="{esc(" ".join(it["tags"]))}" data-text="{esc(haystack)}">
<summary><div class="sum-top"><span class="exp">{esc(r["expediente"])}</span><span class="badges">{"".join(badges)}</span></div>
<div class="title">{esc(r["titulo"])}</div>
<div class="meta"><span>{esc(r["organo"])}</span><span>{esc(head_imp)}</span><span>Cierre {esc(r["cierre_fecha"])} {esc(r["cierre_hora"][:5])}</span></div></summary>
<div class="body">
<h3>Datos básicos</h3>{basics_html}
<h3>1. Qué piden</h3>{que}
<h3>2. Cuánto pagan</h3>{pagan}{lotes}
<h3>3. Baremo</h3>{baremo}
<h3>4. Cierre</h3>{cierre}
{disc}{obs}{docs}
</div></details>'''


# ------------------------------------------------------------------ HTML
CSS = """
:root{--bg:#f4f6f9;--surface:#fff;--surface2:#f0f3f7;--text:#1a2030;--muted:#5a6578;--border:#dde2ea;--accent:#1f5fbf;
--c-IA:#6d3fc7;--c-web:#0b7a75;--c-software:#2457c5;--warn:#9a5b00;--warn-bg:#fff2d9;--ok:#1b7a3d;--ok-bg:#e1f5e8;
--formula:#eaf1fd;--formula-b:#1f5fbf;--baja:#fdeceb;--baja-b:#b3261e;--shadow:0 1px 2px rgba(20,30,50,.06),0 4px 14px rgba(20,30,50,.05);color-scheme:light}
@media (prefers-color-scheme:dark){:root{--bg:#0e1217;--surface:#171d25;--surface2:#1f2630;--text:#e7ebf1;--muted:#98a3b3;--border:#2b3441;--accent:#7fb0ff;
--c-IA:#b794ff;--c-web:#3fd0c8;--c-software:#7fb0ff;--warn:#ffc266;--warn-bg:#3a2c10;--ok:#6fdc97;--ok-bg:#163523;
--formula:#15263f;--formula-b:#7fb0ff;--baja:#3a1a19;--baja-b:#ff8a80;--shadow:none;color-scheme:dark}}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif}
.wrap{max-width:1120px;margin:0 auto;padding:24px 20px 64px}
header.top{padding:8px 0 18px}
h1{font-size:clamp(1.5rem,3.2vw,2.1rem);line-height:1.2;margin:0 0 6px;letter-spacing:-.01em}
.src{color:var(--muted);font-size:.9rem;margin:0}
h2{font-size:1.25rem;margin:36px 0 12px}
h3{font-size:.8rem;text-transform:uppercase;letter-spacing:.07em;color:var(--muted);margin:22px 0 8px}
h4{font-size:.95rem;margin:14px 0 6px}
a{color:var(--accent)}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:12px;margin:10px 0 18px}
.kpi{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:14px 16px;box-shadow:var(--shadow)}
.kpi .n{font-size:1.55rem;font-weight:700;letter-spacing:-.01em}
.kpi .l{color:var(--muted);font-size:.85rem}
.kpi .s{color:var(--muted);font-size:.78rem;margin-top:2px}
.charts{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px}
.panel{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:14px 16px;box-shadow:var(--shadow)}
.panel h3{margin-top:0}
svg.chart{width:100%;height:auto;display:block}
.chart .ax{fill:var(--muted);font-size:12px}.chart .val{fill:var(--text);font-weight:600}
.bar.cat-IA{fill:var(--c-IA)}.bar.cat-web{fill:var(--c-web)}.bar.cat-software{fill:var(--c-software)}
.filters{position:sticky;top:0;z-index:5;background:var(--bg);padding:10px 0;margin:18px 0 6px;border-bottom:1px solid var(--border)}
.frow{display:flex;flex-wrap:wrap;gap:10px 14px;align-items:flex-end}
.fld{display:flex;flex-direction:column;gap:3px;font-size:.78rem;color:var(--muted)}
.fld input[type=search],.fld input[type=number],.fld select{font:inherit;color:var(--text);background:var(--surface);border:1px solid var(--border);border-radius:8px;padding:7px 9px;min-width:0}
.fld input[type=search]{width:min(260px,100%)}.fld input[type=number]{width:110px}
.chk{display:flex;gap:12px;flex-wrap:wrap;font-size:.88rem;color:var(--text);padding-bottom:6px}
.chk label{display:flex;gap:5px;align-items:center;cursor:pointer}
button{font:inherit;border:1px solid var(--border);background:var(--surface);color:var(--text);border-radius:8px;padding:7px 11px;cursor:pointer}
button:hover{border-color:var(--accent)}
#count{color:var(--muted);font-size:.88rem;margin:8px 0}
details.card,details.annex{background:var(--surface);border:1px solid var(--border);border-radius:12px;margin:12px 0;box-shadow:var(--shadow)}
details.card>summary,details.annex>summary{list-style:none;cursor:pointer;padding:14px 16px}
details>summary::-webkit-details-marker{display:none}
details.card>summary::after{content:"▾";float:right;color:var(--muted);transition:transform .15s}
details.card[open]>summary::after{transform:rotate(180deg)}
.sum-top{display:flex;gap:10px;flex-wrap:wrap;align-items:center;justify-content:space-between}
.exp{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.82rem;color:var(--muted)}
.badges{display:flex;gap:6px;flex-wrap:wrap}
.badge{display:inline-block;font-size:.72rem;font-weight:600;border-radius:999px;padding:2px 9px;border:1px solid transparent;white-space:nowrap}
.badge.cat-IA{color:var(--c-IA);border-color:var(--c-IA)}.badge.cat-web{color:var(--c-web);border-color:var(--c-web)}
.badge.cat-software{color:var(--c-software);border-color:var(--c-software)}
.badge.soft{background:var(--surface2);color:var(--muted)}.badge.tag-lic{background:var(--surface2);color:var(--text)}
.badge.tag-fr{background:var(--warn-bg);color:var(--warn)}.badge.tag-warn{background:var(--warn-bg);color:var(--warn)}
.badge.tag-closed{background:var(--baja);color:var(--baja-b)}.badge.ok{background:var(--ok-bg);color:var(--ok)}
.title{font-weight:650;font-size:1.02rem;margin:6px 0 4px;overflow-wrap:anywhere;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
@media print{.title{display:block;-webkit-line-clamp:unset}}
.meta{display:flex;gap:6px 18px;flex-wrap:wrap;color:var(--muted);font-size:.85rem}
.body{padding:2px 18px 18px;border-top:1px solid var(--border)}
dl.kv{margin:0}dl.kv dt{font-size:.78rem;color:var(--muted);margin-top:8px}dl.kv dd{margin:1px 0 0;overflow-wrap:anywhere}
dl.kv.grid{display:grid;grid-template-columns:minmax(150px,230px) 1fr;gap:0 18px}
dl.kv.grid dt{margin:0;padding:8px 0;border-bottom:1px solid var(--border)}dl.kv.grid dd{margin:0;padding:8px 0;border-bottom:1px solid var(--border)}
.sub{color:var(--muted);font-size:.85rem}.sub dl.kv{margin-top:4px}
.cite{color:var(--muted);font-size:.76rem;margin-left:2px;white-space:normal;overflow-wrap:anywhere;word-break:break-word}
.nc{color:var(--muted);font-style:italic}
.tw{overflow-x:auto}
td.mono{white-space:nowrap;font-size:.78rem}.rep-table{table-layout:fixed;min-width:1000px}.rep-table th:nth-child(1){width:140px}.rep-table th:nth-child(3){width:150px}.rep-table th:nth-child(4){width:120px}.rep-table th:nth-child(5){width:24%}.rep-table td.num{white-space:normal}.rep-table td.mono{white-space:normal;overflow-wrap:anywhere}.clamp3{display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
@media print{.clamp3{display:block}}
table{border-collapse:collapse;width:100%;font-size:.9rem}
th,td{text-align:left;vertical-align:top;padding:8px 10px;border-bottom:1px solid var(--border)}
th{font-size:.75rem;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);background:var(--surface2)}
td.num{white-space:nowrap}
.callout{border-left:4px solid;border-radius:8px;padding:10px 14px;margin:12px 0}
.callout.formula{background:var(--formula);border-color:var(--formula-b)}.callout.baja{background:var(--baja);border-color:var(--baja-b)}
.callout .lab{font-size:.74rem;text-transform:uppercase;letter-spacing:.06em;font-weight:700;margin-bottom:4px}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:.85rem;overflow-wrap:anywhere}
.lots{display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:10px}
.lot{border:1px solid var(--border);border-radius:10px;padding:10px 12px;background:var(--surface2);font-size:.88rem}
ul.obs,ul.docs{margin:6px 0;padding-left:20px}ul.obs li{margin:4px 0}
details.annex>summary{font-weight:650}
details.annex .inner{padding:0 16px 16px}
.method{background:var(--surface);border:1px solid var(--border);border-radius:12px;padding:6px 18px 14px}
.method li{margin:5px 0}
footer{color:var(--muted);font-size:.82rem;margin-top:30px}
.empty{padding:24px;text-align:center;color:var(--muted)}
@media (max-width:640px){dl.kv.grid{grid-template-columns:1fr}dl.kv.grid dt{border:0;padding-bottom:0}.wrap{padding:16px 14px 48px}}
@media print{
 :root{--bg:#fff;--surface:#fff;--surface2:#f3f3f3;--text:#000;--muted:#444;--border:#bbb;--shadow:none}
 body{font-size:11pt}.filters,button,.noprint{display:none!important}
 details.card,details.annex{break-inside:avoid-page;box-shadow:none}
 details>summary::after{display:none}
 details::details-content{content-visibility:visible!important;display:block!important}
 .wrap{max-width:none;padding:0}
}
"""

JS = """
(function(){
 var cards=[].slice.call(document.querySelectorAll('details.card'));
 var q=document.getElementById('q'),cat=document.getElementById('cat'),imin=document.getElementById('imin'),imax=document.getElementById('imax'),
 est=document.getElementById('est'),chks=[].slice.call(document.querySelectorAll('input[data-tag]')),count=document.getElementById('count'),empty=document.getElementById('empty');
 function apply(){
  var t=(q.value||'').toLowerCase().trim(),c=cat.value,e=est.value,lo=parseFloat(imin.value),hi=parseFloat(imax.value);
  var tags=chks.filter(function(x){return x.checked}).map(function(x){return x.getAttribute('data-tag')});
  var n=0;
  cards.forEach(function(el){
   var ok=true,imp=el.getAttribute('data-imp');
   if(t&&el.getAttribute('data-text').indexOf(t)<0)ok=false;
   if(c&&el.getAttribute('data-cat')!==c)ok=false;
   if(e&&el.getAttribute('data-estado')!==e)ok=false;
   if(!isNaN(lo)||!isNaN(hi)){ if(imp===''){ok=false}else{var v=parseFloat(imp);if(!isNaN(lo)&&v<lo)ok=false;if(!isNaN(hi)&&v>hi)ok=false}}
   var et=(el.getAttribute('data-tags')||'').split(' ');
   tags.forEach(function(g){if(et.indexOf(g)<0)ok=false});
   el.hidden=!ok;if(ok)n++;
  });
  count.textContent=n+' de '+cards.length+' licitaciones';empty.hidden=n>0;
 }
 [q,cat,imin,imax,est].forEach(function(x){x.addEventListener('input',apply)});
 chks.forEach(function(x){x.addEventListener('change',apply)});
 document.getElementById('reset').addEventListener('click',function(){q.value='';cat.value='';est.value='';imin.value='';imax.value='';chks.forEach(function(x){x.checked=false});apply()});
 document.getElementById('openall').addEventListener('click',function(){var any=cards.some(function(c){return !c.open});cards.forEach(function(c){c.open=any});this.textContent=any?'Plegar todas':'Desplegar todas'});
 var saved=[];
 window.addEventListener('beforeprint',function(){saved=[].slice.call(document.querySelectorAll('details')).map(function(d){return d.open});[].forEach.call(document.querySelectorAll('details'),function(d){d.open=true})});
 window.addEventListener('afterprint',function(){[].forEach.call(document.querySelectorAll('details'),function(d,i){d.open=saved[i]})});
 apply();
})();
"""


def build_html(rows, incl, desc, rep):
    n = len(incl)
    tot_sin = sum(i["sin"] for i in incl if i["sin"] is not None)
    tot_con = sum(i["con"] for i in incl if i["con"] is not None)
    sin_imp = [i for i in incl if i["sin"] is None]
    cats = {c: [i for i in incl if i["row"]["tipo_principal"] == c] for c in CAT_ORDER}
    abiertas = sum(1 for i in incl if i["row"]["abierta_03_12_2026"] == "abierta")
    cerradas = n - abiertas
    n_lic = sum(1 for i in incl if "licencia" in i["tags"])
    n_fr = sum(1 for i in incl if "frontera" in i["tags"])
    n_inc = sum(1 for i in incl if "incidencias" in i["tags"])
    gen = datetime.now().strftime("%d/%m/%Y %H:%M")

    alias = lambda i: "Invox" if "invox" in i["row"]["titulo"].lower() else i["row"]["expediente"]
    sum_note = f"suma de {n - len(sin_imp)} de {n}" + (f"; {', '.join(esc(alias(i)) for i in sin_imp)} sin importe en pliegos" if sin_imp else "")
    kpis = [
        (str(n), "Licitaciones incluidas", f"{len(desc)} descartadas · {len(rep)} republicadas en anexo"),
        (money(tot_sin), "Importe total sin IVA", sum_note),
        (money(tot_con), "Importe total con IVA", sum_note),
        (f"{abiertas} / {cerradas}", "Abiertas / cerradas a 03/12/2026", "según la fecha de cierre del XML"),
        (str(n_lic), "Con etiqueta licencia", f"{n_fr} frontera · {n_inc} con incidencias"),
    ]
    kpi_html = "".join(f'<div class="kpi"><div class="n">{k}</div><div class="l">{l}</div><div class="s">{s}</div></div>' for k, l, s in kpis)
    ch_cat = bar_chart([(CAT_LABEL[c], len(cats[c]), f"cat-{c}") for c in CAT_ORDER],
                       "Licitaciones por categoría principal", lambda v: f"{int(v)}")
    imp_items = sorted(((i["row"]["expediente"], i["sin"], f"cat-{i['row']['tipo_principal']}") for i in incl if i["sin"]),
                       key=lambda x: -x[1])
    ch_imp = bar_chart(imp_items, "Importe sin IVA por licitación", lambda v: f"{v:,.0f} €".replace(",", "."), width=560)
    cat_note = " · ".join(f"{CAT_LABEL[c]}: {len(cats[c])} ({money(sum(i['sin'] or 0 for i in cats[c]))})" for c in CAT_ORDER)

    cards = "\n".join(card(it, k) for k, it in enumerate(incl))

    drows = "".join(
        f'<tr><td class="mono">{esc(r["expediente"])}</td><td><div class="clamp3">{esc(r["titulo"])}</div><div class="sub">{esc(r["organo"])}</div></td>'
        f'<td class="num">{text(money(num_es(r["base_sin_iva"]) if r["base_sin_iva"] != NC else None))}</td>'
        f'<td>{badge("Tras leer el pliego (fase 2)" if r["motivo_clasificacion"].startswith("Fase 2") else "Fase 1", "soft")}</td>'
        f'<td>{text(cap(re.sub(r"^Fase 2: ", "", r["motivo_clasificacion"])))}</td>'
        f'<td><a href="{esc(r["enlace_placsp"])}" target="_blank" rel="noopener">PLACSP</a></td></tr>' for r in desc)
    n_f2 = sum(1 for r in desc if r["motivo_clasificacion"].startswith("Fase 2"))
    annex = (f'<details class="annex"><summary>Anexo · Licitaciones descartadas ({len(desc)}: {len(desc) - n_f2} en la fase 1 y {n_f2} tras leer el pliego)</summary>'
             '<div class="inner"><div class="tw"><table><thead><tr><th>Expediente</th><th>Licitación</th><th>Base sin IVA</th><th>Momento</th>'
             f'<th>Motivo</th><th>Enlace</th></tr></thead><tbody>{drows}</tbody></table></div></div></details>')

    n_tic_rep = sum(1 for r in rep if r["clasificacion_tic"] == "TIC")
    rrows = "".join(
        f'<tr><td class="mono">{esc(r["expediente"])}</td>'
        f'<td><div class="clamp3">{esc(r["titulo"])}</div><div class="sub">{esc(r["organo"])}</div></td>'
        f'<td class="num">{text(money(num_es(r["base_sin_iva"]) if r["base_sin_iva"] != NC else None))}'
        f'<div class="sub">estimado {text(money(num_es(r["valor_estimado"]) if r["valor_estimado"] != NC else None))}</div></td>'
        f'<td>{esc(r["primer_anuncio"])}<div class="sub">Cierre {esc(r["cierre_fecha"])} · {esc(r["abierta_03_12_2026"])}</div></td>'
        f'<td>{badge("TIC" if r["clasificacion_tic"] == "TIC" else "Descartada", "ok" if r["clasificacion_tic"] == "TIC" else "soft")}'
        f'<div>{text(r["motivo_clasificacion"])}</div></td>'
        f'<td>{text(r["motivo_nuevo_anuncio"])}<div class="sub">{esc(r["evidencia"])}</div>'
        f'<div class="cite">[{esc(r["fuente"])}]</div></td></tr>' for r in rep)
    annex_rep = (f'<details class="annex"><summary>Anexo · Republicadas el 24/11 ({len(rep)} candidatas TIC &lt; 70.000 €; {n_tic_rep} TIC)</summary>'
                 '<div class="inner"><p class="sub">Expedientes cuyo <strong>primer</strong> anuncio de licitación es anterior al 24/11 pero que tienen un nuevo anuncio '
                 'fechado el 24/11. Se excluyen de la lista principal porque el criterio es la fecha del primer anuncio; se documentan aparte por si el '
                 'buscador de PLACSP los lista por la fecha del último anuncio. «TIC» = cumplirían importe y temática si se contase esa fecha. '
                 'El XML no indica el motivo del nuevo anuncio: se muestra la evidencia disponible (documentos, importes, plazo y avisos) y la fuente.</p>'
                 '<div class="tw"><table class="rep-table"><thead><tr><th>Expediente</th><th>Licitación</th><th>Base sin IVA</th><th>Primer anuncio</th>'
                 f'<th>Clasificación</th><th>Motivo del nuevo anuncio, evidencia y fuente</th></tr></thead><tbody>{rrows}</tbody></table></div></div></details>') if rep else ""
    cat_opts = "".join(f'<option value="{c}">{CAT_LABEL[c]}</option>' for c in CAT_ORDER if cats[c])
    method = f"""<div class="method"><ul>
<li><strong>Fuentes:</strong> ZIP mensuales (nov y dic 2026) y feeds en vivo de las sindicaciones 643 (perfiles del contratante) y 1044 (plataformas autonómicas agregadas, sin menores) de PLACSP; pliegos PCAP/PPT enlazados en esos feeds.</li>
<li><strong>Fecha:</strong> fecha de publicación = primer anuncio de licitación (DOC_CN) de cualquier versión del expediente = 24/11/2026; no se usa el campo «updated». Los expedientes republicados el 24/11 que ya se habían publicado antes quedan fuera de la lista principal y se documentan en un anexo aparte.</li>
<li><strong>Importe:</strong> presupuesto base sin IVA &lt; 70.000 € (también se guardan valor estimado y con IVA; «frontera» = pasa con un criterio y con otro no). Con lotes, un mismo lote debe cumplir importe y temática.</li>
<li><strong>Temática:</strong> CPV 72*/48* o palabras clave en título/lotes; después clasificación manual y con el pliego: entran desarrollo y mantenimiento de software/web/apps, implantación de plataformas y licencias (incl. SaaS) e IA/datos; quedan fuera hardware, telecomunicaciones, soporte microinformático, ciberseguridad sin desarrollo y consultoría sin entregable de software.</li>
<li><strong>Reglas:</strong> no se infiere ningún dato («no consta»), cada dato lleva su cita {{documento, página}}; 1 petición/s con User-Agent identificable y caché.</li>
<li><strong>Robots.txt y acceso a fuentes:</strong> los ZIP y feeds de sindicación son un servicio oficial de datos abiertos (Ley 37/2007) y se usan como vía autorizada aunque el robots.txt de PLACSP tenga <code>Disallow: /</code>; los pliegos se descargaron solo desde las URLs que enlaza ese feed. La ficha de contratosdegalicia.gal no es un servicio de datos abiertos y su robots.txt la prohíbe, por lo que no se usó (de ahí que Invox no tenga pliegos). Detalle en <a href="metodologia.md">metodologia.md</a>.</li>
<li><strong>Limitaciones:</strong> sin OCR automático (fórmulas en imagen transcritas a mano y marcadas), festivos locales no considerados en el cómputo de plazos, y las fuentes (643 y 1044 sin menores) no cubren necesariamente todo PLACSP.</li>
<li>Metodología completa: <a href="metodologia.md">metodologia.md</a> · Datos: <a href="licitaciones.json">licitaciones.json</a> · <a href="licitaciones.xlsx">licitaciones.xlsx</a></li>
</ul></div>"""

    return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="color-scheme" content="light dark"><title>Licitaciones TIC publicadas el 24/11/2026 (&lt; 70.000 €)</title>
<style>{CSS}</style></head><body><div class="wrap">
<header class="top"><h1>Licitaciones TIC publicadas el 24/11/2026 (&lt; 70.000 €)</h1>
<p class="src"><strong>Fuente:</strong> {esc(FUENTE)}. <strong>Generado:</strong> {gen}. Estado de los plazos a fecha de referencia 03/12/2026.</p></header>
<section aria-label="Resumen"><h2 style="margin-top:12px">Resumen</h2><div class="kpis">{kpi_html}</div>
<div class="charts"><div class="panel"><h3>Reparto por categoría principal</h3>{ch_cat}<p class="sub">{esc(cat_note)}. Prioridad IA &gt; web &gt; software.</p></div>
<div class="panel"><h3>Importe sin IVA por licitación (€)</h3>{ch_imp}</div></div></section>
<section aria-label="Licitaciones"><h2>Licitaciones incluidas</h2>
<div class="filters noprint"><div class="frow">
<label class="fld">Buscar<input id="q" type="search" placeholder="Texto, órgano, CPV…"></label>
<label class="fld">Categoría<select id="cat"><option value="">Todas</option>{cat_opts}</select></label>
<label class="fld">Importe mín. (€ sin IVA)<input id="imin" type="number" min="0" step="1000"></label>
<label class="fld">Importe máx. (€ sin IVA)<input id="imax" type="number" min="0" step="1000"></label>
<label class="fld">Estado a 03/12<select id="est"><option value="">Todas</option><option value="abierta">Abiertas</option><option value="cerrada">Cerradas</option></select></label>
<div class="chk"><label><input type="checkbox" data-tag="licencia"> Licencia</label><label><input type="checkbox" data-tag="frontera"> Frontera</label><label><input type="checkbox" data-tag="incidencias"> Con incidencias</label></div>
<div class="fld"><span>&nbsp;</span><span><button id="reset" type="button">Limpiar</button> <button id="openall" type="button">Desplegar todas</button></span></div></div>
<div id="count" role="status"></div></div>
{cards}
<div id="empty" class="empty" hidden>Ninguna licitación coincide con los filtros.</div></section>
<section aria-label="Anexo"><h2>Anexos</h2>{annex}{annex_rep}</section>
<section aria-label="Metodología"><h2>Metodología</h2>{method}</section>
<footer>Informe generado automáticamente por <code>src/build_report.py</code> a partir de <code>output/candidatas.csv</code> y <code>output/fase2/*.json</code>.</footer>
</div><script>{JS}</script></body></html>"""


# ------------------------------------------------------------------ XLSX y JSON
def build_xlsx(incl, desc, rep, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    head_font, head_fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="1F4E8C")
    wrap = Alignment(wrap_text=True, vertical="top")

    def sheet(ws, headers, data, widths, money_cols=(), link_cols=()):
        ws.append(headers)
        for c in ws[1]:
            c.font, c.fill, c.alignment = head_font, head_fill, Alignment(wrap_text=True, vertical="center")
        for row in data:
            ws.append(row)
        for i, w in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = wrap
                if c.column in money_cols and isinstance(c.value, (int, float)):
                    c.number_format = '#,##0.00 "€"'
                if c.column in link_cols and c.value and str(c.value).startswith("http"):
                    c.hyperlink, c.font = c.value, Font(color="1F5FBF", underline="single")
        ws.freeze_panes = "B2"
        ws.auto_filter.ref = ws.dimensions
        ws.row_dimensions[1].height = 32

    ws = wb.active
    ws.title = "Incluidas"
    hdr = ["Expediente", "Órgano de contratación", "Título", "Categoría principal", "Etiquetas", "Procedimiento (código)",
           "Importe sin IVA (€)", "Importe con IVA (€)", "Valor estimado XML (€)", "Duración", "Prórrogas",
           "Fecha cierre", "Hora cierre", "Estado a 03/12/2026", "Plazo coherente con XML", "Lotes que cumplen",
           "CPV", "Nº observaciones", "Enlace PLACSP"]
    data = []
    for it in incl:
        r, d = it["row"], it["d"]
        cp = d["cuanto_pagan"]
        dur = (f"PCAP: {cp['duraciones_pcap_ppt']['PCAP']['valor']} | PPT: {cp['duraciones_pcap_ppt']['PPT']['valor']}"
               if cp.get("duraciones_pcap_ppt") else cp["duracion"]["valor"])
        pr = cp["prorrogas"]
        coh = {True: "sí", False: "no", None: "no comprobable"}[d["cierre"].get("coherente")]
        etq = [t for t in it["tags"]] + [t for t in r["tipos"].split("|") if t != "licencia"]
        data.append([r["expediente"], r["organo"], r["titulo"], CAT_LABEL[r["tipo_principal"]], ", ".join(dict.fromkeys(etq)),
                     r["procedimiento"], it["sin"] if it["sin"] is not None else NC, it["con"] if it["con"] is not None else NC,
                     num_es(r["valor_estimado"]) if r["valor_estimado"] != NC else NC, dur,
                     f"{pr.get('numero', NC)} ({pr.get('duracion', NC)})", r["cierre_fecha"], r["cierre_hora"],
                     r["abierta_03_12_2026"], coh, r["lotes_que_cumplen"].replace("|", ", ") or "—",
                     r["cpv"].replace("|", ", "), len(d["observaciones"]), r["enlace_placsp"]])
    sheet(ws, hdr, data, [22, 34, 48, 12, 22, 12, 16, 16, 16, 40, 28, 12, 10, 14, 14, 14, 28, 12, 40], money_cols=(7, 8, 9), link_cols=(19,))

    ws2 = wb.create_sheet("Baremos")
    brows = []
    for it in incl:
        r, bm = it["row"], it["d"]["baremo"]
        for key, tipo in (("criterios_automaticos", "Automático"), ("criterios_juicio_de_valor", "Juicio de valor")):
            for c in bm.get(key, []):
                brows.append([r["expediente"], r["titulo"], tipo, c.get("criterio", NC), c.get("puntos", NC),
                              c.get("como_se_calcula", NC), re.sub(r"<[^>]+>|^\[|\]$", "", cite(c.get("cita")))])
        fp = bm.get("formula_precio", {})
        brows.append([r["expediente"], r["titulo"], "Fórmula del precio", "Fórmula del precio", "—", fp.get("texto_literal", NC),
                      re.sub(r"<[^>]+>|^\[|\]$", "", cite(fp.get("cita")))])
        bt = bm.get("anormalidad_baja_temeraria", {})
        brows.append([r["expediente"], r["titulo"], "Baja temeraria", "Ofertas anormalmente bajas", "—",
                      " ".join(x for x in [bt.get("texto_literal", NC), bt.get("nota", "")] if x),
                      re.sub(r"<[^>]+>|^\[|\]$", "", cite(bt.get("cita")))])
    sheet(ws2, ["Expediente", "Título", "Tipo", "Criterio", "Puntos", "Cómo se calcula", "Cita"], brows, [22, 40, 16, 40, 14, 80, 28])

    ws3 = wb.create_sheet("Descartadas")
    drows = [[r["expediente"], r["organo"], r["titulo"], num_es(r["base_sin_iva"]) if r["base_sin_iva"] != NC else NC,
              "Tras leer el pliego (fase 2)" if r["motivo_clasificacion"].startswith("Fase 2") else "Fase 1",
              cap(re.sub(r"^Fase 2: ", "", r["motivo_clasificacion"])), r["cpv"].replace("|", ", "),
              r["activadores"].replace("|", ", "), r["enlace_placsp"]] for r in desc]
    sheet(ws3, ["Expediente", "Órgano", "Título", "Base sin IVA (€)", "Momento", "Motivo", "CPV", "Activadores", "Enlace PLACSP"],
          drows, [22, 34, 48, 16, 20, 80, 28, 30, 40], money_cols=(4,), link_cols=(9,))
    ws4 = wb.create_sheet("Republicadas")
    rr = [[r["expediente"], r["organo"], r["titulo"], num_es(r["base_sin_iva"]) if r["base_sin_iva"] != NC else NC,
           num_es(r["valor_estimado"]) if r["valor_estimado"] != NC else NC, r["primer_anuncio"], r["fechas_DOC_CN"],
           r["cierre_fecha"], r["abierta_03_12_2026"], r["clasificacion_tic"], r["motivo_clasificacion"],
           r["motivo_nuevo_anuncio"], r["evidencia"], r["fuente"], r["enlace_placsp"]] for r in rep]
    sheet(ws4, ["Expediente", "Órgano", "Título", "Base sin IVA (€)", "Valor estimado (€)", "Primer anuncio", "Fechas DOC_CN",
                "Cierre", "Estado a 03/12/2026", "Clasificación", "Motivo de la clasificación", "Motivo del nuevo anuncio 24/11",
                "Evidencia", "Fuente", "Enlace"], rr, [18, 32, 44, 15, 15, 13, 38, 12, 14, 14, 60, 50, 60, 60, 40],
          money_cols=(4, 5), link_cols=(15,))
    wb.save(path)


def build_json(incl, desc, rep, path):
    out = {
        "generado": datetime.now().isoformat(timespec="seconds"),
        "titulo": "Licitaciones TIC publicadas el 24/11/2026 (< 70.000 €)",
        "fuente": FUENTE, "fecha_referencia_estado": REF_DATE,
        "resumen": {"incluidas": len(incl), "descartadas": len(desc),
                    "importe_total_sin_iva": round(sum(i["sin"] for i in incl if i["sin"] is not None), 2),
                    "importe_total_con_iva": round(sum(i["con"] for i in incl if i["con"] is not None), 2),
                    "nota_importes": "Suma de las licitaciones con importe fiable; para lotes parciales, solo el lote incluido; "
                                     "PcPG/2026/829652 queda fuera (importe no consta)."},
        "licitaciones": [],
    }
    for it in incl:
        r = it["row"]
        out["licitaciones"].append({
            "expediente": r["expediente"], "organo": r["organo"], "titulo": r["titulo"], "enlace_placsp": r["enlace_placsp"],
            "categoria_principal": r["tipo_principal"], "etiquetas": r["tipos"].split("|") + it["tags"],
            "fecha_publicacion": r["fecha_publicacion"], "estado_a_03_12_2026": r["abierta_03_12_2026"],
            "importes_numericos": {"sin_iva": it["sin"], "con_iva": it["con"]},
            "datos_xml": {k: r[k] for k in ("procedimiento", "cpv", "base_sin_iva", "valor_estimado", "con_iva", "duracion",
                                            "cierre_fecha", "cierre_hora", "lotes_que_cumplen", "frontera", "motivo_frontera",
                                            "url_pcap", "url_ppt", "urls_adicionales")},
            "pliegos": it["d"]})
    out["descartadas"] = [{"expediente": r["expediente"], "titulo": r["titulo"], "organo": r["organo"],
                           "motivo": r["motivo_clasificacion"], "enlace_placsp": r["enlace_placsp"]} for r in desc]
    out["republicadas_24_11"] = {
        "criterio": "Primer anuncio de licitación anterior al 24/11 con un nuevo anuncio fechado el 24/11; fuera de la lista principal.",
        "expedientes": [dict(r) for r in rep]}
    Path(path).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


def main():
    rows, incl, desc = load()
    rep = load_rep()
    (OUT / "informe.html").write_text(build_html(rows, incl, desc, rep), encoding="utf-8")
    build_xlsx(incl, desc, rep, OUT / "licitaciones.xlsx")
    build_json(incl, desc, rep, OUT / "licitaciones.json")
    print(f"informe.html, licitaciones.xlsx y licitaciones.json generados: {len(incl)} incluidas, {len(desc)} descartadas, {len(rep)} republicadas")


if __name__ == "__main__":
    main()
