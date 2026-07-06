# Fysisk bas for Hygro1D

Primar referens: WUFI Wiki, "Details:Physics"  
https://www.wufi-wiki.com/mediawiki/index.php/Details:Physics

Senast kontrollerad: 2026-07-03

## Princip

Hygro1D ska utvecklas mot WUFI:s beskrivna fysik, men med tydlig stegvis avgransning. WUFI:s modell ar en transient, kopplad varme- och fukttransportmodell. Den ar mer omfattande an Glaser eftersom den hanterar lagring, klimatvariationer, sorption, angdiffusion, flytande transport, sol, nederbord och ytrandvillkor.

For appen betyder det:

- U-varde och stationar Glaser ska vara exakt verifierbara basfunktioner.
- Transient MVP ska ses som en forenklad WUFI-inspirerad modell.
- Full WUFI-lik korrekthet kraver senare tillagg av flytande transport, fuktberoende materialdata och konvergens-/balanskontroller.

## Fysik som ska styra modellen

WUFI beskriver fukttransport i byggmaterial som en kombination av:

- Angdiffusion driven av angtrycksgradient.
- Sorption och fuktlagring beskriven med materialets fuktlagringsfunktion.
- Yt-/sorbattransport och kapillarledning driven av relativ fuktighet.
- Koppling mellan temperatur och fukt eftersom mattnadsangtrycket ar starkt temperaturberoende.

WUFI:s rekommenderade potentialer ar temperatur och relativ fuktighet. Angtryck kan beraknas entydigt fran dessa. Det ar viktigt eftersom temperatur och relativ fuktighet ar kontinuerliga over materialgranser, till skillnad fran vatteninnehall.

## Materialdata

Minimidata for varmeberakning:

- torr densitet
- specifik varmekapacitet
- varmekonduktivitet

Minimidata for fuktberakning:

- angdiffusionsmotstand, mu
- porositet eller max vatteninnehall

Data som behovs for mer WUFI-lik simulering:

- fuktlagringsfunktion eller sorptionskurva
- fri vattenmattnad
- vattenabsorptionskoefficient, A-varde
- fuktberoende flytande transportkoefficienter
- eventuell fuktberoende lambda

Nuvarande Hygro1D har densitet, varmekapacitet, lambda, mu, porositet och valfri sorptionskurva. Det saknar annu kapillar transportkoefficient och fuktberoende lambda.

## Klimat och ytrandvillkor

WUFI anger att relevant uteklimat omfattar:

- lufttemperatur
- relativ fuktighet
- solstralning
- nederbord
- vindhastighet och vindriktning
- langvagig motstralning om nattutstralning ska beraknas

Ytutbyte ska beskrivas med varme- och fuktovergangskoefficienter. WUFI:s text anger typiska medelvarden for varmeovergang pa cirka 17 W/m2K utvandigt och 8 W/m2K invandigt, samt fuktovergangskoefficienter for utvändig och invändig yta. Den noterar ocksa att langvagsstralning kan krava sarskild hantering nar ytan kyls under lufttemperaturen nattetid.

Nuvarande Hygro1D har varmeovergangstal, sd-liknande ytresistans, solabsorptans, emissivitet och en forenklad sky-temperature-offset. Nederbord lagras men transporteras inte in i materialet.

## Berakningsmodell

WUFI:s modell bygger pa kopplade differentialekvationer for:

- varmetransport med varmelagring i torrt material och fukt
- fukttransport med fuktlagring, angdiffusion och flytande transport
- latent varmeeffekt genom evaporation/kondensation och angentalpiflöde

Ekvationerna diskretiseras implicit med finita volymer och losningen sker iterativt. Numerisk noggrannhet beror pa nat, tidssteg och konvergenskriterier. Resultaten bor kontrolleras med plausibilitetskontroller och fuktbalans.

Nuvarande Hygro1D anvander implicit finita volymer for varme och angdiffusion, men saknar full iteration mellan varme/fukt, latent varmeflode, flytande transport och explicit fuktbalansrapport.

## Implementeringsordning framåt

1. Behall U-varde och Glaser som verifierade stationara referenser.
2. Gor transient solver konsekvent i potentialerna temperatur och relativ fuktighet.
3. Lagg till fuktbalansrapport per tidssteg: inflode, utflode, ackumulering och residual.
4. Lagg till fuktberoende lambda som valfri materialfunktion.
5. Lagg till flytande transport driven av RH-gradient, forst som enkel koefficientfunktion.
6. Lagg till nederbordsupptag som ytlig fuktkalla.
7. Lagg till konvergenskontroll och adaptiv varning for grovt nat/tidssteg.
8. Validera mot analytiska fall, darefter mot WUFI-exporterade referensfall.

## Nuvarande modellstatus

| Omrade | Status |
| --- | --- |
| U-varde | Implementerat och testat mot analytisk formel |
| Stationar Glaser | Implementerat och testat for sd-linjar angtrycksprofil |
| Transient varmeledning | Implementerat med implicit finita volymer |
| Transient angdiffusion | Implementerat forenklat |
| Sorptionslagring | Delvis implementerat via sorptionskurva |
| Kondensreserv | Forenklad implementering |
| Flytande transport | Saknas |
| Kapillarledning | Saknas |
| Latent varmeeffekt | Saknas |
| Fuktberoende lambda | Saknas |
| Nederbordsupptag | Saknas i transportmodellen |
| Fuktbalans/konvergensrapport | Saknas |

