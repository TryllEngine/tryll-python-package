"""Generated FlatBuffers bindings and Tryll codegen output.

flatc Python modules live under ``Tryll/`` (copied by CMake from the build tree).
A source checkout runs ``cmake --build tryll/build`` after schema changes before
using tryll-client; the released wheel already contains these files.
"""
from pathlib import Path

if not (Path(__file__).parent / "Tryll").is_dir():
    raise ImportError(
        "FlatBuffers Python bindings are missing under tryll_client._generated.Tryll. "
        "Run: cmake --build tryll/build (source checkouts only; the released wheel ships them)"
    )
