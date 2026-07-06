# WUFI Pro-utvardering och MVP-avgransning

Senast uppdaterad: 2026-07-03

## Sammanfattning

WUFI Pro ar ett moget 1D-program for transient hygrotermisk simulering av byggnadsdelar. Det ar betydligt mer omfattande an en dynamisk Glaser-berakning: det hanterar kopplad varme- och fukttransport, materialdatabas, klimatdatabas, sol, langvagig stralning, slagregn, sorption, kapillartransport, numeriska installningar, resultatgrafer och valideringspraxis.

En forenklad ingenjors-MVP ar rimlig om den tydligt avgransas till beslutsstod for egna typfall. Den ska inte beskrivas som en WUFI-ersattare eller ett certifierat EN 15026-verktyg innan den har validerats mot analytiska fall, egna matningar och WUFI-jamforelser.

## WUFI Pro i korthet

WUFI Pro beskrivs av Fraunhofer IBP som standardprogram for fuktbedomning av klimatskal. Programmet gor endimensionella hygrotermiska berakningar och kan beakta inbyggd fukt, slagregn, solstralning, langvagig stralning, kapillartransport och sommarkondens. Materialdatabasen anges innehalla omkring 600 material och klimatdata omkring 149 platser.

Viktiga delsystem:

- Projekt/case-hantering med flera berakningsfall.
- Lageruppbyggnad med material, tjocklek, numeriskt nat och monitorpositioner.
- Orientering, lutning och hojd for klimatlaster.
- Ytrandvillkor for varmeovergang, angdiffusion, stralning och regnupptag.
- Uteklimat fran databas eller fil.
- Inneklimat fran fil, konstant klimat eller standardmodeller.
- Implicit finita volymer for kopplad varme- och fukttransport.
- Resultat som profiler, tidsserier, total vattenhalt, lagerfukt och filmdata.
- Add-ons for bland annat mogel- och korrosionsbedomning.

## Dynamisk Glaser jamfort med full WUFI-modell

En klassisk Glaser-kalkyl ar stationar, arbetar huvudsakligen med angdiffusion och vinterkondens, och saknar normal hantering av sorption, kapillartransport, slagregn, solvarmning, nattutstralning och sommarkondens.

Den foreslagna MVP:n ska ligga mellan Glaser och WUFI:

- Transient tidsteg med timdata.
- Temperaturberoende mattnadsangtryck och angdiffusion.
- Sorptionskurva som fuktlagring nar materialdata finns.
- Förenklad kondensreserv nar RH overstiger 100 %.
- Sol- och langvagsrandvillkor.
- Ventilerad spalt som luftnod eller effektivt ytrandvillkor.

MVP:n ska uttryckligen inte omfatta generell kapillar vattentransport, slagregnsupptag i porosa ytor med omfordelning, full kopplad latent varmeeffekt eller validerad skadebedomning.

## Filformat och licensrisk

Rekommenderad policy ar att bara anvanda oppna eller exporterade format:

- WAC/KLI-klimatfiler dar specifikation eller exempeldata kan bekraftas.
- WUFI-exporterade material-XML via programmets export/importfunktion.
- Egna JSON/YAML-projektfiler for intern modell.

Undvik direktlasning av WUFIs interna databaser eller binara projektformat utan uttryckligt tillstand. Det kan skapa licens-, upphovsratts- och underhallsrisker. Om WUFI-data anvands i professionella projekt bor kallfil, version och licensstatus loggas tillsammans med berakningen.

## Rekommenderad utvecklingsordning

1. Psykrometri och materialmodell.
2. Klimat- och materialimport for sma testfiler.
3. Stationar Glaser och transient varmeledning.
4. Transient angdiffusion med sorption och kondensreserv.
5. Sol, langvagsstralning och ytrandvillkor.
6. Ventilerad spalt som forenklad luftnod.
7. Resultatexport och jamforelsefall mot WUFI.
8. Enkel UI nar berakningskarnan ar stabil.

Se aven `References/physics-basis.md` for den fysikbas som appen ska utvecklas mot enligt WUFI Wiki-sidan "Details:Physics".

## Komplexitetsbedomning

- Ingenjors-MVP for egna typfall: 2-6 veckor for anvandbar karnfunktion, beroende pa datatillgang och valideringskrav.
- Robust verktyg med UI, import, batchning och rapporter: 2-4 manader.
- WUFI-lik allman solver med validering, materialdatabas och skadebedomning: forsknings- och produktprojekt over langre tid.

## Kallor

- WUFI Pro: https://wufi.de/en/software/wufi-pro/
- Downloads och manualer: https://wufi.de/en/service/downloads/
- Weather files: https://wufi.de/en/service/downloads/creating-weather-files/
- Climate file creation: https://wufi.de/en/service/downloads/creation-of-your-own-climate-files-for-wufi/
- Material XML import: https://wufi.de/en/wp-content/uploads/sites/11/How-to-import-an-xml-file.pdf
- Physical background: https://www.wufi-wiki.com/mediawiki/index.php/Details%3APhysics
- Validation: https://wufi.de/en/software/validation/
