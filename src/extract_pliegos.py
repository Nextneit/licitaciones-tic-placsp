"""Fase 2 (parte determinista): descarga PCAP/PPT/adicionales y extrae su texto página a página.
La lectura de baremo, importes, etc. la hace un subagente por licitación a partir de estos textos."""
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

from . import download as dl

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "data" / "raw" / "pliegos"
MIN_CHARS_PER_PAGE = 40  # por debajo, la página se considera sin texto (posible escaneo)


def safe_id(rec):
    base = re.sub(r"[^A-Za-z0-9._-]+", "_", rec["folder_id"])[:60]
    return f"{base}_{hashlib.sha1((rec['folder_id'] + '|' + str(rec['organo_id'])).encode()).hexdigest()[:6]}"


def _sniff(path: Path) -> str:
    head = path.read_bytes()[:8]
    if head.startswith(b"%PDF"):
        return "pdf"
    if head.startswith(b"PK"):
        names = zipfile.ZipFile(path).namelist() if zipfile.is_zipfile(path) else []
        if any(n.startswith("word/") for n in names):
            return "docx"
        if any(n.startswith("xl/") for n in names):
            return "xlsx"
        if any(n.startswith("content.xml") or n == "content.xml" for n in names):
            return "odt"
        return "zip"
    if head.startswith(b"\xd0\xcf\x11\xe0"):  # contenedor OLE (doc/xls/ppt antiguos)
        try:
            import olefile
            names = ["/".join(x) for x in olefile.OleFileIO(str(path)).listdir()]
        except Exception:
            return "ole"
        return "doc" if "WordDocument" in names else ("xls" if "Workbook" in names or "Book" in names else "ole")
    if head.startswith(b"<"):
        return "html"
    return "desconocido"


def _pdf_pages(path: Path):
    import pymupdf
    with pymupdf.open(path) as doc:
        return [p.get_text("text") for p in doc]


def _docx_pages(path: Path):
    import xml.etree.ElementTree as ET
    z = zipfile.ZipFile(path)
    root = ET.fromstring(z.read("word/document.xml"))
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paras = ["".join(t.text or "" for t in p.iter(f"{ns}t")) for p in root.iter(f"{ns}p")]
    return ["\n".join(paras)]  # docx no tiene páginas fijas


def _xlsx_pages(path: Path):
    """Una 'página' por hoja, con las filas como texto separado por tabuladores."""
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(path.read_bytes()), data_only=True)  # sin extensión en la caché
    pages = []
    for ws in wb.worksheets:
        rows = []
        for row in ws.iter_rows(values_only=True):
            if any(c is not None for c in row):
                rows.append("\t".join("" if c is None else str(c) for c in row))
        pages.append(f"[HOJA: {ws.title}]\n" + "\n".join(rows))
    return pages


def _html_pages(path: Path):
    """HTML/XML con BeautifulSoup: texto visible con saltos de línea."""
    from bs4 import BeautifulSoup
    raw = path.read_bytes()
    import warnings
    from bs4 import XMLParsedAsHTMLWarning
    warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)
    soup = BeautifulSoup(raw, "html.parser")
    for t in soup(["script", "style"]):
        t.decompose()
    text = soup.get_text("\n")
    return ["\n".join(l.strip() for l in text.splitlines() if l.strip())]


def _doc_pages(path: Path):
    """Texto de un .doc (Word 97-2003) leyendo la tabla de piezas (Clx) con olefile; sin dependencias externas."""
    import struct
    import olefile
    ole = olefile.OleFileIO(str(path))
    wd = ole.openstream("WordDocument").read()
    if struct.unpack_from("<H", wd, 0)[0] != 0xA5EC:
        raise ValueError("no es un documento Word 97-2003")
    flags = struct.unpack_from("<H", wd, 0x0A)[0]
    tbl = ole.openstream("1Table" if flags & 0x0200 else "0Table").read()
    fc_clx, lcb_clx = struct.unpack_from("<II", wd, 0x01A2)
    clx = tbl[fc_clx:fc_clx + lcb_clx]
    i = 0
    while clx[i] == 0x01:  # saltar bloques Prc
        i += 3 + struct.unpack_from("<H", clx, i + 1)[0]
    if clx[i] != 0x02:
        raise ValueError("Clx sin Pcdt")
    size = struct.unpack_from("<I", clx, i + 1)[0]
    plc = clx[i + 5:i + 5 + size]
    n = (size - 4) // 12
    cps = struct.unpack_from(f"<{n + 1}I", plc, 0)
    out = []
    for k in range(n):
        fc = struct.unpack_from("<I", plc, 4 * (n + 1) + 8 * k + 2)[0]
        length = cps[k + 1] - cps[k]
        if fc & 0x40000000:  # texto comprimido (cp1252)
            start = (fc & 0x3FFFFFFF) // 2
            out.append(wd[start:start + length].decode("cp1252", "replace"))
        else:  # UTF-16LE
            out.append(wd[fc:fc + 2 * length].decode("utf-16le", "replace"))
    text = "".join(out).replace("\r", "\n").replace("\x07", "\t").replace("\x0b", "\n").replace("\x0c", "\n")
    return [text]


def render_page_png(pdf_path: Path, page: int, out_png: Path, dpi: int = 110):
    """Renderiza una página (1-indexada) a PNG para leer a mano fórmulas/tablas que son imágenes (sin OCR)."""
    import pymupdf
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with pymupdf.open(pdf_path) as doc:
        doc[page - 1].get_pixmap(dpi=dpi).save(str(out_png))
    return out_png


def prepare(rec, include_additional=True):
    """Descarga y extrae texto de los documentos de una licitación. Devuelve el manifiesto."""
    out = DOCS / safe_id(rec)
    out.mkdir(parents=True, exist_ok=True)
    jobs = [("PCAP", d) for d in rec["pcap"]] + [("PPT", d) for d in rec["ppt"]]
    if include_additional:
        jobs += [("ADICIONAL", d) for d in rec["adicionales"]]
    manifest = {"expediente": rec["folder_id"], "organo_id": rec["organo_id"], "carpeta": str(out.relative_to(ROOT)),
                "documentos": []}
    for n, (rol, d) in enumerate(jobs, 1):
        item = {"rol": rol, "id_xml": d.get("id"), "uri": d.get("uri")}
        if not d.get("uri"):
            item["error"] = "sin URI en el XML"
            manifest["documentos"].append(item)
            continue
        p = dl.fetch(d["uri"], raw=True)
        if p is None:
            item["error"] = "no se pudo descargar"
            manifest["documentos"].append(item)
            continue
        kind = _sniff(p)
        item.update(tipo=kind, bytes=p.stat().st_size)
        try:
            readers = {"pdf": _pdf_pages, "docx": _docx_pages, "xlsx": _xlsx_pages, "doc": _doc_pages, "html": _html_pages}
            pages = readers[kind](p) if kind in readers else None
        except Exception as e:  # PDF corrupto, cifrado, etc.
            pages, item["error"] = None, f"error al leer: {e}"
        if pages is None:
            item.setdefault("error", f"formato no soportado: {kind}")
        else:
            txt = out / f"{n:02d}_{rol}.txt"
            with open(txt, "w", encoding="utf-8") as f:
                for i, t in enumerate(pages, 1):
                    f.write(f"\n=== PÁGINA {i} ===\n{t}\n")
            sin_texto = sum(1 for t in pages if len(t.strip()) < MIN_CHARS_PER_PAGE)
            item.update(texto=str(txt.relative_to(ROOT)), paginas=len(pages), paginas_sin_texto=sin_texto,
                        posible_escaneo=(sin_texto > len(pages) / 2))
            if item["posible_escaneo"]:  # sin OCR disponible (tesseract no instalado)
                item["estado"] = "escaneado, no leído"
                item["error"] = "escaneado, no leído (PDF sin capa de texto; OCR no disponible)"
        manifest["documentos"].append(item)
    (out / "manifiesto.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    return manifest


def write_context(rec, row):
    """Datos del XML y de la fase 1 que el subagente debe contrastar con el pliego."""
    out = DOCS / safe_id(rec)
    ctx = {
        "expediente": rec["folder_id"], "organo": rec["organo"], "titulo": rec["titulo"], "enlace_placsp": rec["link"],
        "fecha_publicacion_xml": rec["fecha_publicacion"], "estado_xml": rec["estado"],
        "importes_xml": rec["importes"], "duracion_xml": rec["duracion"], "cierre_xml": rec["cierre"],
        "procedimiento_xml_codigo": rec["procedimiento"], "nuts": rec.get("nuts"),
        "ccaa": __import__("src.calendario", fromlist=["x"]).ccaa_de(rec.get("nuts")), "cpv_xml": rec["cpv_todos"],
        "lotes_xml": [{"lote_id": l.get("lote_id"), "titulo": l.get("titulo"), "cpv": l.get("cpv"),
                       "importes": l.get("importes")} for l in rec["lotes"]],
        "clasificacion_fase1": {k: row[k] for k in ("clasificacion", "motivo_clasificacion", "confianza", "tipos",
                                                    "tipo_principal", "lotes_que_cumplen", "frontera",
                                                    "motivo_frontera")},
    }
    (out / "contexto_xml.json").write_text(json.dumps(ctx, ensure_ascii=False, indent=1), encoding="utf-8")
    return out / "contexto_xml.json"


def finalize(json_path: Path, ctx_path: Path):
    """Calcula `cierre.coherente` aplicando la regla del pliego desde la fecha de publicación (con festivos
    nacionales y autonómicos) y la compara con la fecha de cierre del XML."""
    from datetime import date
    from . import calendario as cal
    d = json.loads(json_path.read_text(encoding="utf-8"))
    ctx = json.loads(ctx_path.read_text(encoding="utf-8"))
    c = d.setdefault("cierre", {})
    xml = ctx["cierre_xml"] or {}
    c["fecha_hora"] = f"{xml.get('fecha')} {xml.get('hora')}" if xml.get("fecha") else "no consta"
    r = c.get("regla_pliego") or {}
    pub = date.fromisoformat(ctx["fecha_publicacion_xml"])
    ccaa = ctx.get("ccaa")
    tipo, n = r.get("tipo"), r.get("n")
    calc = {"fecha_publicacion_base": pub.isoformat(), "ccaa_calendario": ccaa or "no consta (solo festivos nacionales)"}
    if tipo in ("naturales", "habiles") and isinstance(n, int):
        fin, aplic = cal.fin_plazo(pub, n, tipo, ccaa)
        calc.update(fecha_calculada=fin.isoformat(), festivos_aplicados=aplic)
        c["coherente"] = fin.isoformat() == xml.get("fecha")
    elif tipo == "fecha_expresa" and r.get("fecha_expresa"):
        calc["fecha_calculada"] = r["fecha_expresa"]
        c["coherente"] = str(r["fecha_expresa"])[:10] == xml.get("fecha")  # se compara solo la fecha
    elif tipo:
        c["coherente"] = None
        calc["nota"] = f"regla con base distinta de la publicación en PLACSP ({tipo}); no se puede comprobar"
    else:
        c["coherente"] = None
        calc["nota"] = "el pliego no fija regla ni fecha de cierre; no se puede comprobar"
    c["calculo"] = calc
    json_path.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return c
