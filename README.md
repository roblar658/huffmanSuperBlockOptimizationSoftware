# Prefiksfri Supernode-komprimering — Visualisering & Sammenligning (v5)

Et selvstendig Python 3- og Tkinter-prosjekt uten eksterne avhengigheter som visualiserer alle tre prinsippene for prefiksfrie supernoder og sammenligner dem direkte mot vanlig Huffman-koding.

> 📄 **Teknisk artikkel (PDF):** [Prefix-Free Supernode Text Compression: A Comparative Analysis Against Standard Huffman Coding](Prefix-Free%20Supernode%20Text%20Compression%20%28IEEE%20Paper%29.pdf)

## Nytt i v5
- **Økt grense for sammenslåinger (0–200):**
  - Maks antall supersymbol-sammenslåinger er økt fra 35 til **200**, med både glider og tallfelt (`Spinbox`) for presis valg av antall.
  - Viser løpende hvor mange sammenslåinger som faktisk ble brukt på teksten (f.eks. `brukt 64 (maks)` dersom ingen flere gjentatte nabopar finnes).
  - Rask eksakt Huffman-bitlengdeberegning gir umiddelbar `Auto-optimaliser` og live-oppdatering selv helt opp til 200 sammenslåinger.
- **Grønn / rød / nøytral farge rett i eksempel-listen:**
  - Den vanlige nedtrekkslisten for eksempler er byttet ut med en egen fargekodet nedtrekksliste (`ColorSampleDropdown`) der hver rad vises i **grønn** (gevinst), **rød** (tap / ordbok-overhead) eller **ingen farge** (nøytral) med prosentendring.
  - Samme grønn/rød/nøytral fargekoding oppdateres også synkront i tabellen under **2. Eksempler (gevinst)** (med Tk 8.6-sikret `Treeview`-fargeoppslag).

## Teoretisk rammeverk og kostnadsmodell

Den medfølgende artikkelen analyserer tre komplementære tolkninger av **prefiksfrie supernoder** implementert i programvaren:

1. **Blokk-supernoder (symbolgruppering):** Hyppige ikke-overlappende nabopar ($f \ge 2$) slås iterativt sammen til sammensatte supersymboler som får egne løvnoder i Huffman-treet. Ved statistisk avhengighet mellom nabotegn ($I(X_1; X_2) > 0$) reduseres entropiraten per tegn med halvparten av gjensidig informasjon:
   $$\frac{1}{2} H(X_1, X_2) = H_1(X) - \frac{1}{2} I(X_1; X_2) \le H_1(X)$$
2. **Interne Huffman-supernoder (bunn-opp konstruksjon):** Hver intern node har vekt $w(\text{supernode}) = w(\text{venstre}) + w(\text{høyre})$ og sender aldri ut symboler selv. Det resulterende fulle binærtreet oppfyller eksakt Kraft–McMillan-likhet:
   $$\sum_{i=1}^{|\Sigma|} 2^{-l_i} = 1$$
3. **Dekoder-supernoder ($k$-bit oppslagstabeller / LUT):** De øverste $k$ nivåene ($k \in \{2, 3, 4, 5\}$) flates ut til hierarkiske oppslagstabeller med $2^k$ rader. Et kodeord med lengde $l_i$ krever kun $\lceil l_i / k \rceil$ oppslag i stedet for $l_i$ bit-for-bit-forgreninger, med forventet arbeid $E[\text{oppslag}] = \sum p_i \lceil l_i / k \rceil$, uten å endre en eneste bit i bitstrømmen.

For rettferdig sammenligning mot vanlig Huffman skiller kostnadsmodellen mellom ren bitstrøm ($B_{\text{pay}}$) og totalstørrelse inkludert kanonisk ordbok ($B_{\text{tot}}$):

$$B_{\text{cb}} = 16 + \sum_{s \in \Sigma} \left(16 + 8 \cdot \text{bytes}_{\text{UTF-8}}(s)\right), \qquad B_{\text{tot}} = B_{\text{pay}} + B_{\text{cb}}$$

Etter **Minimum Description Length (MDL)**-prinsippet er en sammenslåing kun netto lønnsom mens payload-reduksjonen overstiger veksten i ordbokstørrelse ($-\Delta B_{\text{pay}} > \Delta B_{\text{cb}}$). Med $\Delta = B_{\text{std}} - B_{\text{blk}}$ og $\delta = 100 \cdot (\Delta / B_{\text{std}})$ klassifiseres hvert eksempel som **Gevinst** ($\Delta > 0,\ |\delta| \ge 0.5\,\%$), **Tap** ($\Delta < 0,\ |\delta| \ge 0.5\,\%$) eller **Nøytral** ($|\delta| < 0.5\,\%$).

## Resultater fra artikkelen og de 13 innebygde eksemplene

Tabellene og figurene under gjengir de empiriske resultatene fra den tekniske artikkelen og de 13 innebygde eksempeltekstene i `src/themes.py` (beregnet med `src/core.py`). Positiv prosent (`+`) betyr sparte bits i favør av blokk-supernoder; negativ prosent (`-`) betyr større totalstørrelse som følge av ordbok-overhead. Alle kjøringer er verifisert 100 % prefiksfrie og tapsfrie for både bit-for-bit tredekoding og $k$-bit LUT-dekoding.

### Utfallsklassifisering (Tabell I i artikkelen, $m = 10$)

| Kategori | Representative eksempler | Hovedmekanisme |
| --- | --- | --- |
| 🟢 **Netto gevinst (Grønn)** | Serverlogg, DNA-motiver, JSON-data, HTML-tabell, CSV-sensorlogg, repeterende tekst, Python-kode | Gjentatte flertegn-mønstre sparer mer payload enn veksten i kanonisk ordbok |
| 🔴 **Netto tap (Rød)** | Norsk fagtekst, skjev frekvensfordeling, kort norsk setning, mange unike ord og tall | Ordbok-overhead $B_{\text{cb}}$ overstiger payload-reduksjonen ved fast $m = 10$ |
| ⚪ **Nøytral (Ingen farge)** | Unike tegn / høy entropi, tilfeldig nøkkelstreng | Ingen gjentatte nabopar ($f < 2$); $0$ sammenslåinger utføres |

![Fig. 1: Effektiv payload-rate mot Shannon-entropi H1(X) og netto totalendring inkl. ordbok på tvers av alle 13 benchmarks](figures/fig1_payload_and_gain.png)
*Fig. 1 (fra artikkelen): (a) Effektiv payload-rate (bit/tegn) sammenlignet mot førsteordens Shannon-entropi $H_1(X)$ for vanlig Huffman og blokk-supernoder ($m = 10$ og optimalt $m^*$); (b) Netto totalendring inkludert kanonisk ordbok på tvers av alle 13 benchmarks.*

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

### 2. Auto-optimalisert antall sammenslåinger (`0–200`, inkl. ordbok, `k = 3`-bit LUT — Tabell II i artikkelen)

Ved bruk av **Auto-optimaliser** (`find_optimal_merges(..., include_codebook=True)`) velges det globale optimumet $m^*$ som minimerer total størrelse inkludert ordbok: **9 gevinst**, **0 tap**, **4 nøytral**. Kolonnen *Maks ren bitstrøm* viser tilleggsresultatet når man optimaliserer kun på ren bitstrøm uten ordbok.

| Eksempeltekst | Opt. $m^*$ | Vanlig totalt (bit) | Blokk totalt (bit) | Total inkl. ordbok | Ren bitstrøm (ved $m^*$) | Maks ren bitstrøm (uten ordbok) | 3-bit LUT-oppslag (Vanlig → Blokk) | Vurdering |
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

### 3. MDL-avveining mellom payload og ordbok (Fig. 2)

![Fig. 2: MDL-avveining mellom payload, ordbok-overhead og totalstørrelse som funksjon av antall sammenslåinger m](figures/fig2_mdl_tradeoff.png)
*Fig. 2 (fra artikkelen): MDL-avveining mellom payload $L_{\text{pay}}(m)$, kanonisk ordbok $L_{\text{cb}}(m)$ og totalstørrelse som funksjon av antall sammenslåinger $m$ for Serverlogg ($m^* = 48$, `1873` bit), JSON-data ($m^* = 38$, `1088` bit) og Norsk fagtekst ($m^* = 0$, `2498` bit).*

### 4. Dekodingshastighet og LUT-minne for $k \in \{2, 3, 4, 5\}$ (Fig. 3)

På tvers av oppslagsbredder $k \in \{2, 3, 4, 5\}$ reduserer flate dekoder-supernoder antall dekodingsoppslag med **opptil 3.70×–4.39× ved $k = 5$** sammenlignet med bit-for-bit tretraversering, med beskjedent tabellminne ($N_{\text{tabeller}} \times 2^k$ rader):

![Fig. 3: Dekodingsakselerasjon og hierarkisk LUT-minnevekst for k = 2, 3, 4, 5](figures/fig3_lut_speedup_memory.png)
*Fig. 3 (fra artikkelen): (a) Reduksjonsfaktor i antall oppslag ($\times$ færre operasjoner mot bit-for-bit traversering) sammenlignet mot ideell øvre grense $k\times$; (b) Totalt antall hierarkiske LUT-rader ($N_{\text{tabeller}} \cdot 2^k$) ved $m = 10$.*

| Eksempeltekst ($m = 10$) | $k = 2$ (fart / rader) | $k = 3$ (fart / rader) | $k = 4$ (fart / rader) | $k = 5$ (fart / rader) |
| --- | ---: | ---: | ---: | ---: |
| Serverlogg (gjentatte felt) | 1.88× (`76` rader) | 2.52× (`96` rader) | 3.03× (`192` rader) | **3.70×** (`384` rader) |
| Python-kode (strukturerte mønstre) | 1.79× (`84` rader) | 2.48× (`104` rader) | 2.87× (`208` rader) | **4.15×** (`256` rader) |
| Norsk fagtekst (kort avsnitt) | 1.78× (`76` rader) | 2.52× (`88` rader) | 2.89× (`192` rader) | **3.94×** (`256` rader) |
| JSON-data (strukturerte nøkler) | 1.81× (`68` rader) | 2.29× (`96` rader) | 3.05× (`160` rader) | **4.39×** (`96` rader) |

### 5. Bryting av 1-bit/tegn-grensen & samlet arkitektur (Fig. 4)

På *Skjev frekvensfordeling* ($n = 220$, $H_1(X) = 0.36$ bit/tegn) viser artikkelen tydelig både begrensningen i vanlig Huffman ($\ge 1$ bit/tegn) og hvordan MDL-optimalisering eliminerer ordbok-overhead:

| Metode (*Skjev frekvensfordeling*, $n = 220$) | Payload (bit) | Payload (bit/tegn) | Total inkl. ordbok (bit) | Total (bit/tegn) | Endring vs. vanlig Huffman |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shannon-entropi $H_1(X)$ (teoretisk grense) | 78.2 | 0.36 | — | — | — |
| Vanlig Huffman ($m = 0$) | 232 | 1.05 | 320 | 1.45 | Referanse |
| Blokk-supernoder — optimal ($m^* = 1$) | **128** | **0.58** | **224** | **1.02** | **+30.0 %** (🟢 Gevinst) |
| Blokk-supernoder — aggressiv ($m = 10$) | 25 | 0.11 | 905 | 4.11 | -182.8 % (🔴 Tap) |

![Fig. 4: Bryting av 1-bit/tegn-grensen på skjev frekvensfordeling og samlet prefiksfri supernode-arkitektur](figures/fig4_breaking_floor_architecture.png)
*Fig. 4 (fra artikkelen): (a) Bryting av 1-bit/tegn-gulvet på Skjev frekvensfordeling ($m^* = 1$ gir `0.58` bit/tegn payload og `1.02` bit/tegn totalt); (b) Samlet prefiksfri supernode-arkitektur med 4-raders $k = 2$ rot-LUT og verifisert Kraft-likhet ($2^{-1} + 2^{-2} + 2^{-3} + 2^{-3} = 1$).*

### Hovedfunn
- **Strukturerte og repeterende data gir størst gevinst:** DNA-motiver (**+77.2 %**), JSON (**+53.6 %**), serverlogger (**+46.6 %**), HTML-tabeller (**+40.4 %**) og CSV-måledata (**+26.4 %**) oppnår betydelig netto innsparing både i payload og totalstørrelse, samtidig som antall 3-bit LUT-oppslag faller drastisk (f.eks. `1033 → 217` på serverloggen og `480 → 20` på DNA-sekvensen).
- **MDL-optimalisering løser ordbok-overhead automatisk:** På korte eller skjeve tekster kan aggressiv sammenslåing blåse opp ordboken raskere enn payload krymper (f.eks. *Skjev frekvensfordeling*: `-182.8 %` ved $m = 10$ → `+30.0 %` ved $m^* = 1$ med `0.58` bit/tegn payload). Med `Auto-optimaliser` oppstår det `0` tap på tvers av alle 13 benchmarks.
- **Sammensatt dekodingsakselerasjon:** $k$-bit dekoder-supernoder reduserer antall dekodingsoppslag med opptil **3.7×–4.4× ved $k = 5$** uten å endre en eneste bit i den komprimerte bitstrømmen, med garantert prefiksfri og 100 % tapsfri rundtur.

## Kjøring

```bash
python main.py
```

På Windows kan du også dobbeltklikke `start_windows.bat` etter utpakking.

## Enhetstester

```bash
python -m unittest discover -s tests -v
```
