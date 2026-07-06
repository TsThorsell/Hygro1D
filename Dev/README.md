# Hygro1D

Forenklad 1D-karnmodell for dynamisk Glaser/hygrotermisk bedomning. Projektet ar en ingenjors-MVP, inte en certifierad EN 15026- eller WUFI-ersattare.

## Innehall

- Lokal webapp med API for U-varde, Glaser och transient berakning.
- Psykrometri: mattnadsangtryck, RH, daggpunkt och absolut fukt.
- Stationart U-varde med Rsi/Rse eller varmeovergangstal.
- Stationar Glaser med temperaturprofil, angtrycksprofil, psat och kondensrisk.
- Materialmodell med sorptionskurva och WUFI-exporterad XML-import.
- Enkel WAC/KLI-lik klimatparser for timdata.
- 1D implicit varmeledning med ytrandvillkor, sol och langvagig nattutstralning.
- Transient angdiffusion med sorptionslagring och forenklad kondensreserv.
- Ventilerad spalt som effektivt luftlager eller ytrandvillkor i projektmodellen.
- Projektinput i JSON utan extra beroenden och YAML om `PyYAML` ar installerat.
- CSV-export och valfri Parquet-export om `pandas` och `pyarrow` ar installerade.
- Transientberakning initieras som standard fran stationar temperatur-/Glaserprofil. Ange `simulation.initial_mode = "constant"` for homogent starttillstand.

## Snabbstart

```powershell
cd Dev
python -m pip install -e .
python -m pytest
python -m hygro1d.cli run examples/simple_wall.json --out out/simple_wall
hygro1d-web
```

Resultat skrivs till `out/simple_wall_nodes.csv`, `out/simple_wall_layers.csv` och `out/simple_wall_summary.json`.
Webbgranssnittet startar normalt pa `http://127.0.0.1:8010`.

## API

- `POST /api/calculate/u-value`
- `POST /api/calculate/glaser`
- `POST /api/calculate/transient`
- `POST /api/projects/load`
- `POST /api/projects/save`

Payload for berakningsendpoints ar `{ "project": <projekt-json> }`.

## Begransningar

- Ingen generell kapillar vattentransport.
- Slagregn lagras som klimatdata men transporteras inte in i konstruktionen i MVP:n.
- Stralningsmodellen ar avsedd for ingenjorsbedomning och ska kalibreras mot WUFI/matdata.
- WUFI interna databaser eller binara projektfiler lases inte.

## Fysisk referens

Den fortsatta utvecklingen ska baseras pa WUFI Wikis fysikbeskrivning:
https://www.wufi-wiki.com/mediawiki/index.php/Details:Physics

Sammanfattning och gap-lista finns i `../References/physics-basis.md`.
