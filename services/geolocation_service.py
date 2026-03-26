"""
Geolocation Service
Handles location-based queries and Google Maps integration (mocked)
"""

import math
from typing import List, Dict, Tuple, Optional
from database import DatabaseManager
from models import Alert


class GeolocationService:
    """Service for geographic operations and location-based filtering"""
    
    # Mock location coordinates for common Lagos locations
    LOCATIONS_DB = {
        'Ikeja': {'lat': 6.5833, 'lon': 3.3333},
        'Victoria Island': {'lat': 6.4344, 'lon': 3.4289},
        'Lekki': {'lat': 6.4280, 'lon': 3.5893},
        'Yaba': {'lat': 6.5104, 'lon': 3.3742},
        'Downtown': {'lat': 6.5333, 'lon': 3.3833},
        'Lagos Island': {'lat': 6.4667, 'lon': 3.4333},
        'Ikoyi': {'lat': 6.4619, 'lon': 3.4433},
        'Surulere': {'lat': 6.4931, 'lon': 3.3658},
        'Agege': {'lat': 6.6289, 'lon': 3.3447},
        'Mushin': {'lat': 6.5367, 'lon': 3.3567},
        'Gbagada': {'lat': 6.5958, 'lon': 3.4208},
        'Ajah': {'lat': 6.3756, 'lon': 3.6244},
        'Ilupeju': {'lat': 6.5500, 'lon': 3.3900},
        'Shomolu': {'lat': 6.5222, 'lon': 3.4056},
        'Ring Road': {'lat': 6.5500, 'lon': 3.3800},
        'Third Mainland Bridge': {'lat': 6.4650, 'lon': 3.4150},
        'Lekki-Epe Expressway': {'lat': 6.4500, 'lon': 3.5500},
        'Lagos-Ibadan Expressway': {'lat': 6.5667, 'lon': 3.4000},
        'Ikorodu Road': {'lat': 6.5800, 'lon': 3.4500},
        'Badagry Expressway': {'lat': 6.4000, 'lon': 2.8667},
    }
    
    def __init__(self, db_manager: DatabaseManager, google_api_key: str = None):
        """
        Initialize geolocation service
        
        Args:
            db_manager: DatabaseManager instance
            google_api_key: Google Maps API key (optional for real integration)
        """
        self.db = db_manager
        self.google_api_key = google_api_key
    
    def get_location_coordinates(self, location_name: str) -> Optional[Dict]:
        """
        Get coordinates for a location (mocked or via Google Maps)
        
        Args:
            location_name: Name of location
            
        Returns:
            Dictionary with 'lat' and 'lon' or None
        """
        
        # First check mock database
        for db_location, coords in self.LOCATIONS_DB.items():
            if db_location.lower() in location_name.lower() or location_name.lower() in db_location.lower():
                return coords.copy()
        
        # In production, use Google Maps Geocoding API
        # if self.google_api_key:
        #     import requests
        #     response = requests.get(
        #         f"https://maps.googleapis.com/maps/api/geocode/json",
        #         params={'address': location_name, 'key': self.google_api_key}
        #     )
        #     ...
        
        return None
    
    def search_nearby_alerts(self, latitude: float, longitude: float,
                            radius_km: float = 5) -> List[Alert]:
        """
        Search for alerts near a location
        
        Args:
            latitude: Reference latitude
            longitude: Reference longitude
            radius_km: Search radius in kilometers
            
        Returns:
            List of nearby alerts
        """
        
        query = """
            SELECT id, user_id, incident_type, description, location, 
                   latitude, longitude, severity, timestamp, status
            FROM alerts 
            WHERE latitude IS NOT NULL AND longitude IS NOT NULL
            ORDER BY timestamp DESC
        """
        
        results = self.db.fetch_all(query)
        nearby_alerts = []
        
        for result in results:
            alert_lat = result[5]
            alert_lon = result[6]
            
            # Calculate distance
            distance = self._calculate_distance(
                latitude, longitude,
                alert_lat, alert_lon
            )
            
            if distance <= radius_km:
                alert = Alert(
                    id=result[0],
                    user_id=result[1],
                    incident_type=result[2],
                    description=result[3],
                    location=result[4],
                    latitude=result[5],
                    longitude=result[6],
                    severity=result[7],
                    timestamp=result[8],
                    status=result[9]
                )
                nearby_alerts.append((alert, distance))
        
        # Sort by distance
        nearby_alerts.sort(key=lambda x: x[1])
        
        return [alert for alert, _ in nearby_alerts]
    
    def get_location_stats(self, location: str) -> Dict:
        """
        Get statistics for a location
        
        Args:
            location: Location name
            
        Returns:
            Dictionary with location stats
        """
        
        query = """
            SELECT COUNT(*) as total,
                   SUM(CASE WHEN severity = 'critical' THEN 1 ELSE 0 END) as critical,
                   SUM(CASE WHEN severity = 'high' THEN 1 ELSE 0 END) as high,
                   SUM(CASE WHEN severity = 'medium' THEN 1 ELSE 0 END) as medium,
                   SUM(CASE WHEN severity = 'low' THEN 1 ELSE 0 END) as low
            FROM alerts
            WHERE LOWER(location) LIKE LOWER(?)
        """
        
        result = self.db.fetch_one(query, (f"%{location}%",))
        
        if not result:
            return {
                'location': location,
                'total_alerts': 0,
                'critical': 0,
                'high': 0,
                'medium': 0,
                'low': 0,
                'risk_level': 'low'
            }
        
        total = result[0] or 0
        critical = result[1] or 0
        high = result[2] or 0
        medium = result[3] or 0
        low = result[4] or 0
        
        # Determine risk level
        if critical > 0:
            risk_level = 'critical'
        elif high > total * 0.3:
            risk_level = 'high'
        elif medium > total * 0.3:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        return {
            'location': location,
            'total_alerts': total,
            'critical': critical,
            'high': high,
            'medium': medium,
            'low': low,
            'risk_level': risk_level
        }
    
    def get_hotspots(self, limit: int = 10, severity_filter: str = None) -> List[Dict]:
        """
        Get geographic hotspots (locations with most incidents)
        
        Args:
            limit: Number of hotspots to return
            severity_filter: Filter by severity (optional)
            
        Returns:
            List of hotspot dictionaries
        """
        
        query = """
            SELECT location, COUNT(*) as count, 
                   AVG(CASE WHEN latitude IS NOT NULL THEN latitude ELSE 0 END) as avg_lat,
                   AVG(CASE WHEN longitude IS NOT NULL THEN longitude ELSE 0 END) as avg_lon
            FROM alerts
        """
        
        if severity_filter:
            query += f" WHERE severity = '{severity_filter}'"
        
        query += " GROUP BY location ORDER BY count DESC LIMIT ?"
        
        results = self.db.fetch_all(query, (limit,))
        
        hotspots = []
        for result in results:
            hotspot = {
                'location': result[0],
                'incident_count': result[1],
                'center_latitude': result[2],
                'center_longitude': result[3],
                'risk_level': self._calculate_risk_level(result[1])
            }
            hotspots.append(hotspot)
        
        return hotspots
    
    def get_safest_locations(self, limit: int = 10) -> List[Dict]:
        """
        Get safest locations (fewest incidents)
        
        Args:
            limit: Number of locations to return
            
        Returns:
            List of safe location dictionaries
        """
        
        query = """
            SELECT DISTINCT location FROM alerts
            UNION ALL
            SELECT location FROM users
            GROUP BY location
            ORDER BY (SELECT COUNT(*) FROM alerts WHERE LOWER(alerts.location) = LOWER(locations.location))
            LIMIT ?
        """
        
        # Simpler query
        query = """
            SELECT location, COUNT(*) as count
            FROM alerts
            GROUP BY location
            ORDER BY count ASC
            LIMIT ?
        """
        
        results = self.db.fetch_all(query, (limit,))
        
        locations = []
        for result in results:
            location = {
                'location': result[0],
                'incident_count': result[1],
                'safety_score': 100 - min(result[1] * 5, 100)  # Simple scoring
            }
            locations.append(location)
        
        return locations
    
    def _calculate_distance(self, lat1: float, lon1: float,
                           lat2: float, lon2: float) -> float:
        """
        Calculate distance between two coordinates using Haversine formula
        
        Args:
            lat1, lon1: First coordinate
            lat2, lon2: Second coordinate
            
        Returns:
            Distance in kilometers
        """
        
        R = 6371  # Earth's radius in kilometers
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lon = math.radians(lon2 - lon1)
        
        a = (math.sin(delta_lat / 2) ** 2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) *
             math.sin(delta_lon / 2) ** 2)
        
        c = 2 * math.asin(math.sqrt(a))
        
        return R * c
    
    def _calculate_risk_level(self, incident_count: int) -> str:
        """Calculate risk level based on incident count"""
        
        if incident_count >= 20:
            return 'critical'
        elif incident_count >= 10:
            return 'high'
        elif incident_count >= 5:
            return 'medium'
        else:
            return 'low'
    
    def get_all_mock_locations(self) -> Dict:
        """Get all mock location coordinates"""
        return self.LOCATIONS_DB.copy()
