# Chollos desde Mallorca

Viajes de ida y vuelta baratos desde Palma (PMI) a España y al resto de Europa. En los
destinos españoles se muestra el precio estimado con el descuento de residente del 75%;
en los europeos, el precio completo (el descuento solo vale en vuelos nacionales).

- `scripts/fetch.py`: descarga de Ryanair y Volotea el precio más barato de cada día (todo el horario publicado, ~10 meses) y escribe `docs/data.json`.
- `docs/index.html`: la web (pensada para el móvil). Ajustes: precio máximo, zona (España / extranjero), noches, destino, solo findes.
- `.github/workflows/update.yml`: GitHub Actions descarga los precios dos veces al día y publica la web en GitHub Pages.

El precio con descuento es una **estimación**: Ryanair solo da el precio total y las
tasas de aeropuerto (a las que no se aplica el descuento) se suponen fijas, ajustables en la web.
Usa una API no documentada de Ryanair, que puede cambiar sin aviso.

Para probarla en local: `python scripts/fetch.py` y luego `python -m http.server -d docs`.
