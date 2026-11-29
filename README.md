# Sõidab

Eesti ühistranspordi peatuste veebirakendus. Veebileht on staatiline ja seda saab avaldada GitHub Pagesis. Kasutajakontod ja lemmikpeatused kasutavad Supabase Authi ja PostgreSQL-i.

## Failid

- `index.html` – leht ja rakenduse loogika.
- `styles.css` – lehe kujundus. Bootstrap 5.3.9 laetakse CDN-ist; `styles.css` sisaldab rakenduse kujundust.
- `supabase/schema.sql` – lemmikute tabel ja kasutajapõhised RLS ligipääsureeglid.

## Seadistamine

1. Loo Supabase'i projekt ning käivita `supabase/schema.sql` Supabase'i SQL Editoris.
2. Kontrolli, et `index.html`-is on Supabase'i õige Project URL ja publishable võti. Ära kasuta `service_role` ega secret võtit.
3. Supabase'i **Authentication → Sign In / Providers → Email** seadetes lülita **Confirm email** välja. Leht küsib ainult kasutajanime ja parooli; Supabase Auth saab kasutajanimest sisemise sisselogimistunnuse. Päris e-posti aadressi ei küsita ning ununenud parooli e-kirjaga taastada ei saa. Kui näed teadet `email rate limit exceeded`, on kinnitus endiselt sisse lülitatud või Supabase'i tunnipõhine meililimiit juba täis; lülita kinnitus välja ja oota enne uut katset.
4. GitHubis ava hoidla **Settings → Pages**. Vali `Deploy from a branch`, haruks `main` ja kaustaks `/(root)`.

GitHub Pages serveerib `index.html` ja `styles.css`; kontod ning lemmikud salvestab Supabase. Andmebaasi ega kasutajate paroole GitHubi ei laadita.

