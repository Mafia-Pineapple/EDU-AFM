"""A model of the coarse stage whose carriage follows the position reading.

It is a drawing, not a camera: the frame and carriage are meshes exported from the CAD of the build
candidate (see tools/make_stage_mesh.py), and the carriage is placed along the model's own travel at
the same fraction of travel as the reading. It shows where the stage is, not what it looks like.
"""

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QStackedWidget, QVBoxLayout, QWidget
import pyqtgraph.opengl as gl

from . import theme
from .paths import asset
from .widgets import label

MODEL_TRAVEL_MM = 12.0      # how far the modelled carriage can rise from its drawn (lowest) position
FRAME_COLOUR = {"dark": (0.66, 0.66, 0.71), "light": (0.70, 0.70, 0.75)}
CARRIAGE_COLOUR = (1.00, 0.40, 0.68)            # the app's pink: the part that moves
CARRIAGE_IDLE = (0.46, 0.46, 0.50)              # no reading: the carriage is drawn grey, at mid travel
# Two fixed lights, in the view's axes (x right, y toward the front of the stage, z up).
LIGHTS = (((0.45, 0.60, 0.66), 0.62), ((-0.70, -0.25, 0.67), 0.22))
AMBIENT = 0.30
MODEL_NAME = "Build candidate, iteration 8C"
FIELD_OF_VIEW = 32          # degrees, across the width of the view
MODEL_HEIGHT_MM = 350       # room the model needs in the view, with a margin
MODEL_WIDTH_MM = 260


def load_model(path):
    """Read the stage meshes and turn them to the view's axes. Returns {name: (vertices, faces)} or None."""
    try:
        with np.load(path) as data:
            parts = {name: (data[f"{name}_vertices"].astype(np.float32), data[f"{name}_faces"].astype(np.uint32))
                     for name in ("fixed", "moving")}
    except (OSError, KeyError, ValueError):
        return None
    # The CAD has Y up and its front toward -Z. The view has Z up, so: x stays, y becomes height.
    low = parts["fixed"][0].min(axis=0)
    high = parts["fixed"][0].max(axis=0)
    centre = (low + high) / 2
    turned = {}
    for name, (vertices, faces) in parts.items():
        moved = vertices - centre
        turned[name] = (np.column_stack((moved[:, 0], -moved[:, 2], moved[:, 1])).astype(np.float32), faces)
    return turned


def face_shade(vertices, faces):
    """How brightly each face is lit, 0 to 1, from its direction to the two fixed lights."""
    corners = vertices[faces]
    normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    normals = normals / np.where(lengths > 0, lengths, 1.0)[:, None]
    shade = np.full(len(faces), AMBIENT, dtype=np.float32)
    for direction, strength in LIGHTS:
        shade += strength * np.clip(normals @ np.asarray(direction, dtype=np.float32), 0.0, None)
    return np.clip(shade, 0.0, 1.0)


def face_colours(shade, colour):
    colours = np.ones((len(shade), 4), dtype=np.float32)
    colours[:, :3] = shade[:, None] * np.asarray(colour, dtype=np.float32)
    return colours


def fitting_distance(aspect):
    """Camera distance at which the model fits a view of the given width over height."""
    half = np.tan(np.radians(FIELD_OF_VIEW / 2))
    return float(max(MODEL_WIDTH_MM / (2 * half), MODEL_HEIGHT_MM * aspect / (2 * half)))


def carriage_rise(fraction):
    """How far above its drawn position the carriage sits, for a fraction of travel (0 at the top end)."""
    return (1.0 - max(0.0, min(1.0, fraction))) * MODEL_TRAVEL_MM


class StageView(QWidget):
    def __init__(self):
        super().__init__()
        self.fraction = None
        self.rise = None
        self.frame = self.carriage = None
        self.view = gl.GLViewWidget()
        self.view.opts["fov"] = FIELD_OF_VIEW
        self.view.setCameraPosition(distance=780, elevation=17, azimuth=52)
        self.shade = {}
        self.carriage_colour = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)
        self.model = load_model(asset("stage.npz"))
        if self.model is not None:
            self.shade = {name: face_shade(*self.model[name]) for name in self.model}
            self.frame = self.mesh(*self.model["fixed"])
            self.carriage = self.mesh(*self.model["moving"])
            self.view.addItem(self.frame)
            self.view.addItem(self.carriage)
        self.restyle()
        self.show_fraction(None)

    def resizeEvent(self, event):
        """Keep the whole model in view whatever shape the panel is: the field of view is horizontal."""
        super().resizeEvent(event)
        if self.height() > 0:
            self.view.setCameraPosition(distance=fitting_distance(self.width() / self.height()))

    @staticmethod
    def mesh(vertices, faces):
        # Faces carry their own lit colour, so the model looks the same from every side.
        return gl.GLMeshItem(meshdata=gl.MeshData(vertexes=vertices, faces=faces), smooth=False, shader=None,
                             glOptions="opaque")

    def paint(self, item, name, colour):
        item.opts["meshdata"].setFaceColors(face_colours(self.shade[name], colour))
        item.meshDataChanged()

    @property
    def available(self):
        return self.model is not None

    def restyle(self):
        self.view.setBackgroundColor(theme.current["viewport"])
        if self.frame is not None:
            self.paint(self.frame, "fixed", FRAME_COLOUR[theme.active])

    def show_fraction(self, fraction):
        """Place the carriage at a fraction of travel (0 is the top end), or at mid travel in grey for None."""
        self.fraction = fraction
        self.rise = carriage_rise(0.5 if fraction is None else fraction)
        if self.carriage is not None:
            self.carriage.resetTransform()
            self.carriage.translate(0, 0, self.rise)
            colour = CARRIAGE_IDLE if fraction is None else CARRIAGE_COLOUR
            if colour != self.carriage_colour:
                self.carriage_colour = colour
                self.paint(self.carriage, "moving", colour)


class StagePanel(QFrame):
    """The stage model as a card, with a caption that says it is a model and where the carriage is."""

    def __init__(self):
        super().__init__()
        self.setObjectName("card")
        column = QVBoxLayout(self)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(0)
        head = QHBoxLayout()
        head.setContentsMargins(14, 9, 14, 9)
        head.setSpacing(10)
        head.addWidget(label("Stage model", role="heading"))
        head.addStretch(1)
        self.caption = label("", role="caption")
        head.addWidget(self.caption)
        column.addLayout(head)
        self.stack = QStackedWidget()
        self.stack.setMinimumHeight(150)
        self.stage_view = StageView()
        missing = QFrame()
        missing.setObjectName("viewport")
        inside = QVBoxLayout(missing)
        note = label("The stage model file is missing, so there is nothing to draw.")
        note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        inside.addWidget(note)
        self.stack.addWidget(self.stage_view)
        self.stack.addWidget(missing)
        self.stack.setCurrentIndex(0 if self.stage_view.available else 1)
        column.addWidget(self.stack, 1)
        self.setToolTip(f"{MODEL_NAME}. A drawing placed from the position reading, not a camera. "
                        "Drag to rotate, scroll to zoom.")
        self.show_reading(None, 0)

    def show_reading(self, reading, travel_mm):
        if reading is None or not travel_mm:
            self.stage_view.show_fraction(None)
            self.caption.setText("Model, not a camera  ·  no reading")
            return
        fraction = max(0.0, min(1.0, reading.mm / travel_mm))
        self.stage_view.show_fraction(fraction)
        self.caption.setText(f"Model, not a camera  ·  carriage at {fraction:.0%} of travel")
