# Bezplatné nasazení: GitHub Pages + Render

Toto nasazení zveřejní malou webovou stránku na GitHub Pages a spustí Python API na Render Free. Fotografie a geometrie se zpracovávají v API. Výstupní ZIP je dočasný a uživatel si ho stáhne.

## 1. Nasazení API na Render

1. Nahraj soubory projektu na GitHub.
2. Na Renderu vyber **New → Blueprint** a připoj repozitář `objektydoomsi/omsi-objekty`.
3. Render načte `render.yaml`. Nech plán **Free** a vytvoř službu.
4. Po dokončení kopíruj HTTPS adresu služby ve tvaru `https://…onrender.com`.
5. V nastavení služby zkopíruj hodnotu `STUDIO_TOKEN`. Token nikam veřejně nevkládej.

Render Free službu uspává při nečinnosti a soubory na serveru jsou dočasné. Proto si hotový ZIP stáhni hned po dokončení.

## 2. Nasazení stránky na GitHub Pages

1. V repozitáři otevři **Settings → Pages** a jako zdroj vyber **GitHub Actions**.
2. Workflow `.github/workflows/pages.yml` stránku automaticky nasadí po změně `studio-c11/web` nebo po ručním spuštění workflow.
3. Otevři adresu stránky zobrazenou v běhu workflow. Standardně je to `https://objektydoomsi.github.io/omsi-objekty/`.

API povoluje požadavky z originu `https://objektydoomsi.github.io`. Pokud se změní vlastník nebo doména Pages, změň `ALLOWED_ORIGINS` v `render.yaml` a znovu nasaď Render službu.

## 3. Použití

Na stránce zadej HTTPS adresu Render API a tajný `STUDIO_TOKEN`, ověř server a spusť generování. Bez ZIPu se použije katalog linky 58; vlastní ZIP může obsahovat pouze `vyber.json` s ID budov. Stejnou adresu API a token můžeš zadat také v okně **Generovat na serveru** v desktopové aplikaci.

Token je pouze v paměti stránky a neukládá se do `localStorage`. Odesílá se jen na adresu API, kterou zadáš. Veřejný web sám token neobsahuje.

## Limity bezplatné varianty

- Render může API po nečinnosti uspat; první požadavek po uspání se může načítat déle.
- Jedna serverová instance zpracuje jednu úlohu současně.
- Úlohy a cache jsou na dočasném disku Renderu a po restartu služby zmizí.
- Nahraný vlastní ZIP má limit 32 MB.
- API omezuje přístup tajným bearer tokenem a požadavky z webu kontroluje přes `ALLOWED_ORIGINS`.

