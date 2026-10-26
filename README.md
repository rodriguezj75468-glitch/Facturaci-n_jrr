# Facturador mensual (laptop)

Toma los tickets que capturaste en el iPhone y genera las facturas (XML + PDF) entrando a los
portales de cada comercio. Todo corre en tu computadora; tus datos fiscales no salen de aqui.

**Estado:** solo existe el robot de Liverpool, y es una primera version que hay que calibrar
con el portal real. Los demas comercios quedan marcados como "sin robot".

## Instalacion (una sola vez)
1. Instala Python 3.10 o mas nuevo (python.org).
2. En una terminal, dentro de esta carpeta:
   ```
   pip install -r requirements.txt
   playwright install chromium
   ```
3. Copia `config.example.json` como `config.json` y pon tus datos tal como aparecen en tu
   constancia de situacion fiscal (el nombre sin regimen societario; en CFDI 4.0 debe coincidir exacto).

## Probar con tu ticket de Liverpool
```
python facturar.py --tickets tickets_ejemplo.json --solo liverpool
```
Se abre un navegador. El programa intenta llenar el portal; cuando no encuentra algo (o hay captcha)
te dice que hacer a mano y sigue. Los XML y PDF que descargues se guardan solos en `facturas/AAAA-MM/`.

Antes de correrlo, confirma que el codigo en `tickets_ejemplo.json` coincide letra por letra con el ticket.

## Calibrar el robot
- `python facturar.py --inspeccionar liverpool` abre el portal con el Inspector de Playwright
  para ver como se llaman los campos.
- Ajusta `URL` en `comercios/liverpool.py` a la pagina de facturacion electronica.
- Cuéntame que paso en cada paso y lo ajusto.

## Cada fin de mes
1. Exporta los tickets del iPhone (archivo `tickets.json`) y pasalo a esta carpeta (AirDrop o iCloud Drive).
2. `python facturar.py`
3. Revisa `reporte.csv`: que salio, que fallo y por que. Los ya facturados no se repiten (`estado.json`).

## Privacidad
`config.json`, `tickets.json`, `facturas/` y `.perfil_navegador/` contienen datos personales.
El `.gitignore` ya los excluye; no los subas a GitHub.
