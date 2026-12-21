# AI statement (nacrt)

> Ovo je nacrt. Uputstvo traži jedan zajednički dokument tima, predat kao **zaseban DOCX ili PDF** do 23. 12. 2026. u 12.00. Proverite svaki red, popunite **[POPUNITI]** i sačuvajte dokument kao DOCX ili PDF. Dovoljan je konkretan opis svrhe, bez dnevnika rada, procenata i samoprocene.

## Opis aplikacije

Aplikacija služi za vođenje programa lojalnosti u maloprodaji. Administrator vodi katalog, zalihe, članove, popuste i nagrade i pregleda kupovine i izveštaje. Kupovina člana donosi bodove prema nivou članstva. Bodovi se troše na popuste i nagrade, a povraćaj robe poništava dodeljene bodove. Zaposleni i članovi imaju poseban interfejs za svoje zadatke i nalog. Aplikacija je namenjena osoblju radnje i članovima programa.

## Delovi projekta i svrha AI pomoći

| Deo projekta | Svrha korišćenja AI |
|---|---|
| ER model i dijagrami procesa | **[POPUNITI]** (npr. „AI nije korišćen”) |
| Interfejs (HTML šabloni, CSS, JavaScript) | **[POPUNITI]** |
| Povezivanje sa bazom i prijava | **[POPUNITI]** |
| Poslovna pravila bodova, popusta i povraćaja | **[POPUNITI]** |
| Analiza normalnih formi i prelazak na šemu 6 | Analiza funkcionalnih zavisnosti, predlog razdvajanja tabela i skripta za prelazak postojećih podataka (Codex). |
| Ispravke 3NF i prelazak na šemu 7 | Provera funkcionalnih zavisnosti na podacima, uklanjanje tranzitivne zavisnosti u `checkout_quotes`, veza kampanje sa kategorijom preko ID-a, skripta za nadogradnju, ispravka greške pri preimenovanju i brisanju kategorije i prateći testovi (Claude). |
| Ispravke i prelazak na šemu 8 | Poređenje sa drugom verzijom projekta, zabrana menjanja tuđih podataka za prijavu na `/manage`, veza nagrade sa kategorijom preko ID-a, spajanje dva statusa člana u jedan, skripta za nadogradnju i prateći testovi (Claude). |
| Automatizovani testovi | **[POPUNITI]** |
| Priprema za predaju | Usklađivanje foldera sa uputstvom, README za pokretanje iz novog foldera, nacrt dokumentacije i izvođenje ručnih provera (Claude). |
