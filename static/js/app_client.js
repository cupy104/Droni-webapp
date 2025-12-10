/**
 * app_client.js - Logica dashboard cliente
 * Carica ordini, mappa Leaflet, polling tracks, rating
 */

let currentOrderId = null;
let currentMissionId = null;
let map = null;
let trackingInterval = null;
let currentPolyline = null;
let currentMarker = null;

// Carica e visualizza ordini
async function loadOrders() {
    try {
        const response = await api('/api/orders');
        
        if (!response.ok) {
            showAlert('Errore caricamento ordini', 'danger');
            return;
        }
        
        const orders = await response.json();
        const ordersList = document.getElementById('ordersList');
        ordersList.innerHTML = '';
        
        if (orders.length === 0) {
            ordersList.innerHTML = '<p class="text-muted">Nessun ordine trovato</p>';
            return;
        }
        
        orders.forEach(order => {
            const badge = order.status === 'in corso' ? 'warning' : 
                         order.status === 'completata' ? 'success' : 'danger';
            
            const element = document.createElement('button');
            element.className = 'list-group-item list-group-item-action text-start';
            element.innerHTML = `
                <div class="d-flex w-100 justify-content-between">
                    <h6 class="mb-1">Ordine #${order.id}</h6>
                    <span class="badge bg-${badge}">${order.status}</span>
                </div>
                <p class="mb-1"><strong>${order.type}</strong> - ${order.total_weight}kg</p>
                <small class="text-muted">${order.address}</small>
            `;
            element.onclick = () => loadOrderDetail(order.id);
            ordersList.appendChild(element);
        });
        
    } catch (error) {
        console.error('Errore:', error);
        showAlert('Errore caricamento ordini', 'danger');
    }
}

// Carica dettagli ordine
async function loadOrderDetail(orderId) {
    try {
        currentOrderId = orderId;
        const response = await api(`/api/orders/${orderId}`);
        
        if (!response.ok) {
            showAlert('Errore caricamento dettagli', 'danger');
            return;
        }
        
        const data = await response.json();
        const order = data.order;
        const products = data.products;
        const mission = data.mission;
        
        // Popola dettagli
        document.getElementById('detailId').textContent = order.id;
        document.getElementById('detailType').textContent = order.type;
        document.getElementById('detailWeight').textContent = order.total_weight;
        document.getElementById('detailAddress').textContent = order.address;
        document.getElementById('detailStatus').textContent = order.status;
        
        // Popola prodotti
        const productsList = document.getElementById('productsList');
        productsList.innerHTML = '';
        products.forEach(product => {
            const li = document.createElement('li');
            li.className = 'list-group-item';
            li.textContent = `${product.name} x${product.quantity} (${product.weight}kg)`;
            productsList.appendChild(li);
        });
        
        // Se c'è una missione, mostra info
        if (mission) {
            currentMissionId = mission.id;
            document.getElementById('missionInfo').style.display = 'block';
            document.getElementById('missionDrone').textContent = mission.drone_model;
            document.getElementById('missionPilot').textContent = mission.pilot_name;
            document.getElementById('missionStatus').textContent = mission.status;
            
            // Se completata, mostra form rating
            if (mission.status === 'completata') {
                document.getElementById('ratingForm').style.display = 'block';
                document.getElementById('ratingForm').onsubmit = submitRating;
            } else {
                document.getElementById('ratingForm').style.display = 'none';
            }
            
            // Se in corso o completata, avvia tracking
            if (mission.status === 'in corso') {
                startTracking(mission.id);
            } else if (mission.status === 'completata') {
                loadMissionTracks(mission.id);
            }
        } else {
            document.getElementById('missionInfo').style.display = 'none';
            document.getElementById('ratingForm').style.display = 'none';
            stopTracking();
        }
        
        // Mostra dettagli
        document.getElementById('orderDetail').style.display = 'block';
        
    } catch (error) {
        console.error('Errore:', error);
        showAlert('Errore caricamento dettagli', 'danger');
    }
}

// Chiudi dettagli
function closeDetail() {
    document.getElementById('orderDetail').style.display = 'none';
    currentOrderId = null;
    currentMissionId = null;
    stopTracking();
    clearMap();
}

// Inizializza mappa
function initMap() {
    if (map) return;
    
    map = L.map('map').setView([45.464, 9.190], 13); // Milano
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap',
        maxZoom: 19
    }).addTo(map);
}

// Pulisci mappa
function clearMap() {
    if (!map) return;
    
    if (currentPolyline) {
        map.removeLayer(currentPolyline);
        currentPolyline = null;
    }
    if (currentMarker) {
        map.removeLayer(currentMarker);
        currentMarker = null;
    }
}

// Aggiorna tracciamento
async function updateTracks(missionId) {
    try {
        const response = await api(`/api/missions/${missionId}/tracks`);
        
        if (!response.ok) return;
        
        const tracks = await response.json();
        
        if (tracks.length === 0) {
            document.getElementById('trackingStatus').textContent = 'Nessun punto traccia disponibile';
            return;
        }
        
        // Inizializza mappa
        initMap();
        
        // Pulisci traccia precedente
        clearMap();
        
        // Prepara coordinate
        const latlngs = tracks.map(t => [t.lat, t.lng]);
        
        // Disegna polyline
        currentPolyline = L.polyline(latlngs, {
            color: '#007bff',
            weight: 3,
            opacity: 0.8
        }).addTo(map);
        
        // Marker ultimo punto
        if (latlngs.length > 0) {
            const lastPoint = latlngs[latlngs.length - 1];
            currentMarker = L.marker(lastPoint, {
                icon: L.icon({
                    iconUrl: 'https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/images/marker-icon.png',
                    shadowUrl: 'https://cdn.jsdelivr.net/npm/leaflet@1.9.4/dist/images/marker-shadow.png',
                    iconSize: [25, 41],
                    shadowSize: [41, 41]
                })
            }).addTo(map);
        }
        
        // Zoom sui bounds
        const bounds = L.latLngBounds(latlngs);
        map.fitBounds(bounds, { padding: [50, 50] });
        
        document.getElementById('trackingStatus').textContent = `Traccia aggiornata: ${tracks.length} punti GPS`;
        
    } catch (error) {
        console.error('Errore update tracks:', error);
    }
}

// Carica traccia completata
async function loadMissionTracks(missionId) {
    await updateTracks(missionId);
}

// Avvia polling traccia
function startTracking(missionId) {
    initMap();
    
    // Carica subito
    updateTracks(missionId);
    
    // Polling ogni 3 secondi
    if (trackingInterval) clearInterval(trackingInterval);
    trackingInterval = setInterval(() => {
        updateTracks(missionId);
    }, 3000);
    
    document.getElementById('trackingStatus').textContent = 'Tracciamento in tempo reale...';
}

// Ferma polling
function stopTracking() {
    if (trackingInterval) {
        clearInterval(trackingInterval);
        trackingInterval = null;
    }
}

// Invia valutazione
async function submitRating(e) {
    e.preventDefault();
    
    const rating = parseInt(document.getElementById('rating').value);
    const comment = document.getElementById('comment').value;
    
    if (rating < 1 || rating > 10) {
        showAlert('Valutazione deve essere tra 1 e 10', 'warning');
        return;
    }
    
    try {
        const response = await api(`/api/missions/${currentMissionId}/rating`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ rating, comment })
        });
        
        if (!response.ok) {
            const data = await response.json();
            showAlert('Errore: ' + data.error, 'danger');
            return;
        }
        
        showAlert('Valutazione salvata! Grazie', 'success');
        document.getElementById('ratingForm').style.display = 'none';
        
    } catch (error) {
        console.error('Errore:', error);
        showAlert('Errore salvataggio valutazione', 'danger');
    }
}