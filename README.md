# Sõidab

Eesti ühistranspordi peatuste veebirakendus. Internetis kasutab see Supabase Authi ja PostgreSQL andmebaasi; eraldi arvutis käivitades saab endiselt kasutada kohalikku Python/SQLite serverit.

Kujundus kasutab Bootstrap 5.3.9 raamistikku CDN-i kaudu. Bootstrap annab lehele paigutuse ja vormiklassid (`container-fluid`, `d-grid`, `form-control`, `btn-primary`); kaardi ja peatuste vaate detailid kasutavad lisaks rakenduse enda CSS-i.

Rakenduse enda stiilid asuvad eraldi `styles.css` failis. Bootstrap laetakse esimesena ning `styles.css` sisaldab lehe värve, kaardi/peatuste kujundust ja Bootstrapile kohandatud vormistiile.

## Supabase'i ja GitHub Pagesi seadistamine

### 1. Loo Supabase'i projekt

Loo projekt [Supabase'is](https://supabase.com/dashboard). Ava projekti **SQL Editor**, kleebi faili `supabase/schema.sql` sisu ja käivita päring. See loob lemmikpeatuste tabeli ning reeglid, mis lubavad igal kontol näha ja muuta ainult enda lemmikuid.

### 2. Supabase'i võtmed

Projekti URL ja **publishable** võti on juba `index.html` failis seadistatud. Need leiab Supabase'i **Project Settings → API Keys** alt. Publishable/anon võti on brauserirakenduse jaoks mõeldud avalik võti. Ära pane HTML-i `service_role` ega secret võtit; lemmikute privaatsust kaitsevad andmebaasi RLS reeglid.

### 3. Lülita e-posti kinnitus välja

Rakendus küsib inimeselt ainult kasutajanime ja parooli. Supabase Authi jaoks teisendatakse kasutajanimi taustal sisemiseks sisselogimistunnuseks; päris e-posti aadressi rakendus ei küsi. Supabase'i **Authentication → Sign In / Providers → Email** seadetes lülita **Confirm email** välja. Nii ei saadeta kinnituskirja ning konto saab kohe sisse logida. Kuna päris e-posti pole, ei saa ununenud parooli e-kirjaga taastada.

### 4. Avalda GitHub Pagesiga

GitHubi hoidlas ava **Settings → Pages** ja vali `Deploy from a branch`, haruks `main` ning kaustaks `/(root)`. Ava GitHub Pagesi antud aadress. Kui Supabase'i URL-i või võtit muudad, commit'i muudetud `index.html` uuesti.

GitHub Pages avaldab staatilise veebilehe; konto- ja lemmikuandmed lähevad otse Supabase'i. GitHubi hoidlasse ei panda andmebaasi ega kasutajate paroole.

### Kohalik käivitamine

1. Veendu, et arvutis on Python 3.10 või uuem.
2. Käivita `Käivita Sõidab.bat` või PowerShellis `python server.py`.
3. Ava `http://127.0.0.1:8000/`.

Kohalikus režiimis kasutab konto API arvuti `soidab.sqlite3` faili. Pilve Supabase'i kontod ja kohalikud SQLite'i kontod on eraldi.

