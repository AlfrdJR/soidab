# Sõidab

Eesti ühistranspordi peatuste veebirakendus. Internetis kasutab see Supabase Authi ja PostgreSQL andmebaasi; eraldi arvutis käivitades saab endiselt kasutada kohalikku Python/SQLite serverit.

## Supabase'i ja GitHub Pagesi seadistamine

### 1. Loo Supabase'i projekt

Loo projekt [Supabase'is](https://supabase.com/dashboard). Ava projekti **SQL Editor**, kleebi faili `supabase/schema.sql` sisu ja käivita päring. See loob lemmikpeatuste tabeli ning reeglid, mis lubavad igal kontol näha ja muuta ainult enda lemmikuid.

### 2. Lisa projekti võtmed veebilehele

Supabase'i **Project Settings → API Keys** alt kopeeri **Project URL** ja **publishable** võti. Ava `index.html` ning asenda faili alguses olevad väärtused:

```js
const SUPABASE_URL = "PASTE_SUPABASE_PROJECT_URL_HERE";
const SUPABASE_ANON_KEY = "PASTE_SUPABASE_PUBLISHABLE_KEY_HERE";
```

Publishable/anon võti on brauserirakenduse jaoks mõeldud avalik võti. Ära pane HTML-i `service_role` ega secret võtit; lemmikute privaatsust kaitsevad andmebaasi RLS reeglid.

### 3. Luba e-posti sisselogimine

Supabase **Authentication → URL Configuration** lehel määra Site URL GitHub Pagesi aadressiks ja lisa sama aadress Redirect URLs nimekirja, näiteks `https://alfrdjr.github.io/soidab/`. E-posti kinnitamine võib jääda sisse; uue konto loomisel tuleb e-postis olev link avada.

### 4. Avalda GitHub Pagesiga

GitHubi hoidlas ava **Settings → Pages** ja vali `Deploy from a branch`, haruks `main` ning kaustaks `/(root)`. Ava GitHub Pagesi antud aadress. Kui Supabase'i URL-i või võtit muudad, commit'i muudetud `index.html` uuesti.

GitHub Pages avaldab staatilise veebilehe; konto- ja lemmikuandmed lähevad otse Supabase'i. GitHubi hoidlasse ei panda andmebaasi ega kasutajate paroole.

### Kohalik käivitamine

1. Veendu, et arvutis on Python 3.10 või uuem.
2. Käivita `Käivita Sõidab.bat` või PowerShellis `python server.py`.
3. Ava `http://127.0.0.1:8000/`.

Kohalikus režiimis kasutab konto API arvuti `soidab.sqlite3` faili. Pilve Supabase'i kontod ja kohalikud SQLite'i kontod on eraldi.

