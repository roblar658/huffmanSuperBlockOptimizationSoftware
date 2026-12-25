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

## Kjøring

```bash
python main.py
```

På Windows kan du også dobbeltklikke `start_windows.bat` etter utpakking.

## Enhetstester

```bash
python -m unittest discover -s tests -v
```
