# Live viewer (ovui + ovrtx)

A small desktop viewer of the twin. It renders the stage with NVIDIA's RTX renderer
[ovrtx](https://pypi.org/project/ovrtx/) in an [ovui](https://pypi.org/project/ovui/)
window, follows a stream of public events and colours each printer's status light
the way `view.json` says. Next to the picture it lists the latest values, alarms and
text attributes per printer, and a camera picker switches between the room's cameras.

To look around, drag in the picture: left button to orbit around the printers, middle
button to pan, right button or the wheel to zoom. **reset view** goes back to the
room's camera.

The room is lit for a darker look, so the viewer adds a dome light of its own, with
an environment texture: by default `StinsonBeach.hdr`, which ships with ovrtx, so
nothing is downloaded. The **light** slider sets its intensity (1000 by default), and
**brightness** brightens the shown picture in stops. Choose another texture with
`--environment my_sky.hdr`, a plain dome with `--environment none`, and the start
intensity with `--light 2000`; `--light 0` shows the room as it is lit.

It needs an NVIDIA RTX GPU and its own Python 3.12 environment. From the example folder:

```powershell
uv venv .venv-viewer --python 3.12
uv pip install --python .venv-viewer/Scripts/python.exe -r ovui_viewer/requirements.txt
```

(On Linux: `.venv-viewer/bin/python`.) Then start a stream and the viewer:

```powershell
# the history player (or the reference sample's service, --state .runtime/printer)
uv run scripts/dashboard.py history --view contracts/base_17/view.json
# the viewer, following it
.venv-viewer/Scripts/python ovui_viewer/viewer.py checkpoints/17/twin.usda --state .runtime/history
```

The first start compiles the RTX shaders and can take a few minutes; later starts take seconds.

How it works, in one paragraph: the viewer opens a small root layer that sublayers the
twin and adds, per camera of the room, a viewer camera that starts at the same pose
with the same lens, and a render product for it, so the twin's files are never changed.
Moving the camera is a live transform write (`omni:xform`) to the viewer camera. The
dome light lives in the same root layer, and the light slider writes its intensity live.
Status colours are live attribute writes (`primvars:displayColor`), picked up by the
renderer on the next frame. The process has no OpenUSD of its own (ovrtx brings its
own USD build): it gets the binding index, the status lights, the cameras with their
poses and lenses, and the printers' centre (the orbit pivot) once from
`scripts/binding_index.py`, run in the example's `.venv`. One loop applies the stream,
writes the colours, moves the camera as the mouse callbacks queued it, renders and
presents. It follows the recipe of NVIDIA's
`omniverse-realtime-viewer` skill for a local ovui viewer, in its standalone renderer
mode; the renderer calls it uses are deprecated in favour of OVStage but keep it small.
