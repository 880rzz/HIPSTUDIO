# HIPStudio ajánlatkérő — Google Apps Script

Ez a könyvtár a hárompillérű (Business / HIPStudio / Flúgos) ajánlatkérő szerveroldali végpontját és a determinisztikus lead-routing logikát tartalmazza.

## Működés

A publikus űrlap nem számol és nem jelenít meg árat. A beküldött projekt-scope alapján:

1. a rendszer normalizálja és validálja a briefet;
2. a `QuoteRouting.gs` kizárólag operatív triage-javaslatot készít;
3. rendezett belső értesítés megy a `nemeth.timea@hipstudio.hu` és `banhalmi.norbert@hipstudio.hu` címekre;
4. az ügyfél Apple/BANHALMI-inspirált, reszponzív HTML-visszaigazolást kap;
5. a belső értesítések központi feladója és Reply-To címe `info@hipstudio.hu`, az ügyfél-visszaigazolás feladója és Reply-To címe `banhalmi.norbert@hipstudio.hu`;
6. minden kérés kap egy azonosítót és egy 24 órás válasz-határidőt az e-mailben.

A belső címzettek nincsenek benne a publikus JavaScriptben vagy HTML-ben.

## Triage és routing

A routing **nem ügyfélpontozás**. A projekt végrehajtási összetettségét, sürgősségét, brief-teljességét és szükséges szakmai egyeztetéseit jelzi. Nem ad árat, nem utasít el megkeresést, nem fogad el automatikusan projektet és nem nevez ki személyes felelőst.

A fő mezők:

- `queue`: `BUSINESS`, `CREATIVE`, `EXPERIENCE`, `CROSS_PILLAR` vagy `MANUAL_REVIEW`;
- `priority`: `NORMAL`, `HIGH`, `URGENT`;
- `complexity_score`: 0–10 közötti végrehajtási komplexitás;
- `completeness_score`: a brief hasznos kitöltöttségének 0–100-as mutatója;
- `next_action`: emberi következő lépés javaslat;
- `routing_flags`: például cross-border, express, streaming technikai review, drón megvalósíthatóság, felhasználási jogok;
- `owner_suggestion`: jelenleg mindig `MANUAL_ASSIGNMENT`, amíg a tényleges felelősségi körök nincsenek jóváhagyva;
- `routing_version`: a szabálykészlet auditálható verziója.

A routing minden esetben emberi felülvizsgálatot igényel.

## Első telepítés

1. Hozz létre egy Google Apps Script projektet abban a Google Workspace-fiókban, amely jogosult a HIPStudio levelezésére.
2. Másold be **mindkét** Apps Script fájlt ugyanabba a projektbe:
   - `HIPStudioQuoteRequest.gs`
   - `QuoteRouting.gs`
3. Futtasd kézzel a `runRoutingSelfTest()` függvényt. Ennek hibamentesen `true` értékkel kell lefutnia.
4. Futtasd egyszer kézzel a `setup()` függvényt, és engedélyezd a szükséges Gmail-jogosultságot.
5. Ellenőrizd a logban a routing verzióját és azt, hogy az `info@hipstudio.hu`, valamint a `banhalmi.norbert@hipstudio.hu` elérhető-e Gmail küldési aliasként.

## Feladó cím

A belső értesítések `info@hipstudio.hu` feladót és Reply-To címet használnak. Az ügyfél-visszaigazolás `banhalmi.norbert@hipstudio.hu` feladót és Reply-To címet használ. Mindkét címnél a script csak igazolt Gmail **Send mail as** alias esetén állítja be a tényleges From címet. Alias hiányában a Gmail a futtató fiók tényleges feladóját használja, a Reply-To továbbra is a kért cím marad. A levél tartalma minden nyelven strukturált, világos hátterű, sötétzöld és arany márkajelzéseket használó HTML-elrendezésben megy ki.

Production előtt ezt tényleges levélküldéssel kell ellenőrizni.

## Web App publikálás

A jogi/adatvédelmi jóváhagyás után:

1. Deploy → New deployment → Web app.
2. A végpont a script tulajdonosaként fusson.
3. Az elérés legyen kompatibilis a publikus weboldalról érkező ajánlatkéréssel.
4. A végleges `/exec` URL-t **ne commitold** a repóba.
5. A weboldal production buildjénél környezeti változóként add meg:

```bash
QUOTE_FORM_ENDPOINT="https://script.google.com/macros/s/.../exec"
```

A platform build production módban blokkol, ha ez az endpoint nincs megadva.

## Kötelező live teszt

Élesítés előtt minimum HU / EN / DE nyelven egy-egy tesztajánlatot küldj be, és ellenőrizd:

- helyes-e a request ID és a 24 órás `response_due_at`;
- a `queue`, `priority`, `complexity_score`, `completeness_score`, `next_action` és `routing_flags` megfelel-e a briefnek;
- az `owner` üres marad-e, amíg ember nem osztja ki;
- mindkét belső címzett megkapja-e a strukturált briefet és a triage-blokkot;
- az ügyfél megkapja-e a visszaigazolást;
- a belső értesítések Reply-To címe `info@hipstudio.hu`, az ügyfél-visszaigazolás Reply-To címe `banhalmi.norbert@hipstudio.hu`;
- ha konfigurálva van az alias, a belső From cím `info@hipstudio.hu`, a visszaigazolás From címe `banhalmi.norbert@hipstudio.hu`;
- nincs-e böngészős CORS / redirect / Apps Script response probléma;
- ismételt beküldés nem generál-e duplikációt váratlanul;
- a honeypot és a rate limit működik-e.

Ha az Apps Script Web App közvetlen böngészős hívása az éles környezetben CORS vagy redirect problémát okoz, ne kerüljön megkerülésként gyengébb kliensoldali ellenőrzés productionbe. Ilyenkor same-origin proxy réteget kell használni.

## Adatvédelmi release gate

Production előtt külön jóváhagyandó:

- az ajánlatkérés pontos jogalapja és tájékoztató szövege;
- megőrzési idő a Gmailben;
- a postaládákhoz hozzáférő személyek köre;
- a Google Workspace adatfeldolgozói szerepe és releváns szerződéses feltételei;
- érintetti joggyakorlás és törlési folyamat;
- a referencia/brief linkek kezelése;
- a leadből CRM-be vagy más rendszerbe történő későbbi továbbítás szabályai;
- a routing szabályok változáskezelése és időszakos emberi felülvizsgálata.

## Biztonsági és működési alapok

- Nincs publikus árkalkuláció.
- Nincs automatikus projektelfogadás vagy elutasítás.
- Nincs automatikus személyes owner-kijelölés.
- Nincs fájlfeltöltés v1-ben; briefhez/referenciához URL adható meg.
- A belső címzettek csak a szerveroldali scriptben szerepelnek.
- A payload mérete korlátozott.
- Honeypot és e-mail alapú rövid idejű rate limit működik.
- A teljes beküldött brief és a routing eredmény rendezett belső e-mailben érkezik meg.
- Deployment URL és bármilyen későbbi secret nem kerülhet a repositoryba.
