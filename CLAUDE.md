@AGENTS.md

# Ohjeet tämän repon muuttamiseen

## Integraatio ja puhelinsovellus jakavat käyttöliittymän

- Puhelinsovellus (`app/`) käyttää integraation lounaskorttia (`custom_components/antell_lounas/frontend/antell-lounas-card.js`)
  ja jäsennintä (`parser.py`) sellaisenaan. Älä kopioi niitä `app/`-kansioon: `app/build.py` ottaa ne mukaan julkaisussa.
- Tee ulkoasun ja jäsennyksen muutokset integraatioon, niin ne tulevat molempiin. Sovelluksen omat rivit
  (ravintolan valinta, jakaminen, asennus, allekirjoitus) ovat `app/public/`-kansiossa.
- Kortti saa sovelluksessa samat attribuutit kuin sensori (`app/build.py: menu_data`). Jos sensori saa uuden
  attribuutin, jota kortti käyttää, lisää se myös sinne.

## Sovelluksen tiedostojen tuoreus

GitHub Pages antaa selaimen käyttää tiedostoja 10 minuuttia kysymättä.

- `app/build.py` lisää tyyli- ja kooditiedostojen osoitteisiin version (`?v=…`).
- `app/public/sw.js` hakee tiedostot ohi selaimen välimuistin. Uusi tiedosto lisätään sen listaan `SHELL`,
  ja `CACHE`-nimen numeroa nostetaan, kun `app/public/`-kansio muuttuu.
- `tests/test_app_build.py` tarkistaa nämä. Testejä ei poisteta eikä ohiteta.

## Muutokset

- Haara, pull request ja squash-yhdistäminen. `pytest` ensin.
- Tarkista sovelluksen ulkoasu leveyksillä 320 ja 390 px, vaaleana ja tummana.
- Release syntyy, kun mainiin tulee uusi versio (`manifest.json`, `const.py`:n `USER_AGENT`, kortin `CARD_VERSION`,
  `CHANGELOG.md` ja `.github/release-notes/vX.Y.Z.md`).
