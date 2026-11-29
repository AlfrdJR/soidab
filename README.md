# Soidab

Soidab on Eesti uhistranspordi peatuste ja valjumiste veebirakendus. Kasutajakontod ja lemmikpeatused salvestatakse selle arvuti SQLite'i andmebaasi.

## Kaivitamine Windowsis

1. Veendu, et Python 3.10 voi uuem on arvutis olemas.
2. Kaivita `Kaivita Soidab.bat` voi ava selles kaustas PowerShell ja kaivita `python server.py`.
3. Hoia serveri aken avatuna ning ava selles arvutis `http://127.0.0.1:8000/`.
4. Loo konto kasutajanime ja vahemalt 8 margi pikkuse parooliga. Peatuse tarn salvestab selle konto lemmikutesse.

### Teisest arvutist kasutamine

Uks kasutaja kaivitab serveri arvutis. Server valjastab selle arvuti kohaliku vorguaadressi, naiteks `http://192.168.1.25:8000/`. Teised arvutid peavad olema samas usaldatud Wi-Fi/LAN-vorgus ja avama valjastatud aadressi. Serveri aken peab avatuks jaama. Kui Windows Firewall kusib, luba Pythonile uhendused ainult eravorgus. Ara ava serverit internetti ega kasuta seda avalikus Wi-Fi-vorgus.

Serveri peatamiseks vajuta terminaliaknas `Ctrl+C`. SQLite'i fail `soidab.sqlite3` luuakse esimesel kaivitamisel samasse kausta. Hoia seda faili alles, kui soovid kontosid ja lemmikuid sailitada.

Vajalikud valjumisandmed laaditakse Peatus.ee-st ja Tallinna avalikust GPS-voost. SQLite'i jaoks pole eraldi pakette vaja; server kasutab Pythoni standardteeki.

## Pilves hostimine GitHubi kaudu

Rakenduse serveriosa ei saa jooksutada GitHub Pagesis. Praeguse kasutajanimega sisselogimise ja SQLite'i sailitamiseks kasuta GitHubi lahtekoodi hoidlana ning Renderi veebiserverit. `render.yaml` maarab Frankfurtis jooksva Python-teenuse ja 1 GB pusiva ketta, kuhu SQLite kirjutatakse. Renderi tasuta teenus ei sobi SQLite'i sailitamiseks, sest tasuta teenuse failid pole pusivad.

Renderis loo uus Blueprint, vali GitHubi hoidla ja kinnita `render.yaml` ressursside loomine. Teenuse arvutusplaan on praeguse hinnakirja jargi $7 kuus ning 1 GB ketas $0.25 kuus. Renderi konto ja makseviis tuleb ise siduda; seda hoidlasse pushimine ei loo.

Ara laadi GitHubi SQLite'i andmebaasi (`soidab.sqlite3`) ega paroole. Andmebaas tekib Renderi pusivale kettale. Hoia GitHubi hoidla privaatne, kui sa ei soovi serveri koodi avaldada.
