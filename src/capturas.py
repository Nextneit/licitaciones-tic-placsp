"""Capturas del informe con Playwright (Chromium headless) y comprobaciones de maqueta."""
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
URL = (ROOT / "output" / "informe.html").as_uri()
IMG = ROOT / "docs" / "img"

CHECK = """() => {
  const out = {};
  const de = document.documentElement;
  out.overflowX = de.scrollWidth - de.clientWidth;
  const bad = [];
  document.querySelectorAll('body *').forEach(el => {
    if (el.closest('.tw') || el.closest('svg')) return;
    if (el.scrollWidth > el.clientWidth + 2 && getComputedStyle(el).overflowX === 'visible') {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && el.clientWidth > 0 && el.offsetParent !== null) bad.push(el.tagName + '.' + el.className + ' ' + (el.textContent||'').slice(0,40));
    }
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.right > de.clientWidth + 2 && !el.closest('.tw') && el.offsetParent !== null) bad.push('FUERA ' + el.tagName + '.' + el.className);
  });
  out.desbordes = bad.slice(0, 10);
  const txt = document.body.innerText;
  out.cadenasMalas = ['undefined', 'None', 'NaN', '[object', 'null'].filter(s => txt.includes(s));
  out.vacios = [...document.querySelectorAll('dd,td,li,.title,.exp')].filter(e => e.offsetParent !== null || e.closest('details')).filter(e => !e.textContent.trim()).length;
  out.tarjetas = document.querySelectorAll('details.card').length;
  return out;
}"""


def main():
    res = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = b.new_context(viewport={"width": 1280, "height": 900}, color_scheme=scheme)
            pg = ctx.new_page()
            pg.goto(URL)
            pg.wait_for_load_state("load")
            pg.screenshot(path=str(IMG / f"informe-{scheme}-resumen.png"), full_page=False)
            pg.add_style_tag(content=".filters{position:static!important}")
            pg.evaluate("document.querySelectorAll('details.card')[0].open = true")
            pg.locator("details.card").first.scroll_into_view_if_needed()
            pg.locator("details.card").first.screenshot(path=str(IMG / f"informe-{scheme}-tarjeta.png"))
            pg.evaluate("document.querySelectorAll('details').forEach(d => d.open = true)")
            res[scheme] = pg.evaluate(CHECK)
            pg.screenshot(path=str(IMG / f"informe-{scheme}-completo.png"), full_page=True)
            if scheme == "light":
                pg.add_style_tag(content=".filters{position:static!important}")
                pg.locator("details.annex").nth(1).screenshot(path=str(IMG / "informe-anexo-republicadas.png"))
            ctx.close()
        # móvil
        ctx = b.new_context(viewport={"width": 390, "height": 800}, color_scheme="light", device_scale_factor=2)
        pg = ctx.new_page()
        pg.goto(URL)
        pg.evaluate("document.querySelectorAll('details.card')[3].open = true")
        res["movil"] = pg.evaluate(CHECK)
        pg.screenshot(path=str(IMG / "informe-movil.png"), full_page=False)
        ctx.close()
        # impresión (PDF) con tarjetas desplegadas
        ctx = b.new_context(color_scheme="light")
        pg = ctx.new_page()
        pg.goto(URL)
        pg.emulate_media(media="print")
        pg.pdf(path=str(IMG.parent.parent / "data" / "cache" / "informe_print.pdf"), format="A4", print_background=True)
        ctx.close()
        # filtros
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page()
        pg.goto(URL)
        pg.select_option("#cat", "IA")
        res["filtro_IA"] = pg.inner_text("#count")
        pg.select_option("#cat", "")
        pg.fill("#q", "docuware")
        res["filtro_texto"] = pg.inner_text("#count")
        pg.fill("#q", "")
        pg.check("input[data-tag=frontera]")
        res["filtro_frontera"] = pg.inner_text("#count")
        pg.uncheck("input[data-tag=frontera]")
        pg.select_option("#est", "cerrada")
        res["filtro_cerradas"] = pg.inner_text("#count")
        pg.select_option("#est", "")
        pg.fill("#imin", "30000")
        pg.fill("#imax", "60000")
        res["filtro_importe_30_60k"] = pg.inner_text("#count")
        ctx.close()
        b.close()
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
