# Spesa

Elenco della spesa condiviso, pensato per il telefono. Django 5.2 e PostgreSQL.

## Come si usa

- **Aggiungi**: scrivi un prodotto, scegli la quantità con − e + e mettilo in lista. I prodotti nuovi entrano da soli nei suggerimenti.
- **Nota**: facoltativa, compare in piccolo sotto il nome. Con note diverse la stessa cosa può stare in elenco più volte. La nota sparisce insieme alla riga.
- **Categorie**: l'elenco è diviso per categoria. Si sceglie quando si aggiunge una cosa oppure toccandone il nome in elenco, e l'app se la ricorda. In `/admin` ("Gestisci categorie", in fondo all'elenco) si trascinano nell'ordine voluto, si aggiungono e si eliminano.
- **X** cancella una cosa dall'elenco, dopo una conferma.
- **Inizia spesa**: al posto della X compare **C'è**. Le cose prese cambiano colore e vanno in fondo; **Rimetti** le riporta tra quelle da prendere.
- **Finisci spesa** toglie le cose prese. Quelle che mancano restano in lista.
- La luna e il sole passano da giorno a notte. All'inizio vale il tema del telefono.

Non c'è password: chi apre l'indirizzo vede e modifica lo stesso elenco, aggiornato ogni 10 secondi. Se cade la rete mentre la pagina è aperta si continua: le modifiche partono appena torna.

## Installazione sul VPS

Serve un VPS Ubuntu o Debian con Python 3.10 o superiore, Caddy e PostgreSQL come servizi di sistema. Punta `spesa.phvitto.app` al VPS, poi:

```sh
git clone -b main https://github.com/vittoriopolto/spesa ~/apps/spesa
sudo ~/apps/spesa/deploy/installa.sh
```

Lo script crea utente e database `spesa` in Postgres, scrive `.env` con chiavi casuali, avvia l'app sulla prima porta libera a partire dalla 8018 e aggiunge il sito in fondo a `/etc/caddy/Caddyfile`, senza toccare gli altri. Prima ne salva una copia in `Caddyfile.prima-di-spesa`; se Caddy rifiuta la modifica, la annulla.

Per aggiornare a mano: `cd ~/apps/spesa && git pull && sudo ./deploy/aggiorna.sh`.

## Deploy automatico

A ogni push su `main` GitHub lancia i test e poi aggiorna il VPS. Si prepara una volta sola:

1. In `~/apps/deploy.sh` aggiungi `|spesa` ai nomi nella riga del `case`.
2. Crea la chiave e autorizzala solo per il deploy:

   ```sh
   ssh-keygen -t ed25519 -N "" -C "github-spesa" -f ~/.ssh/github_deploy_spesa
   echo "command=\"/home/phvitto/apps/deploy.sh\",no-port-forwarding,no-agent-forwarding,no-X11-forwarding,no-pty $(cat ~/.ssh/github_deploy_spesa.pub)" >> ~/.ssh/authorized_keys
   cat ~/.ssh/github_deploy_spesa
   ```

3. Copia la chiave privata stampata in un nuovo [secret](https://github.com/vittoriopolto/spesa/settings/secrets/actions/new) chiamato `DEPLOY_SSH_KEY`, poi cancellala dal server con `rm ~/.ssh/github_deploy_spesa`.

Finché il secret non c'è, a ogni push partono solo i test.

## Sul proprio computer

Serve un Postgres locale con un utente `spesa` che possa creare database.

```sh
python3 -m venv venv && venv/bin/pip install -r requirements.txt
cp .env.example .env    # DEBUG=1 e i dati del database
venv/bin/python manage.py migrate
venv/bin/python manage.py runserver 0.0.0.0:8000
venv/bin/python manage.py test
```
