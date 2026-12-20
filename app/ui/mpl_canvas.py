"""Matplotlib Qt canvases used by the desktop shell."""

from __future__ import annotations

import logging

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

logger = logging.getLogger("STDMS.UI.Canvas")

class MplCanvas(FigureCanvas):
    def __init__(self, parent=None, width=5, height=4, dpi=100):
        # Ensure minimum size to prevent negative dimensions
        width = max(width, 1.0)
        height = max(height, 1.0)
        dpi = max(dpi, 50)
        
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        from app.ui.mpl_theme import apply_fusion_matplotlib

        apply_fusion_matplotlib(self.fig, self.axes)

        FigureCanvas.__init__(self, self.fig)
    
    def resizeEvent(self, event):
        """Override resize event to prevent negative figure sizes"""
        try:
            if event is not None:
                # Get widget size
                size = event.size()
                width = max(size.width(), 100)  # Minimum 100 pixels
                height = max(size.height(), 100)  # Minimum 100 pixels
                
                # Convert to inches (assuming 100 DPI)
                width_inches = max(width / 100.0, 1.0)
                height_inches = max(height / 100.0, 1.0)
                
                # Safely resize the figure
                self.figure.set_size_inches(width_inches, height_inches, forward=False)
                self.draw_idle()
            
            # Call parent resize event
            super().resizeEvent(event)
            
        except Exception as e:
            # Log the error but don't crash the application
            logger.warning(f"Error in canvas resize event: {str(e)}")
            # Ensure minimum figure size
            try:
                self.figure.set_size_inches(5.0, 4.0, forward=False)
                self.draw_idle()
            except:
                pass  # If this fails too, just continue

class SafeFigureCanvas(FigureCanvas):
    """A safer version of FigureCanvas that prevents resize crashes"""
    
    def __init__(self, figure):
        super().__init__(figure)
        self.setMinimumSize(200, 150)  # Set minimum widget size
    
    def resizeEvent(self, event):
        """Override resize event to prevent negative figure sizes"""
        try:
            if event is not None:
                # Get widget size with safety bounds
                size = event.size()
                width = max(size.width(), 200)  # Minimum 200 pixels
                height = max(size.height(), 150)  # Minimum 150 pixels
                
                # Convert to inches with safety bounds
                dpi = self.figure.dpi
                width_inches = max(width / dpi, 2.0)  # Minimum 2 inches
                height_inches = max(height / dpi, 1.5)  # Minimum 1.5 inches
                
                # Safely resize the figure
                self.figure.set_size_inches(width_inches, height_inches, forward=False)
                self.draw_idle()
            
            # Call parent resize event
            super().resizeEvent(event)
            
        except Exception as e:
            # Log the error but don't crash the application
            logger.warning(f"Error in safe canvas resize event: {str(e)}")
            # Ensure safe minimum figure size
            try:
                self.figure.set_size_inches(8.0, 6.0, forward=False)
                self.draw_idle()
            except:
                pass  # If this fails too, just continue
