#!/usr/bin/env python3
# -*- coding: utf-8 -*-
from __future__ import annotations

import sys, re, argparse
from pathlib import Path
from urllib.parse import urlencode, urljoin, urlparse
from urllib.request import Request, urlopen
from bs4 import BeautifulSoup, NavigableString

try:
    import mammoth
except ImportError:
    mammoth = None

ARTICLE_RE = re.compile(r"""\b(?:art\.?|artículo|articulo)\s+(?P<num>\d{1,4}(?:\.\d{1,4})*(?:\.?\s*[ºª])?)\s+(?P<ley>[A-Za-zÁÉÍÓÚÜÑáéíóúüñ][A-Za-zÁÉÍÓÚÜÑáéíóúüñ\.]{1,30})\b""", re.I | re.X)

BOE_BASE = "https://www.boe.es"
BOE_SEARCH = BOE_BASE + "/buscar/legislacion.php"
ACT_MARK = "/buscar/act.php?id="

def http_get(u: str, timeout: int) -> str:
    r = Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}, method="GET")
    with urlopen(r, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")

def norm_ley(s: str) -> str:
    return s.strip().rstrip(".").upper()

def base_num(num: str) -> str:
    num = re.sub(r"\s*[ºª]\s*$", "", num.strip()).rstrip(".")
    return num.split(".", 1)[0]

def search_url(ley: str) -> str:
    return BOE_SEARCH + "?" + urlencode({
        "campo[2]": "TITULOS", "dato[2]": ley, "accion": "Buscar", "checkbox_solo_tit": "S",
        "sort_field[0]": "PESO", "sort_order[0]": "desc"
    })

def norm_boe_url(u: str) -> str:
    a = urljoin(BOE_BASE, u)
    p = urlparse(a)
    if p.netloc.endswith("boe.es"):
        a = BOE_BASE + p.path + (("?" + p.query) if p.query else "")
    return a

def first_act_url(ley: str, timeout: int) -> str:
    soup = BeautifulSoup(http_get(search_url(ley), timeout), "lxml")
    for a in soup.select("a[href]"):
        href = (a.get("href") or "").strip()
        if not href:
            continue
        au = norm_boe_url(href)
        if ACT_MARK in au:
            return BOE_BASE + au[au.find(ACT_MARK):]
    return ""

def extract_div(act_html: str, base: str) -> str:
    soup = BeautifulSoup(act_html, "lxml")
    d = soup.find("div", id=f"a{base}", class_=lambda c: c and "bloque" in c.split())
    return str(d) if d else ""

def docx_to_html(p: Path) -> str:
    if mammoth is None:
        raise RuntimeError("Falta dependencia: pip install mammoth")
    with p.open("rb") as f:
        return mammoth.convert_to_html(f).value

def insert_boe(body: str, timeout: int) -> str:
    act_url: dict[str, str] = {}
    act_html: dict[str, str] = {}
    div_cache: dict[tuple[str, str], str] = {}
    soup = BeautifulSoup(body, "lxml")

    def get_div(ley: str, base: str) -> tuple[str, str]:
        if ley not in act_url:
            act_url[ley] = first_act_url(ley, timeout)
        u = act_url[ley]
        if not u:
            return "", ""
        if ley not in act_html:
            act_html[ley] = http_get(u, timeout)
        h = act_html[ley]
        if not h:
            return u, ""
        k = (ley, base)
        if k not in div_cache:
            div_cache[k] = extract_div(h, base)
        return u, div_cache[k]

    nodes: list[NavigableString] = []
    for n in soup.find_all(string=True):
        if not isinstance(n, NavigableString) or not n.strip():
            continue
        pn = n.parent.name if n.parent else ""
        if pn in ("script", "style"):
            continue
        if ARTICLE_RE.search(str(n)):
            nodes.append(n)

    for node in nodes:
        s = str(node)
        ms = list(ARTICLE_RE.finditer(s))
        if not ms:
            continue
        out = []
        last = 0
        for m in ms:
            a, b = m.span()
            if a > last:
                out.append(NavigableString(s[last:a]))
            raw = s[a:b]
            ley = norm_ley(m.group("ley"))
            base = base_num(m.group("num"))

            sp = soup.new_tag("span"); sp["class"] = ["ref"]; sp.string = raw
            out.append(sp)

            u, div = get_div(ley, base)

            det = soup.new_tag("details"); det["class"] = ["boe"]; det["open"] = ""
            sm = soup.new_tag("summary"); sm.string = f"BOE · {ley} · art. {base}" + (f" · {u}" if u else "")
            det.append(sm)

            ctr = soup.new_tag("div"); ctr["class"] = ["boe-controls"]
            ok = soup.new_tag("button", type="button"); ok["class"] = ["btn", "btn-ok"]; ok.string = "Válida"
            bad = soup.new_tag("button", type="button"); bad["class"] = ["btn", "btn-bad"]; bad.string = "Inválida"
            ctr.append(ok); ctr.append(bad); det.append(ctr)

            cont = soup.new_tag("div"); cont["class"] = ["boe-html"]
            if u and div:
                frag = BeautifulSoup(div, "lxml")
                ft = frag.find(True)
                cont.append(ft if ft is not None else NavigableString(div))
            elif u and not div:
                cont.append(NavigableString(f"No se encontró el bloque del artículo (id=a{base} class=bloque) en esa norma."))
            else:
                cont.append(NavigableString(f"No se encontró norma BOE para '{ley}'."))
            det.append(cont)
            out.append(det)
            last = b
        if last < len(s):
            out.append(NavigableString(s[last:]))
        for x in reversed(out):
            node.insert_after(x)
        node.extract()

    return str(soup)

def wrap(title: str, body: str) -> str:
    return f"""<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>
body{{font-family:system-ui,-apple-system,Segoe UI,Roboto,Arial,sans-serif;margin:24px;line-height:1.45}}
.ref{{font-weight:700;background:rgba(255,230,120,.35);padding:0 .2em;border-radius:4px}}
details.boe{{margin:.6em 0 1.2em;padding:.6em .8em;border:1px solid rgba(0,0,0,.15);border-radius:10px;background:#fff7e6;transition:background-color .12s ease}}
details.boe>summary{{cursor:pointer;font-weight:650}}
details.boe.is-valid{{background:#e6ffe8}}
details.boe.is-invalid{{background:#ffe6e6}}
.boe-controls{{margin-top:.55em;display:flex;gap:.5em;align-items:center}}
.btn{{border:1px solid rgba(0,0,0,.18);border-radius:10px;padding:.25em .6em;cursor:pointer;font-weight:650;background:#fff}}
.btn-ok{{color:#0a7a2a;border-color:rgba(10,122,42,.35)}}
.btn-bad{{color:#a40000;border-color:rgba(164,0,0,.35)}}
.boe-html{{margin-top:.6em;padding-top:.6em;border-top:1px dashed rgba(0,0,0,.2)}}
</style><script>
document.addEventListener('click',e=>{{const t=e.target;if(!t||!t.classList)return;
if(t.classList.contains('btn-ok')){{const b=t.closest('details.boe');if(!b)return;b.classList.add('is-valid');b.classList.remove('is-invalid');e.preventDefault();}}
else if(t.classList.contains('btn-bad')){{const b=t.closest('details.boe');if(!b)return;b.classList.add('is-invalid');b.classList.remove('is-valid');e.preventDefault();}}
}});
</script></head><body>{body}</body></html>"""

def main() -> int:

    print("┬  ┌─┐┬ ┬┌─┐┌─┐┬─┐┌─┐┌┐┌┌─┐┬┌─┐")
    print("│  ├─┤│││├─┘├─┤├┬┘├─┤││││ ││├─┤")
    print("┴─┘┴ ┴└┴┘┴  ┴ ┴┴└─┴ ┴┘└┘└─┘┴┴ ┴ v.0.1")
    print("Revisión semiautomática de artículos citados en DOCX jurídicos - By JC Rueda")
    print("github.com/disketteomelette - CC 3.0 BY - Algunos derechos reservados")
    print(" ")

    ap = argparse.ArgumentParser(description="DOCX->HTML (mammoth) + inserción de bloques BOE por referencia.")
    ap.add_argument("file", help="Ruta al .docx")
    ap.add_argument("--timeout", type=int, default=25, help="Timeout HTTP (segundos), default 25")
    a = ap.parse_args()

    p = Path(a.file)
    if not p.exists():
        print(f"ERROR: no existe: {p}", file=sys.stderr); return 2
    if p.suffix.lower() != ".docx":
        print("ERROR: Esta implementación usa mammoth y requiere .docx.", file=sys.stderr); return 2

    try:
        body = docx_to_html(p)
    except Exception as e:
        print(f"ERROR convirtiendo DOCX->HTML: {e}", file=sys.stderr); return 2

    try:
        merged = insert_boe(body, a.timeout)
    except Exception as e:
        print(f"ERROR insertando bloques BOE: {e}", file=sys.stderr); return 2

    out = p.with_name(f"{p.stem}_resultados.html")
    out.write_text(wrap(out.name, merged), encoding="utf-8", errors="strict")
    print(str(out))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
