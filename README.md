# Sõidab

Eesti ühistranspordi peatuste veebirakendus. Konto ja lemmikpeatused töötavad kahel viisil:

- Kohapeal `server.py` abil, kasutades arvuti enda SQLite-faili.
- Internetis Cloudflare Pagesi ja D1 abil. D1 on serverivaba SQLite-andmebaas ning ei vaja sinu arvutis avatud serverit.

## Tasuta pilveversiooni seadistamine

Kood asub GitHubis: <https://github.com/AlfrdJR/soidab>.

1. Logi Cloudflare'i sisse ja ava **Workers & Pages**.
2. Vali **Create application → Pages → Connect to Git** ja ühenda `AlfrdJR/soidab`.
3. Vali `main` haru. Build command jäta tühjaks ja Build output directory pane `.`. Salvesta ning loo projekt.
4. Ava Cloudflare'is **Workers & Pages → D1 SQL Database → Create database**. Pane nimeks näiteks `soidab-db`.
5. Ava andmebaas ning käivita **Console** vaates kogu faili `migrations/0001_init.sql` sisu.
6. Ava Pagesi projekti **Settings → Bindings → Add → D1 database binding**. Variable name peab olema `DB`; vali loodud `soidab-db` ja salvesta.
7. Tee Pagesi projektile uus deploy. Ava veebileht ja loo konto.

Pagesi Functions kaustas olev API tegeleb kontode, sisselogimise ja lemmikutega; D1 hoiab andmeid Cloudflare'is. GitHubi üles ei laadita kasutajate andmebaasi ega paroole. Kui kood muutub `main` harus, ehitab Cloudflare veebilehe uuesti.

Cloudflare D1 tasuta kasutuslimiidid on praegu 5 miljonit loetud rida päevas, 100 000 kirjutatud rida päevas ja kokku 5 GB salvestusruumi. Piiride muutumist kontrolli [D1 hinnakirjast](https://developers.cloudflare.com/d1/platform/pricing/).

### Kohapeal käivitamine

1. Veendu, et arvutis on Python 3.10 või uuem.
2. Käivita `Käivita Sõidab.bat` või PowerShellis `python server.py`.
3. Ava `http://127.0.0.1:8000/`.

Kohalikud kontod ja lemmikud paiknevad failis `soidab.sqlite3`. Pilveversioon kasutab eraldi D1 andmebaasi. Olemasolevaid kohalikke kontosid pilve ei kopeerita.

