"""The 3D view of a scan: a height map drawn as a lit, coloured surface that can be rotated and zoomed."""

import numpy as np
from PySide6.QtWidgets import QVBoxLayout, QWidget
import pyqtgraph.opengl as gl

from . import theme

RELIEF = 0.4                        # height of the tallest feature, in the view's units (the scan is 2 x 2)
UNSCANNED = (0.22, 0.22, 0.25, 1.0)


# Heights from lowest to highest: deep plum, magenta, the app's pink, then almost white.
HEIGHT_STOPS = (0.0, 0.4, 0.75, 1.0)
HEIGHT_RGB = ((0.20, 0.04, 0.13), (0.78, 0.16, 0.48), (1.00, 0.50, 0.74), (1.00, 0.95, 0.97))


def height_colours(level):
    """Colour for heights scaled 0 to 1, in the app's pink. Higher is brighter. Returns RGBA."""
    level = np.clip(np.asarray(level, dtype=float), 0.0, 1.0)
    colours = np.ones(level.shape + (4,), dtype=np.float32)
    for channel in range(3):
        colours[..., channel] = np.interp(level, HEIGHT_STOPS, [rgb[channel] for rgb in HEIGHT_RGB])
    return colours


def surface_data(heights_nm):
    """Turn a height map with NaN for unscanned lines into (levels 0 to 1, RGBA colours) for drawing."""
    heights = np.asarray(heights_nm, dtype=float)
    known = ~np.isnan(heights)
    if not known.any():
        return None
    low, high = heights[known].min(), heights[known].max()
    level = np.where(known, (heights - low) / max(high - low, 1e-9), 0.0)
    colours = height_colours(level)
    colours[~known] = UNSCANNED
    return level, colours


class SurfaceView(QWidget):
    def __init__(self):
        super().__init__()
        self.heights = None
        self.surface = None
        self.shape = None
        self.view = gl.GLViewWidget()
        self.view.setCameraPosition(distance=4.2, elevation=32, azimuth=-55)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)
        self.restyle()

    def restyle(self):
        self.view.setBackgroundColor(theme.current["viewport"])

    def clear(self):
        self.heights = None
        if self.surface is not None:
            self.surface.setVisible(False)

    def show_heights(self, heights_nm):
        """Draw a height map. Rows are scan lines; rows that are still NaN are drawn flat and grey."""
        self.heights = np.array(heights_nm, dtype=float)
        data = surface_data(self.heights)
        if data is None:
            self.clear()
            return
        level, colours = data
        lines, points = level.shape
        # The plot wants z indexed [x][y]; the scan is stored [line][point], which is [y][x].
        z = (level.T * RELIEF).astype(np.float32)
        colours = colours.transpose(1, 0, 2).reshape(-1, 4)
        if self.surface is None or self.shape != (points, lines):
            if self.surface is not None:
                self.view.removeItem(self.surface)
            self.surface = gl.GLSurfacePlotItem(x=np.linspace(-1, 1, points), y=np.linspace(-1, 1, lines), z=z,
                                                colors=colours, shader="shaded", smooth=True)
            self.shape = (points, lines)
            self.surface.translate(0, 0, -RELIEF / 2)
            self.view.addItem(self.surface)
        else:
            self.surface.setData(z=z, colors=colours)
        self.surface.setVisible(True)
