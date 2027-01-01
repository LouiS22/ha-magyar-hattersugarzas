# Kiadási napló

## 1.3.2 (2027-01-01)

Igazodás a Home Assistant Marketplace előírásaihoz. A szenzorok működése nem változik.

### Javítások

- A kártyák akkor is betöltődnek, ha induláskor nem érhető el az adatforrás.
- Az utolsó helyszín törlése után a kártyák szkriptje azonnal eltűnik, nem csak a következő újraindításkor.
- Frissítés után a böngésző biztosabban az új kártyafájlt tölti be.

### Változások

- A manifest megadja a kategóriát és azt, hogyan éri el az integráció az adatokat (`categories`, `connectivity`), így a Marketplace szűrőiben is megtalálható.
- A kártyák szerkesztőjéből a súgó ikonnal megnyitható a leírásuk.
- A tesztek a Home Assistant hivatalos tesztcsomagjára álltak át, és minden módosításkor maguktól lefutnak.

### Dokumentáció

- A README a Marketplace-es telepítéssel kezd, és gombbal nyitja meg a telepítést és a beállítást. A Marketplace-ben a telepítési rész nem jelenik meg.
- Rövid angol leírás a README végén.

## 1.3.1 (2026-12-31)

A dokumentáció frissítése. Az integráció és a kártyák működése nem változik.

### Változások

- Új képek a jelenlegi kártyákról és a beállító ablakról.
- A README kiegészült a szenzorok azonosítóival és attribútumaival, a kártyák leírásával és beállításaival, a frissítés lépéseivel és egy új automatizálási mintával.
- Leírás arról, miért térhet el rövid ideig az érték a hivatalos oldalétól.

## 1.3.0 (2026-12-29)

A helyszín utólag is módosítható, és hibakereséshez letölthető az integráció állapota.

### Újdonságok

- **Helyszín módosítása:** az integráció ⋮ menüjében az **Újrakonfigurálás** ponttal. Az új helyszín új szenzorokat kap, így a két állomás előzményei nem keverednek.
- **Diagnosztika:** ugyanebből a menüből letölthető a beállítás, az utolsó mérés és az ellenőrzések ideje.
- Ha egyetlen helyszín van beállítva, a kártyák helyszíncsere után maguktól az újra váltanak, kivéve, ha egyedi nevük van.

### Javítások

- Ha a forrás egyszer hibás, túl késői időpontot adott meg egy méréshez, a kártya addig nem frissült, amíg az az időpont el nem múlt.
- Kieséskor egyetlen sor kerül a naplóba, majd még egy, amikor az adatsor újra elérhető. Eddig minden sikertelen lekérdezés külön sort írt.
- A beállító ablakokban minden mezőhöz tartozik magyarázat.

### Frissítés

- Frissítés után indítsd újra a Home Assistantot, majd töltsd újra az oldalt (Ctrl+F5, telefonon zárd be és nyisd meg újra az alkalmazást).
- A meglévő szenzorok azonosítói nem változnak.

## 1.2.0 (2026-12-28)

Az integráció gyakrabban is kereshet frissítést.

### Változások

- A frissítés gyakorisága 15 perctől 24 óráig választható, legördülő menüből. Eddig 1 óra volt a legkisebb érték.
- Az alapérték 3 óra helyett 15 perc.

### Frissítés

- Frissítés után indítsd újra a Home Assistantot, majd töltsd újra az oldalt. Enélkül a beállító ablakban felirat helyett `update_minutes` jelenhet meg.
- Ha eddig az alapértelmezett 3 óra volt beállítva, 15 percre vált. Minden más beállított érték megmarad.
- Ha továbbra is 3 óránként szeretnéd, az integráció fogaskerék ikonjával állíthatod vissza.

## 1.1.0 (2026-12-28)

Beállítható, milyen gyakran keressen frissítést az integráció.

### Újdonságok

- **Választható gyakoriság:** 1 és 24 óra között, alapból 3 óra. Hozzáadáskor és később a fogaskerék ikonnal is megadható.
- **Nincs lekérdezés újraindításkor:** a Home Assistant indulásakor az utolsó tárolt mérés jelenik meg, az ellenőrzés az eredeti ütemezés szerint folytatódik.
- **Jelzés, ha 24 órán túl nincs új mérés:** a kártyákon, a Home Assistant javításai között, és az új „Elavult adat” érzékelővel automatizálásban is. A jelzés magától megszűnik, amint új mérés érkezik.

### Változások

- Eddig 10 percenként volt lekérdezés, frissítés után 3 óránként lesz.
- Ha a forrás nem érhető el, vagy a mérés 24 óránál régebbi, az utolsó érték látható marad. Eddig ilyenkor a szenzor nem volt elérhető.

### Frissítés

- Frissítés után indítsd újra a Home Assistantot, majd töltsd újra az oldalt. Ekkor még egyszer lefut a lekérdezés, mert nincs tárolt mérés.
- A szenzorok azonosítói nem változnak.

## 1.0.3 (2026-12-28)

Választható a magyar és az angol nyelv.

### Újdonságok

- A nyelv az integráció hozzáadásakor, később a fogaskerék ikonnal választható. Alapból magyar, akkor is, ha a Home Assistant angolra van állítva.
- A választott nyelv érvényes a kártyákra, a kártyák nevére a kártyaválasztóban, a szenzorok nevére, a sugárzási szintre és a beállító ablakokra is.
- A kártyákon külön is megadható a nyelv, így egy műszerfalon magyar és angol kártya is lehet.

### Frissítés

- Frissítés után indítsd újra a Home Assistantot, majd töltsd újra az oldalt.
- Ha eddig angolul jelent meg, magyarra vált. Az angolt az integráció fogaskerék ikonjával állíthatod vissza.
- A szenzorok azonosítói nem változnak, az automatizálásaidat nem kell módosítani.

## 1.0.2 (2026-12-28)

A kártyák könnyebben megtalálhatók a kártyaválasztóban.

### Javítások

- A kártyaválasztó „Entitás szerint” füle eddig nem ajánlotta fel a kártyákat. Most a helyszín bármelyik szenzorát kiválasztva mind az öt megjelenik (Home Assistant 2026.6-tól).
- Az integráció hozzáadása után üzenet jelzi, hogy frissíteni kell az oldalt, és hol találhatók a kártyák.

### Frissítés

- Frissítés után indítsd újra a Home Assistantot, majd töltsd újra az oldalt.

## 1.0.1 (2026-12-28)

### Változások

- Új ikon: Magyarország térképe sugárjellel és az adatforrás színskálájával. Home Assistant 2026.3-tól jelenik meg.

A szenzorok és a kártyák működése nem változik.

## 1.0.0 (2026-12-28)

Az első nyilvános kiadás.

### Újdonságok

- **Integráció** a katasztrófavédelem háttérsugárzási adatsorához. A helyszín beállításkor legördülő menüből választható, az otthonhoz legközelebbi állomás az alapértelmezett.
- **Szenzorok** a mért értékhez, a sugárzási szinthez és a mérés időpontjához.
- **Öt kártya** grafikus szerkesztővel, az adatforrás színkódjaival: műszer, színskála, sugárjel, idősor és kompakt.
- A 24 óránál régebbi mérés nem jelenik meg aktuális értékként.

### Tudnivalók

- Home Assistant 2026.2 vagy újabb kell hozzá.
