"""Robot de Liverpool (PRIMERA VERSION: hay que calibrarlo con el portal real).

Flujo esperado segun guias publicas: entrar a Facturacion electronica -> aceptar terminos ->
capturar el codigo de facturacion del ticket (20 caracteres) -> capturar RFC y codigo postal ->
generar y descargar XML y PDF. Si algo no se encuentra, el programa te pide hacerlo a mano
y sigue; las descargas se guardan solas aunque las hagas tu.
"""
from comercios.comun import clic, pausa, rellenar

NOMBRE = "Liverpool"
# AJUSTAR: pon aqui la direccion de la pagina de facturacion electronica de Liverpool.
URL = "https://www.liverpool.com.mx"

AVANZAR = [r"^enviar", r"continuar", r"siguiente", r"aceptar"]


def facturar(page, ticket, datos):
    codigo = ticket["codigo_facturacion"].replace(" ", "")
    print(f"  Liverpool: ticket {ticket.get('folio', '')} del {ticket['fecha']}")
    page.goto(URL, wait_until="domcontentloaded")

    # 1) Entrar a la facturacion electronica
    clic(page, [r"factura(ci[oó]n)? electr[oó]nica", r"^factura"])
    page.wait_for_timeout(1500)
    clic(page, [r"acepto", r"t[eé]rminos"])

    # 2) Codigo de facturacion del ticket
    if not rellenar(page, [r"c[oó]digo de factura"], codigo):
        pausa("No encontre el campo del codigo. Llega a esa pantalla (inicia sesion si lo pide).")
        if not rellenar(page, [r"c[oó]digo de factura"], codigo):
            pausa(f"Captura tu el codigo: {codigo}")
    clic(page, AVANZAR)
    page.wait_for_timeout(1500)

    # 3) Datos fiscales (se llenan los que existan en la pantalla)
    rellenar(page, [r"^rfc", r"rfc"], datos["rfc"])
    rellenar(page, [r"nombre|raz[oó]n social"], datos["nombre"])
    rellenar(page, [r"c[oó]digo postal", r"^c\.?\s?p\.?"], datos["codigo_postal"])
    clic(page, AVANZAR)
    page.wait_for_timeout(1500)

    # 4) Cierre asistido: regimen, uso de CFDI, captcha, generar y descargar
    pausa(
        "Revisa los datos, completa lo que falte (regimen: "
        f"{datos.get('regimen_fiscal', '')}; uso de CFDI: {datos.get('uso_cfdi', '')}), "
        "genera la factura y descarga el XML y el PDF. Si ya se descargaron solos, solo presiona Enter."
    )
