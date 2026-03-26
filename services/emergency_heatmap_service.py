"""
Emergency Heatmap Service
Generates visual density maps of emergency alerts by location
"""

from typing import List, Dict, Optional, Tuple
from collections import defaultdict
import math


class EmergencyHeatmapService:
    """Generates heatmap data for emergency alert visualization"""

    # Lagos region boundary (approximate)
    REGION_BOUNDS = {
        'lat_min': 6.3,
        'lat_max': 6.8,
        'lon_min': 2.8,
        'lon_max': 3.8,
    }

    # Grid resolution for heatmap (0.1 degrees ≈ 11km)
    GRID_SIZE = 0.1

    def __init__(self):
        self.alerts_cache = []
        self.heatmap_grid = defaultdict(float)

    def process_alerts_for_heatmap(self, alerts: List[Dict]) -> Dict:
        """
        Process alert list to generate heatmap grid intensities.

        Args:
            alerts: List of alert dictionaries with latitude/longitude

        Returns:
            Dictionary with heatmap metadata and grid data
        """
        self.alerts_cache = alerts
        self.heatmap_grid = defaultdict(float)

        if not alerts:
            return {
                'grid': {},
                'min_intensity': 0,
                'max_intensity': 0,
                'alert_count': 0,
                'hotspots': [],
            }

        # Build heatmap grid
        for alert in alerts:
            lat = alert.get('latitude')
            lon = alert.get('longitude')
            
            if lat is None or lon is None:
                continue

            # Skip out-of-bounds
            if not self._in_bounds(lat, lon):
                continue

            # Determine grid cell
            grid_key = self._get_grid_key(lat, lon)
            
            # Weight by severity
            severity_weight = {
                'critical': 5.0,
                'high': 3.0,
                'medium': 2.0,
                'low': 1.0,
            }.get(str(alert.get('severity', 'medium')).lower(), 1.0)

            self.heatmap_grid[grid_key] += severity_weight

        # Normalize and smooth
        heatmap_data = self._normalize_and_smooth_grid()

        hotspots = self._identify_hotspots(heatmap_data)

        return {
            'grid': heatmap_data,
            'min_intensity': min(heatmap_data.values()) if heatmap_data else 0,
            'max_intensity': max(heatmap_data.values()) if heatmap_data else 0,
            'alert_count': len(alerts),
            'hotspots': hotspots,
        }

    def _in_bounds(self, lat: float, lon: float) -> bool:
        """Check if coordinates are within region bounds"""
        return (
            self.REGION_BOUNDS['lat_min'] <= lat <= self.REGION_BOUNDS['lat_max']
            and self.REGION_BOUNDS['lon_min'] <= lon <= self.REGION_BOUNDS['lon_max']
        )

    def _get_grid_key(self, lat: float, lon: float) -> str:
        """Convert lat/lon to grid cell key"""
        grid_lat = int(lat / self.GRID_SIZE) * self.GRID_SIZE
        grid_lon = int(lon / self.GRID_SIZE) * self.GRID_SIZE
        return f"{grid_lat:.1f},{grid_lon:.1f}"

    def _normalize_and_smooth_grid(self) -> Dict[str, float]:
        """Normalize grid values and apply smoothing"""
        if not self.heatmap_grid:
            return {}

        max_val = max(self.heatmap_grid.values())
        if max_val == 0:
            return {}

        # Normalize to 0-100 scale
        normalized = {k: (v / max_val) * 100 for k, v in self.heatmap_grid.items()}

        # Apply simple smoothing (average with neighbors)
        smoothed = {}
        for key, value in normalized.items():
            smoothed[key] = self._smooth_value(key, normalized)

        return smoothed

    def _smooth_value(self, key: str, grid: Dict[str, float]) -> float:
        """Smooth a grid value by averaging with neighbors"""
        parts = key.split(',')
        if len(parts) != 2:
            return grid.get(key, 0)

        try:
            lat, lon = float(parts[0]), float(parts[1])
        except ValueError:
            return grid.get(key, 0)

        # Sample 9-point neighborhood
        neighbors = []
        for dlat in [-self.GRID_SIZE, 0, self.GRID_SIZE]:
            for dlon in [-self.GRID_SIZE, 0, self.GRID_SIZE]:
                neighbor_key = f"{lat+dlat:.1f},{lon+dlon:.1f}"
                neighbors.append(grid.get(neighbor_key, 0))

        return sum(neighbors) / len(neighbors)

    def _identify_hotspots(self, heatmap: Dict[str, float]) -> List[Dict]:
        """Identify high-intensity alert zones"""
        hotspots = []
        
        if not heatmap:
            return hotspots

        # Find cells above 70th percentile
        sorted_values = sorted(heatmap.values())
        threshold = sorted_values[int(len(sorted_values) * 0.7)] if sorted_values else 0

        for key, intensity in heatmap.items():
            if intensity >= threshold:
                parts = key.split(',')
                try:
                    lat = float(parts[0])
                    lon = float(parts[1])
                    hotspots.append({
                        'latitude': lat,
                        'longitude': lon,
                        'intensity': intensity,
                        'location_approx': self._get_location_name(lat, lon),
                    })
                except ValueError:
                    continue

        # Sort by intensity (descending)
        hotspots.sort(key=lambda x: x['intensity'], reverse=True)
        
        return hotspots[:10]  # Top 10 hotspots

    def _get_location_name(self, lat: float, lon: float) -> str:
        """Get approximate location name from coordinates"""
        # Mock location mapping
        locations = {
            (6.5833, 3.3333): 'Ikeja',
            (6.4344, 3.4289): 'Victoria Island',
            (6.4280, 3.5893): 'Lekki',
            (6.5104, 3.3742): 'Yaba',
            (6.5333, 3.3833): 'Downtown',
            (6.4667, 3.4333): 'Lagos Island',
            (6.4619, 3.4433): 'Ikoyi',
            (6.4931, 3.3658): 'Surulere',
        }

        # Find closest known location
        min_dist = float('inf')
        closest_name = 'Unknown Area'
        
        for (loc_lat, loc_lon), name in locations.items():
            dist = math.sqrt((lat - loc_lat)**2 + (lon - loc_lon)**2)
            if dist < min_dist:
                min_dist = dist
                closest_name = name

        return closest_name

    def get_heatmap_color(self, intensity: float) -> str:
        """Get color code for heatmap intensity (0-100)"""
        # Red scale: low intensity = light red, high intensity = dark red
        if intensity < 20:
            return '#ffe6e6'  # Light red
        elif intensity < 40:
            return '#ffcccc'  # Light-medium red
        elif intensity < 60:
            return '#ff9999'  # Medium red
        elif intensity < 80:
            return '#ff6666'  # Medium-dark red
        else:
            return '#cc0000'  # Dark red

    def get_statistical_summary(self, alerts: List[Dict]) -> Dict:
        """Generate statistical summary of alerts"""
        if not alerts:
            return {
                'total_alerts': 0,
                'avg_severity': 'none',
                'incidents_by_type': {},
                'incidents_by_severity': {},
                'hottest_zone': None,
            }

        # Count by type
        by_type = defaultdict(int)
        by_severity = defaultdict(int)
        
        for alert in alerts:
            by_type[alert.get('incident_type', 'Unknown')] += 1
            by_severity[alert.get('severity', 'medium')] += 1

        return {
            'total_alerts': len(alerts),
            'avg_severity': self._calculate_avg_severity(by_severity),
            'incidents_by_type': dict(by_type),
            'incidents_by_severity': dict(by_severity),
        }

    @staticmethod
    def _calculate_avg_severity(severity_counts: Dict[str, int]) -> str:
        """Calculate average severity level"""
        severity_scores = {
            'critical': 4,
            'high': 3,
            'medium': 2,
            'low': 1,
        }
        
        total_score = sum(severity_scores.get(k, 0) * v for k, v in severity_counts.items())
        total_count = sum(severity_counts.values())
        
        if total_count == 0:
            return 'none'
        
        avg_score = total_score / total_count
        
        if avg_score >= 3.5:
            return 'critical'
        elif avg_score >= 2.5:
            return 'high'
        elif avg_score >= 1.5:
            return 'medium'
        else:
            return 'low'
