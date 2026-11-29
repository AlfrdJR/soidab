# Sõidab

Eesti ühistranspordi peatuste veebirakendus. Veebileht on staatiline ja seda saab avaldada GitHub Pagesis. Konto ja lemmikpeatuste andmed salvestatakse Supabase'i PostgreSQL andmebaasi.

## Failid

- `index.html` – leht ja rakenduse loogika.
- `styles.css` – kujundus. Bootstrap 5.3.9 laetakse CDN-ist.
- `supabase/schema.sql` – kasutajanimede, paroolide, sessioonide ja lemmikute tabelid ning piiratud ligipääsuga SQL-funktsioonid.

## Esmakordne seadistamine

1. Ava Supabase'i projektis **SQL Editor** ja käivita kogu faili `supabase/schema.sql` sisu. See loob Sõidabi enda kasutajanimega sisselogimise. Supabase Authi e-posti sisselogimist pole vaja seadistada; kinnituskirju ei saadeta.
2. Kontrolli, et `index.html`-is oleksid õige Supabase Project URL ja publishable võti. Brauseris kasutatakse ainult publishable võtit, mitte `service_role` ega secret võtit.
3. GitHubis ava hoidla **Settings → Pages**. Vali `Deploy from a branch`, haruks `main` ja kaustaks `/(root)`.

Kasutajale kuvatakse ainult kasutajanime ja parooli väljad. Paroolid salvestatakse andmebaasi bcrypt-räsina; sessiooni salvestusvõti hoitakse andmebaasis räsituna. Supabase'i API kaudu ei saa otse kasutajate tabeleid lugeda ega muuta; lemmikute päringud kontrollivad sessiooni omanikku.

Varasemad Supabase Authi kaudu tehtud testkontod ei kandu uude kasutajate tabelisse. Loo konto uuesti kasutajanime ja parooliga.
