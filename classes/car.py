from abc import ABC, abstractmethod
from datetime import datetime, timedelta
import random
import math
import urllib.request
import urllib.parse
import json


class Car(ABC):
    def __init__(
        self,
        vin,
        model,
        base_rate,
        img_url,
        seating_capacity,
        colour,
        car_type,
        features,
        rental_history={"active": None, "inactive": []},
        gps_history=[],
    ):
        self.vin = vin
        self.model = model
        self.base_rate = base_rate
        self.img_url = img_url
        self.seating_capacity = seating_capacity
        self.colour = colour
        self.car_type = car_type
        self.features = features
        self.rental_history = rental_history
        self.gps_history = gps_history

    # Getters
    def get_vin(self):
        return self.vin

    def get_model(self):
        return self.model

    def get_base_rate(self):
        return self.base_rate

    def get_img_url(self):
        return self.img_url

    def get_seating_capacity(self):
        return self.seating_capacity

    def get_colour(self):
        return self.colour

    def get_car_type(self):
        return self.car_type

    def get_features(self):
        return self.features

    def get_active_reservation(self):
        return self.rental_history["active"]

    def get_inactive_reservations(self):
        return self.rental_history["inactive"]

    def get_gps_history(self):
        return self.gps_history

    def get_current_location(self):
        """Get the most recent GPS location"""
        if self.gps_history:
            return self.gps_history[-1]
        return None

    def get_location_name(self, latitude, longitude):
        """Convert GPS coordinates to location name using reverse geocoding"""
        try:
            # Using Nominatim (OpenStreetMap) for reverse geocoding
            url = f"https://nominatim.openstreetmap.org/reverse?format=json&lat={latitude}&lon={longitude}&zoom=16&addressdetails=1"
            
            # Create request with proper headers
            req = urllib.request.Request(url)
            req.add_header('User-Agent', 'AutoHire-Fleet-Management/1.0')
            
            # Make the request with timeout
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode())
                
                if 'display_name' in data:
                    # Extract the most relevant part of the address
                    address_parts = data['display_name'].split(', ')
                    # Return the first 2-3 parts for a cleaner location name
                    return ', '.join(address_parts[:3])
                else:
                    return f"Near {latitude:.4f}, {longitude:.4f}"
        except Exception as e:
            # Fallback to coordinates if geocoding fails
            return f"Near {latitude:.4f}, {longitude:.4f}"

    def get_speed_data(self, hours=24):
        """Get speed data for the last N hours"""
        if not self.gps_history or len(self.gps_history) < 2:
            return []
        
        cutoff_time = datetime.now() - timedelta(hours=hours)
        recent_data = [entry for entry in self.gps_history 
                      if datetime.fromisoformat(entry['timestamp']) > cutoff_time]
        
        speed_data = []
        for i in range(1, len(recent_data)):
            prev = recent_data[i-1]
            curr = recent_data[i]
            
            # Calculate distance between points (simplified)
            distance = self._calculate_distance(
                prev['latitude'], prev['longitude'],
                curr['latitude'], curr['longitude']
            )
            
            # Calculate time difference in hours
            prev_time = datetime.fromisoformat(prev['timestamp'])
            curr_time = datetime.fromisoformat(curr['timestamp'])
            time_diff = (curr_time - prev_time).total_seconds() / 3600
            
            if time_diff > 0:
                speed = distance / time_diff  # km/h
                speed_data.append({
                    'timestamp': curr['timestamp'],
                    'speed': round(speed, 2),
                    'latitude': curr['latitude'],
                    'longitude': curr['longitude']
                })
        
        return speed_data

    def _calculate_distance(self, lat1, lon1, lat2, lon2):
        """Calculate distance between two GPS coordinates in kilometers"""
        R = 6371  # Earth's radius in kilometers
        
        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        return R * c

    def add_gps_location(self, latitude, longitude, speed=None):
        """Add a new GPS location entry"""
        location_data = {
            'timestamp': datetime.now().isoformat(),
            'latitude': latitude,
            'longitude': longitude,
            'speed': speed
        }
        self.gps_history.append(location_data)
        
        # Keep only last 1000 entries to prevent memory issues
        if len(self.gps_history) > 1000:
            self.gps_history = self.gps_history[-1000:]

    def get_average_speed(self, speed_limit=80):
        """Calculate average speed relative to speed limit"""
        speed_data = self.get_speed_data(24)  # Last 24 hours
        if not speed_data:
            return 0
        
        # Calculate average speed and compare to speed limit
        avg_speed = sum(entry['speed'] for entry in speed_data) / len(speed_data)
        return min(avg_speed, speed_limit)  # Cap at speed limit

    def get_max_speed(self, max_limit=100):
        """Get maximum speed relative to maximum limit"""
        speed_data = self.get_speed_data(24)  # Last 24 hours
        if not speed_data:
            return 0
        
        max_speed = max(entry['speed'] for entry in speed_data)
        return min(max_speed, max_limit)  # Cap at maximum limit

    def get_speed_violations(self, speed_limit=80, hours=24):
        """Get speed violations over the last N hours"""
        speed_data = self.get_speed_data(hours)
        violations = [entry for entry in speed_data if entry['speed'] > speed_limit]
        return violations

    # Setters
    def set_vin(self, vin):
        self.vin = vin

    def set_model(self, model):
        self.model = model

    def set_base_rate(self, base_rate):
        self.base_rate = base_rate

    def set_img_url(self, img_url):
        self.img_url = img_url

    def set_seating_capacity(self, seating_capacity):
        self.seating_capacity = seating_capacity

    def set_colour(self, colour):
        self.colour = colour

    def set_car_type(self, car_type):
        self.car_type = car_type

    def set_features(self, features):
        self.features = features

    def set_rental_history(self, status, reservation_id):
        if status == "active":
            self.rental_history["active"].append(reservation_id)
        elif status == "inactive":
            self.rental_history["inactive"].append(reservation_id)
        elif status == "delete":
            self.rental_history["active"].remove(reservation_id)

    def delete_reservation(self, reservation_id):
        if reservation_id in self.rental_history["active"]:
            self.rental_history["active"].remove(reservation_id)
        elif reservation_id in self.rental_history["inactive"]:
            self.rental_history["inactive"].remove(reservation_id)

    @abstractmethod
    def calculate_rental_cost(self, days):
        pass

    def to_dict(self):
        return {
            "vin": self.vin,
            "model": self.model,
            "base_rate": self.base_rate,
            "img_url": self.img_url,
            "seating_capacity": self.seating_capacity,
            "colour": self.colour,
            "car_type": self.car_type,
            "features": self.features,
            "category": self.__class__.__name__,
            "rental_history": self.rental_history,
            "gps_history": self.gps_history,
        }


class EconomyCar(Car):
    def __init__(
        self,
        vin,
        model,
        base_rate,
        img_url,
        seating_capacity,
        colour,
        car_type,
        features,
        fuel_efficiency,
        rental_history={"active": None, "inactive": []},
        gps_history=[],
    ):
        super().__init__(
            vin,
            model,
            base_rate,
            img_url,
            seating_capacity,
            colour,
            car_type,
            features,
            rental_history,
            gps_history,
        )
        self.fuel_efficiency = fuel_efficiency

    def calculate_rental_cost(self, days):
        return (self.base_rate + (self.fuel_efficiency * 10)) * days

    def get_fuel_efficiency(self):
        return self.fuel_efficiency

    def set_fuel_efficiency(self, fuel_efficiency):
        self.fuel_efficiency = fuel_efficiency

    def to_dict(self):
        base = super().to_dict()
        extra = {"fuel_efficiency": self.fuel_efficiency}
        return {**base, **extra}

    @classmethod
    def from_dict(cls, data):
        return cls(
            vin=data["vin"],
            model=data["model"],
            base_rate=data["base_rate"],
            img_url=data["img_url"],
            seating_capacity=data["seating_capacity"],
            colour=data["colour"],
            car_type=data["car_type"],
            features=data["features"],
            fuel_efficiency=data["fuel_efficiency"],
            rental_history=data["rental_history"],
            gps_history=data.get("gps_history", []),
        )


class LuxuryCar(Car):
    def __init__(
        self,
        vin,
        model,
        base_rate,
        img_url,
        seating_capacity,
        colour,
        car_type,
        features,
        chauffeur_available,
        rental_history={"active": None, "inactive": []},
        gps_history=[],
    ):
        super().__init__(
            vin,
            model,
            base_rate,
            img_url,
            seating_capacity,
            colour,
            car_type,
            features,
            rental_history,
            gps_history,
        )
        self.chauffeur_available = chauffeur_available

    def calculate_rental_cost(self, days):
        return (self.base_rate + (int(self.chauffeur_available) * 3000)) * days

    def get_chauffeur_available(self):
        return self.chauffeur_available

    def set_chauffeur_available(self, chauffeur_available):
        self.chauffeur_available = chauffeur_available

    def to_dict(self):
        base = super().to_dict()
        extra = {"chauffeur_available": self.chauffeur_available}
        return {**base, **extra}

    @classmethod
    def from_dict(cls, data):
        return cls(
            vin=data["vin"],
            model=data["model"],
            base_rate=data["base_rate"],
            img_url=data["img_url"],
            seating_capacity=data["seating_capacity"],
            colour=data["colour"],
            car_type=data["car_type"],
            features=data["features"],
            chauffeur_available=data["chauffeur_available"],
            rental_history=data["rental_history"],
            gps_history=data.get("gps_history", []),
        )


class CommercialCar(Car):
    def __init__(
        self,
        vin,
        model,
        base_rate,
        img_url,
        seating_capacity,
        colour,
        car_type,
        features,
        cargo_capacity,
        rental_history={"active": None, "inactive": []},
        gps_history=[],
    ):
        super().__init__(
            vin,
            model,
            base_rate,
            img_url,
            seating_capacity,
            colour,
            car_type,
            features,
            rental_history,
            gps_history,
        )
        self.cargo_capacity = cargo_capacity

    def calculate_rental_cost(self, days):
        return (self.base_rate * days) + (self.cargo_capacity * 10)

    def get_cargo_capacity(self):
        return self.cargo_capacity

    def set_cargo_capacity(self, cargo_capacity):
        self.cargo_capacity = cargo_capacity

    def to_dict(self):
        base = super().to_dict()
        extra = {"cargo_capacity": self.cargo_capacity}
        return {**base, **extra}

    @classmethod
    def from_dict(cls, data):
        return cls(
            vin=data["vin"],
            model=data["model"],
            base_rate=data["base_rate"],
            img_url=data["img_url"],
            seating_capacity=data["seating_capacity"],
            colour=data["colour"],
            car_type=data["car_type"],
            features=data["features"],
            cargo_capacity=data["cargo_capacity"],
            rental_history=data["rental_history"],
            gps_history=data.get("gps_history", []),
        )


# Mapping of car categories to classes
CAR_CLASS_MAP = {
    "EconomyCar": EconomyCar,
    "LuxuryCar": LuxuryCar,
    "CommercialCar": CommercialCar,
}
