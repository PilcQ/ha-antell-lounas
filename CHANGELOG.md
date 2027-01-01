# Muutosloki / Changelog

## 1.0.1 – 2027-01-01

- Epäonnistunut haku ei enää piilota lounaslistaa: tämän viikon lista pysyy näkyvissä.
- Yhteysvirheen jälkeen haku yritetään uudelleen 15 minuutin päästä (ennen 2 tuntia).
- Hidas antell.fi pidättää Home Assistantin käynnistystä enintään 10 sekuntia (ennen 30).
- Ravintolan lisääminen ei enää kaadu, jos Antellin sivulla on virheellinen päivämäärä tai merkistö.
- **Puhelinsovellus:** huonolla yhteydellä viimeksi haettu lista näkyy muutamassa sekunnissa.

## 1.0.0 – 2026-12-29

- Integraatio on hyväksytty Home Assistant Marketplaceen. Toiminta on ennallaan.

## 0.5.2 – 2026-12-29

- Antellin sivut puretaan nyt Home Assistantin tapahtumasilmukan ulkopuolella.
- Lokin ja vianmääritystiedoston virheilmoituksissa ei enää ole sivun osoitetta.

## 0.5.1 – 2026-12-28

- Poistettu automaatiopohja ei enää palaa Home Assistantin käynnistyessä. Pohjan saa takaisin README:n tuontinapilla.
- README: integraatio löytyy nyt Marketplacesta haulla, eikä linkkiä tarvitse lisätä.
- **Puhelinsovellus:** haku luovuttaa 15 sekunnissa, jos palvelin ei vastaa.

## 0.5.0 – 2026-12-24

- **Seuraava lounas:** kun päivälle ei ole lounasta, kortti näyttää listan seuraavan lounaspäivän, ja napautus avaa sen.
- **Puhelinsovellus, lähin ravintola:** uusi painike valitsee lähimmän ravintolan ja näyttää etäisyydet. Sijaintisi pysyy puhelimessa.

## 0.4.1 – 2026-12-23

- Kortin tilalla saattoi näkyä virhe "Custom element doesn't exist", kun Home Assistant avattiin. Kortti odottaa nyt, että Home Assistant on valmis.

## 0.4.0 – 2026-12-23

- **Oma ruokavalio:** valitse esimerkiksi G, L tai VEG, niin kortti korostaa sopivat ruoat ja himmentää muut.
- **Merkkien selitykset:** napauta ruoan merkkejä, niin kortti kertoo, mitä ne tarkoittavat.
- **Lounasajan tila:** kortti kertoo, milloin lounas avautuu tai sulkeutuu. Kun päivän lounas on päättynyt, näkyviin
  tulee listan seuraava lounaspäivä.
- **Lempiruokahälytys:** uusi automaatiopohja ilmoittaa, kun lempiruokasi on lounaslistalla samana tai seuraavana päivänä.
- **Puhelinsovellus:** suosikkiravintolat, joiden välillä vaihdetaan yhdellä napautuksella, ja oman ruokavalion valinta.
- Korjaus: kortti siirtyy uuteen päivään keskiyöllä, vaikka se olisi jäänyt auki.

## 0.3.4 – 2026-12-23

- Puhelinsovellus: lounasaika ravintolan valinnassa, itsestään päivittyvä sovellus ja suuntaa-antava käyttäjälaskuri.
- README: linkki kuvalliseen esittelyyn [Kulppa Labsin sivuilla](https://www.kulppalabs.fi/home-assistant/antell-lounas/).
- Integraatio itse toimii kuten ennen.

## 0.3.3 – 2026-12-19

- Puhelinsovellukselle lyhyt osoite: [kulppalabs.fi/antell](https://www.kulppalabs.fi/antell/). README:n linkki ja QR-koodi käyttävät sitä.
- Integraatio itse toimii kuten ennen.

## 0.3.2 – 2026-12-19

- Puhelinsovellus: sama lounaskortti puhelimessa ilman Home Assistantia,
  [pilcq.github.io/ha-antell-lounas](https://pilcq.github.io/ha-antell-lounas/). Sovellus on kansiossa `app/`,
  ja GitHub Actions julkaisee sen GitHub Pagesiin.
- Integraatio itse toimii kuten ennen.

## 0.3.1 – 2026-12-18

- Ravintolasivujen jäsennys ei enää pysäytä Home Assistantia hetkeksi päivityksen tai asennuksen aikana. Ero näkyy eniten hitailla laitteilla, kuten Raspberry Pi:llä.
- Antellin etusivu jäsennetään kaupunkilistaa varten vain kerran.
- Testi estää nyt sen, ettei hidas jäsennys palaa Home Assistantin tapahtumasilmukkaan.

## 0.3.0 – 2026-12-17

- Ravintolan voi vaihtaa lisäämättä integraatiota uudelleen: integraatiomerkinnän valikosta
  **Uudelleenmääritä**. Sensorin id säilyy, joten automaatiot ja kortit toimivat edelleen.
- Vianmääritystiedot voi ladata ongelman ilmoittamista varten.
- Asennuksen kentissä on nyt ohjetekstit.
- README: vianetsintä ja poisto-ohje.
- Tarpeeton `strings.json` poistettu. Testit ajetaan nyt myös Python 3.14:llä.

## 0.2.3 – 2026-12-16

- Jokaiseen releaseen liitetään automaattisesti ladattava `antell_lounas.zip` (integraatio ja
  lounaskortti) sekä erillinen `antell-lounas-card.js`. Marketplace asentaa integraation nyt
  release-paketista, joten latausmäärä kasvaa Marketplacessa.
- README: latausmäärä-badge.

## 0.2.2 – 2026-12-15

- Kortti ei enää näytä "Configuration error" -virhettä, jos sensoria ei ole valittu, vaan pyytää valitsemaan sen.
- README: ohje, jos kortti ei näy mobiilisovelluksessa (välimuistin tyhjennys).

## 0.2.1 – 2026-12-15

- Lounasaika luetaan ravintolan sivulta: sensorin uudet attribuutit `lunch_hours` (tänään) ja
  `lunch_hours_week` (viikonpäivittäin).
- Lounaskortti näyttää lounasajan otsikossa ravintolan nimen alla, valitun päivän mukaan
  (esim. perjantaina eri aika).

## 0.2.0 – 2026-12-15

- **Uusi: lounaskortti** (`custom:antell-lounas-card`). Näyttää päivän lounaan lisukkeineen,
  ruokavaliomerkintöineen ja hintoineen sekä viikon päivät, joista voi valita toisen päivän.
  Seuraa Home Assistantin teemaa ja kieltä, ja asetukset valitaan visuaalisessa editorissa.
  Kortti tulee integraation mukana, eikä resurssia tarvitse lisätä.
- README: "Mitä saat" -yhteenveto, lounaskorttiosio kuvineen ja laajempi englanninkielinen osio.

## 0.1.5 – 2026-12-14

- README: esimerkkikuva lounasilmoituksesta.

## 0.1.4 – 2026-12-14

- README: "Tue kehitystä / Support" -osio ja Buy Me a Coffee -nappi.

## 0.1.3 – 2026-12-14

- README: asennusohje Home Assistantin Marketplacelle (HA 2026.11+).

## 0.1.2 – 2026-12-13

- Lounasilmoituksen automaatiopohja asennetaan integraation mukana.

## 0.1.1 – 2026-12-13

- Lounasilmoitus-blueprint: ilmoitus päivän lounaasta valittuna kellonaikana, kun olet valitulla alueella.
- README: badget ja Buy Me a Coffee.

## 0.1.0 – 2026-12-13

- Ensimmäinen versio: kaupungin ja ravintolan valinta, "Lounas tänään" -sensori.
