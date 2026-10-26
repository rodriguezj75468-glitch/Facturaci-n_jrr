"""Funciones comunes para llenar portales sin depender de selectores exactos."""
import re


def rellenar(page, etiquetas, valor, timeout=3000):
    """Busca un campo por etiqueta, placeholder o nombre (regex, sin importar mayusculas) y lo llena."""
    valor = str(valor)
    for etiqueta in etiquetas:
        patron = re.compile(etiqueta, re.I)
        candidatos = (
            page.get_by_label(patron),
            page.get_by_placeholder(patron),
            page.get_by_role("textbox", name=patron),
        )
        for loc in candidatos:
            try:
                if loc.count() > 0:
                    loc.first.fill(valor, timeout=timeout)
                    return True
            except Exception:
                continue
    return False


def clic(page, textos, timeout=3000):
    """Hace clic en un boton, enlace o texto que coincida con alguno de los patrones."""
    for texto in textos:
        patron = re.compile(texto, re.I)
        candidatos = (
            page.get_by_role("button", name=patron),
            page.get_by_role("link", name=patron),
            page.get_by_text(patron),
        )
        for loc in candidatos:
            try:
                if loc.count() > 0:
                    loc.first.click(timeout=timeout)
                    return True
            except Exception:
                continue
    return False


def pausa(mensaje):
    """Detiene el programa para que tu hagas un paso a mano (captcha, login, etc.)."""
    input(f"\n  >>> {mensaje}\n      Cuando termines, presiona Enter... ")
