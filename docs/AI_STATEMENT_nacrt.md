# AI statement

> Isti sadržaj kao dokument `AI_statement_Program_lojalnosti.docx`, koji se predaje zasebno.

Članovi tima: Božidar Radovanović; Milica Mićić.

## Opis aplikacije

Aplikacija služi za vođenje programa lojalnosti u maloprodaji. Administrator vodi katalog, zalihe, članove, popuste i nagrade i pregleda kupovine i izveštaje. Kupovina člana donosi bodove prema nivou članstva. Bodovi se troše na popuste i nagrade, a povraćaj robe poništava dodeljene bodove. Zaposleni i članovi imaju poseban interfejs za svoje zadatke i nalog. Aplikacija je namenjena osoblju radnje i članovima programa.

## Delovi projekta i svrha AI pomoći

| Deo projekta | Svrha korišćenja AI |
|---|---|
| Dijagram konteksta i dijagrami tokova podataka | Predlog modela. |
| ER model | Objašnjenje greške. |
| Interfejs: HTML šabloni, CSS i JavaScript | Sređivanje postojećeg koda, generisanje rute za prikaz stranica, objašnjenje greške i pomoć pri testiranju. |
| Prijava i povezivanje sa bazom: izrada koda | Generisanje rute, objašnjenje greške i pomoć pri testiranju. |
| Katalog i kategorije (CRUD) | Predlog modela, generisanje rute, objašnjenje greške i pomoć pri testiranju. |
| Kupovina, bodovi, popusti i povraćaji | Predlog modela, generisanje rute, objašnjenje greške i pomoć pri testiranju. |
| Dodatni interfejs /course/ i izveštaji | Predlog modela, generisanje rute, objašnjenje greške i pomoć pri testiranju. |
| Struktura baze i normalizacija | Analiza funkcionalnih zavisnosti, predlog razdvajanja tabela i skripta za prelazak podataka na šemu 6 (Codex). Provera 3NF, veza kampanja i nagrada sa kategorijom preko ID-a, spajanje statusa člana i skripta za nadogradnju na šeme 7 i 8 (Claude). |
| Ispravke grešaka i zaštita naloga | Ispravka greške pri preimenovanju i brisanju kategorije i zabrana menjanja tuđih podataka za prijavu (Claude). |
| Osposobljavanje baze i pokretanje na Windowsu | Objašnjenje greške pri povezivanju sa bazom, pronalaženje pogrešnog imena baze i praznih tabela, izrada skripte pokreni.py za uvoz podataka i pokretanje i podešavanje fajla .gitattributes (Claude). |
| Automatizovani testovi | Testovi za izmene u šemama 7 i 8 (Claude). Ostali testovi: predlog modela, objašnjenje greške i pomoć pri testiranju. |
| Ručne provere i dokumentacija | Izvođenje i zapisivanje provera graničnih slučajeva, README i izrada projektne dokumentacije (Claude). |
