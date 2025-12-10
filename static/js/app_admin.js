/**
 * app_admin.js - Logica dashboard admin
 * KPI, CRUD droni/piloti, filtri missioni, statistiche
 */

let dronesData = [];
let pilotsData = [];
let missionsData = [];
let statsChart = null;

// Carica dashboard completa
async function loadDashboard() {
    await loadKPI();
    await loadDrones();
    await loadPilots();
    await loadMissions();
    await loadStats();
}

// ============================================================================
// KPI
// ============================================================================

async function loadKPI() {
    try {
        const response = await api('/api/admin/dashboard');
        
        if (!response.ok) {
            showAlert('Errore caricamento KPI', 'danger');
            return;
        }
        
        const data = await response.json();
        
        document.getElementById('k_in').textContent = data.missions_in_progress || 0;
        document.getElementById('k_ok').textContent = data.missions_completed || 0;
        document.getElementById('k_cancel').textContent = data.missions_cancelled || 0;
        document.getElementById('k_peso').textContent = data.avg_order_weight || 0;
        document.getElementById('k_voto').textContent = data.avg_rating || 0;
        
    } catch (error) {
        console.error('Errore:', error);
    }
}

// ============================================================================
// DRONI
// ============================================================================

async function loadDrones() {
    try {
        const response = await api('/api/admin/drones');
        
        if (!response.ok) {
            showAlert('Errore caricamento droni', 'danger');
            return;
        }
        
        dronesData = await response.json();
        renderDronesTable();
        
    } catch (error) {
        console.error('Errore:', error);
        showAlert('Errore caricamento droni', 'danger');
    }
}

function renderDronesTable() {
    const tbody = document.querySelector('#dronesTable tbody');
    tbody.innerHTML = '';
    
    dronesData.forEach(drone => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${drone.id}</td>
            <td>${drone.model}</td>
            <td>${drone.battery}%</td>
            <td>${drone.capacity}kg</td>
            <td>
                <button class="btn btn-sm btn-warning" onclick="editDrone(${drone.id})">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="btn btn-sm btn-danger" onclick="deleteDrone(${drone.id})">
                    <i class="fas fa-trash"></i>
                </button>
            </td>
        `;
        tbody.appendChild(row);
    });
}

function openDroneForm(droneId = null) {
    document.getElementById('droneId').value = droneId || '';
    document.getElementById('droneModel').value = '';
    document.getElementById('droneBattery').value = '';
    document.getElementById('droneCapacity').value = '';
    
    if (droneId) {
        const drone = dronesData.find(d => d.id === droneId);
        if (drone) {
            document.getElementById('droneModel').value = drone.model;
            document.getElementById('droneBattery').value = drone.battery;
            document.getElementById('droneCapacity').value = drone.capacity;
        }
    }
}

function editDrone(droneId) {
    openDroneForm(droneId);
    new bootstrap.Modal(document.getElementById('droneModal')).show();
}

async function deleteDrone(droneId) {
    if (!confirm('Sei sicuro?')) return;
    
    try {
        const response = await api(`/api/admin/drones/${droneId}`, { method: 'DELETE' });
        
        if (!response.ok) {
            const data = await response.json();
            showAlert('Errore: ' + data.error, 'danger');
            return;
        }
        
        showAlert('Drone eliminato', 'success');
        loadDrones();
        
    } catch (error) {
        console.error('Errore:', error);
        showAlert('Errore eliminazione', 'danger');
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const droneForm = document.getElementById('droneForm');
    if (droneForm) {
        droneForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const id = document.getElementById('droneId').value;
            const data = {
                model: document.getElementById('droneModel').value,
                battery: parseInt(document.getElementById('droneBattery').value),
                capacity: parseFloat(document.getElementById('droneCapacity').value)
            };
            
            try {
                const endpoint = id ? `/api/admin/drones/${id}` : '/api/admin/drones';
                const method = id ? 'PUT' : 'POST';
                
                const response = await api(endpoint, {
                    method: method,
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                
                if (!response.ok) {
                    const resp = await response.json();
                    showAlert('Errore: ' + resp.error, 'danger');
                    return;
                }
                
                showAlert(id ? 'Drone aggiornato' : 'Drone creato', 'success');
                bootstrap.Modal.getInstance(document.getElementById('droneModal')).hide();
                loadDrones();
                
            } catch (error) {
                console.error('Errore:', error);
                showAlert('Errore salvataggio', 'danger');
            }
        });
    }
});

// ============================================================================
// PILOTI
// ============================================================================

async function loadPilots() {
    try {
        const response = await api('/api/admin/pilots');
        
        if (!response.ok) {
            showAlert('Errore caricamento piloti', 'danger');
            return;
        }
        
        pilotsData = await response.json();
        renderPilotsTable();
        populatePilotFilter();
        
    } catch (error) {
        console.error('Errore:', error);
        showAlert('Errore caricamento piloti', 'danger');
    }
}

function renderPilotsTable() {
    const tbody = document.querySelector('#pilotsTable tbody');
    tbody.innerHTML = '';
    
    pilotsData.forEach(pilot => {
        const row = document.createElement('tr');
        row.innerHTML = `
            <td>${pilot.id}</td>
            <td>${pilot.name}</td>
            <td>${pilot.surname}</td>
            <td>${pilot.shift}</td>
            <td>${pilot.license}</td>
            <td>
                <button class="btn btn-sm btn-warning" onclick="editPilot(${pilot.id})">
                    <i class="fas fa-edit"></i>
                </button>
                <button class="btn btn-sm btn-danger" onclick="deletePilot(${pilot.id})">
                    <i class="fas fa-trash"></i>
                </button>
            </td>
        `;
        tbody.appendChild(row);
    });
}

function populatePilotFilter() {
    const select = document.getElementById('f_pilota');
    select.innerHTML = '<option value="">Tutti i piloti</option>';
    
    pilotsData.forEach(pilot => {
        const option = document.createElement('option');
        option.value = pilot.id;
        option.textContent = `${pilot.name} ${pilot.surname}`;
        select.appendChild(option);
    });
}

function openPilotForm(pilotId = null) {
    document.getElementById('pilotId').value = pilotId || '';
    document.getElementById('pilotName').value = '';
    document.getElementById('pilotSurname').value = '';
    document.getElementById('pilotShift').value = '';
    document.getElementById('pilotLicense').value = '';
    
    if (pilotId) {
        const pilot = pilotsData.find(p => p.id === pilotId);
        if (pilot) {
            document.getElementById('pilotName').value = pilot.name;
            document.getElementById('pilotSurname').value = pilot.surname;
            document.getElementById('pilotShift').value = pilot.shift;
            document.getElementById('pilotLicense').value = pilot.license;
        }
    }
}

function editPilot(pilotId) {
    openPilotForm(pilotId);
    new bootstrap.Modal(document.getElementById('pilotModal')).show();
}

async function deletePilot(pilotId) {
    if (!confirm('Sei sicuro?')) return;
    
    try {
        const response = await api(`/api/admin/pilots/${pilotId}`, { method: 'DELETE' });
        
        if (!response.ok) {
            const data = await response.json();
            showAlert('Errore: ' + data.error, 'danger');
            return;
        }
        
        showAlert('Pilota eliminato', 'success');
        loadPilots();
        loadMissions();
        
    } catch (error) {
        console.error('Errore:', error);
        showAlert('Errore eliminazione', 'danger');
    }
}

document.addEventListener('DOMContentLoaded', () => {
    const pilotForm = document.getElementById('pilotForm');
    if (pilotForm) {
        pilotForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const id = document.getElementById('pilotId').value;
            const data = {
                name: document.getElementById('pilotName').value,
                surname: document.getElementById('pilotSurname').value,
                shift: document.getElementById('pilotShift').value,
                license: document.getElementById('pilotLicense').value
            };
            
            try {
                const endpoint = id ? `/api/admin/pilots/${id}` : '/api/admin/pilots';
                const method = id ? 'PUT' : 'POST';
                
                const response = await api(endpoint, {
                    method: method,
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                
                if (!response.ok) {
                    const resp = await response.json();
                    showAlert('Errore: ' + resp.error, 'danger');
                    return;
                }
                
                showAlert(id ? 'Pilota aggiornato' : 'Pilota creato', 'success');
                bootstrap.Modal.getInstance(document.getElementById('pilotModal')).hide();
                loadPilots();
                loadMissions();
                
            } catch (error) {
                console.error('Errore:', error);
                showAlert('Errore salvataggio', 'danger');
            }
        });
    }
});

// ============================================================================
// MISSIONI
// ============================================================================

async function loadMissions() {
    try {
        const response = await api('/api/admin/missions');
        
        if (!response.ok) {
            showAlert('Errore caricamento missioni', 'danger');
            return;
        }
        
        missionsData = await response.json();
        renderMissionsTable();
        populateDroneFilter();
        
    } catch (error) {
        console.error('Errore:', error);
        showAlert('Errore caricamento missioni', 'danger');
    }
}

function populateDroneFilter() {
    const select = document.getElementById('f_drone');
    select.innerHTML = '<option value="">Tutti i droni</option>';
    
    dronesData.forEach(drone => {
        const option = document.createElement('option');
        option.value = drone.id;
        option.textContent = drone.model;
        select.appendChild(option);
    });
}

function renderMissionsTable(missions = null) {
    const data = missions || missionsData;
    const tbody = document.querySelector('#missionsTable tbody');
    tbody.innerHTML = '';
    
    data.forEach(mission => {
        const row = document.createElement('tr');
        
        const ratingBadge = mission.rating ? 
            `<span class="badge bg-success">${mission.rating}/10</span>` : 
            '<span class="badge bg-secondary">-</span>';
        
        row.innerHTML = `
            <td>${mission.id}</td>
            <td>${mission.date}</td>
            <td>
                <select class="form-select form-select-sm" onchange="updateMissionStatus(${mission.id}, this.value)">
                    <option value="in corso" ${mission.status === 'in corso' ? 'selected' : ''}>In Corso</option>
                    <option value="completata" ${mission.status === 'completata' ? 'selected' : ''}>Completata</option>
                    <option value="annullata" ${mission.status === 'annullata' ? 'selected' : ''}>Annullata</option>
                </select>
            </td>
            <td>${mission.drone_model}</td>
            <td>${mission.pilot_name}</td>
            <td>${ratingBadge}</td>
            <td></td>
        `;
        tbody.appendChild(row);
    });
}

async function filterMissions() {
    const stato = document.getElementById('f_stato').value;
    const pilota_id = document.getElementById('f_pilota').value;
    const drone_id = document.getElementById('f_drone').value;
    const dal = document.getElementById('f_dal').value;
    const al = document.getElementById('f_al').value;
    
    let query = '/api/admin/missions?';
    const params = [];
    
    if (stato) params.push(`stato=${encodeURIComponent(stato)}`);
    if (pilota_id) params.push(`pilota_id=${pilota_id}`);
    if (drone_id) params.push(`drone_id=${drone_id}`);
    if (dal) params.push(`dal=${dal}`);
    if (al) params.push(`al=${al}`);
    
    query += params.join('&');
    
    try {
        const response = await api(query);
        
        if (!response.ok) {
            showAlert('Errore filtro', 'danger');
            return;
        }
        
        const filtered = await response.json();
        renderMissionsTable(filtered);
        
    } catch (error) {
        console.error('Errore:', error);
        showAlert('Errore filtro', 'danger');
    }
}

async function updateMissionStatus(missionId, newStatus) {
    try {
        const response = await api(`/api/admin/missions/${missionId}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ status: newStatus })
        });
        
        if (!response.ok) {
            const data = await response.json();
            showAlert('Errore: ' + data.error, 'danger');
            return;
        }
        
        showAlert('Missione aggiornata', 'success');
        loadMissions();
        loadKPI();
        loadStats();
        
    } catch (error) {
        console.error('Errore:', error);
        showAlert('Errore aggiornamento', 'danger');
    }
}

// Esporta CSV
function exportMissionsCSV() {
    if (missionsData.length === 0) {
        showAlert('Nessuna missione da esportare', 'warning');
        return;
    }
    
    let csv = 'ID,Data,Stato,Drone,Pilota,Valutazione\n';
    
    missionsData.forEach(m => {
        csv += `${m.id},"${m.date}","${m.status}","${m.drone_model}","${m.pilot_name}","${m.rating || '-'}"\n`;
    });
    
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `missioni_${new Date().toISOString().split('T')[0]}.csv`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.URL.revokeObjectURL(url);
    
    showAlert('CSV scaricato', 'success');
}

// ============================================================================
// STATISTICHE
// ============================================================================

async function loadStats() {
    try {
        const response = await api('/api/admin/stats');
        
        if (!response.ok) {
            showAlert('Errore caricamento statistiche', 'danger');
            return;
        }
        
        const data = await response.json();
        renderStatsChart(data);
        
    } catch (error) {
        console.error('Errore:', error);
    }
}

function renderStatsChart(data) {
    const ctx = document.getElementById('statsChart');
    if (!ctx) return;
    
    if (statsChart) {
        statsChart.destroy();
    }
    
    statsChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: data.dates,
            datasets: [
                {
                    label: 'In Corso',
                    data: data.in_corso,
                    backgroundColor: '#ffc107'
                },
                {
                    label: 'Completate',
                    data: data.completata,
                    backgroundColor: '#28a745'
                },
                {
                    label: 'Annullate',
                    data: data.annullata,
                    backgroundColor: '#dc3545'
                }
            ]
        },
        options: {
            responsive: true,
            plugins: {
                title: {
                    display: true,
                    text: 'Missioni per Data e Stato'
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}