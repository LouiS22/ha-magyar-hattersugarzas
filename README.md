<img src="docs/ikon.svg" width="96" align="right" alt="Magyarország térképe sugárjellel és színskálával">

# Háttérsugárzás Magyarország – Home Assistant

Egy kiválasztott magyar mérőállomás háttérsugárzási adatát hozza be a Home Assistantba, öt grafikus kártyával. Az adatok a [katasztrófavédelem aktuális adatsorából](https://www.katasztrofavedelem.hu/modules/hattersugarzas/aktualis_adatsor) származnak. API-kulcs nem kell.

![A kártyák sötét és világos témában](docs/kartyak.webp)

*Mintaadatok: a grafikonok előzménye és a barcsi 322 nSv/h nem valós mérés.*

## Telepítés

Home Assistant 2026.2 vagy újabb kell hozzá.

### HACS-szal

1. HACS > ⋮ > **Egyéni tárolók**: add hozzá ezt a címet: `https://github.com/LouiS22/ha-magyar-hattersugarzas`, típusa **Integráció**.
2. Keresd meg a **Háttérsugárzás Magyarország** bejegyzést, és töltsd le.
3. Indítsd újra a Home Assistantot.

### Kézzel

Másold a `custom_components/hattersugarzas` mappát a konfigurációs mappád `custom_components` könyvtárába, majd indítsd újra a Home Assistantot.

## Beállítás

1. **Beállítások > Eszközök és szolgáltatások > Integráció hozzáadása > Háttérsugárzás Magyarország**.
2. Válaszd ki a nyelvet (alapból magyar), majd a helyszínt a legördülő menüből és a frissítés gyakoriságát.
3. **Frissítsd az oldalt**: számítógépen Ctrl+F5, telefonon zárd be teljesen, majd nyisd meg újra az alkalmazást.
4. A műszerfal szerkesztésekor: **Kártya hozzáadása > Kártya szerint**, és keress a „háttérsugárzás” szóra. Az **Entitás szerint** fülön a helyszín szenzorát kiválasztva is megjelennek (Home Assistant 2026.6-tól).

<img src="docs/helyszin.webp" width="320" alt="A helyszín kiválasztása legördülő menüből">

A listában azok az állomások szerepelnek, amelyek az elmúlt 24 órában küldtek adatot.
Több településen több üzemeltető is mér, ezért áll a név után zárójelben az üzemeltető.
További helyszínhez add hozzá újra az integrációt.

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
- Ha soron kívül szeretnél frissíteni, használd a `homeassistant.update_entity` műveletet a helyszín szenzorán.

### Jelzés, ha nincs új adat

Ha 24 órán túl sem érkezik új mérés, az utolsó érték látható marad, és ezt jelzik a kártyák, a **Beállítások > Rendszer > Javítások** oldal és az **Elavult adat** érzékelő. Az integráció ezt az ellenőrzésekkor vizsgálja, ezért a jelzés legfeljebb egy ellenőrzésnyi időt késhet.

## Szenzorok

| Szenzor | Tartalom |
|---|---|
| Háttérsugárzás | mért érték, nSv/h |
| Sugárzási szint | `normal`, `warning` vagy `alert` (Normál érték, Figyelmeztetés, Riasztás) |
| Mérés időpontja | az állomás utolsó mérése |
| Elavult adat | bekapcsol, ha 24 órán túl nincs új mérés; attribútumai az utolsó és a következő ellenőrzés ideje |

## Színkódok (az adatforrás szerint)

| Szín | Érték | Jelentés |
|---|---|---|
| Zöld `#008000` | 0 – 250 nSv/h | Normál érték |
| Narancs `#ff8000` | 250 – 500 nSv/h | Figyelmeztetés |
| Piros `#ff0000` | 500 nSv/h felett | Riasztás |

## Kártyák

A kártyák az irányítópult kártyaválasztójában „Háttérsugárzás” néven találhatók.
Erőforrást nem kell külön felvenni.

| Kártya | Típus |
|---|---|
| Műszer | `custom:hattersugarzas-gauge-card` |
| Színskála | `custom:hattersugarzas-scale-card` |
| Sugárjel | `custom:hattersugarzas-symbol-card` |
| Idősor | `custom:hattersugarzas-history-card` |
| Kompakt | `custom:hattersugarzas-compact-card` |

```yaml
type: custom:hattersugarzas-history-card
entity: sensor.veszprem_hm_hattersugarzas  # elhagyható, ha egy helyszín van beállítva
name: Otthon                               # elhagyható
language: hu                               # elhagyható; hu vagy en, alapból az integrációban választott nyelv
hours: "24"                                # csak az idősornál: 12, 24, 72, 168 vagy 720
```

Az idősor a Home Assistant saját előzményeiből épül, ezért a telepítés után fokozatosan telik meg.

## Automatizálás riasztásra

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

## Jó tudni

- A forrás nem jelöl időzónát. Az integráció ugyanazt az időpontot mutatja, mint a hivatalos oldal.
- Az integrációnak Home Assistant 2026.3-tól jelenik meg saját ikonja.
- Veszélyhelyzetben a hatóságok tájékoztatása az irányadó.

## Ha a kártyák nem jelennek meg

1. Ellenőrizd, hogy az integráció szerepel-e az **Eszközök és szolgáltatások** oldalon. A kártyákat az integráció tölti be, a HACS-letöltés önmagában nem elég.
2. Indítsd újra a Home Assistantot, majd töltsd újra az oldalt Ctrl+F5-tel. Telefonon zárd be teljesen, majd nyisd meg újra az alkalmazást.
3. A kártyaválasztóban a **Kártya szerint** fülön keress. Az **Entitás szerint** fülön a kártyák a javaslatok alatt, a **Közösség** részben vannak.

## Hibakeresés

Az integráció oldalán, a helyszín ⋮ menüjében a **Diagnosztikai adatok letöltése** pont elmenti a beállításokat, az utolsó mérést és az ellenőrzések idejét. A fájl nem tartalmazza az otthonod helyét. Hibát a [hibajelentések](https://github.com/LouiS22/ha-magyar-hattersugarzas/issues) között tudsz bejelenteni, ezt a fájlt is csatolva.

## Eltávolítás

1. **Beállítások > Eszközök és szolgáltatások > Háttérsugárzás Magyarország**: a helyszín ⋮ menüjében válaszd a **Törlés** pontot. Ha több helyszín van, mindegyiknél.
2. Vedd le a kártyákat a műszerfalról.
3. HACS-ban a bejegyzés ⋮ menüjében válaszd az eltávolítást. Kézi telepítésnél töröld a `custom_components/hattersugarzas` mappát.
4. Indítsd újra a Home Assistantot.

## Változások

A változatok leírása a [kiadási naplóban](CHANGELOG.md) olvasható.

## Tesztek

```
pip install pytest-homeassistant-custom-component home-assistant-frontend
python -m pytest
```

---

Nem hivatalos projekt, nem áll kapcsolatban a katasztrófavédelemmel. Licenc: [MIT](LICENSE).
