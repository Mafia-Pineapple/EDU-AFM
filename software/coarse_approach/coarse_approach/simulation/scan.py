"""A simulated sample and a simulated raster scan of it.

The sample is invented: a calibration-style grating with one particle on it. It is not a model of any real
sample or of the instrument's response. It exists so the 3D view has a height map to draw.
"""

import numpy as np


def smooth_edge(value, width=0.35):
    """0 below -width, 1 above +width, with a smooth ramp between: the side wall of a grating step."""
    ramp = np.clip((value + width) / (2 * width), 0.0, 1.0)
    return ramp * ramp * (3 - 2 * ramp)


class SimulatedSample:
    """A square grating of raised pads with one particle, a slight tilt and fine texture."""

    def __init__(self, size_um=20.0, pitch_um=5.0, step_nm=100.0, particle_nm=150.0, tilt_nm=20.0):
        self.size_um = size_um
        self.pitch_um = pitch_um
        self.step_nm = step_nm
        self.particle_nm = particle_nm
        self.tilt_nm = tilt_nm

    def height_nm(self, x_um, y_um):
        """Surface height at a position. Accepts numbers or arrays that broadcast together."""
        x_um, y_um = np.asarray(x_um, dtype=float), np.asarray(y_um, dtype=float)
        turn = 2 * np.pi / self.pitch_um
        pads = smooth_edge(np.sin(turn * x_um)) * smooth_edge(np.sin(turn * y_um))
        distance_sq = (x_um - 0.62 * self.size_um) ** 2 + (y_um - 0.41 * self.size_um) ** 2
        particle = np.exp(-distance_sq / (2 * (0.03 * self.size_um) ** 2))
        texture = np.sin(7.3 * turn * x_um + 1.0) * np.sin(5.9 * turn * y_um + 2.0)
        return (self.step_nm * pads + self.particle_nm * particle
                + self.tilt_nm * x_um / self.size_um + 2.0 * texture)


class SimulatedScan:
    """A raster scan that fills in one line each time it is stepped.

    `heights_nm` has one row per scan line and is NaN where the scan has not reached yet.
    """

    def __init__(self, sample=None, lines=128, points=128, noise_nm=1.0, seed=1):
        self.sample = sample or SimulatedSample()
        self.lines, self.points = lines, points
        self.noise_nm = noise_nm
        self.seed = seed
        self.restart()

    def restart(self):
        self.heights_nm = np.full((self.lines, self.points), np.nan)
        self.next_line = 0
        self.random = np.random.default_rng(self.seed)

    @property
    def done(self):
        return self.next_line >= self.lines

    def scan_line(self):
        """Measure the next line. Returns its index, or None once the scan is complete."""
        if self.done:
            return None
        line = self.next_line
        size = self.sample.size_um
        x_um = np.linspace(0.0, size, self.points)
        y_um = size * line / max(1, self.lines - 1)
        noise = self.random.normal(0.0, self.noise_nm, self.points) if self.noise_nm else 0.0
        self.heights_nm[line] = self.sample.height_nm(x_um, y_um) + noise
        self.next_line += 1
        return line
