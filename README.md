# Antell lounaslista – Home Assistant

[![Validate](https://github.com/PilcQ/ha-antell-lounas/actions/workflows/validate.yml/badge.svg)](https://github.com/PilcQ/ha-antell-lounas/actions/workflows/validate.yml)
[![Tests](https://github.com/PilcQ/ha-antell-lounas/actions/workflows/tests.yml/badge.svg)](https://github.com/PilcQ/ha-antell-lounas/actions/workflows/tests.yml)
[![Marketplace](https://img.shields.io/badge/Marketplace-Default-41BDF5?logo=home-assistant&logoColor=white)](https://www.hacs.xyz/docs/marketplace/)
[![Release](https://img.shields.io/github/v/release/PilcQ/ha-antell-lounas)](https://github.com/PilcQ/ha-antell-lounas/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/PilcQ/ha-antell-lounas/total?label=lataukset)](https://github.com/PilcQ/ha-antell-lounas/releases)
[![License](https://img.shields.io/github/license/PilcQ/ha-antell-lounas)](LICENSE)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2024.12%2B-41BDF5?logo=home-assistant&logoColor=white)](https://www.home-assistant.io/)
[![Asennuksia](https://img.shields.io/badge/dynamic/json?color=41BDF5&logo=home-assistant&logoColor=white&label=asennuksia&cacheSeconds=15600&url=https%3A%2F%2Fanalytics.home-assistant.io%2Fcustom_integrations.json&query=%24.antell_lounas.total)](https://analytics.home-assistant.io/)
[![Last commit](https://img.shields.io/github/last-commit/PilcQ/ha-antell-lounas)](https://github.com/PilcQ/ha-antell-lounas/commits/main)
[![Issues](https://img.shields.io/github/issues/PilcQ/ha-antell-lounas)](https://github.com/PilcQ/ha-antell-lounas/issues)
[![Stars](https://img.shields.io/github/stars/PilcQ/ha-antell-lounas?style=flat)](https://github.com/PilcQ/ha-antell-lounas/stargazers)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-pilcq-FFDD00?logo=buymeacoffee&logoColor=black)](https://buymeacoffee.com/pilcq)

Näyttää valitsemasi Antell-lounasravintolan päivän lounaan Home Assistantissa.
*Shows today's lunch menu of an Antell lunch restaurant (Finland) in Home Assistant. English summary below.*

**Mitä saat:**

- 🍽️ [**Sensori**](#sensori): päivän pääruoat tilana, ja hinta, lisukkeet, ruokavaliot sekä koko viikko attribuuteissa
- 🗂️ [**Lounaskortti**](#lounaskortti): kojelautakortti päivän listasta lisukkeineen ja hintoineen sekä viikon päivät, vaalea ja tumma teema
- 🔔 [**Lounasilmoitus**](#ilmoitus-lounaasta-kun-olet-alueella): ilmoitus puhelimeen valittuna kellonaikana, kun olet töissä
- ❤️ [**Lempiruokahälytys**](#lempiruokahälytys): ilmoitus, kun lempiruokasi on lounaslistalla
- 📱 [**Puhelinsovellus**](#puhelinsovellus): sama lounaskortti puhelimessa ilman Home Assistantia

Kortti ja ilmoitusten automaatiopohjat tulevat integraation mukana, joten niitä ei tarvitse asentaa erikseen.
Muutokset versioittain: [CHANGELOG](CHANGELOG.md).

> Tämä on epävirallinen yhteisöprojekti, eikä Antell ole tehnyt tai hyväksynyt sitä.

> [!TIP]
> **Sama lounaslista puhelimeen ilman Home Assistantia:** [kulppalabs.fi/antell](https://www.kulppalabs.fi/antell/)
> Ilmainen, ei vaadi sovelluskauppaa eikä kirjautumista. Näin saat sen aloitusnäytölle:<br>
> **iPhone ja iPad:** avaa osoite Safarissa, valitse **Jaa** (neliö ja nuoli ylös; uudemmissa iOS-versioissa valikon **⋯** takana) → **Lisää Koti-valikkoon** → **Lisää**.<br>
> **Android:** avaa osoite Chromessa ja valitse **Asenna**, jos sivu ehdottaa sitä. Muuten valikko **⋮** → **Lisää aloitusnäytölle** → **Asenna**.<br>
> Lisätietoja: [Puhelinsovellus](#puhelinsovellus)

> 🌐 **Esittely kuvien kanssa:** [mitä integraatio tekee ja miten saat sen käyttöön](https://www.kulppalabs.fi/home-assistant/antell-lounas/) (Kulppa Labs)

## Asennus

### Marketplace (suositeltu, Home Assistant 2026.11 tai uudempi)

Home Assistantissa on nykyään sisäänrakennettu **Marketplace** (aiemmin HACS), eikä mitään
tarvitse asentaa ensin.

[![Avaa Antell lounaslista Marketplacessa](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=PilcQ&repository=ha-antell-lounas&category=integration)

1. Avaa integraatio yllä olevalla napilla tai avaa **Asetukset → Marketplace** ja hae `Antell`.
2. Avaa **Antell lounaslista**, valitse **Install** ja vahvista **Install**.

Integraatio on Marketplacen yleisessä katalogissa, joten linkkiä tai GitHub-tiliä ei tarvita.
Jos lisäsit sen aiemmin linkillä, sinun ei tarvitse tehdä mitään.
Päivitykset tulevat kohtaan **Asetukset → Päivitykset**.
Päivityksen jälkeen Home Assistant pyytää uudelleenkäynnistystä Korjaukset-kohdassa.

### HACS (Home Assistant 2026.10 tai vanhempi)

1. Avaa HACS ja hae `Antell`.
2. Avaa **Antell lounaslista**, valitse **Download** ja käynnistä Home Assistant uudelleen.

### Käsin

Kopioi `custom_components/antell_lounas` Home Assistantin `config/custom_components/`-kansioon ja käynnistä uudelleen.

## Käyttöönotto

**Asetukset → Laitteet ja palvelut → Lisää integraatio → Antell lounaslista**

1. Valitse kaupunki.
2. Valitse kaupungin ravintola.
3. Lisää halutessasi [lounaskortti](#lounaskortti) kojelautaan ja luo [lounasilmoitus](#ilmoitus-lounaasta-kun-olet-alueella).

Kaupungit ja ravintolat luetaan antell.fi:n valikosta, joten uudet ravintolat tulevat listaan itsestään.
Jos ravintolaa ei löydy, valitse *Muu / Other (URL)* ja liitä ravintolan sivun osoite,
esim. `https://antell.fi/lounas/helsinki/akavatalo/`. Ravintoloita voi lisätä useamman.

Ravintolan voi vaihtaa integraatiomerkinnän valikosta (⋮) kohdasta **Uudelleenmääritä**. Sensorin id
säilyy, joten automaatiot ja kortit toimivat edelleen. Id:ssä voi siksi näkyä vanhan ravintolan nimi.

## Sensori

`sensor.<ravintola>_lounas_tanaan` (englanninkielisessä HA:ssa `..._lunch_today`)

- **Tila**: päivän pääruoat pilkulla eroteltuna, esim. `Riistapyöryköitä, Lohipastaa, Itte tehtyjä kukkakaaliwingsejä`.
  Viikonloppuna ja kun listaa ei ole: `Ei lounasta`. Tila vaihtuu puolenyön jälkeen.
  Buffetravintoloissa pääruoat ovat ryhmä "Pääruoaksi". Annoslounasravintoloissa
  (esim. Kotiruokalounas, Makumatka) mukana on kunkin linjan ensimmäinen ruoka.
- **Attribuutit**:
  - `price`: hinta
  - `main_dishes`: pääruoat listana
  - `groups`: päivän ryhmät ruokineen ja ruokavaliomerkintöineen (esim. `["A", "L", "M", "VEG"]`)
  - `week_menu`: koko viikon lista
  - `lunch_hours`: tämän päivän lounasaika, esim. `10.45 – 13.30` (ravintolan sivulta)
  - `lunch_hours_week`: lounasajat viikonpäivittäin
  - `week`, `date`, `restaurant`, `url`

## Lounaskortti

Integraation mukana tulee kojelautakortti, joka näyttää päivän lounaan lisukkeineen,
ruokavaliomerkintöineen ja hintoineen sekä viikon päivät. Otsikkopalkissa näkyvät ravintolan
nimi, lounasaika (esim. *Lounas 10.45–13.30*) ja hinta. Päivää napauttamalla näet
sen päivän listan, ja ruokaa napauttamalla aukeavat sensorin tiedot. Kortti seuraa
Home Assistantin teemaa (vaalea ja tumma) ja kieltä (suomi tai englanti).

<img src="https://raw.githubusercontent.com/PilcQ/ha-antell-lounas/main/images/lounaskortti.png" alt="Antell lounaskortti vaaleassa ja tummassa teemassa" width="700">

Lisää kortti kojelautaan: **Muokkaa → Lisää kortti → Antell lounaslista**. Korttia ei
tarvitse asentaa erikseen eikä resurssia lisätä, sillä integraatio lataa sen itse.
- **Oma ruokavalio:** valitse kortin asetuksista esimerkiksi G, L tai VEG, niin sopivat ruoat korostuvat ja muut
  himmenevät. Maidoton ruoka sopii myös laktoosittomaan.
- **Merkkien selitykset:** napauta ruoan merkkejä, niin kortti kertoo, mitä ne tarkoittavat. Merkki **A** tarkoittaa,
  että ruoka *sisältää allergeeneja*.
- **Lounasajan tila:** kortti kertoo, milloin lounas avautuu tai sulkeutuu (esim. *Sulkeutuu 45 min päästä*). Kun päivän
  lounas on päättynyt, kortti näyttää listan seuraavan lounaspäivän.
- **Seuraava lounas:** jos päivälle ei ole lounasta, kortti kertoo listan seuraavan lounaspäivän, ja napautus avaa sen.

> [!IMPORTANT]
> Merkinnät luetaan antell.fi:stä sellaisinaan. Varmista allergeenit aina ravintolan henkilökunnalta.

Asetukset voi valita kortin visuaalisessa editorissa tai YAML:lla:

```yaml
type: custom:antell-lounas-card
entity: sensor.antell_akavatalo_lounas_tanaan
show_side_dishes: true   # lisukkeet ja jälkiruoat (oletus true)
show_diets: true         # ruokavaliomerkinnät (oletus true)
show_week: true          # viikon päivät (oletus true)
diets: [G, L]            # oma ruokavalio: G, L, VL, M, VEG (oletus tyhjä)
# title: Lounas         # oma otsikko ravintolan nimen tilalle
```

**Jos kortin tilalla lukee "Configuration error" tai "Custom element doesn't exist"**,
selain tai mobiilisovellus käyttää vielä vanhaa välimuistissa olevaa käyttöliittymää,
jossa korttia ei ole ladattu. Käynnistä Home Assistant uudelleen asennuksen tai
päivityksen jälkeen ja lataa sivu uudelleen (tietokoneella Ctrl+F5). iPhonen ja Androidin
Home Assistant -sovelluksessa: **Asetukset → Companion App → Vianetsintä → Tyhjennä
käyttöliittymän välimuisti** (*Settings → Companion App → Debugging → Reset frontend
cache*) ja sulje sovellus kokonaan ennen kuin avaat sen uudelleen.

## Ilmoitus lounaasta, kun olet alueella

Mukana on automaatio-blueprint, joka lähettää valittuna kellonaikana (oletus 11:00)
ilmoituksen päivän lounaasta, jos joku valituista henkilöistä on silloin valitulla
alueella (zone), esimerkiksi työpaikalla. Viikonloppuisin ja silloin, kun lounasta ei ole,
ilmoitusta ei tule.

<img src="https://raw.githubusercontent.com/PilcQ/ha-antell-lounas/main/images/lounasilmoitus.png" alt="Esimerkki lounasilmoituksesta puhelimessa" width="450">

*Esimerkki: ilmoitus puhelimessa klo 11.*

[![Tuo blueprint Home Assistantiin](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-antell-lounas%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fantell_lounas%2Flunch_notification.yaml)

Integraatio asentaa blueprintin automaattisesti, kun se otetaan käyttöön, ja kertoo siitä
Home Assistantin ilmoituksissa. Blueprintin voi myös tuoda käsin yllä olevalla napilla.
Jos poistat blueprintin, integraatio ei asenna sitä uudelleen. Saat sen takaisin samalla napilla.

1. Tee alue, jos sitä ei vielä ole: **Asetukset → Alueet, tunnisteet ja vyöhykkeet → Vyöhykkeet**.
2. Avaa **Asetukset → Automaatiot ja skenaariot → Blueprintit → Antell – päivän lounas ilmoituksena**
   ja luo siitä automaatio.
3. Valitse lounassensori, henkilöt, alue, kellonaika ja ilmoituspalvelu
   (esim. `notify.mobile_app_oma_puhelin`). Halutessasi ilmoitukseen voi ottaa mukaan myös
   lisukkeet ja jälkiruoat.

Henkilön sijainti tulee Home Assistantin henkilöön liitetystä laitteesta, yleensä
puhelimen Companion-sovelluksesta. Ilmoitusta napauttamalla aukeaa ravintolan sivu.

## Lempiruokahälytys

Toinen automaatiopohja lähettää ilmoituksen, kun jokin lempiruoistasi on lounaslistalla.

[![Tuo blueprint Home Assistantiin](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FPilcQ%2Fha-antell-lounas%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Fantell_lounas%2Ffavorite_dish.yaml)

1. Avaa **Asetukset → Automaatiot ja skenaariot → Blueprintit → Antell – lempiruoka listalla** ja luo siitä automaatio.
   Integraatio asentaa pohjan itse.
2. Valitse lounassensorit (yksi tai useampi) ja kirjoita lempiruoat omille riveilleen. Käytä sanan alkua ilman
   päätettä: `lohikei` löytää sekä lohikeiton että lohikeittoa.
3. Valitse kellonaika, ilmoituspalvelu ja se, tarkistetaanko saman vai seuraavan päivän lista.

## Puhelinsovellus

Lounaslista toimii myös puhelimessa ilman Home Assistantia ja ilman sovelluskauppaa, iPhonessa ja Androidissa.
Valitse kaupunki ja ravintola kerran, niin sovellus muistaa ne. **Lähin ravintola** valitsee ne puolestasi puhelimen sijainnin perusteella. Sijainti pysyy puhelimessa.

> [!TIP]
> **Avaa sovellus:** [kulppalabs.fi/antell](https://www.kulppalabs.fi/antell/)
>
> Luetko tätä tietokoneella? Avaa sovellus puhelimeen osoittamalla koodia puhelimen kameralla:
>
> <img src="https://raw.githubusercontent.com/PilcQ/ha-antell-lounas/main/images/sovellus-qr.png" alt="QR-koodi: kulppalabs.fi/antell" width="180">
>
> Näin saat sen puhelimen aloitusnäytölle:
>
> - **iPhone ja iPad:** avaa osoite Safarissa, valitse **Jaa** (neliö ja nuoli ylös; uudemmissa
>   iOS-versioissa valikon **⋯** takana) → **Lisää Koti-valikkoon** → **Lisää**.
>   Valitse ravintola uudelleen, kun avaat sovelluksen ensimmäisen kerran kuvakkeesta.
> - **Android:** avaa osoite Chromessa ja valitse **Asenna**, jos sivu ehdottaa sitä. Muuten valikko **⋮** →
>   **Lisää aloitusnäytölle** → **Asenna**.

<img src="https://raw.githubusercontent.com/PilcQ/ha-antell-lounas/main/images/sovellus.png" alt="Puhelinsovellus: Antell Akavatalon päivän lounas, ravintolan vaihto ja jakaminen" width="320">
<img src="https://raw.githubusercontent.com/PilcQ/ha-antell-lounas/main/images/sovellus-lahin.png" alt="Ravintolan valinta: Lähin ravintola -painike, kaupunki ja ravintola etäisyyksineen" width="320">

- Kortti on sama tiedosto kuin Home Assistantissa (`custom_components/antell_lounas/frontend/antell-lounas-card.js`),
  ja listat luetaan samalla jäsentimellä (`parser.py`). Kun niitä korjataan tässä repossa, korjaus näkyy myös sovelluksessa.
- **Suosikkiravintolat:** lisää ravintola suosikkeihin kortin yläpuolelta. Suosikkien välillä vaihdetaan yhdellä napautuksella.
- **Oma ruokavalio:** valitse ruokavaliosi, niin kortti korostaa sopivat ruoat. Valinnat pysyvät puhelimessa.
- **Lähdetäänkö lounaalle?** -rivi jakaa päivän pääruoat ja linkin kaverille puhelimen omalla jakovalikolla.
- Ravintolan voi vaihtaa **Vaihda ravintola** -riviltä tai napauttamalla kortin otsikkoa. Valinta jää myös osoitteeseen
  (`?r=helsinki/akavatalo`), joten linkin voi jakaa tai tallentaa.
- GitHub Actions ([`app.yml`](.github/workflows/app.yml)) hakee listat neljästi päivässä ja julkaisee sovelluksen
  GitHub Pagesiin. Jos jonkin ravintolan sivua ei saada, näkyy edellinen lista ja sen ikä.
- Ilman verkkoyhteyttä tai hitaalla yhteydellä näkyy viimeksi haettu lista. Ei kirjautumista eikä evästeitä.
- Sivun alareunassa näkyy suuntaa-antava käyttäjämäärä viimeisen 7 päivän ajalta. Puhelin luo satunnaisen
  tunnisteen ja kertoo sen enintään kerran päivässä Supabaseen ([`supabase/migrations/`](supabase/migrations/)).
  Nimeä, IP-osoitetta tai muuta tietoa ei tallenneta, ja yli viikon vanhat rivit poistetaan.

Sovelluksen omat tiedostot ovat kansiossa [`app/`](app/). Ravintoloiden sijainnit ovat tiedostossa [`coordinates.json`](app/coordinates.json) (© [OpenStreetMapin tekijät](https://www.openstreetmap.org/copyright), ODbL). Lisää uusi ravintola sinne, kun julkaisu varoittaa puuttuvasta sijainnista. Kokeile paikallisesti:
`OFFLINE=1 python app/build.py && python -m http.server -d app/dist` (ilman listoja), tai ilman `OFFLINE`-muuttujaa
oikeilla listoilla.

## Oma Markdown-kortti

```yaml
type: markdown
title: Lounas tänään
content: >
  {% set s = 'sensor.antell_akavatalo_lounas_tanaan' %}
  {% for g in state_attr(s, 'groups') or [] %}
  **{{ g.name }}**{% if g.price %} ({{ g.price }}){% endif %}
  {% for d in g.dishes %}
  - {{ d.name }} <small>{{ d.diets | join(', ') }}</small>
  {% endfor %}
  {% else %}
  Ei lounasta tänään.
  {% endfor %}
  {% if state_attr(s, 'price') %}Hinta: {{ state_attr(s, 'price') }}{% endif %}
```

## Miten data haetaan

Antellilla ei ole avointa rajapintaa. Integraatio lukee ravintolan julkisen sivun
(`https://antell.fi/lounas/<kaupunki>/<ravintola>/`) kahden tunnin välein ja poimii
viikon lounaslistan HTML:stä. Jos Antell muuttaa sivujensa rakennetta, jäsennin voi
lakata toimimasta. Tee silloin [issue](https://github.com/PilcQ/ha-antell-lounas/issues).

Haku kestää enintään 10 sekuntia, eikä se pysäytä muuta Home Assistantia. Jos yhteys
epäonnistuu, haku yritetään uudelleen 15 minuutin päästä, ja tämän viikon jo haettu
lista pysyy näkyvissä.

## Vianetsintä

| Ongelma | Mitä tehdä |
|---|---|
| "Yhteys antell.fi:hin epäonnistui" | Tarkista verkkoyhteys ja se, että ravintolan sivu avautuu selaimessa. |
| "Sivulta ei löytynyt lounaslistaa" | Ravintola ei ehkä ole julkaissut viikon listaa. Yritä myöhemmin uudelleen. |
| Tila on "Ei lounasta" arkipäivänä | Listaa ei ole sille päivälle, esimerkiksi loma-aikana. Tarkista ravintolan sivu. |
| Kortti ei näy tai näyttää virhettä | Katso ohje kohdasta [Lounaskortti](#lounaskortti). |

Ongelmailmoitukseen kannattaa liittää vianmääritystiedot: integraatiomerkinnän valikko (⋮) →
**Lataa diagnostiikka**. Tiedostossa on valitsemasi ravintola ja sen viikon lista. Ilmoita ongelmasta
[GitHubissa](https://github.com/PilcQ/ha-antell-lounas/issues).

## Poistaminen

1. Poista lounaskortit kojelaudoilta ja lounasilmoituksen automaatio.
2. **Asetukset → Laitteet ja palvelut → Antell lounaslista**: poista jokainen ravintola valikosta (⋮) kohdasta **Poista**.
3. Poista integraatio Marketplacesta. Jos asensit sen käsin, poista kansio `config/custom_components/antell_lounas`.
4. Poista halutessasi myös automaatiopohja kohdasta **Asetukset → Automaatiot ja skenaariot → Blueprintit**.
5. Käynnistä Home Assistant uudelleen.

## English

Unofficial integration for [Antell](https://antell.fi) lunch restaurants in Finland.

- **Install:** on Home Assistant 2026.11+ go to **Settings → Marketplace**, search for `Antell`, open
  **Antell lounaslista** and select **Install**. On older versions search for it in HACS and select **Download**.
- **Set up:** **Settings → Devices & services → Add integration → Antell lounaslista**, then pick your
  city and restaurant. To switch restaurants later, pick **Reconfigure** from the entry's menu; the
  entity ID stays the same.
- **Sensor:** the state is today's main dishes; attributes hold the price, lunch serving hours, all
  dish groups with diet labels and the whole week's menu.
- **Card:** a bundled dashboard card (`custom:antell-lounas-card`, *Add card → Antell lunch menu*)
  shows the day's menu with side dishes, diet labels, price and lunch serving hours, plus selectable week days. It follows
  your theme and language. No resource needs to be added. If the card shows "Configuration error"
  after installing or updating, restart Home Assistant and reload the page; in the mobile app use
  *Settings → Companion App → Debugging → Reset frontend cache*.
- **Notification:** a bundled automation blueprint notifies you of today's lunch at a chosen time
  (default 11:00) when you are in a chosen zone.
- **Favourite dish alert:** a second blueprint notifies you when one of your favourite dishes is on the menu today or
  tomorrow.
- **My diet:** pick G, L, VL, M or VEG in the card settings to highlight matching dishes, and tap a dish's labels to see
  what they mean. *A* means the dish contains allergens. Always check allergens with the restaurant staff.
- **Next lunch:** when there is no lunch on a day, or today's lunch has ended, the card points to the next lunch day on
  the list.
- **Phone app:** the same card works on a phone without Home Assistant:
  [kulppalabs.fi/antell](https://www.kulppalabs.fi/antell/). Open it and add it to your
  home screen.

Data is scraped from the restaurant's public web page every two hours.

## Kehitys

```bash
pip install -r requirements_test.txt
pytest
```

## Tue kehitystä / Support

Lisää integraatioita ja puhelinsovelluksia: [Kulppa Labs](https://www.kulppalabs.fi/home-assistant/).

Viat ja toiveet / *Bugs and ideas:* [GitHub Issues](https://github.com/PilcQ/ha-antell-lounas/issues)

Jos integraatiosta on iloa, voit tarjota kahvit / *If you find this useful, you can buy me a coffee:*

[![Buy me a coffee](https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&emoji=&slug=pilcq&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff)](https://buymeacoffee.com/pilcq)

Lisenssi: MIT
