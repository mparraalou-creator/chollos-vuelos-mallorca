# Chollos desde Mallorca

Viajes de ida y vuelta baratos desde Palma (PMI) al resto de España, con el precio
estimado después del descuento de residente del 75%.

- `scripts/fetch.py`: descarga de Ryanair el precio más barato de cada día (todo el horario publicado, ~10 meses) y escribe `docs/data.json`.
- `docs/index.html`: la web (pensada para el móvil). Ajustes: precio máximo, noches, destino, solo findes.
- Sección Vueling: la lista pública de rutas de Vueling (sin precios; Vueling bloquea las consultas automáticas de precios) con enlaces a Google Flights.
- `.github/workflows/update.yml`: GitHub Actions descarga los precios dos veces al día y publica la web en GitHub Pages.

El precio con descuento es una **estimación**: Ryanair solo da el precio total y las
tasas de aeropuerto (a las que no se aplica el descuento) se suponen fijas, ajustables en la web.
Usa una API no documentada de Ryanair, que puede cambiar sin aviso.

Para probarla en local: `python scripts/fetch.py` y luego `python -m http.server -d docs`.
