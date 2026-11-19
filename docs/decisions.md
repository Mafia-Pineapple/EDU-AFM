# Build decisions

Decisions that affect more than one subsystem, newest first. Each entry says what was decided, why, and
what it leaves open.

## 19 November 2026

### Nanopositioner: build against the stage in the current model

- **Decided:** the app's nanopositioner work goes ahead against the nanopositioner in the current CAD
  model, not against the team-built one.
- **Why:** it is not yet clear whether Ike and Claudia's nanopositioner will succeed, and the app should
  not wait on it.
- **Open:** the controller. The stage in the current model will probably be driven by a different
  controller from the one in the reference documents, and that controller has not been chosen. Keep the
  app's nanopositioner code behind a driver so the controller, and later the team-built stage, can be
  swapped in.

### App work: nanopositioner yes, cantilever no

- **Decided:** building the nanopositioner side of the app can continue. The cantilever readout is Nick and
  Seb's work, and the app does not get ahead of them: the Cantilever readout page stays a placeholder until
  they define what it reads and how it connects.

### 3D view: native Qt plot, with a simulated sample

- **Decided:** the panel on the Control page that was labelled Camera is now the **3D view**. It is drawn
  with pyqtgraph's OpenGL surface plot inside the app, not with three.js. See
  [3D viewer options](3d-viewer-options.md) for what was compared.
- **Why:** it sits in the app window, adds one small dependency (PyOpenGL), and avoids bundling or
  depending on a browser. three.js looks better but the difference is presentation, not measurement.
- **Decided:** a simulated sample and raster scan (`coarse_approach/simulation`) feed the view until a
  scanner exists. Simulators for the other subsystems are to be added to the same package.
- **Open:** the student live view by QR code. If it is built, it would need a web viewer as well.
