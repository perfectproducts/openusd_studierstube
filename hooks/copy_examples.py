"""MkDocs hook: publish example files that live outside docs/.

Files under examples/ are copied into the built site so the Examples chapter
can embed and link them without duplicating them in docs/. Relative folder
structure below the source directory is preserved.
"""

import shutil
import zipfile
from pathlib import Path

# (source directory relative to repo root, glob, target directory inside site)
EXAMPLE_FILES = [
    ("examples/abene_agentic", "*.html", "examples/abene_agentic"),
    ("examples/composable_bindings_printer", "checkpoints/**/*.usda", "examples/composable_bindings_printer/files"),
    ("examples/composable_bindings_printer", "assets/*.usda", "examples/composable_bindings_printer/files"),
    ("examples/composable_bindings_printer", "contracts/**/*.json*", "examples/composable_bindings_printer/files"),
    ("examples/composable_bindings_printer", "scripts/*.py", "examples/composable_bindings_printer/files"),
    ("examples/two_pump_bindings", "checkpoints/**/*.usda", "examples/two_pump_bindings/files"),
    ("examples/two_pump_bindings", "upstream/**/*.json", "examples/two_pump_bindings/files"),
    ("examples/two_pump_bindings", "scripts/*.py", "examples/two_pump_bindings/files"),
]

# (source directory, zip path inside site, excluded top-level or nested folder names)
EXAMPLE_ZIPS = [
    ("examples/composable_bindings_printer",
     "examples/composable_bindings_printer/composable_bindings_printer.zip",
     {"vendor", ".venv", ".venv-viewer", "out", ".runtime", "__pycache__"}),
    ("examples/two_pump_bindings",
     "examples/two_pump_bindings/two_pump_bindings.zip",
     {".venv", "out", ".runtime", "__pycache__"}),
]


def on_post_build(config, **kwargs):
    root = Path(config["config_file_path"]).parent
    site = Path(config["site_dir"])
    for src_dir, pattern, dst_dir in EXAMPLE_FILES:
        base = root / src_dir
        for src in base.glob(pattern):
            if src.is_file():
                target = site / dst_dir / src.relative_to(base)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, target)
    for src_dir, zip_path, excluded in EXAMPLE_ZIPS:
        base = root / src_dir
        target = site / zip_path
        target.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
            for src in sorted(base.rglob("*")):
                relative = src.relative_to(base)
                if src.is_file() and not excluded.intersection(relative.parts):
                    archive.write(src, Path(base.name) / relative)
