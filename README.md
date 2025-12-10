# Sistema Gestione Consegne Droni

## Descrizione
Applicazione Flask full-stack per la gestione di consegne con droni. Include autenticazione a ruoli, dashboard cliente con tracking live su mappa, dashboard admin con KPI e CRUD, e API REST completa.

## Architettura

### Tecnologie
- **Backend**: Flask 2.3, Python 3.8+, MySQL Connector
- **Frontend**: HTML5, CSS3 (Bootstrap 5), JavaScript ES6
- **Librerie**: Leaflet.js (mappe), Chart.js (grafici)
- **Database**: MySQL su Aiven Cloud

### Struttura Progetto
```
proj_droni/
├── app.py                    # Entry point Flask
├── config.py                 # Configurazione
├── db.py                     # Layer database
├── auth.py                   # Decoratori autenticazione
├── api.py                    # Blueprint API REST
├── routes.py                 # Blueprint pagine HTML
├── requirements.txt          # Dipendenze Python
├── .env.example              # Template configurazione
├── README.md                 # Questo file
├── templates/
│   ├── base.html             # Layout base
│   ├── login.html            # Form login
│   ├── register.html         # Form registrazione
│   ├── index.html            # Homepage pubblica
│   ├── customer.html         # Dashboard cliente
│   └── admin.html            # Dashboard admin
└── static/
    ├── css/
    │   └── style.css         # Stili custom
    └── js/
        ├── auth.js           # Gestione autenticazione
        ├── app_client.js     # Logica cliente
        └── app_admin.js      # Logica admin
```

## Installazione

### 1. Clona il progetto
```bash
git clone <repo>
cd proj_droni
```

### 2. Crea ambiente virtuale
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Installa dipendenze
```bash
pip install -r requirements.txt
```

### 4. Configura database

#### Opzione A: Database Aiven Cloud (consigliato)
1. Crea account su [Aiven](https://aiven.io)
2. Crea servizio MySQL con lo schema che include le 8 tabelle
3. Copia le credenziali

#### Opzione B: Database locale
```bash
# Crea database MySQL locale
mysql -u root -p
CREATE DATABASE droni_db;
# Importa schema SQL (fornito separatamente)
```

### 5. Configura variabili ambiente
```bash
# Copia il template
cp .env.example .env

# Modifica .env con le tue credenziali
# DB_HOST=il_tuo_host_aiven
# DB_PORT=il_tuo_port
# DB_USER=avnadmin
# DB_PASSWORD=tua_password
# DB_NAME=droni_db
# SECRET_KEY=genera-una-chiave-casuale-di-32-caratteri
```

### 6. Avvia il server
```bash
# Accesso locale
flask run

# Accesso da rete locale (qualsiasi dispositivo sulla stessa WiFi)
flask run --host=0.0.0.0 --port=5000
```

Il server sarà disponibile a:
- **Locale**: http://localhost:5000
- **Rete**: http://192.168.X.X:5000 (sostituisci X con il tuo IP)

## Utilizzo

### Account Test
```
Admin:
  Email: admin@mail.com
  Password: admin123

Cliente:
  Email: mario.rossi@mail.com
  Password: pass123
```

### Flussi Utente

#### Cliente
1. Login con credenziali
2. Dashboard cliente mostra i tuoi ordini
3. Clicca su un ordine per vedere i dettagli
4. Se c'è una missione attiva, visualizza il tracking live sulla mappa
5. Una volta completata, puoi valutare la missione (1-10 stelle + commento)

#### Admin
1. Login con credenziali admin
2. Dashboard admin mostra KPI e statistiche
3. **Droni**: visualizza, crea, modifica, elimina
4. **Piloti**: stessa gestione CRUD
5. **Missioni**: filtra per stato, pilota, drone, data
6. **Statistiche**: grafico bar con missioni per data e stato
7. **Esporta CSV**: scarica dati missioni in CSV

## API REST

### Autenticazione
- `POST /api/auth/register` - Registrazione nuovo cliente
- `POST /api/auth/login` - Login
- `POST /api/auth/logout` - Logout
- `GET /api/auth/me` - Utente corrente

### Cliente
- `GET /api/orders` - Lista ordini
- `GET /api/orders/<id>` - Dettaglio ordine + prodotti + missione
- `GET /api/missions/<id>` - Dettaglio missione
- `GET /api/missions/<id>/tracks` - Punti GPS traccia live
- `POST /api/missions/<id>/rating` - Valuta missione

### Admin
- `GET /api/admin/drones` - Lista droni
- `POST /api/admin/drones` - Crea drone
- `PUT /api/admin/drones/<id>` - Aggiorna drone
- `DELETE /api/admin/drones/<id>` - Elimina drone
- `GET /api/admin/pilots` - Lista piloti
- `POST /api/admin/pilots` - Crea pilota
- `PUT /api/admin/pilots/<id>` - Aggiorna pilota
- `DELETE /api/admin/pilots/<id>` - Elimina pilota
- `GET /api/admin/missions` - Lista missioni (con filtri)
- `PUT /api/admin/missions/<id>` - Aggiorna stato missione
- `GET /api/admin/dashboard` - KPI
- `GET /api/admin/stats` - Statistiche per grafici

## Database Schema

### Tabelle principali
1. **Utente** - Registrazione utenti con ruolo
2. **Drone** - Dati droni disponibili
3. **Pilota** - Piloti certificati
4. **Missione** - Missioni di consegna
5. **Ordine** - Ordini clienti
6. **Prodotto** - Catalogo prodotti
7. **Contiene** - Join table ordini-prodotti
8. **Traccia** - Punti GPS traccia live

## Sicurezza

### Password
- Hash con Werkzeug `generate_password_hash`
- Verifica con `check_password_hash`

### SQL Injection
- Query parametrizzate con placeholders `%s`
- Mai concatenazione di stringhe

### Sessioni
- Secure cookies in produzione
- HttpOnly per prevenire XSS
- SameSite=Lax per CSRF

### Controllo Accesso
- Decoratori `@login_required` e `@role_required(role)`
- Validazione lato server su ogni API

## Troubleshooting

### Errore di connessione database
```
"Pool di connessioni non inizializzato"
```
- Verifica credenziali in `.env`
- Controlla che il database sia raggiungibile
- Verifica le regole firewall se Aiven Cloud

### Port già in uso
```bash
# Cambia porta
flask run --port=5001
```

### Cookie/Sessioni non funzionano
- Svuota cache browser
- Cancella cookies locali
- Verifica `SECRET_KEY` è impostato in `.env`

### Mappa non carica
- Controlla che Leaflet CDN sia raggiungibile
- Verifica che il browser supporti JavaScript

## Supporto

Per bug o domande:
1. Controlla i log dell'applicazione
2. Verifica la console browser (F12)
3. Consulta la documentazione delle librerie usate

## Licenza
Progetto scolastico - uso libero