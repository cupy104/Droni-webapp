"""
API module - Blueprint API REST JSON
Contiene tutti gli endpoint per autenticazione, cliente e admin
"""

from flask import Blueprint, request, jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash
import db
from auth import login_required, role_required, current_user, login_user, logout_user
import logging

logger = logging.getLogger(__name__)

api_bp = Blueprint('api', __name__)

# ============================================================================
# SEZIONE 1: AUTENTICAZIONE (/api/auth/...)
# ============================================================================

@api_bp.route('/auth/register', methods=['POST'])
def register():
    """POST /api/auth/register - Registrazione nuovo utente"""
    try:
        data = request.get_json()
        
        # Validazione input
        if not data or not all(k in data for k in ['name', 'email', 'password']):
            return jsonify({'error': 'Nome, email e password obbligatori'}), 400
        
        name = data['name'].strip()
        email = data['email'].strip()
        password = data['password']
        
        if not name or not email or not password:
            return jsonify({'error': 'Campi non possono essere vuoti'}), 400
        
        # Verifica se email esiste già
        user = db.query_one("SELECT ID FROM Utente WHERE Mail = %s", (email,))
        if user:
            return jsonify({'error': 'Email già registrata'}), 400
        
        # Hash password
        hashed_password = generate_password_hash(password)
        
        # Inserisci utente
        user_id = db.execute_with_lastid(
            "INSERT INTO Utente (Nome, Mail, Password, Ruolo) VALUES (%s, %s, %s, %s)",
            (name, email, hashed_password, 'cliente')
        )
        
        # Crea sessione
        user_data = {
            'id': user_id,
            'name': name,
            'email': email,
            'role': 'customer'  # Normalizza 'cliente' → 'customer'
        }
        login_user(user_data)
        
        logger.info(f"Registrazione nuovo utente: {email}")
        return jsonify(user_data), 201
        
    except Exception as e:
        logger.error(f"Errore registrazione: {e}")
        return jsonify({'error': 'Errore interno del server'}), 500

@api_bp.route('/auth/login', methods=['POST'])
def login():
    """POST /api/auth/login - Login"""
    try:
        data = request.get_json()
        
        if not data or not all(k in data for k in ['email', 'password']):
            return jsonify({'error': 'Email e password obbligatorie'}), 400
        
        email = data['email'].strip()
        password = data['password']
        
        # Cerca utente nel DB
        user = db.query_one("SELECT ID, Nome, Mail, Password, Ruolo FROM Utente WHERE Mail = %s", (email,))
        
        if not user or not check_password_hash(user['Password'], password):
            return jsonify({'error': 'Email o password non valide'}), 401
        
        # Crea sessione
        # Normalizza ruolo: 'cliente' → 'customer', 'admin' → 'admin'
        role = 'customer' if user['Ruolo'] == 'cliente' else user['Ruolo']
        
        user_data = {
            'id': user['ID'],
            'name': user['Nome'],
            'email': user['Mail'],
            'role': role
        }
        login_user(user_data)
        
        logger.info(f"Login utente: {email}")
        return jsonify(user_data), 200
        
    except Exception as e:
        logger.error(f"Errore login: {e}")
        return jsonify({'error': 'Errore interno del server'}), 500

@api_bp.route('/auth/logout', methods=['POST'])
def logout():
    """POST /api/auth/logout - Logout"""
    try:
        logout_user()
        return jsonify({'message': 'Logout effettuato'}), 200
    except Exception as e:
        logger.error(f"Errore logout: {e}")
        return jsonify({'error': 'Errore logout'}), 500

@api_bp.route('/auth/me', methods=['GET'])
def me():
    """GET /api/auth/me - Restituisce utente corrente"""
    try:
        user = current_user()
        if not user:
            return jsonify({'error': 'Non autenticato'}), 401
        return jsonify(user), 200
    except Exception as e:
        logger.error(f"Errore /me: {e}")
        return jsonify({'error': 'Errore interno'}), 500

# ============================================================================
# SEZIONE 2: API CLIENTE (/api/... - richiede role='customer')
# ============================================================================

@api_bp.route('/orders', methods=['GET'])
@login_required
@role_required('customer')
def get_orders():
    """GET /api/orders - Lista ordini dell'utente loggato"""
    try:
        user = current_user()
        user_id = user['id']
        
        # Query con JOIN su Missione
        query = """
        SELECT 
            o.ID as id,
            o.Tipo as type,
            o.PesoTotale as total_weight,
            COALESCE(m.Stato, 'non_assegnata') as status,
            o.Orario as scheduled_at,
            o.IndirizzoDestinazione as address,
            o.ID_Missione as mission_id
        FROM Ordine o
        LEFT JOIN Missione m ON o.ID_Missione = m.ID
        WHERE o.ID_Utente = %s
        ORDER BY o.Orario DESC
        """
        
        orders = db.query_all(query, (user_id,))
        return jsonify(orders), 200
        
    except Exception as e:
        logger.error(f"Errore get_orders: {e}")
        return jsonify({'error': 'Errore lettura ordini'}), 500

@api_bp.route('/orders/<int:order_id>', methods=['GET'])
@login_required
@role_required('customer')
def get_order_detail(order_id):
    """GET /api/orders/<order_id> - Dettaglio ordine con prodotti e missione"""
    try:
        user = current_user()
        
        # Ottieni ordine
        order = db.query_one("""
            SELECT 
                o.ID as id,
                o.Tipo as type,
                o.PesoTotale as total_weight,
                o.Orario as scheduled_at,
                o.IndirizzoDestinazione as address,
                o.ID_Missione as mission_id,
                o.ID_Utente as user_id
            FROM Ordine o
            WHERE o.ID = %s
        """, (order_id,))
        
        if not order:
            return jsonify({'error': 'Ordine non trovato'}), 404
        
        # Verifica che appartenga all'utente
        if order['user_id'] != user['id']:
            return jsonify({'error': 'Non autorizzato'}), 403
        
        # Ottieni prodotti
        products = db.query_all("""
            SELECT 
                p.ID as id,
                p.nome as name,
                p.categoria as category,
                p.peso as weight,
                c.Quantita as quantity
            FROM Contiene c
            JOIN Prodotto p ON c.ID_Prodotto = p.ID
            WHERE c.ID_Ordine = %s
        """, (order_id,))
        
        # Ottieni missione se assegnata
        mission = None
        if order['mission_id']:
            mission = db.query_one("""
                SELECT 
                    m.ID as id,
                    m.DataMissione as date,
                    m.Ora as time,
                    m.Stato as status,
                    d.Modello as drone_model,
                    CONCAT(p.Nome, ' ', p.Cognome) as pilot_name,
                    m.Valutazione as rating,
                    m.Commento as comment
                FROM Missione m
                JOIN Drone d ON m.IdDrone = d.ID
                JOIN Pilota p ON m.IdPilota = p.ID
                WHERE m.ID = %s
            """, (order['mission_id'],))
        
        return jsonify({
            'order': order,
            'products': products,
            'mission': mission
        }), 200
        
    except Exception as e:
        logger.error(f"Errore get_order_detail: {e}")
        return jsonify({'error': 'Errore lettura dettagli'}), 500

@api_bp.route('/missions/<int:mission_id>', methods=['GET'])
@login_required
@role_required('customer')
def get_mission(mission_id):
    """GET /api/missions/<mission_id> - Dettaglio missione"""
    try:
        mission = db.query_one("""
            SELECT 
                m.ID as id,
                m.DataMissione as date,
                m.Ora as time,
                m.Stato as status,
                m.Valutazione as rating,
                m.Commento as comment,
                d.ID as drone_id,
                d.Modello as drone_model,
                d.Batteria as drone_battery,
                p.ID as pilot_id,
                p.Nome as pilot_name,
                p.Cognome as pilot_surname
            FROM Missione m
            JOIN Drone d ON m.IdDrone = d.ID
            JOIN Pilota p ON m.IdPilota = p.ID
            WHERE m.ID = %s
        """, (mission_id,))
        
        if not mission:
            return jsonify({'error': 'Missione non trovata'}), 404
        
        # Verifica che sia associata a un ordine dell'utente
        user = current_user()
        order_check = db.query_one("""
            SELECT ID FROM Ordine WHERE ID_Missione = %s AND ID_Utente = %s
        """, (mission_id, user['id']))
        
        if not order_check:
            return jsonify({'error': 'Non autorizzato'}), 403
        
        return jsonify(mission), 200
        
    except Exception as e:
        logger.error(f"Errore get_mission: {e}")
        return jsonify({'error': 'Errore lettura missione'}), 500

@api_bp.route('/missions/<int:mission_id>/tracks', methods=['GET'])
@login_required
@role_required('customer')
def get_mission_tracks(mission_id):
    """GET /api/missions/<mission_id>/tracks - Punti GPS traccia live"""
    try:
        user = current_user()
        
        # Verifica autorizzazione
        order_check = db.query_one("""
            SELECT ID FROM Ordine WHERE ID_Missione = %s AND ID_Utente = %s
        """, (mission_id, user['id']))
        
        if not order_check:
            return jsonify({'error': 'Non autorizzato'}), 403
        
        # Ottieni tracce
        tracks = db.query_all("""
            SELECT 
                Latitudine as lat,
                Longitudine as lng,
                TIMESTAMP as timestamp
            FROM Traccia
            WHERE ID_Missione = %s
            ORDER BY TIMESTAMP ASC
        """, (mission_id,))
        
        return jsonify(tracks), 200
        
    except Exception as e:
        logger.error(f"Errore get_mission_tracks: {e}")
        return jsonify({'error': 'Errore lettura tracce'}), 500

@api_bp.route('/missions/<int:mission_id>/rating', methods=['POST'])
@login_required
@role_required('customer')
def submit_mission_rating(mission_id):
    """POST /api/missions/<mission_id>/rating - Valuta missione completata"""
    try:
        user = current_user()
        data = request.get_json()
        
        # Validazione
        if not data or 'rating' not in data:
            return jsonify({'error': 'Valutazione obbligatoria'}), 400
        
        rating = data.get('rating')
        comment = data.get('comment', '')
        
        # Verifica rating 1-10
        try:
            rating = int(rating)
            if rating < 1 or rating > 10:
                return jsonify({'error': 'Valutazione deve essere tra 1 e 10'}), 400
        except:
            return jsonify({'error': 'Valutazione non valida'}), 400
        
        # Verifica autorizzazione e che missione sia completata
        mission = db.query_one("""
            SELECT m.ID, m.Stato FROM Missione m
            JOIN Ordine o ON o.ID_Missione = m.ID
            WHERE m.ID = %s AND o.ID_Utente = %s
        """, (mission_id, user['id']))
        
        if not mission:
            return jsonify({'error': 'Missione non trovata'}), 404
        
        if mission['Stato'] != 'completata':
            return jsonify({'error': 'Puoi valutare solo missioni completate'}), 400
        
        # Aggiorna rating
        db.execute("""
            UPDATE Missione SET Valutazione = %s, Commento = %s WHERE ID = %s
        """, (rating, comment, mission_id))
        
        logger.info(f"Valutazione missione {mission_id}: {rating}/10")
        return jsonify({'message': 'Valutazione salvata'}), 200
        
    except Exception as e:
        logger.error(f"Errore submit_rating: {e}")
        return jsonify({'error': 'Errore salvataggio valutazione'}), 500

# ============================================================================
# SEZIONE 3: API ADMIN (/api/admin/... - richiede role='admin')
# ============================================================================

@api_bp.route('/admin/drones', methods=['GET'])
@login_required
@role_required('admin')
def admin_get_drones():
    """GET /api/admin/drones - Lista droni"""
    try:
        drones = db.query_all("""
            SELECT 
                ID as id,
                Modello as model,
                Batteria as battery,
                Capacita as capacity
            FROM Drone
            ORDER BY ID
        """)
        return jsonify(drones), 200
    except Exception as e:
        logger.error(f"Errore get_drones: {e}")
        return jsonify({'error': 'Errore lettura droni'}), 500

@api_bp.route('/admin/drones', methods=['POST'])
@login_required
@role_required('admin')
def admin_create_drone():
    """POST /api/admin/drones - Crea nuovo drone"""
    try:
        data = request.get_json()
        
        if not data or not all(k in data for k in ['model', 'battery', 'capacity']):
            return jsonify({'error': 'Campi obbligatori mancanti'}), 400
        
        drone_id = db.execute_with_lastid("""
            INSERT INTO Drone (Modello, Batteria, Capacita) VALUES (%s, %s, %s)
        """, (data['model'], data['battery'], data['capacity']))
        
        logger.info(f"Drone creato: ID {drone_id}")
        return jsonify({'id': drone_id, 'message': 'Drone creato'}), 201
        
    except Exception as e:
        logger.error(f"Errore create_drone: {e}")
        return jsonify({'error': 'Errore creazione drone'}), 500

@api_bp.route('/admin/drones/<int:drone_id>', methods=['PUT'])
@login_required
@role_required('admin')
def admin_update_drone(drone_id):
    """PUT /api/admin/drones/<id> - Aggiorna drone"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dati mancanti'}), 400
        
        # Verifica che drone esista
        drone = db.query_one("SELECT ID FROM Drone WHERE ID = %s", (drone_id,))
        if not drone:
            return jsonify({'error': 'Drone non trovato'}), 404
        
        # Aggiorna i campi forniti
        updates = []
        params = []
        
        if 'model' in data:
            updates.append("Modello = %s")
            params.append(data['model'])
        if 'battery' in data:
            updates.append("Batteria = %s")
            params.append(data['battery'])
        if 'capacity' in data:
            updates.append("Capacita = %s")
            params.append(data['capacity'])
        
        if not updates:
            return jsonify({'error': 'Nessun campo da aggiornare'}), 400
        
        params.append(drone_id)
        query = f"UPDATE Drone SET {', '.join(updates)} WHERE ID = %s"
        
        db.execute(query, params)
        
        logger.info(f"Drone aggiornato: ID {drone_id}")
        return jsonify({'message': 'Drone aggiornato'}), 200
        
    except Exception as e:
        logger.error(f"Errore update_drone: {e}")
        return jsonify({'error': 'Errore aggiornamento drone'}), 500

@api_bp.route('/admin/drones/<int:drone_id>', methods=['DELETE'])
@login_required
@role_required('admin')
def admin_delete_drone(drone_id):
    """DELETE /api/admin/drones/<id> - Elimina drone"""
    try:
        drone = db.query_one("SELECT ID FROM Drone WHERE ID = %s", (drone_id,))
        if not drone:
            return jsonify({'error': 'Drone non trovato'}), 404
        
        # Verifica che non sia usato in missioni attive
        mission = db.query_one("""
            SELECT ID FROM Missione WHERE IdDrone = %s AND Stato != 'completata'
        """, (drone_id,))
        
        if mission:
            return jsonify({'error': 'Drone usato in missioni attive'}), 400
        
        db.execute("DELETE FROM Drone WHERE ID = %s", (drone_id,))
        
        logger.info(f"Drone eliminato: ID {drone_id}")
        return jsonify({'message': 'Drone eliminato'}), 200
        
    except Exception as e:
        logger.error(f"Errore delete_drone: {e}")
        return jsonify({'error': 'Errore eliminazione drone'}), 500

# Funzioni identiche per Piloti
@api_bp.route('/admin/pilots', methods=['GET'])
@login_required
@role_required('admin')
def admin_get_pilots():
    """GET /api/admin/pilots - Lista piloti"""
    try:
        pilots = db.query_all("""
            SELECT 
                ID as id,
                Nome as name,
                Cognome as surname,
                Turno as shift,
                Brevetto as license
            FROM Pilota
            ORDER BY ID
        """)
        return jsonify(pilots), 200
    except Exception as e:
        logger.error(f"Errore get_pilots: {e}")
        return jsonify({'error': 'Errore lettura piloti'}), 500

@api_bp.route('/admin/pilots', methods=['POST'])
@login_required
@role_required('admin')
def admin_create_pilot():
    """POST /api/admin/pilots - Crea nuovo pilota"""
    try:
        data = request.get_json()
        
        if not data or not all(k in data for k in ['name', 'surname', 'shift', 'license']):
            return jsonify({'error': 'Campi obbligatori mancanti'}), 400
        
        pilot_id = db.execute_with_lastid("""
            INSERT INTO Pilota (Nome, Cognome, Turno, Brevetto) VALUES (%s, %s, %s, %s)
        """, (data['name'], data['surname'], data['shift'], data['license']))
        
        logger.info(f"Pilota creato: ID {pilot_id}")
        return jsonify({'id': pilot_id, 'message': 'Pilota creato'}), 201
        
    except Exception as e:
        logger.error(f"Errore create_pilot: {e}")
        return jsonify({'error': 'Errore creazione pilota'}), 500

@api_bp.route('/admin/pilots/<int:pilot_id>', methods=['PUT'])
@login_required
@role_required('admin')
def admin_update_pilot(pilot_id):
    """PUT /api/admin/pilots/<id> - Aggiorna pilota"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'Dati mancanti'}), 400
        
        pilot = db.query_one("SELECT ID FROM Pilota WHERE ID = %s", (pilot_id,))
        if not pilot:
            return jsonify({'error': 'Pilota non trovato'}), 404
        
        updates = []
        params = []
        
        if 'name' in data:
            updates.append("Nome = %s")
            params.append(data['name'])
        if 'surname' in data:
            updates.append("Cognome = %s")
            params.append(data['surname'])
        if 'shift' in data:
            updates.append("Turno = %s")
            params.append(data['shift'])
        if 'license' in data:
            updates.append("Brevetto = %s")
            params.append(data['license'])
        
        if not updates:
            return jsonify({'error': 'Nessun campo da aggiornare'}), 400
        
        params.append(pilot_id)
        query = f"UPDATE Pilota SET {', '.join(updates)} WHERE ID = %s"
        
        db.execute(query, params)
        
        logger.info(f"Pilota aggiornato: ID {pilot_id}")
        return jsonify({'message': 'Pilota aggiornato'}), 200
        
    except Exception as e:
        logger.error(f"Errore update_pilot: {e}")
        return jsonify({'error': 'Errore aggiornamento pilota'}), 500

@api_bp.route('/admin/pilots/<int:pilot_id>', methods=['DELETE'])
@login_required
@role_required('admin')
def admin_delete_pilot(pilot_id):
    """DELETE /api/admin/pilots/<id> - Elimina pilota"""
    try:
        pilot = db.query_one("SELECT ID FROM Pilota WHERE ID = %s", (pilot_id,))
        if not pilot:
            return jsonify({'error': 'Pilota non trovato'}), 404
        
        mission = db.query_one("""
            SELECT ID FROM Missione WHERE IdPilota = %s AND Stato != 'completata'
        """, (pilot_id,))
        
        if mission:
            return jsonify({'error': 'Pilota assegnato a missioni attive'}), 400
        
        db.execute("DELETE FROM Pilota WHERE ID = %s", (pilot_id,))
        
        logger.info(f"Pilota eliminato: ID {pilot_id}")
        return jsonify({'message': 'Pilota eliminato'}), 200
        
    except Exception as e:
        logger.error(f"Errore delete_pilot: {e}")
        return jsonify({'error': 'Errore eliminazione pilota'}), 500

@api_bp.route('/admin/missions', methods=['GET'])
@login_required
@role_required('admin')
def admin_get_missions():
    """GET /api/admin/missions - Lista missioni con filtri"""
    try:
        # Parametri filtro opzionali
        stato = request.args.get('stato')
        pilot_id = request.args.get('pilota_id')
        drone_id = request.args.get('drone_id')
        dal = request.args.get('dal')
        al = request.args.get('al')
        
        query = """
            SELECT 
                m.ID as id,
                m.DataMissione as date,
                m.Ora as time,
                m.Stato as status,
                d.Modello as drone_model,
                CONCAT(p.Nome, ' ', p.Cognome) as pilot_name,
                m.Valutazione as rating
            FROM Missione m
            JOIN Drone d ON m.IdDrone = d.ID
            JOIN Pilota p ON m.IdPilota = p.ID
            WHERE 1=1
        """
        
        params = []
        
        if stato:
            query += " AND m.Stato = %s"
            params.append(stato)
        if pilot_id:
            query += " AND m.IdPilota = %s"
            params.append(pilot_id)
        if drone_id:
            query += " AND m.IdDrone = %s"
            params.append(drone_id)
        if dal:
            query += " AND m.DataMissione >= %s"
            params.append(dal)
        if al:
            query += " AND m.DataMissione <= %s"
            params.append(al)
        
        query += " ORDER BY m.DataMissione DESC"
        
        missions = db.query_all(query, params) if params else db.query_all(query)
        return jsonify(missions), 200
        
    except Exception as e:
        logger.error(f"Errore get_missions: {e}")
        return jsonify({'error': 'Errore lettura missioni'}), 500

@api_bp.route('/admin/missions/<int:mission_id>', methods=['PUT'])
@login_required
@role_required('admin')
def admin_update_mission(mission_id):
    """PUT /api/admin/missions/<id> - Aggiorna stato missione"""
    try:
        data = request.get_json()
        
        if not data or 'status' not in data:
            return jsonify({'error': 'Stato obbligatorio'}), 400
        
        status = data['status']
        if status not in ['in corso', 'completata', 'annullata']:
            return jsonify({'error': 'Stato non valido'}), 400
        
        mission = db.query_one("SELECT ID FROM Missione WHERE ID = %s", (mission_id,))
        if not mission:
            return jsonify({'error': 'Missione non trovata'}), 404
        
        db.execute("UPDATE Missione SET Stato = %s WHERE ID = %s", (status, mission_id))
        
        logger.info(f"Missione {mission_id} aggiornata: {status}")
        return jsonify({'message': 'Stato missione aggiornato'}), 200
        
    except Exception as e:
        logger.error(f"Errore update_mission: {e}")
        return jsonify({'error': 'Errore aggiornamento missione'}), 500

@api_bp.route('/admin/dashboard', methods=['GET'])
@login_required
@role_required('admin')
def admin_dashboard():
    """GET /api/admin/dashboard - KPI dashboard admin"""
    try:
        # Missioni in corso
        in_progress = db.query_one("""
            SELECT COUNT(*) as count FROM Missione WHERE Stato = 'in corso'
        """)
        
        # Missioni completate
        completed = db.query_one("""
            SELECT COUNT(*) as count FROM Missione WHERE Stato = 'completata'
        """)
        
        # Missioni annullate
        cancelled = db.query_one("""
            SELECT COUNT(*) as count FROM Missione WHERE Stato = 'annullata'
        """)
        
        # Peso medio ordini
        avg_weight = db.query_one("""
            SELECT AVG(PesoTotale) as avg FROM Ordine
        """)
        
        # Voto medio missioni
        avg_rating = db.query_one("""
            SELECT AVG(Valutazione) as avg FROM Missione WHERE Valutazione IS NOT NULL
        """)
        
        return jsonify({
            'missions_in_progress': in_progress['count'] or 0,
            'missions_completed': completed['count'] or 0,
            'missions_cancelled': cancelled['count'] or 0,
            'avg_order_weight': round(avg_weight['avg'] or 0, 2),
            'avg_rating': round(avg_rating['avg'] or 0, 1)
        }), 200
        
    except Exception as e:
        logger.error(f"Errore admin_dashboard: {e}")
        return jsonify({'error': 'Errore lettura KPI'}), 500

@api_bp.route('/admin/stats', methods=['GET'])
@login_required
@role_required('admin')
def admin_stats():
    """GET /api/admin/stats - Statistiche per Chart.js"""
    try:
        # Ottieni missioni per data e stato
        stats = db.query_all("""
            SELECT 
                DataMissione as date,
                Stato as status,
                COUNT(*) as count
            FROM Missione
            GROUP BY DataMissione, Stato
            ORDER BY DataMissione
        """)
        
        # Organizza dati per Chart.js
        dates = []
        in_corso = []
        completata = []
        annullata = []
        
        dates_dict = {}
        
        for stat in stats:
            date = stat['date'].strftime('%Y-%m-%d') if hasattr(stat['date'], 'strftime') else str(stat['date'])
            
            if date not in dates_dict:
                dates.append(date)
                dates_dict[date] = {
                    'in corso': 0,
                    'completata': 0,
                    'annullata': 0
                }
            
            dates_dict[date][stat['status']] = stat['count']
        
        for date in dates:
            in_corso.append(dates_dict[date]['in corso'])
            completata.append(dates_dict[date]['completata'])
            annullata.append(dates_dict[date]['annullata'])
        
        return jsonify({
            'dates': dates,
            'in_corso': in_corso,
            'completata': completata,
            'annullata': annullata
        }), 200
        
    except Exception as e:
        logger.error(f"Errore admin_stats: {e}")
        return jsonify({'error': 'Errore lettura statistiche'}), 500