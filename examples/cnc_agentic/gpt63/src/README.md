# ABENE VHF-680 | Fir program reproduction

This is the program-generation subset of the GPT project for Windows x64, tested with CPython 3.12.13. Work from this directory. Keep all files together. The reconstructed paths and tool settings are for simulation only.

## Reproduce the program

    py -3.12 -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt
    .venv\Scripts\python -B -m unittest -v test_cnc
    .venv\Scripts\python -B contour.py

The generator writes Fir.H in the current directory and replaces any existing copy. The first test generates a separate copy and checks its bytes against both the supplied file and its original SHA-256. The expected program has 4,762 numbered lines and 4,628 nonzero linear moves. Preserve CRLF line endings in Fir.H.

The tool table in tools.json was extracted from the final inline TOOL DEF and TOOL CALL blocks. The generator reads it and emits those same blocks. Radii, offsets and cleanup passes in contour.py were tuned for this set of tools. Changing the table alone does not recalculate cutter compensation. The GPT project used geometric offsets and explicit cleanup passes. It had no separate feed optimizer.

## Simulate

    .venv\Scripts\python -B simulate.py Fir.H 0.5
    .venv\Scripts\python -B simulate.py Test.H 0.5

Each command runs both supplied FMI 2.0 co-simulation FMUs and replaces run.npz with the numerical result. Test.H is the small square-groove regression fixture. Optional third argument is a closed mesh in millimetres fitting the centred BLK FORM with its top at Z zero. The interpreter supports a limited linear Heidenhain-style subset. The controller advances numerical XYZ targets and the milling model sweeps a flat vertical cutter through a sampled field. The simulator reads the field through the milling DLL's grid export.

At 0.5 mm pitch the Fir run should remove 267,136.5 cubic millimetres in about 1,331.49 simulated seconds. The tests cover generation, FMU validation, tool data, both cuts, final wall geometry, USD dependencies, conservative assembly clearances over program endpoints and rated XY travel. Run without Python optimization so that geometric assertions are active. These checks do not certify a physical machine.

## Machine and optional FMU build

ABENE.usdc is the static machine template. Its 11 materials are embedded. The asset references Fir.H and both FMUs by relative filename. The simulator uses the FMUs directly. Loading the machine in a viewer does not run them.

To rebuild the DLLs, use an x64 Visual Studio developer shell with MSVC C++17 and the Windows SDK. Work in a disposable copy because build.py replaces both FMUs.

    .venv\Scripts\python -B build.py

The build uses FMPy's FMI headers and generates stubs.inc from the installed headers. New GUIDs and archive timestamps mean rebuilt FMUs need functional validation rather than byte comparison. The prebuilt FMUs are included for normal use. No rendering, video, telemetry overlays or animated USD export are required.

## License

GNU Affero General Public License v3.0 (AGPL-3.0-only), copyright 2026 SyncTwin GmbH. You may use and change this work. If you pass it on, or let others use a changed version over a network, you must provide the source under the same license. See `LICENSE` and `NOTICE` in `examples/cnc_agentic` for the full terms and what they do not cover.
