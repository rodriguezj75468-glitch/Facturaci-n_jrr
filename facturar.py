#!/usr/bin/env python3
"""Facturador mensual.

Lee los tickets exportados desde el iPhone y genera las facturas (XML + PDF) entrando a los
portales de cada comercio con un navegador automatizado. Tus datos fiscales viven solo en
config.json, en esta computadora.
"""
import argparse
import csv
import importlib
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

from playwright.sync_api import sync_playwright

# Comercios con robot. Agregar uno nuevo = crear comercios/<nombre>.py y registrarlo aqui.
COMERCIOS = {
    "liverpool": "comercios.liverpool",
}

CARPETA_PERFIL = ".perfil_navegador"  # guarda sesiones (login) entre corridas
ARCHIVO_ESTADO = "estado.json"


def leer_json(ruta, defecto=None):
    ruta = Path(ruta)
    if not ruta.exists():
        if defecto is not None:
            return defecto
        sys.exit(f"No encuentro el archivo: {ruta}")
    return json.loads(ruta.read_text(encoding="utf-8"))


def cargar_tickets(ruta):
    """Lee tickets desde .json o desde un .txt por bloques '=== TICKET ==='."""
    archivo = Path(ruta)
    if not archivo.exists():
        sys.exit(f"No encuentro el archivo: {archivo}")
    if archivo.suffix.lower() != ".txt":
        return leer_json(archivo)

    tickets = []
    for bloque in archivo.read_text(encoding="utf-8").split("=== TICKET ==="):
        bloque = bloque.strip()
        if not bloque:
            continue
        ticket = {}
        for linea in bloque.splitlines():
            if ":" not in linea:
                continue
            clave, valor = linea.split(":", 1)
            clave = clave.strip().lower().replace(" ", "_")
            valor = valor.strip()
            if valor:
                ticket[clave] = valor
        if ticket:
            tickets.append(ticket)
    return tickets


def limpiar(texto):
    return re.sub(r"[^A-Za-z0-9_-]+", "-", str(texto)).strip("-")


def dias_desde(fecha_iso):
    try:
        return (date.today() - datetime.strptime(fecha_iso, "%Y-%m-%d").date()).days
    except ValueError:
        return None


def procesar_ticket(context, modulo, ticket, datos, carpeta_salida):
    base = f"{ticket['fecha']}_{limpiar(ticket['comercio'])}_{limpiar(ticket['id'])}"
    carpeta = Path(carpeta_salida) / ticket["fecha"][:7]
    carpeta.mkdir(parents=True, exist_ok=True)
    archivos = []

    def guardar_descarga(descarga):
        ext = Path(descarga.suggested_filename).suffix.lower() or ".bin"
        destino = carpeta / f"{base}{ext}"
        descarga.save_as(destino)
        archivos.append(str(destino))
        print(f"    guardado: {destino.name}")

    page = context.new_page()
    page.on("download", guardar_descarga)
    try:
        modulo.facturar(page, ticket, datos)
        page.wait_for_timeout(2000)
        if any(a.endswith(".xml") for a in archivos):
            return {"estado": "facturado", "archivos": archivos, "error": ""}
        return {"estado": "pendiente", "archivos": archivos, "error": "No se descargo el XML"}
    except Exception as e:  # el error de un ticket no detiene a los demas
        try:
            page.screenshot(path=str(carpeta / f"{base}_error.png"))
        except Exception:
            pass
        return {"estado": "error", "archivos": archivos, "error": str(e)[:300]}
    finally:
        page.close()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tickets", default="tickets.json", help="archivo .json o .txt con los tickets")
    ap.add_argument("--config", default="config.json", help="tus datos fiscales")
    ap.add_argument("--salida", default="facturas", help="carpeta donde se guardan XML y PDF")
    ap.add_argument("--solo", help="procesar solo un comercio (ej. liverpool)")
    ap.add_argument("--inspeccionar", help="abre el portal de un comercio con el Inspector de Playwright")
    args = ap.parse_args()

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            CARPETA_PERFIL, headless=False, accept_downloads=True
        )
        try:
            if args.inspeccionar:
                modulo = importlib.import_module(COMERCIOS[args.inspeccionar.lower()])
                page = context.new_page()
                page.goto(modulo.URL)
                page.pause()
                return

            datos = leer_json(args.config)
            tickets = cargar_tickets(args.tickets)
            estado = leer_json(ARCHIVO_ESTADO, defecto={})

            pendientes = []
            for t in tickets:
                t["id"] = t.get("id") or f"{t['comercio']}-{t['fecha']}-{t.get('folio', '')}"
                clave = t["comercio"].strip().lower()
                if args.solo and clave != args.solo.lower():
                    continue
                if estado.get(t["id"], {}).get("estado") == "facturado":
                    continue
                pendientes.append((clave, t))

            print(f"\nTickets por procesar: {len(pendientes)}")
            for n, (clave, t) in enumerate(pendientes, 1):
                dias = dias_desde(t["fecha"])
                edad = f" (hace {dias} dias)" if dias is not None else ""
                print(f"\n[{n}/{len(pendientes)}] {t['comercio']} - {t['fecha']}{edad} - ${t.get('total', '?')}")
                if clave not in COMERCIOS:
                    estado[t["id"]] = {"estado": "sin_robot", "archivos": [], "error": "Factura este ticket a mano"}
                    print("  Sin robot para este comercio todavia. Factura a mano.")
                else:
                    modulo = importlib.import_module(COMERCIOS[clave])
                    estado[t["id"]] = procesar_ticket(context, modulo, t, datos, args.salida)
                    print(f"  Resultado: {estado[t['id']]['estado']} {estado[t['id']]['error']}")
                Path(ARCHIVO_ESTADO).write_text(json.dumps(estado, indent=2, ensure_ascii=False), encoding="utf-8")

            with open("reporte.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["id", "comercio", "fecha", "total", "estado", "archivos", "error"])
                for t in tickets:
                    e = estado.get(t["id"], {})
                    w.writerow([t["id"], t["comercio"], t["fecha"], t.get("total", ""),
                                e.get("estado", "sin procesar"), " | ".join(e.get("archivos", [])), e.get("error", "")])
            print("\nListo. Reporte: reporte.csv")
        finally:
            context.close()


if __name__ == "__main__":
    main()
