# Silnice Studio C11 • domy linky 58

Server generuje 29 jednotlivých objektů pro OMSI 2, bez silnic a bez mapových dlaždic. Vstupem je pevný katalog 29 půdorysů. Jedna dobová fotografie je přiřazena ke konkrétní stěně, která odpovídá původnímu výběru C9. Ostatní stěny jsou bez textury. U 12 střech je povolen výřez ortofota. Kontrolní součet vyřadí změněný snímek. Při výpadku zdroje může být textur méně. Změny budov v čase, posun snímků a zjednodušené sklony mohou ovlivnit vzhled.

## Spuštění
V GitHub Actions spusťte Silnice C11 na větvi main, volba line58. Výsledek Studio58_C11 je dostupný jeden den. Vlastní výběr custom načítá studio-c11/input.zip se souborem vyber.json obsahujícím například [16277241,62169960]. Do veřejného repozitáře neukládejte soukromá data. Pro EXE zadejte vlastníka/repozitář a fine-grained token pouze pro daný repozitář s oprávněním Actions read/write. Token nevkládejte do souborů. Sestavení klienta v PowerShellu z kořene repozitáře:

    C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe /nologo /target:winexe /codepage:65001 /optimize+ /r:System.Web.Extensions.dll /r:System.IO.Compression.dll /out:Silnice-Studio-C11.exe .\studio-c11\Cloud11.cs

Alternativně lze použít bezplatné nasazení GitHub Pages + Render podle [DEPLOY.md](DEPLOY.md). Render služba používá HTTPS, bearer token a povolený origin GitHub Pages. Pro vlastní server použijte Python 3.11+, Pillow a `python studio-c11/server.py`. Nastavte tajný `STUDIO_TOKEN` (32 až 128 znaků z A–Z, a–z, číslic a `_+/=-`), `BIND=0.0.0.0` a port `PORT` podle hostingu. `DATA` určuje neveřejný pracovní adresář. Server při běhu čistí úlohy starší než hodinu.

Po rozbalení zkopírujte Sceneryobjects do OMSI 2, zachovejte licence. V editoru vyberte skupinu Silnice CZ. Puvod.json obsahuje polohu středu objektu v pořadí délka, šířka, zdroj výšky a tvaru a použité snímky. Null znamená chybějící foto. Nejde o ověření výsledného vzhledu ve hře.

## Data
Půdorysy a atributy © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL 1.0. Odvozená databáze půdorysů je dostupná v buildings.json za stejných podmínek. Ortofoto ČR © [ČÚZK](https://geoportal.cuzk.gov.cz/), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), výřezy a UV projekce. U snímků Wikimedia Commons jsou uvedeni autoři, odkazy a licence v buildings.json a v Licence.txt výstupu. Snímky jsou mapované pomocí UV souřadnic. Názvy domů a přiřazení mohou odrážet stav v době pořízení.

