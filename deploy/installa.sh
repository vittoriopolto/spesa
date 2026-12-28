#!/bin/sh
# Prima installazione su un VPS con Caddy. Si può rilanciare senza danni:
#   sudo ~/apps/spesa/deploy/installa.sh
set -e
cd "$(dirname "$0")/.."
CARTELLA=$(pwd)
DOMINIO=${SPESA_HOST:-spesa.phvitto.app}
CADDYFILE=${CADDYFILE:-/etc/caddy/Caddyfile}

errore() { echo "ERRORE: $*" >&2; exit 1; }

# Controlli, prima di toccare qualsiasi cosa.
[ "$(id -u)" = 0 ] || errore "lancialo con sudo."
systemctl is-active -q caddy || errore "il servizio caddy non è attivo. Mandami l'output di: sudo ss -ltnp"
systemctl show caddy -p ExecStart | grep -qF -- "$CADDYFILE" ||
    errore "Caddy non usa $CADDYFILE. Mandami l'output di: systemctl show caddy -p ExecStart"
[ -f "$CADDYFILE" ] || errore "non trovo $CADDYFILE."
postgres_sql() { (cd / && runuser -u postgres -- psql -qAtX -v ON_ERROR_STOP=1 "$@"); }
[ -f .env ] || postgres_sql -c 'select 1' > /dev/null || errore "non riesco a usare Postgres come utente postgres."

if ! python3 -c 'import ensurepip, venv' 2>/dev/null; then
    apt-get update -q && apt-get install -y -q python3-venv
fi

# L'app gira con l'utente che possiede la cartella, mai come root.
if [ "$(stat -c %U .)" = root ]; then
    [ -n "$SUDO_USER" ] && [ "$SUDO_USER" != root ] || errore "lancialo con sudo dal tuo utente, non da root."
    chown -R "$SUDO_USER:" .
fi
UTENTE=$(stat -c %U .)

# La prima volta crea database, chiave e password, e li scrive in .env (che non va su GitHub).
if [ ! -f .env ]; then
    [ -z "$(postgres_sql -c "select 1 from pg_roles where rolname = 'spesa'")" ] ||
        errore "in Postgres esiste già un utente spesa ma manca .env: non tocco niente."
    [ -z "$(postgres_sql -c "select 1 from pg_database where datname = 'spesa'")" ] ||
        errore "in Postgres esiste già un database spesa ma manca .env: non tocco niente."
    casuale() { python3 -c "import secrets; print(secrets.token_$1($2))"; }
    DB_PASSWORD=$(casuale hex 24)
    PORTA_DB=$(postgres_sql -c 'show port')
    (umask 077; cat > .env.nuovo) <<FINE
SECRET_KEY=$(casuale urlsafe 50)
# Password per entrare, chiesta una volta su ogni dispositivo
SPESA_PASSWORD=$(casuale hex 4)
SPESA_HOST=$DOMINIO
DB_NAME=spesa
DB_USER=spesa
DB_PASSWORD=$DB_PASSWORD
DB_HOST=localhost
DB_PORT=$PORTA_DB
FINE
    chown "$UTENTE:" .env.nuovo
    # Le istruzioni passano da stdin: la password non compare tra i processi.
    echo "create role spesa login password '$DB_PASSWORD'; create database spesa owner spesa;" |
        sed 's/; /;\n/' | postgres_sql
    mv .env.nuovo .env
fi
DOMINIO=$(sed -n 's/^SPESA_HOST=//p' .env)

# La porta si sceglie la prima volta: la prima libera che nessun altro sito usa già.
UNITA=/etc/systemd/system/spesa.service
PORTA=
if [ -f "$UNITA" ]; then PORTA=$(sed -n 's/.*127\.0\.0\.1:\([0-9][0-9]*\).*/\1/p' "$UNITA"); fi
if [ -z "$PORTA" ]; then
    PORTA=8018
    while [ -n "$(ss -ltnH "sport = :$PORTA")" ] ||
        grep -rqsE ":$PORTA([^0-9]|\$)" "$(dirname "$CADDYFILE")" /etc/systemd/system; do
        PORTA=$((PORTA + 1))
    done
fi

./deploy/aggiorna.sh

sed -e "s|@CARTELLA@|$CARTELLA|" -e "s|@UTENTE@|$UTENTE|" -e "s|@PORTA@|$PORTA|" \
    deploy/spesa.service > "$UNITA"
systemctl daemon-reload
systemctl enable spesa
systemctl restart spesa
curl -fs -o /dev/null --retry 15 --retry-connrefused --retry-delay 1 "http://127.0.0.1:$PORTA/entra/" ||
    errore "l'app non risponde. Mandami l'output di: journalctl -u spesa -n 40"

# Aggiunge il sito in fondo al Caddyfile, senza toccare quelli già presenti.
if grep -qF "$DOMINIO" "$CADDYFILE"; then
    echo "$DOMINIO è già nel Caddyfile: lo lascio com'è (deve puntare a 127.0.0.1:$PORTA)."
else
    COPIA="$CADDYFILE.prima-di-spesa"
    cp -p "$CADDYFILE" "$COPIA"
    printf '\n%s {\n\treverse_proxy 127.0.0.1:%s\n}\n' "$DOMINIO" "$PORTA" >> "$CADDYFILE"
    # Se la configurazione non va, Caddy continua con quella vecchia e il file torna com'era.
    if ! caddy adapt --config "$CADDYFILE" --adapter caddyfile > /dev/null || ! systemctl reload caddy; then
        cat "$COPIA" > "$CADDYFILE"
        errore "Caddy ha rifiutato la modifica: ho ripristinato il Caddyfile, gli altri siti non sono cambiati."
    fi
fi

echo "La password per entrare è in $CARTELLA/.env, alla riga SPESA_PASSWORD."
echo "Aspetto il certificato https..."
for _ in 1 2 3 4 5 6 7 8 9 10; do
    if curl -fsS -o /dev/null --max-time 5 "https://$DOMINIO/entra/" 2>/dev/null; then
        echo "Fatto: https://$DOMINIO"
        exit 0
    fi
    sleep 3
done
echo "L'app è attiva, ma https://$DOMINIO non risponde ancora: controlla che il dominio punti a questo VPS."
