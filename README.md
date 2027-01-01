<img src="docs/ikon.svg" width="96" align="right" alt="Magyarország térképe sugárjellel és színskálával">

# Háttérsugárzás Magyarország – Home Assistant

Egy kiválasztott magyar mérőállomás háttérsugárzási adatát hozza be a Home Assistantba, öt grafikus kártyával. Az adatok a [katasztrófavédelem aktuális adatsorából](https://www.katasztrofavedelem.hu/modules/hattersugarzas/aktualis_adatsor) származnak. API-kulcs nem kell.

![A kártyák sötét és világos témában](docs/kartyak.webp)

*Mintaadatok: a grafikonok előzménye és a barcsi 322 nSv/h nem valós mérés. A rétsági kártya azt mutatja, amikor 24 órán túl nincs új adat.*

<!-- ha-marketplace:exclude-start -->
## Telepítés

Home Assistant 2026.2 vagy újabb kell hozzá.

### Marketplace-ből (Home Assistant 2026.11-től)

A HACS a 2026.11-es verziótól Marketplace néven a Home Assistant része.

[![Megnyitás a Home Assistantban](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=LouiS22&repository=ha-magyar-hattersugarzas&category=integration)

Vagy kézzel:

1. **Beállítások > Marketplace > Hozzáadás hivatkozásból**: a **GitHub-hivatkozás** mezőbe illeszd be ezt a címet: `https://github.com/LouiS22/ha-magyar-hattersugarzas`. Ha még nem kapcsoltad össze a GitHub-fiókoddal, előbb ezt kéri.
2. Nyisd meg a listában a **Háttérsugárzás Magyarország** bejegyzést, és válaszd a **Telepítés** gombot.
3. Ha a Home Assistant újraindítást kér, indítsd újra.

### HACS-szal (Home Assistant 2026.10-ig)

1. HACS > ⋮ > **Egyéni tárolók**: add hozzá ezt a címet: `https://github.com/LouiS22/ha-magyar-hattersugarzas`, típusa **Integráció**.
2. Keresd meg a **Háttérsugárzás Magyarország** bejegyzést, és töltsd le.
3. Indítsd újra a Home Assistantot.

### Kézzel

Másold a `custom_components/hattersugarzas` mappát a konfigurációs mappád `custom_components` könyvtárába, majd indítsd újra a Home Assistantot.
<!-- ha-marketplace:exclude-end -->

## Beállítás

[![Integráció hozzáadása](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=hattersugarzas)

1. **Beállítások > Eszközök és szolgáltatások > Integráció hozzáadása > Háttérsugárzás Magyarország**.
2. Válaszd ki a nyelvet (alapból magyar), majd a helyszínt a legördülő menüből és a frissítés gyakoriságát.
3. **Frissítsd az oldalt**: számítógépen Ctrl+F5, telefonon zárd be teljesen, majd nyisd meg újra az alkalmazást.
4. A műszerfal szerkesztésekor: **Kártya hozzáadása > Kártya szerint**, és keress a „háttérsugárzás” szóra. Az **Entitás szerint** fülön a helyszín szenzorát kiválasztva is megjelennek (Home Assistant 2026.6-tól).

<img src="docs/helyszin.webp" width="320" alt="A helyszín és a frissítés gyakoriságának kiválasztása">

- Az előre kiválasztott állomás az otthonodhoz legközelebbi.
- A listában azok az állomások szerepelnek, amelyek az elmúlt 24 órában küldtek adatot.
- Több településen több üzemeltető is mér, akár eltérő értékekkel, ezért áll a név után zárójelben az üzemeltető.
- További helyszínhez add hozzá újra az integrációt.

### Nyelv

A kártyák, a szenzorok és a beállító ablakok alapból magyarul jelennek meg, akkor is, ha a Home Assistant angol nyelvű. Az angolt az integráció fogaskerék ikonjával választhatod, több helyszínnél mindegyiknél külön. A kártyákon a **Nyelv / Language** mezővel ettől eltérő nyelv is megadható.

### Helyszín módosítása

Az integráció oldalán, a helyszín ⋮ menüjében válaszd az **Újrakonfigurálás** pontot.

- Az új helyszín új szenzorokat kap, a régiek törlődnek, így a két állomás előzményei nem keverednek.
- Az automatizálásokban az új azonosítókat kell megadni.
- Ha csak egy helyszín van beállítva, a kártyák maguktól az újra váltanak. Az egyedi névvel ellátott kártyákon a szenzort neked kell kiválasztanod.

### Frissítés gyakorisága

Az integráció 15 perc és 24 óra között beállítható időnként nézi meg, van-e új mérés. Alapból 15 percenként, később a fogaskerék ikonnal módosíthatod.

- A Home Assistant újraindításakor nincs lekérdezés: az utolsó tárolt mérés látszik, és az eredeti ütemezés folytatódik.
- Ha a forrás éppen nem érhető el, az utolsó mérés látszik, és a következő esedékes időpontban újra próbálkozik.
- Ha soron kívül szeretnél frissíteni, használd a `homeassistant.update_entity` műveletet a helyszín szenzorán:

```yaml
action: homeassistant.update_entity
data:
  entity_id: sensor.veszprem_hm_hattersugarzas
```

### Jelzés, ha nincs új adat

Ha 24 órán túl sem érkezik új mérés, az utolsó érték látható marad, és ezt jelzik a kártyák, a **Beállítások > Rendszer > Javítások** oldal és az **Elavult adat** érzékelő. A jelzés magától megszűnik, amint új mérés érkezik. Az integráció ezt az ellenőrzésekkor vizsgálja, ezért a jelzés legfeljebb egy ellenőrzésnyi időt késhet.

### Frissítés új verzióra

1. Telepítsd az új verziót: a **Beállítások > Frissítések** oldalon, Home Assistant 2026.10-ig pedig a HACS-ban.
2. Indítsd újra a Home Assistantot.
3. Töltsd újra az oldalt: számítógépen Ctrl+F5, telefonon zárd be teljesen, majd nyisd meg újra az alkalmazást. Enélkül a régi kártyák maradnak betöltve, és a beállító ablakban felirat helyett kulcs jelenhet meg, például `update_minutes`.

## Szenzorok

Minden helyszínhez négy szenzor tartozik. Az azonosítókban a település és az üzemeltető szerepel, például:

| Szenzor | Azonosító | Tartalom |
|---|---|---|
| Háttérsugárzás | `sensor.veszprem_hm_hattersugarzas` | mért érték, nSv/h |
| Sugárzási szint | `sensor.veszprem_hm_sugarzasi_szint` | `normal`, `warning` vagy `alert` (Normál érték, Figyelmeztetés, Riasztás) |
| Mérés időpontja | `sensor.veszprem_hm_meres_idopontja` | az állomás utolsó mérése |
| Elavult adat | `binary_sensor.veszprem_hm_elavult_adat` | bekapcsol, ha 24 órán túl nincs új mérés |

Ha hozzáadáskor az angol nyelvet választod, az azonosítók is angolok lesznek, például `sensor.veszprem_hm_background_radiation`. A nyelv későbbi módosítása az azonosítókat nem változtatja meg.

A **Háttérsugárzás** szenzor attribútumai:

| Attribútum | Tartalom |
|---|---|
| `station`, `operator`, `station_code` | a mérőállomás neve, üzemeltetője és kódja |
| `measured_at` | a mérés időpontja |
| `level`, `level_color` | a sugárzási szint és a hozzá tartozó szín |
| `stale` | `true`, ha 24 órán túl nincs új mérés |

Az **Elavult adat** érzékelő attribútumai:

| Attribútum | Tartalom |
|---|---|
| `last_checked` | az utolsó ellenőrzés ideje |
| `last_check_ok` | sikerült-e az utolsó ellenőrzés |
| `next_check` | a következő ellenőrzés ideje |

## Színkódok (az adatforrás szerint)

| Szín | Érték | Jelentés |
|---|---|---|
| Zöld `#008000` | 0 – 250 nSv/h | Normál érték |
| Narancs `#ff8000` | 250 – 500 nSv/h | Figyelmeztetés |
| Piros `#ff0000` | 500 nSv/h felett | Riasztás |

## Kártyák

A kártyákat a műszerfal kártyaválasztójában „Háttérsugárzás” néven találod, erőforrást nem kell külön felvenni. Minden kártya egyetlen helyszín adatát mutatja, és grafikus szerkesztővel állítható be. A kártyára, az idősornál a fejlécére koppintva megnyílnak a szenzor részletei.

| Kártya | Típus | Mit mutat |
|---|---|---|
| Műszer | `custom:hattersugarzas-gauge-card` | félköríves skála a három színzónával |
| Színskála | `custom:hattersugarzas-scale-card` | vízszintes sáv a színkódok magyarázatával |
| Sugárjel | `custom:hattersugarzas-symbol-card` | nagy sugárjel a szint színében, figyelmeztetéskor és riasztáskor pulzál |
| Idősor | `custom:hattersugarzas-history-card` | grafikon minimummal, átlaggal és maximummal |
| Kompakt | `custom:hattersugarzas-compact-card` | egysoros kártya |

A beállításokat egyik kártyánál sem kötelező megadni:

| Beállítás | Kártya | Leírás |
|---|---|---|
| `entity` | mind | a helyszín szenzora; ha hiányzik, az elsőként talált helyszín |
| `name` | mind | egyedi név az állomás neve helyett |
| `language` | mind | `hu` vagy `en`; ha hiányzik, az integrációban választott nyelv |
| `hours` | idősor | `12`, `24`, `72`, `168` vagy `720` óra; alapból `24` |

```yaml
type: custom:hattersugarzas-history-card
entity: sensor.veszprem_hm_hattersugarzas
name: Otthon
hours: "168"
```

Az idősorról:

- A Home Assistant saját előzményeiből épül, ezért a telepítés után fokozatosan telik meg.
- 72 óráig a rögzített értékeket, azon túl óránkénti átlagokat mutat.
- Az időtengelyen az az idő látszik, amikor az érték megérkezett a Home Assistantba, nem a mérés ideje.

## Automatizálás

Értesítés, ha a szint figyelmeztetésre vagy riasztásra vált:

```yaml
triggers:
  - trigger: state
    entity_id: sensor.veszprem_hm_sugarzasi_szint
    to: ["warning", "alert"]
actions:
  - action: notify.notify
    data:
      message: "Megemelkedett háttérsugárzás: {{ states('sensor.veszprem_hm_hattersugarzas') }} nSv/h"
```

Értesítés, ha 24 órán túl nincs új mérés:

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.veszprem_hm_elavult_adat
    to: "on"
actions:
  - action: notify.notify
    data:
      message: "24 órán túl nem érkezett új háttérsugárzási adat."
```

## Jó tudni

- Rövid ideig eltérő értéket láthatsz itt és a hivatalos oldalon, mert az nagyjából 10 percenként frissül, az integráció pedig a beállított időnként ellenőrzi. Összehasonlításkor a **Mérés** időpontját is nézd: ha az egyezik, az értéknek is egyeznie kell.
- A kártyák egészre kerekítve mutatják az értéket, a pontos szám a szenzor állapotában van.
- A forrás nem jelöl időzónát. Az integráció ugyanazt az időpontot mutatja, mint a hivatalos oldal.
- Az integrációnak Home Assistant 2026.3-tól jelenik meg saját ikonja.
- Veszélyhelyzetben a hatóságok tájékoztatása az irányadó.

## Ha a kártyák nem jelennek meg

1. Ellenőrizd, hogy az integráció szerepel-e az **Eszközök és szolgáltatások** oldalon. A kártyákat az integráció tölti be, a letöltés önmagában nem elég.
2. Indítsd újra a Home Assistantot, majd töltsd újra az oldalt Ctrl+F5-tel. Telefonon zárd be teljesen, majd nyisd meg újra az alkalmazást.
3. A kártyaválasztóban a **Kártya szerint** fülön keress. Az **Entitás szerint** fülön a kártyák a javaslatok alatt, a **Közösség** részben vannak.

## Hibakeresés

Az integráció oldalán, a helyszín ⋮ menüjében a **Diagnosztikai adatok letöltése** pont elmenti a beállításokat, az utolsó mérést és az ellenőrzések idejét. A fájl nem tartalmazza az otthonod helyét. Hibát a [hibajelentések](https://github.com/LouiS22/ha-magyar-hattersugarzas/issues) között tudsz bejelenteni, ezt a fájlt is csatolva.

## Eltávolítás

1. **Beállítások > Eszközök és szolgáltatások > Háttérsugárzás Magyarország**: a helyszín ⋮ menüjében válaszd a **Törlés** pontot. Ha több helyszín van, mindegyiknél.
2. Vedd le a kártyákat a műszerfalról.
3. A Marketplace-ben (Home Assistant 2026.10-ig a HACS-ban) a bejegyzés ⋮ menüjében válaszd az eltávolítást. Kézi telepítésnél töröld a `custom_components/hattersugarzas` mappát.
4. Indítsd újra a Home Assistantot.

## Változások

A változatok leírása a [kiadási naplóban](CHANGELOG.md) olvasható.

## Tesztek

Python 3.14 kell hozzájuk.

```
pip install pytest-homeassistant home-assistant-frontend
python -m pytest
```

---

Nem hivatalos projekt, nem áll kapcsolatban a katasztrófavédelemmel. Licenc: [MIT](LICENSE).

---

**English:** background radiation from a selected Hungarian monitoring station, with five dashboard cards and a notice when no new data has arrived for 24 hours. Data comes from the Hungarian disaster management authority. In **Settings > Marketplace > Add from link**, enter `https://github.com/LouiS22/ha-magyar-hattersugarzas` and install it (on Home Assistant 2026.10 or older, add it to HACS as a custom repository, type: Integration, and restart). Then add the **Háttérsugárzás Magyarország** integration and choose **English** in the first step. Reload the page, then add the cards from the **By card** tab. Unofficial project.
