# 3D scan viewer: options

**Decided 19 November 2026:** the desktop panel uses the native Qt surface plot, fed by a simulated sample
until a scanner exists. It is built. The student live view is still undecided. See
[build decisions](decisions.md).

The Control page has a panel on the left for a 3D view of the sample scan. A further idea is to let
students watch a scan live on their phones by scanning a QR code. This note records the options that were
compared.

## What the view has to do

An AFM scan is a height map: one height per pixel. A 256 x 256 scan is about 65,000 values, which is small
for any of the options below. For reading a scan, a flat false-colour image with a line profile is more
useful than a 3D view, so the 3D view is mainly for demonstrations and teaching.

## Options for the desktop panel

| Option | For | Against |
| --- | --- | --- |
| Native Qt surface plot (pyqtgraph's OpenGL module) | The app already uses pyqtgraph for the position chart. Sits inside the panel. Adds only the PyOpenGL package. | Plainer shading. A second viewer to maintain if a web view is also built for students. |
| three.js in the PC's own browser, opened in app mode (`--app=http://localhost:...`) | Best-looking result. Nothing to bundle: Edge ships with Windows. One viewer shared with the student page. | A separate window beside the app, not inside the panel. |
| three.js in an embedded WebView2 (Edge's engine, preinstalled on Windows 11) | three.js inside the panel without bundling a browser. | Not checked whether the PySide6 version in use supports WebView2 on Windows. Needs a trial first. |
| three.js in Qt's bundled web view (QtWebEngine) | Known to work. Inside the panel. | Adds a private copy of Chromium to the .exe, well over 100 MB. |

Qt's bundled web view cannot use a Chrome that is already installed; only the app-mode and WebView2 routes
use the browser on the machine.

## Student live view by QR code

- The PC running the app would serve a small web page on the local network and show a QR code with its
  address. Phones draw the scan themselves in three.js; the app pushes each scan line over a WebSocket.
- The page should be view-only. Jog and STOP stay on the bench PC.
- An ESP32 is not a good host: it holds only a handful of connections reliably, its own access point tops
  out around 10 clients, and the scan data lives in the Python app anyway. If a microcontroller ends up in
  the instrument, it should be left to real-time control.
- The network is the real constraint. University Wi-Fi usually stops devices talking to each other, so
  phones cannot reach the bench PC. The Windows mobile hotspot allows only 8 devices. A small travel router
  on the bench is the simplest fix for a full class; a cloud relay also works but needs hosting and internet.

## Where this was left

- The native Qt plot was chosen for the desktop panel and is built.
- If the student page goes ahead, it needs a three.js viewer as well. The scan data feed would be the same
  for both.

## Open questions

- Is the student live view wanted for the first version?
- What network will the instrument be on when it is used for teaching?
