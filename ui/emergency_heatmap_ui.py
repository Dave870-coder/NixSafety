"""
Emergency Heatmap UI Module
Visualizes emergency alert density on a map grid
"""

import tkinter as tk
from tkinter import ttk
from typing import Optional, List, Dict


class EmergencyHeatmapUI:
    """UI component for displaying emergency alert heatmap"""

    AUTO_REFRESH_MS = 10000

    def __init__(self):
        self._canvas = None
        self._heatmap_data = {}
        self._refresh_job = None

    def create_heatmap_panel(
        self,
        parent: tk.Widget,
        alert_service,
        heatmap_service,
        geolocation_service
    ) -> Optional[tk.Frame]:
        """
        Create heatmap visualization panel.

        Args:
            parent: Parent tkinter widget
            alert_service: AlertService instance
            heatmap_service: EmergencyHeatmapService instance
            geolocation_service: GeolocationService instance

        Returns:
            Frame widget containing heatmap
        """
        frame = ttk.LabelFrame(parent, text='🔥 EMERGENCY DENSITY HEATMAP', padding='12')

        # Title/Description
        ttk.Label(
            frame,
            text='Real-time alert density visualization. Red = More incidents. Zones indicate emergency hotspots.',
            style='Subtle.TLabel'
        ).pack(anchor='w', pady=(0, 8))

        # Canvas for heatmap visualization
        canvas_frame = ttk.Frame(frame, height=300, width=600)
        canvas_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 8))
        canvas_frame.pack_propagate(False)

        self._canvas = tk.Canvas(
            canvas_frame,
            bg='#f5f5f5',
            highlightthickness=0,
            cursor='cross'
        )
        self._canvas.pack(fill=tk.BOTH, expand=True)

        # Bind canvas resize to redraw
        self._canvas.bind('<Configure>', lambda e: self._render_heatmap(
            heatmap_service, alert_service, geolocation_service
        ))

        # Status/Stats panel below heatmap
        stats_frame = ttk.LabelFrame(frame, text='Alert Statistics', padding='8')
        stats_frame.pack(fill=tk.X, pady=(0, 0))

        self._stats_label = ttk.Label(stats_frame, text='Loading...', style='Subtle.TLabel')
        self._stats_label.pack(anchor='w', pady=(0, 6))

        self._hotspots_listbox = tk.Listbox(stats_frame, height=4)
        self._hotspots_listbox.pack(fill=tk.X, expand=False)

        controls = ttk.Frame(frame)
        controls.pack(fill=tk.X, pady=(8, 0))

        auto_refresh_var = tk.BooleanVar(value=False)

        def cancel_refresh_job():
            if self._refresh_job is not None and self._canvas:
                try:
                    self._canvas.after_cancel(self._refresh_job)
                except Exception:
                    pass
            self._refresh_job = None

        def schedule_refresh_job():
            cancel_refresh_job()
            if not auto_refresh_var.get() or not self._canvas:
                return
            try:
                self._refresh_job = self._canvas.after(self.AUTO_REFRESH_MS, run_refresh)
            except Exception:
                self._refresh_job = None

        def run_refresh():
            self._render_heatmap(heatmap_service, alert_service, geolocation_service)
            if auto_refresh_var.get():
                schedule_refresh_job()

        ttk.Button(
            controls,
            text='Refresh Heatmap',
            command=run_refresh,
            style='Secondary.TButton'
        ).pack(side=tk.LEFT)

        ttk.Checkbutton(
            controls,
            text='Auto-refresh',
            variable=auto_refresh_var,
            command=lambda: schedule_refresh_job() if auto_refresh_var.get() else cancel_refresh_job(),
        ).pack(side=tk.LEFT, padx=(10, 0))

        frame.bind('<Destroy>', lambda _e: cancel_refresh_job())
        run_refresh()

        return frame

    def _render_heatmap(
        self,
        heatmap_service,
        alert_service,
        geolocation_service
    ) -> None:
        """Render heatmap on canvas"""
        if not self._canvas:
            return

        try:
            # Get active alerts
            alerts = alert_service.get_alerts(status='active')

            # Enrich alerts with geolocation if missing
            for alert in alerts:
                if alert.get('latitude') is None or alert.get('longitude') is None:
                    loc_name = alert.get('location', '')
                    coords = geolocation_service.get_location_coordinates(loc_name)
                    if coords:
                        alert['latitude'] = coords['lat']
                        alert['longitude'] = coords['lon']

            # Generate heatmap
            heatmap_result = heatmap_service.process_alerts_for_heatmap(alerts)
            self._heatmap_data = heatmap_result

            # Clear canvas
            self._canvas.delete('all')

            # Draw grid
            self._draw_heatmap_grid(heatmap_service, heatmap_result)

            # Update statistics
            self._update_statistics(heatmap_service, alerts)

        except Exception as exc:
            self._canvas.delete('all')
            self._canvas.create_text(
                self._canvas.winfo_width() / 2,
                self._canvas.winfo_height() / 2,
                text=f'Heatmap Error: {exc}',
                fill='#666',
                font=('Segoe UI', 10)
            )

    def _draw_heatmap_grid(self, heatmap_service, heatmap_result) -> None:
        """Draw heatmap grid cells on canvas"""
        canvas = self._canvas
        width = canvas.winfo_width()
        height = canvas.winfo_height()

        if width < 100 or height < 100:
            return

        grid_data = heatmap_result.get('grid', {})
        if not grid_data:
            # Draw empty state
            canvas.create_rectangle(0, 0, width, height, fill='#e0e0e0', outline='#999')
            canvas.create_text(
                width / 2,
                height / 2,
                text='No emergency data available',
                fill='#666',
                font=('Segoe UI', 11)
            )
            return

        # Calculate grid cell size
        cell_width = width / 8
        cell_height = height / 6

        # Draw cells
        grid_col = 0
        grid_row = 0

        for key, intensity in grid_data.items():
            x0 = grid_col * cell_width
            y0 = grid_row * cell_height
            x1 = x0 + cell_width
            y1 = y0 + cell_height

            color = heatmap_service.get_heatmap_color(intensity)

            canvas.create_rectangle(
                x0, y0, x1, y1,
                fill=color,
                outline='#999',
                width=1
            )

            # Draw intensity label if significant
            if intensity > 30:
                canvas.create_text(
                    (x0 + x1) / 2,
                    (y0 + y1) / 2,
                    text=f'{intensity:.0f}%',
                    fill='#333',
                    font=('Segoe UI', 8, 'bold')
                )

            grid_col += 1
            if grid_col >= 8:
                grid_col = 0
                grid_row += 1
                if grid_row >= 6:
                    break

        # Draw legend
        legend_x = width - 150
        legend_y = 10

        canvas.create_text(
            legend_x,
            legend_y,
            text='Intensity Scale:',
            fill='#333',
            font=('Segoe UI', 9, 'bold'),
            anchor='nw'
        )

        colors_scale = [
            ('#ffe6e6', 'Low'),
            ('#ffcccc', 'Med-Low'),
            ('#ff9999', 'Medium'),
            ('#ff6666', 'Med-High'),
            ('#cc0000', 'Critical'),
        ]

        for idx, (color, label) in enumerate(colors_scale):
            y_pos = legend_y + 20 + (idx * 16)
            canvas.create_rectangle(
                legend_x, y_pos, legend_x + 15, y_pos + 12,
                fill=color, outline='#666'
            )
            canvas.create_text(
                legend_x + 22,
                y_pos + 6,
                text=label,
                fill='#333',
                font=('Segoe UI', 8),
                anchor='w'
            )

    def _update_statistics(self, heatmap_service, alerts: List[Dict]) -> None:
        """Update statistics display"""
        stats = heatmap_service.get_statistical_summary(alerts)

        # Format stats text
        stats_text = (
            f"Total Alerts: {stats['total_alerts']} | "
            f"Avg Severity: {stats['avg_severity'].upper()} | "
            f"Incident Types: {len(stats['incidents_by_type'])}"
        )

        self._stats_label.config(text=stats_text)

        # Update hotspots list
        hotspots = self._heatmap_data.get('hotspots', [])
        self._hotspots_listbox.delete(0, tk.END)

        if hotspots:
            self._hotspots_listbox.insert(tk.END, '🔴 CRITICAL HOTSPOTS:')
            for idx, hotspot in enumerate(hotspots[:5], 1):
                location = hotspot.get('location_approx', 'Unknown')
                intensity = hotspot.get('intensity', 0)
                self._hotspots_listbox.insert(
                    tk.END,
                    f"  {idx}. {location} (Intensity: {intensity:.0f}%)"
                )
        else:
            self._hotspots_listbox.insert(tk.END, 'No critical hotspots identified')
