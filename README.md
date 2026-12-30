# Hospital Shift Planner

Aplikace pro paralelní plánování směn lékařů v malé nemocnici.

**Autor:** Ondřej Mrkos  
**Třída:** C4c  
**Škola:** SPŠE Ječná  
**Jazyk:** Python 3.12  
**Verze:** 1.0

## Stažení a spuštění aplikace

[Stáhnout hotovou aplikaci pro Windows](https://github.com/MrkosOndra/hospital-planner/releases/latest)

1. Stáhněte soubor HospitalShiftPlanner-v1.0-windows.zip.
2. Rozbalte celý ZIP archiv.
3. Otevřete složku HospitalShiftPlanner.
4. Spusťte HospitalShiftPlanner.exe.

Instalace Pythonu ani vývojového prostředí není nutná.

Je nutné zachovat všechny soubory a složky rozbalené aplikace.

## Hlavní funkce

- Generování přípustných rozpisů směn lékařů.
- Skutečné paralelní zpracování pomocí multiprocessing.
- Konfigurovatelný počet výpočetních procesů.
- Pozastavení, obnovení, restart a zastavení výpočtu.
- Průběžné zobrazování stavu pracovních procesů.
- Hodnocení rozpisů podle preferencí lékařů.
- Grafické uživatelské rozhraní vytvořené pomocí Tkinter.
- Diagnostika konfigurace nemocnice.
- Automatické zaznamenávání průběhu do logů.

## Režimy generování

| Režim | Popis |
| --- | --- |
| UNLIMITED | Vyhledání všech přípustných rozpisů. |
| LIMIT | Vyhledání maximálně zadaného počtu rozpisů. |
| TIMEOUT | Vyhledávání po maximálně zadanou dobu. |

Výpočet může skončit dříve, pokud byly vyčerpány všechny
možnosti.

## Pravidla plánování

Aplikace podporuje:

- Denní a noční směny.
- Individuální dostupnost lékařů.
- Dovolené a časová omezení.
- Minimální a maximální počet směn.
- Týdenní limity směn.
- Omezení po sobě jdoucích směn.
- Požadované kvalifikace lékařů.
- Pravidla spolupráce mezi lékaři.
- Různé počty lékařů podle dne v týdnu.
- Preference denních a nočních směn.

## Konfigurace

Konfigurace nemocnice jsou uložené ve složce config
ve formátu JSON.

Hlavní soubor hospital.json se automaticky načítá
při spuštění grafické aplikace.

| Soubor | Účel |
| --- | --- |
| hospital.json | Hlavní ukázková konfigurace nemocnice. |
| simple_demo.json | Jednoduchá ukázka plánování. |
| stress_test.json | Test zatížení a paralelního zpracování. |
| diagnostic_demo.json | Ukázka neřešitelné konfigurace. |

## Ovládání aplikace

1. Vyberte konfigurační soubor JSON.
2. Nastavte počet pracovních procesů.
3. Vyberte režim generování.
4. Případně nastavte časový nebo početní limit.
5. Klikněte na Spustit výpočet.
6. Sledujte průběh výpočtu a nejlepší nalezený rozpis.

## Funkce navíc

Aplikace obsahuje diagnostiku konfigurace nemocnice.

Diagnostika kontroluje základní personální kapacitu,
dostupnost lékařů a požadované kvalifikace.

Dokáže před samotným generováním odhalit některé důvody,
kvůli kterým nelze vytvořit přípustný rozpis.

Pokud diagnostika žádný problém nenajde, neznamená to
automaticky, že přípustný rozpis existuje.

## Logování

Aplikace automaticky vytváří složku logs.

Logovací soubory obsahují například:

- Spuštění a ukončení aplikace.
- Zahájení výpočtu.
- Informace o pracovních procesech.
- Počty nalezených rozpisů.
- Pozastavení a obnovení výpočtu.
- Důvod ukončení výpočtu.
- Informace o případných chybách.

## Struktura projektu

- gui.py – grafické uživatelské rozhraní.
- main.py – konzolové uživatelské rozhraní.
- src/ – zdrojové moduly aplikace.
- config/ – konfigurační soubory nemocnice.
- tests/ – automatické testy.
- doc/ – složka dokumentace.
- logs/ – automaticky vytvářené logovací soubory.

## Použité technologie

- Python
- Tkinter
- Multiprocessing
- Threading
- JSON
- Logging
- Unittest
- PyInstaller
- Git a GitHub

## Spuštění ze zdrojového kódu

Grafická aplikace:

```powershell
python gui.py
```

Konzolová aplikace:

```powershell
python main.py
```

## Automatické testy

Projekt byl ověřen pomocí 139 automatických testů.

Spuštění testů:

```powershell
python -m unittest discover -s tests -v
```

## Omezení aplikace

Počet možných rozpisů může s rostoucím počtem lékařů
a délkou plánovaného období výrazně narůstat.

Pro rozsáhlá plánování je proto vhodné použít početní
nebo časový limit.

Při předčasném ukončení výpočtu je zobrazen nejlepší
dosud nalezený rozpis, nikoliv nutně nejlepší ze všech
existujících možností.

Aplikace vznikla jako školní projekt a používá modelová
pravidla plánování služeb.
