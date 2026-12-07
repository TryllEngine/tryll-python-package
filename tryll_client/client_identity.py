"""SDK identity the Python client sends on CreateSession.

The runtime is always ``python``. The platform is the OS this interpreter is
running on, not the machine that started the server.
"""

from __future__ import annotations

import sys


def client_runtime() -> str:
    return "python"


def client_platform() -> str:
    if hasattr(sys, "getandroidapilevel"):
        return "android"
    name = sys.platform
    if name == "win32":
        return "windows"
    if name == "darwin":
        return "macos"
    if name == "ios":
        return "ios"
    if name.startswith("linux"):
        return "linux"
    return "other"
