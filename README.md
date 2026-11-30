# Hladiny řek ČR

Webová aplikace (PWA) s aktuálními vodními stavy na tocích v ČR z otevřených dat ČHMÚ:
mimořádné stavy (nadstav podle SPA, podstav pod limitem sucha), celková analýza, vyhledávání a mapa.

Data stahuje každých 30 minut GitHub Actions (`scripts/fetch.py`) a zveřejňuje je spolu s aplikací na GitHub Pages.

Zdroj dat: [ČHMÚ – otevřená data](https://opendata.chmi.cz/hydrology/now/), CC BY 4.0.
