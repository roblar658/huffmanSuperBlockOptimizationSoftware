# Prefiksfri Supernode-komprimering — Visualisering & Sammenligning (v5)

Et selvstendig Python 3- og Tkinter-prosjekt uten eksterne avhengigheter som visualiserer alle tre prinsippene for prefiksfrie supernoder og sammenligner dem direkte mot vanlig Huffman-koding.

## Nytt i v5
- **Økt grense for sammenslåinger (0–200):**
  - Maks antall supersymbol-sammenslåinger er økt fra 35 til **200**, med både glider og tallfelt (`Spinbox`) for presis valg av antall.
  - Viser løpende hvor mange sammenslåinger som faktisk ble brukt på teksten (f.eks. `brukt 64 (maks)` dersom ingen flere gjentatte nabopar finnes).
  - Rask eksakt Huffman-bitlengdeberegning gir umiddelbar `Auto-optimaliser` og live-oppdatering selv helt opp til 200 sammenslåinger.
- **Grønn / rød / nøytral farge rett i eksempel-listen:**
  - Den vanlige nedtrekkslisten for eksempler er byttet ut med en egen fargekodet nedtrekksliste (`ColorSampleDropdown`) der hver rad vises i **grønn** (gevinst), **rød** (tap / ordbok-overhead) eller **ingen farge** (nøytral) med prosentendring.
  - Samme grønn/rød/nøytral fargekoding oppdateres også synkront i tabellen under **2. Eksempler (gevinst)** (med Tk 8.6-sikret `Treeview`-fargeoppslag).

## Resultater fra de innebygde eksemplene

Tabellene under viser de eksakte målingene fra alle de 13 innebygde eksempeltekstene i `src/themes.py`, sammenlignet mot vanlig tegnbasert Huffman-koding (`src/core.py`). Positiv prosent (`+`) betyr sparte bits i favør av blokk-supernoder; negativ prosent (`-`) betyr større totalstørrelse som følge av ordbok-overhead. Alle eksempler er verifisert 100 % prefiksfrie og tapsfrie for både tredekoding og dekoder-supernoder (LUT).

### 1. Standardinnstilling (`max_merges = 10`, `k = 3`-bit LUT)

Oppsummering (totalt inkl. ordbok): **7 gevinst**, **4 tap (ordbok-overhead)**, **2 nøytral**.

| Eksempeltekst | Tegn | Rå UTF-8 (bit) | Brukt `m` | Vanlig payload (bit) | Blokk payload (bit) | Ren bitstrøm | Vanlig totalt (bit) | Blokk totalt (bit) | Total inkl. ordbok | Vurdering |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Serverlogg (gjentatte felt) | 510 | 4080 | 10 | 2483 | 2073 | +16.5 % (+410) | 3507 | 3265 | +6.9 % (+242) | 🟢 Gevinst |
| DNA-sekvens med motiver | 480 | 3840 | 10 | 960 | 40 | +95.8 % (+920) | 1072 | 280 | +73.9 % (+792) | 🟢 Gevinst |
| JSON-data (strukturerte nøkler) | 374 | 2992 | 10 | 1561 | 1193 | +23.6 % (+368) | 2345 | 2153 | +8.2 % (+192) | 🟢 Gevinst |
| HTML-tabell (gjentatte tagger) | 388 | 3104 | 10 | 1481 | 831 | +43.9 % (+650) | 2193 | 1863 | +15.0 % (+330) | 🟢 Gevinst |
| CSV-måledata (sensorlogg) | 266 | 2128 | 10 | 1210 | 756 | +37.5 % (+454) | 1994 | 1572 | +21.2 % (+422) | 🟢 Gevinst |
| Repeterende tekst (sterk gevinst) | 490 | 3952 | 10 | 2039 | 1597 | +21.7 % (+442) | 2695 | 2629 | +2.4 % (+66) | 🟢 Gevinst |
| Python-kode (strukturerte mønstre) | 364 | 2912 | 10 | 1572 | 1188 | +24.4 % (+384) | 2428 | 2372 | +2.3 % (+56) | 🟢 Gevinst |
| Norsk fagtekst (kort avsnitt) | 438 | 3568 | 10 | 1794 | 1711 | +4.6 % (+83) | 2498 | 2751 | -10.1 % (-253) | 🔴 Tap (overhead) |
| Skjev frekvensfordeling (payload vs. ordbok) | 220 | 1760 | 10 | 232 | 25 | +89.2 % (+207) | 320 | 905 | -182.8 % (-585) | 🔴 Tap (overhead) |
| Kort norsk setning (ordbok-overhead) | 63 | 504 | 7 | 243 | 209 | +14.0 % (+34) | 691 | 865 | -25.2 % (-174) | 🔴 Tap (overhead) |
| Mange unike ord og tall (ordbok-tap) | 130 | 1056 | 8 | 629 | 563 | +10.5 % (+66) | 1613 | 1747 | -8.3 % (-134) | 🔴 Tap (overhead) |
| Unike tegn / høy entropi (ingen gevinst) | 90 | 720 | 0 | 592 | 592 | +0.0 % (+0) | 2768 | 2768 | +0.0 % (+0) | ⚪ Nøytral |
| Tilfeldig nøkkelstreng (ingen gjentatte par) | 56 | 448 | 0 | 320 | 320 | +0.0 % (+0) | 1584 | 1584 | +0.0 % (+0) | ⚪ Nøytral |

### 2. Auto-optimalisert antall sammenslåinger (`0–200`, inkl. ordbok, `k = 3`-bit LUT)

Ved bruk av **Auto-optimaliser** (`find_optimal_merges(..., include_codebook=True)`) velges antallet sammenslåinger (`m`) som minimerer total størrelse inkludert ordbok: **9 gevinst**, **0 tap**, **4 nøytral**. Kolonnen *Maks ren bitstrøm* viser tilleggsresultatet når man optimaliserer kun på ren bitstrøm uten ordbok.

| Eksempeltekst | Opt. `m` | Vanlig totalt (bit) | Blokk totalt (bit) | Total inkl. ordbok | Ren bitstrøm (ved opt. `m`) | Maks ren bitstrøm (uten ordbok) | 3-bit LUT-oppslag (Vanlig → Blokk) | Vurdering |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Serverlogg (gjentatte felt) | 48 | 3507 | 1873 | +46.6 % (+1634) | +80.6 % | +93.5 % (`m=69`) | 1033 → 217 | 🟢 Gevinst |
| DNA-sekvens med motiver | 11 | 1072 | 244 | +77.2 % (+828) | +97.9 % | +99.7 % (`m=14`) | 480 → 20 | 🟢 Gevinst |
| JSON-data (strukturerte nøkler) | 38 | 2345 | 1088 | +53.6 % (+1257) | +85.1 % | +95.6 % (`m=48`) | 643 → 91 | 🟢 Gevinst |
| HTML-tabell (gjentatte tagger) | 24 | 2193 | 1307 | +40.4 % (+886) | +77.7 % | +92.6 % (`m=37`) | 561 → 141 | 🟢 Gevinst |
| CSV-måledata (sensorlogg) | 19 | 1994 | 1467 | +26.4 % (+527) | +60.7 % | +78.7 % (`m=37`) | 499 → 198 | 🟢 Gevinst |
| Repeterende tekst (sterk gevinst) | 8 | 2695 | 2591 | +3.9 % (+104) | +16.9 % | +85.7 % (`m=110`) | 835 → 717 | 🟢 Gevinst |
| Python-kode (strukturerte mønstre) | 33 | 2428 | 2161 | +11.0 % (+267) | +56.2 % | +79.4 % (`m=66`) | 639 → 274 | 🟢 Gevinst |
| Norsk fagtekst (kort avsnitt) | 0 | 2498 | 2498 | +0.0 % (+0) | +0.0 % | +30.8 % (`m=64`) | 751 → 751 | ⚪ Nøytral |
| Skjev frekvensfordeling (payload vs. ordbok) | 1 | 320 | 224 | +30.0 % (+96) | +44.8 % | +89.2 % (`m=10`) | 220 → 116 | 🟢 Gevinst |
| Kort norsk setning (ordbok-overhead) | 0 | 691 | 691 | +0.0 % (+0) | +0.0 % | +14.0 % (`m=7`) | 101 → 101 | ⚪ Nøytral |
| Mange unike ord og tall (ordbok-tap) | 1 | 1613 | 1603 | +0.6 % (+10) | +2.9 % | +10.5 % (`m=8`) | 257 → 251 | 🟢 Gevinst |
| Unike tegn / høy entropi (ingen gevinst) | 0 | 2768 | 2768 | +0.0 % (+0) | +0.0 % | +0.0 % (`m=0`) | 232 → 232 | ⚪ Nøytral |
| Tilfeldig nøkkelstreng (ingen gjentatte par) | 0 | 1584 | 1584 | +0.0 % (+0) | +0.0 % | +0.0 % (`m=0`) | 112 → 112 | ⚪ Nøytral |

### Hovedfunn
- **Strukturerte og repeterende data gir størst gevinst:** DNA-sekvenser (**+77.2 %**), JSON (**+53.6 %**), serverlogger (**+46.6 %**), HTML-tabeller (**+40.4 %**) og CSV-måledata (**+26.4 %**) sparer betydelig plass selv når ordboken tas med, og krever langt færre 3-bit LUT-oppslag (f.eks. fra `1033` til `217` på serverloggen og fra `480` til `20` på DNA-sekvensen).
- **Ordbok-balanse er avgjørende på korte/skjeve tekster:** *Skjev frekvensfordeling* går fra **-182.8 % tap** ved `m = 10` til **+30.0 % gevinst** ved `m = 1`. Med auto-optimalisering oppstår det ingen ordbok-tap på noen av eksemplene.
- **Høy entropi uten gjentatte par:** På helt unike eller tilfeldige strenger finnes ingen gjentatte nabopar (`m = 0`), slik at metoden faller tilbake til vanlig Huffman uten overhead.

## Kjøring

```bash
python main.py
```

På Windows kan du også dobbeltklikke `start_windows.bat` etter utpakking.

## Enhetstester

```bash
python -m unittest discover -s tests -v
```
