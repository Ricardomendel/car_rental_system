// Geofencing and Notifications System for Admin Dashboard

// Constants
const ACCRA_BOUNDS = {
    north: 5.75,  // Northern boundary of Greater Accra
    south: 5.45,  // Southern boundary
    east: 0.05,   // Eastern boundary
    west: -0.35   // Western boundary
};

let geofencePolygon = null;
let notificationSystem = null;

class NotificationSystem {
    constructor() {
        this.notifications = [];
        this.setupNotificationUI();
        this.setupWebSocket();
    }

    setupNotificationUI() {
        // Create notification container if it doesn't exist
        if (!document.getElementById('notification-container')) {
            const container = document.createElement('div');
            container.id = 'notification-container';
            container.className = 'position-fixed top-0 end-0 p-3';
            container.style.zIndex = '1050';
            document.body.appendChild(container);
        }
    }

    setupWebSocket() {
        // Setup WebSocket connection for real-time notifications
        try {
            this.ws = new WebSocket(`ws://${window.location.host}/ws/notifications`);
            
            this.ws.onmessage = (event) => {
                const data = JSON.parse(event.data);
                this.showNotification(data.title, data.message, data.type);
            };

            this.ws.onclose = () => {
                console.log('WebSocket connection closed. Retrying in 5 seconds...');
                setTimeout(() => this.setupWebSocket(), 5000);
            };
        } catch (error) {
            console.error('WebSocket connection failed:', error);
        }
    }

    showNotification(title, message, type = 'info') {
        const id = 'notification-' + Date.now();
        const html = `
            <div id="${id}" class="toast" role="alert" aria-live="assertive" aria-atomic="true">
                <div class="toast-header bg-${type} text-white">
                    <strong class="me-auto">${title}</strong>
                    <button type="button" class="btn-close btn-close-white" data-bs-dismiss="toast" aria-label="Close"></button>
                </div>
                <div class="toast-body">
                    ${message}
                </div>
            </div>
        `;

        const container = document.getElementById('notification-container');
        container.insertAdjacentHTML('beforeend', html);

        const toastElement = document.getElementById(id);
        const toast = new bootstrap.Toast(toastElement, { autohide: true, delay: 5000 });
        toast.show();

        // Store notification
        this.notifications.push({
            id,
            timestamp: new Date(),
            title,
            message,
            type
        });

        // Remove from DOM after hiding
        toastElement.addEventListener('hidden.bs.toast', () => {
            toastElement.remove();
        });
    }
}

class GeofencingSystem {
    constructor(map) {
        this.map = map;
        this.bounds = ACCRA_BOUNDS;
        this.setupGeofence();
    }

    setupGeofence() {
        // Create a polygon for the geofence
        const coordinates = [
            [this.bounds.north, this.bounds.west],
            [this.bounds.north, this.bounds.east],
            [this.bounds.south, this.bounds.east],
            [this.bounds.south, this.bounds.west]
        ];

        if (geofencePolygon) {
            this.map.removeLayer(geofencePolygon);
        }

        geofencePolygon = L.polygon(coordinates, {
            color: 'red',
            fillColor: '#f03',
            fillOpacity: 0.1,
            weight: 2
        }).addTo(this.map);

        // Add geofence controls
        this.addGeofenceControls();
    }

    addGeofenceControls() {
        // Create geofence control panel if it doesn't exist
        if (!document.getElementById('geofence-controls')) {
            const controlsHtml = `
                <div id="geofence-controls" class="card position-absolute" style="top: 10px; right: 10px; z-index: 1000;">
                    <div class="card-header bg-primary text-white">
                        <h6 class="mb-0">Geofence Controls</h6>
                    </div>
                    <div class="card-body">
                        <div class="form-check form-switch mb-2">
                            <input class="form-check-input" type="checkbox" id="geofence-toggle" checked>
                            <label class="form-check-label" for="geofence-toggle">Show Geofence</label>
                        </div>
                        <button id="edit-geofence" class="btn btn-sm btn-outline-primary">Edit Boundaries</button>
                    </div>
                </div>
            `;
            
            const mapContainer = document.getElementById('gps-map');
            mapContainer.insertAdjacentHTML('beforeend', controlsHtml);

            // Add event listeners
            document.getElementById('geofence-toggle').addEventListener('change', (e) => {
                if (e.target.checked) {
                    geofencePolygon.addTo(this.map);
                } else {
                    this.map.removeLayer(geofencePolygon);
                }
            });

            document.getElementById('edit-geofence').addEventListener('click', () => {
                this.enableGeofenceEditing();
            });
        }
    }

    enableGeofenceEditing() {
        // Make geofence editable
        if (!this.editing) {
            geofencePolygon.editing.enable();
            const editBtn = document.getElementById('edit-geofence');
            editBtn.textContent = 'Save Changes';
            editBtn.classList.replace('btn-outline-primary', 'btn-success');
            this.editing = true;
        } else {
            geofencePolygon.editing.disable();
            const editBtn = document.getElementById('edit-geofence');
            editBtn.textContent = 'Edit Boundaries';
            editBtn.classList.replace('btn-success', 'btn-outline-primary');
            this.editing = false;

            // Save new boundaries
            const latlngs = geofencePolygon.getLatLngs()[0];
            const bounds = {
                north: Math.max(...latlngs.map(ll => ll.lat)),
                south: Math.min(...latlngs.map(ll => ll.lat)),
                east: Math.max(...latlngs.map(ll => ll.lng)),
                west: Math.min(...latlngs.map(ll => ll.lng))
            };

            // Update server with new boundaries
            this.updateGeofenceBoundaries(bounds);
        }
    }

    updateGeofenceBoundaries(bounds) {
        fetch('/api/update-geofence', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify(bounds)
        })
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                notificationSystem.showNotification(
                    'Geofence Updated',
                    'Geofence boundaries have been successfully updated.',
                    'success'
                );
            } else {
                notificationSystem.showNotification(
                    'Update Failed',
                    'Failed to update geofence boundaries. Please try again.',
                    'danger'
                );
            }
        })
        .catch(error => {
            console.error('Error updating geofence:', error);
            notificationSystem.showNotification(
                'Error',
                'An error occurred while updating the geofence.',
                'danger'
            );
        });
    }

    checkVehicleGeofence(vehicle) {
        const { lat, lon } = vehicle;
        const isInside = lat >= this.bounds.south && 
                        lat <= this.bounds.north && 
                        lon >= this.bounds.west && 
                        lon <= this.bounds.east;

        if (!isInside) {
            notificationSystem.showNotification(
                'Geofence Alert',
                `Vehicle ${vehicle.model} (${vehicle.vin}) has left the designated area!`,
                'danger'
            );
        }
        return isInside;
    }
}

// Initialize systems when map is ready
function initializeAdminFeatures(map) {
    notificationSystem = new NotificationSystem();
    const geofencingSystem = new GeofencingSystem(map);

    // Modify the existing loadGPSDashboard function to include geofence checks
    const originalLoadGPSDashboard = window.loadGPSDashboard;
    window.loadGPSDashboard = function() {
        fetch('/api/gps-vehicles')
            .then(res => res.json())
            .then(vehicles => {
                // Check each vehicle against geofence
                vehicles.forEach(vehicle => {
                    geofencingSystem.checkVehicleGeofence(vehicle);
                });
                
                // Call original function
                originalLoadGPSDashboard.call(this);
            });
    };
}

// Add initialization to DOMContentLoaded
document.addEventListener('DOMContentLoaded', function() {
    if (document.getElementById('gps-map')) {
        // Wait for map to be initialized in main.js
        const checkMap = setInterval(() => {
            if (window.gpsMap) {
                initializeAdminFeatures(window.gpsMap);
                clearInterval(checkMap);
            }
        }, 100);
    }
});
