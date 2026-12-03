"""Descarga con caché en disco, limitador de 1 petición/s por dominio y dominio alternativo."""
import hashlib
import threading
import time
import urllib.error
import urllib.robotparser
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CACHE = ROOT / "data" / "cache"
USER_AGENT = "licitaciones-tic-placsp/0.1 (proyecto de investigacion con datos abiertos PLACSP)"
PRIMARY = "contrataciondelsectorpublico.gob.es"
ALTERNATE = "contrataciondelestado.es"
MIN_INTERVAL = 1.0  # segundos entre peticiones al mismo dominio

BASE = f"https://{PRIMARY}/sindicacion"
SOURCES = {
    "643": {
        "zips": [f"{BASE}/sindicacion_643/licitacionesPerfilesContratanteCompleto3_{m}.zip" for m in ("202611", "202612")],
        "live": f"{BASE}/sindicacion_643/licitacionesPerfilesContratanteCompleto3.atom",
    },
    "1044": {
        "zips": [f"{BASE}/sindicacion_1044/PlataformasAgregadasSinMenores_{m}.zip" for m in ("202611", "202612")],
        "live": f"{BASE}/sindicacion_1044/PlataformasAgregadasSinMenores.atom",
    },
}

_lock = threading.Lock()
_last: dict[str, float] = {}


def _wait(domain: str) -> None:
    """Reserva el siguiente hueco de 1 s para el dominio (seguro entre hilos)."""
    with _lock:
        now = time.monotonic()
        at = max(now, _last.get(domain, 0.0) + MIN_INTERVAL)
        _last[domain] = at
    delay = at - now
    if delay > 0:
        time.sleep(delay)


def cache_path(url: str, raw: bool = False) -> Path:
    name = Path(urlparse(url).path).name or "index"
    h = hashlib.sha1(url.split("//", 1)[-1].split("/", 1)[-1].encode()).hexdigest()[:10]
    # La clave no incluye el dominio: el mismo recurso en el dominio alternativo comparte caché.
    return (RAW if raw else CACHE) / f"{h}_{name}"


def _get(url: str, dest: Path, timeout: int = 120) -> None:
    _wait(urlparse(url).netloc)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    tmp = dest.with_suffix(dest.suffix + ".part")
    with urllib.request.urlopen(req, timeout=timeout) as r, open(tmp, "wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    tmp.rename(dest)


OFFICIAL_HOSTS = {PRIMARY, ALTERNATE}  # servicio oficial de datos abiertos (sindicación) y documentos enlazados
_robots: dict[str, urllib.robotparser.RobotFileParser] = {}


def robots_allows(url: str) -> bool:
    """Fuera de los feeds oficiales se comprueba SIEMPRE el robots.txt del host antes de cualquier petición."""
    host = urlparse(url).netloc
    if host in OFFICIAL_HOSTS:
        return True
    if host not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            _wait(host)
            req = urllib.request.Request(f"https://{host}/robots.txt", headers={"User-Agent": USER_AGENT})
            rp.parse(urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace").splitlines())
        except Exception:
            rp.disallow_all = True  # sin robots.txt legible, no se accede
        _robots[host] = rp
    return _robots[host].can_fetch(USER_AGENT, url)


def fetch(url: str, raw: bool = False, retries: int = 2) -> Path | None:
    """Devuelve la ruta en caché; descarga si falta. None si el recurso no existe (404) en ambos dominios."""
    dest = cache_path(url, raw)
    if dest.exists():
        return dest
    if not robots_allows(url):
        print(f"[bloqueado por robots.txt] {url}")
        return None
    dest.parent.mkdir(parents=True, exist_ok=True)
    candidates = [url, url.replace(PRIMARY, ALTERNATE)] if PRIMARY in url else [url]
    last_err = None
    for u in candidates:
        for attempt in range(retries + 1):
            try:
                _get(u, dest)
                if u != url:
                    print(f"[aviso] usado dominio alternativo para {url}")
                return dest
            except urllib.error.HTTPError as e:
                last_err = e
                if e.code == 404:
                    break
            except Exception as e:  # red, timeout...
                last_err = e
            time.sleep(2 * (attempt + 1))
    print(f"[error] no se pudo descargar {url}: {last_err}")
    return None
