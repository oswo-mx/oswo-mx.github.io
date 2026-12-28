#!/usr/bin/env python3
"""Genera las páginas cortas con vista previa: a/<código>/ (artículos) y s/<sección>/ (secciones).
Lo ejecuta GitHub solo cuando cambia productos.json. No edites las carpetas a/ ni s/ a mano."""
import json, shutil, unicodedata
import urllib.error, urllib.request
from functools import lru_cache
from html import escape
from pathlib import Path
from urllib.parse import quote

SITIO = "https://oswo.mx/"
IMG = "https://ik.imagekit.io/oswo/"
TR = "?tr=w-1200,h-630,cm-pad_resize,bg-FFFFFF,f-jpg"
LOGO = IMG + "LOGOoswo512a.png" + TR
CATS = {"vasos": ("Cristalería", "Vasos"), "copas": ("Cristalería", "Copas"), "jarras": ("Cristalería", "Jarras"),
        "tarros": ("Cristalería", "Tarros"), "servicio": ("Cristalería", "Servicio"), "refractarios": ("Cristalería", "Refractarios"),
        "vajillas": ("Cocina", "Vajillas"), "baterias": ("Cocina", "Baterías"), "sartenes": ("Cocina", "Sartenes"),
        "cacerolas": ("Cocina", "Cacerolas"), "cubiertos": ("Cocina", "Cubiertos"), "accesorios": ("Cocina", "Accesorios")}
AREAS = {"cristaleria": "Cristalería", "cocina": "Cocina"}


def sn(t):
    return "".join(c for c in unicodedata.normalize("NFD", str(t or "")) if not unicodedata.combining(c)).lower().strip()


def frase(t):
    return str(t or "").lower().capitalize()


@lru_cache(maxsize=None)
def buscar_foto(cod):
    """Primera foto del artículo en ImageKit (código-1), o None si no existe."""
    for ext in ("jpg", "jpeg", "png", "webp"):
        url = f"{IMG}{cod}/{cod}-1.{ext}"
        try:
            pedido = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "OSWO-vistas"})
            with urllib.request.urlopen(pedido, timeout=30):
                return url + TR
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise  # ImageKit falló: se detiene sin borrar las páginas anteriores
    return None


def foto(p):
    return buscar_foto(p["codigo"]) or LOGO


def pagina(ruta, titulo, detalle, imagen, destino):
    t, d, i, u = (escape(x, quote=True) for x in (titulo, detalle, imagen, SITIO + ruta))
    salto = json.dumps("/" + destino)
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t}</title>
<meta name="description" content="{d}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="OSWO">
<meta property="og:title" content="{t}">
<meta property="og:description" content="{d}">
<meta property="og:url" content="{u}">
<meta property="og:image" content="{i}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<script>location.replace({salto});</script>
</head>
<body><p><a href="/{escape(destino)}">Ver en OSWO</a></p></body>
</html>
"""
    carpeta = Path(ruta)
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / "index.html").write_text(html, encoding="utf-8")


def main():
    # Si productos.json tiene un error, el programa se detiene aquí y no borra nada.
    datos = json.loads(Path("productos.json").read_text(encoding="utf-8-sig"))
    try:
        grupos = [sn(g) for g in json.loads(Path("grupos.json").read_text(encoding="utf-8-sig"))]
    except (OSError, ValueError):
        grupos = []
    for p in datos:  # consulta las fotos antes de borrar nada
        buscar_foto(p["codigo"])
    for carpeta in ("a", "s"):
        shutil.rmtree(carpeta, ignore_errors=True)

    for p in datos:
        c = quote(str(p["codigo"]), safe="")
        nombre = f"{frase(p.get('tipo'))} {p.get('modelo', '')}".strip()
        detalle = " · ".join(x for x in (f"Código {p['codigo']}", frase(p.get("marca"))) if x)
        pagina(f"a/{c}/", f"{nombre} | OSWO", detalle, foto(p), f"articulo.html?codigo={c}")

    def orden(p):
        g = sn(p.get("grupo"))
        return (grupos.index(g) if g in grupos else len(grupos), p.get("orden") or 999, str(p.get("modelo", "")))

    disponibles = sorted((p for p in datos if (p.get("estado") or "disponible") == "disponible"), key=orden)
    secciones = {k: (f"{a} · {n}", [p for p in disponibles if p.get("categoria") == k]) for k, (a, n) in CATS.items()}
    for k, area in AREAS.items():
        secciones[k] = (area, [p for p in disponibles if CATS.get(p.get("categoria"), ("",))[0] == area])
    for k, (nombre, lista) in secciones.items():
        imagen = next((u for u in (buscar_foto(p["codigo"]) for p in lista) if u), LOGO)
        pagina(f"s/{k}/", f"{nombre} | OSWO", "Catálogo OSWO en CDMX y Estado de México", imagen, f"categoria.html?c={k}")
    print(f"Listo: {len(datos)} artículos y {len(secciones)} secciones")


if __name__ == "__main__":
    main()
