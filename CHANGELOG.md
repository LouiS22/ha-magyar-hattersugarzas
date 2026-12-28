# Kiadási napló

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
