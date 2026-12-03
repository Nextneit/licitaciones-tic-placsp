"""Fase 2 (parte determinista): descarga PCAP/PPT/adicionales y extrae su texto página a página.
La lectura de baremo, importes, etc. la hace un subagente por licitación a partir de estos textos."""
import hashlib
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
            pages = _pdf_pages(p) if kind == "pdf" else _docx_pages(p) if kind == "docx" else None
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
        "procedimiento_xml_codigo": rec["procedimiento"], "cpv_xml": rec["cpv_todos"],
        "lotes_xml": [{"lote_id": l.get("lote_id"), "titulo": l.get("titulo"), "cpv": l.get("cpv"),
                       "importes": l.get("importes")} for l in rec["lotes"]],
        "clasificacion_fase1": {k: row[k] for k in ("clasificacion", "motivo_clasificacion", "confianza", "tipos",
                                                    "tipo_principal", "lotes_que_cumplen", "frontera",
                                                    "motivo_frontera")},
    }
    (out / "contexto_xml.json").write_text(json.dumps(ctx, ensure_ascii=False, indent=1), encoding="utf-8")
    return out / "contexto_xml.json"
