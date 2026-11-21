# Build decisions

Decisions that affect more than one subsystem, newest first. Each entry says what was decided, why, and
what it leaves open.

## 21 November 2026

### App layout: a sidebar again, and one top bar

- **Decided:** the modules move from tabs across the top to a sidebar on the left, which can be hidden. The
  sidebar also lists the most recent trial runs and shows the state of each module's hardware. The open
  module's pages, its connection controls and Stop share a single top bar.
- **Why:** the window is wide and was short of height. One bar in place of two gives the height back, and
  the side has room to spare. It is also the layout most current desktop apps use.
- **Decided:** while the sidebar is hidden, the hardware state moves into the top bar so it is never out
  of sight. The top bar no longer says "Disconnected": the Connect button, the Position panel and the
  sidebar already do.
- **Done with it:** the illustrated tour in `docs/app-tour.md` was regenerated for this layout.

### The scan view moves to Home, and Coarse approach shows a model of the stage

- **Decided:** the 3D view of a scan is on the Home page, beside the status of each component. A scan is
  what the whole instrument produces, not the coarse stage.
- **Decided:** the Coarse approach Control page shows a model of the stage in its place. The frame and
  carriage are meshes exported from the SolidWorks assembly of the build candidate (iteration 8C), with
  screws, washers and T-nuts left out. The carriage is placed from the position reading.
- **Why:** a drawing of the stage shows at a glance where the carriage is, which a number does not.
- **Limits, stated on the panel:** it is a model, not a camera. The carriage sits at the same fraction of
  travel as the reading, along the model's own 12 mm of travel, so it is not to scale with the bench
  stage's travel. With no reading it is drawn grey at mid travel.
- **How to update it:** export the fixed parts and the moving parts of the assembly as two STL files in
  assembly coordinates, then run `software/coarse_approach/tools/make_stage_mesh.py` on the folder.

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
