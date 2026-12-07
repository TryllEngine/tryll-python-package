r"""server_install — install and find the Tryll server this client starts.

A released ``tryll-client`` carries no server. It carries a *server pin*
(``tryll_client/_server_pin.json``, written by the release pipeline): the
server version it expects and, for each platform and variant, the name, size
and SHA-256 of the server zip. :func:`install_server` downloads that zip,
checks it against the pin and unpacks it into the per-user server cache. The
cache is the one the Unity, Unreal and Godot plugins use, so one download
serves all of them::

    %LOCALAPPDATA%\Tryll\server\<version>\<variant>\tryll_server.exe         (Windows)
    ~/Library/Application Support/Tryll/server/<version>/lite/tryll_server   (macOS)

``<variant>`` is ``lite`` (CPU + Vulkan; CPU + Metal on macOS) or ``full``
(adds CUDA; Windows only).

The command line does the same: ``tryll-client install`` (or
``python -m tryll_client install``), ``where``, ``remove`` and ``licence``.

Nothing is downloaded when a server is started.
:meth:`~tryll_client.managed_server.ManagedServer.start` and
``TryllClient.run_and_connect`` call :func:`resolve_server_exe`, which looks
for a server in this order and never fetches one:

1. the ``exe`` argument;
2. the environment variable ``TRYLL_SERVER_EXE``;
3. the server cache, for the version the pin names. This needs the Tryll
   licence to be accepted (:func:`is_licence_accepted`); the first two do not.

A source checkout has no pin and no licence file: :func:`load_pin` returns
``None``, :func:`install_server` raises :class:`ServerInstallError` with code
``no_pin``, and a server is started from ``exe`` or ``TRYLL_SERVER_EXE`` only.

Environment variables:

* ``TRYLL_SERVER_EXE``: path of the server executable to start. The
  Unity, Unreal and Godot plugins do not read it.
* ``TRYLL_SERVER_CACHE``: replaces the cache root. The Unity, Unreal and
  Godot plugins read it too.
* ``TRYLL_APP_DATA``: read by this client only (tests, CI). It moves the
  default of this client's cache and its licence acceptance. It does not
  move the plugins' cache or the server's own data folder; to share another
  cache folder with the plugins, set ``TRYLL_SERVER_CACHE``.
* ``TRYLL_SERVER_BASE_URL``: replaces the folder URL the zips are downloaded
  from (a mirror, a test release). The zip must still match the pin. The
  plugins read it too.
* ``TRYLL_SERVER_DOWNLOAD_TOKEN``: a GitHub token for a release in a private
  repository. It is sent to ``api.github.com`` only, never to the host the
  file is stored on. The Unity and Godot plugins read it too.

``HTTPS_PROXY`` is honoured. Without network access, download the zip on
another machine and pass it as ``from_zip``.

Errors.  Nothing here raises :class:`~tryll_client.errors.TryllError`: no
connection is involved. A failed install raises :class:`ServerInstallError`,
whose ``code`` says why; a missing licence acceptance raises
:class:`LicenceNotAcceptedError`; :func:`resolve_server_exe` raises
``FileNotFoundError`` when it finds no server.
"""

from __future__ import annotations

import errno
import hashlib
import json
import logging
import os
import re
import secrets
import shutil
import stat
import sys
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, NamedTuple

from tryll_client._version import __version__
from tryll_client.protocol import PROTOCOL_VERSION

# The file lock of the cache (_VersionLock).
if os.name == "nt":
    import msvcrt
else:
    import fcntl

# The public names of this module. Every other helper below is private; it
# stays importable by name because the client's own tests use it.
__all__ = [
    "ServerPin",
    "ServerVariant",
    "InstalledServer",
    "ServerInstallError",
    "LicenceNotAcceptedError",
    "load_pin",
    "platform_id",
    "app_data_root",
    "cache_root",
    "variant_dir",
    "find_installed_server",
    "install_server",
    "remove_server",
    "resolve_server_exe",
    "licence_path",
    "licence_version",
    "is_licence_accepted",
    "accept_licence",
]

_log = logging.getLogger("tryll_client")

# Folder of the installed package. The release writes the pin and the licence
# text into it; a source checkout has neither. The tests point it elsewhere.
_PACKAGE_DIR = Path(__file__).resolve().parent
_PIN_FILE_NAME = "_server_pin.json"
_LICENCE_FILE_NAME = "LICENSE.md"
# The permanent address of the licence (its section 17.1 cites it). The docs
# site serves /latest/ and /vX.Y/ only, and the release stamps no .py file.
_LICENCE_URL = "https://docs.tryllengine.com/latest/reference/legal/licence.html"
_ACCEPTANCE_FILE_NAME = "licence-accepted.json"

# Environment variables; the module docstring says which program reads which.
_ENV_SERVER_EXE = "TRYLL_SERVER_EXE"
_ENV_CACHE_ROOT = "TRYLL_SERVER_CACHE"
_ENV_APP_DATA = "TRYLL_APP_DATA"
_ENV_BASE_URL = "TRYLL_SERVER_BASE_URL"
_ENV_TOKEN = "TRYLL_SERVER_DOWNLOAD_TOKEN"

_WIN64 = "win64"
_MACOS_ARM64 = "macos-arm64"
_FULL_VARIANT = "full"
_LITE_VARIANT = "lite"
# A full install wins over lite, as in the plugins.
_VARIANTS_BY_PREFERENCE = (_FULL_VARIANT, _LITE_VARIANT)
_WINDOWS_EXE_NAME = "tryll_server.exe"
_POSIX_EXE_NAME = "tryll_server"
_WINDOWS_EXECUTABLES = (_WINDOWS_EXE_NAME, "tryll_server_client_prod.exe")
# zipfile drops Unix modes, so these get 0755 again after extraction.
_POSIX_EXECUTABLES = (_POSIX_EXE_NAME, "tryll_server_client_prod")

# The lock file of one version folder of the cache (_VersionLock).
_LOCK_FILE_NAME = ".install.lock"
_LOCK_ATTEMPTS = 5
# Temporary names next to an installed variant. This client's own end in
# "py" + 6 hex: under the version's lock they belong to an install that was
# killed, and they are deleted at once. The plugins make
# "<variant>.partial-<8 hex>" and "<variant>.old-<8 hex>" and take no lock, so
# theirs are deleted only when they are old enough to be dead.
_OWN_LEFTOVER = re.compile(r"^(?P<variant>.+)\.(partial|old|download)-py[0-9a-f]{6}$")
_PLUGIN_LEFTOVER = re.compile(r"^(?P<variant>.+)\.(partial|old)-[0-9a-f]{8}$")
_PLUGIN_LEFTOVER_AGE_S = 3600.0

_CHUNK_BYTES = 1 << 20
# Socket timeout of the download: the connect and every single read.
_READ_TIMEOUT_S = 60.0
_GITHUB_API = "https://api.github.com"
_GITHUB_API_TIMEOUT_S = 30.0
# The asset request of the token path must answer with a redirect, never
# with the zip itself; this bounds what is read from it.
_GITHUB_API_BODY_LIMIT = 8 << 20
_GITHUB_RELEASE_ASSET = re.compile(
    r"^https://github\.com/(?P<owner>[^/]+)/(?P<repo>[^/]+)"
    r"/releases/download/(?P<tag>[^/]+)/(?P<file>[^/]+)$")
# Hosts an explicit http:// base URL may name (tests, the CI smoke).
_LOOPBACK_HOSTS = ("127.0.0.1", "localhost")

# What .NET's string.TrimEnd() removes; the licence version must be the one
# the Unity package computes (TryllLicence.VersionOf).
_DOTNET_WHITESPACE = (
    "\t\n\v\f\r \x85\xa0        "
    "        　")

_WINDOWS_RESERVED_NAMES = frozenset(
    ["CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"]
    + [f"COM{n}" for n in range(1, 10)] + [f"LPT{n}" for n in range(1, 10)])

_install_lock = threading.Lock()
_warned_pin_versions: set[str] = set()


# ── Errors ───────────────────────────────────────────────────────────────────


class ServerInstallError(RuntimeError):
    """Raised when the server cannot be installed or removed.

    ``code`` says why, in the words the Unity, Unreal and Godot installers use:

    * ``no_pin``: this install names no server build (a source checkout), or
      not the variant that was asked for, or it has no download location.
    * ``network``: the download failed, or its URL is not allowed.
    * ``hash_mismatch``: the zip is not the build the pin names. Nothing was
      installed.
    * ``extract_failed``: the zip could not be read or unpacked, or it holds
      an entry that would land outside the install folder.
    * ``busy``: another install or remove of this version runs (in this
      process or in another ``tryll-client``), or a server runs from the
      installed folder. Stop the server, or wait, and try again.
    * ``cancelled``: Ctrl+C during the install.
    * ``unsupported_platform``: there is no server build for this machine,
      or this release names none for it.
    * ``protocol_mismatch``: the pin names a server with another wire
      protocol than this client speaks (a broken package).
    * ``no_licence``: this install has no licence text to accept.

    ``str(error)`` is a sentence for the person, without the code.
    """

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


class LicenceNotAcceptedError(RuntimeError):
    """Raised when the server from the cache is used before the Tryll licence
    is accepted.

    :func:`install_server` raises it without ``accept_licence=True``, and
    :func:`resolve_server_exe` (so ``ManagedServer.start`` and
    ``TryllClient.run_and_connect`` too) when it would start the server from
    the cache. Read the licence (:func:`licence_path`), then run
    ``tryll-client licence --accept`` or call :func:`accept_licence`. A
    server named by ``exe`` or ``TRYLL_SERVER_EXE`` is not checked.
    """


# ── The pin ──────────────────────────────────────────────────────────────────


@dataclass(frozen=True)
class ServerVariant:
    """One server zip a :class:`ServerPin` names.

    ``name`` is ``full`` or ``lite``, ``platform`` is ``win64`` or
    ``macos-arm64``, ``file`` the zip's file name under the pin's base URL,
    ``size`` its size in bytes (0 when the pin does not say) and ``sha256``
    its SHA-256 as lower-case hex.
    """

    name: str
    platform: str
    file: str
    size: int
    sha256: str


@dataclass(frozen=True)
class ServerPin:
    """The server build this install of the client expects.

    Read from ``tryll_client/_server_pin.json`` by :func:`load_pin`. The
    release pipeline writes that file; it has the schema of the Unity
    package's ``TryllServerPin.json``. ``version`` is the server version (the
    spelling of the Git tag, such as ``0.11.0`` or ``0.11.0-rc.1``),
    ``protocol_version`` its wire protocol, ``base_url`` the folder URL the
    zips are downloaded from, and ``variants`` the zips.
    """

    schema: int
    version: str
    protocol_version: int
    base_url: str
    channel: str
    variants: tuple[ServerVariant, ...]

    def find(self, name: str, platform: str | None = None) -> ServerVariant | None:
        """The variant called *name* for *platform* (default: this machine)."""
        wanted = platform if platform is not None else platform_id()
        if wanted is None:
            return None
        for variant in self.variants:
            if variant.name == name and variant.platform.lower() == wanted.lower():
                return variant
        return None

    def find_by_sha256(self, sha256: str, platform: str | None = None) -> ServerVariant | None:
        """The variant whose zip has this SHA-256, for *platform* (default:
        this machine)."""
        wanted = platform if platform is not None else platform_id()
        if wanted is None or not sha256:
            return None
        for variant in self.variants:
            if (variant.sha256.lower() == sha256.lower()
                    and variant.platform.lower() == wanted.lower()):
                return variant
        return None

    def effective_base_url(self) -> str:
        """``TRYLL_SERVER_BASE_URL`` when set, else ``base_url``; ends with
        ``/``, or is empty when neither is set."""
        url = os.environ.get(_ENV_BASE_URL) or self.base_url
        if not url:
            return ""
        return url if url.endswith("/") else url + "/"


def _parse_pin(text: str) -> ServerPin:
    """Parse pin JSON. A value of the wrong JSON type reads as its default.

    Raises:
        ValueError: The text is not a JSON object, or it has no version or no
            variants.
    """
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("server pin is not a JSON object")

    def _text(source: dict, key: str) -> str:
        value = source.get(key)
        return value if isinstance(value, str) else ""

    def _int(source: dict, key: str) -> int:
        value = source.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return 0
        return int(value)

    variants = []
    raw_variants = data.get("variants")
    for entry in raw_variants if isinstance(raw_variants, list) else []:
        if not isinstance(entry, dict):
            continue
        variants.append(ServerVariant(
            name=_text(entry, "name"),
            # A pin from before the macOS server has no platform field.
            platform=_text(entry, "platform") or _WIN64,
            file=_text(entry, "file"),
            size=_int(entry, "size"),
            sha256=_text(entry, "sha256").lower(),
        ))
    pin = ServerPin(
        schema=_int(data, "schema"),
        version=_text(data, "version"),
        protocol_version=_int(data, "protocol_version"),
        base_url=_text(data, "base_url"),
        channel=_text(data, "channel"),
        variants=tuple(variants),
    )
    if not pin.version or not pin.variants:
        raise ValueError("server pin has no version or no variants")
    return pin


def load_pin() -> ServerPin | None:
    """The server pin of this install, or ``None``.

    ``None`` means a source checkout (the release writes the pin) or a pin
    file that cannot be read; the second case is logged as a warning on the
    ``tryll_client`` logger. A pin for another version than the package's own
    is returned and logged once.
    """
    path = _PACKAGE_DIR / _PIN_FILE_NAME
    try:
        text = path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as ex:
        _log.warning("Ignoring unreadable server pin '%s': %s", path, ex)
        return None
    try:
        pin = _parse_pin(text)
    except ValueError as ex:
        _log.warning("Ignoring unreadable server pin '%s': %s", path, ex)
        return None
    if pin.version != __version__ and pin.version not in _warned_pin_versions:
        _warned_pin_versions.add(pin.version)
        _log.warning(
            "The server pin names version %s, but this is tryll-client %s. "
            "Install the client again.", pin.version, __version__)
    return pin


# ── Platform and folders ─────────────────────────────────────────────────────


@lru_cache(maxsize=1)
def _is_apple_silicon() -> bool:
    """True on an Apple Silicon Mac, also for an x86_64 Python under Rosetta."""
    import platform
    import subprocess
    if platform.machine().lower() in ("arm64", "aarch64"):
        return True
    try:
        out = subprocess.run(
            ["sysctl", "-n", "hw.optional.arm64"],
            capture_output=True, text=True, timeout=5, check=False)
        return out.stdout.strip() == "1"
    except (OSError, subprocess.SubprocessError):
        return False


def platform_id() -> str | None:
    """``win64``, ``macos-arm64``, or ``None`` when no server is built for
    this machine (Linux, a Mac with an Intel processor)."""
    if sys.platform == "win32":
        # Windows on Arm runs the x64 server emulated, as with the plugins.
        return _WIN64
    if sys.platform == "darwin" and _is_apple_silicon():
        return _MACOS_ARM64
    return None


def _unsupported_platform_error() -> ServerInstallError:
    if sys.platform == "darwin":
        why = ("The Tryll server needs a Mac with Apple Silicon (M1 or later); "
               "Intel Macs are not supported.")
    else:
        why = (f"There is no Tryll server for this platform ({sys.platform}). It "
               "runs on Windows x64 and on macOS with Apple Silicon.")
    return ServerInstallError(
        "unsupported_platform",
        why + " TryllClient.connect() to a server on another machine still works.")


def _no_server_here(pin: ServerPin) -> ServerInstallError | None:
    """Why no server can be installed on this machine, or ``None`` when one
    can: no server is built for it, or *pin* names none for it (a release
    made without the macOS server)."""
    platform = platform_id()
    if platform is None:
        return _unsupported_platform_error()
    if not any(variant.platform.lower() == platform.lower() for variant in pin.variants):
        return ServerInstallError(
            "unsupported_platform",
            f"This tryll-client release names no server build for {platform} yet. "
            "TryllClient.connect() to a server on another machine still works.")
    return None


def _server_exe_name() -> str:
    return _WINDOWS_EXE_NAME if sys.platform == "win32" else _POSIX_EXE_NAME


def app_data_root() -> Path:
    """The per-user Tryll folder of this client: it holds the server cache
    and the licence acceptance.

    ``%LOCALAPPDATA%\\Tryll`` on Windows, ``~/Library/Application
    Support/Tryll`` on macOS: the folder the plugins keep their server cache
    in. ``TRYLL_APP_DATA`` replaces it for this client only; the plugins and
    the server do not read that variable. The folder may not exist yet.
    """
    overridden = os.environ.get(_ENV_APP_DATA)
    if overridden:
        return Path(os.path.abspath(overridden))
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        base = Path(local) if local else Path.home() / "AppData" / "Local"
        return base / "Tryll"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Tryll"
    data_home = os.environ.get("XDG_DATA_HOME")
    base = Path(data_home) if data_home else Path.home() / ".local" / "share"
    return base / "Tryll"


def cache_root() -> Path:
    """Root of the server cache: ``<app_data_root>/server``, or
    ``TRYLL_SERVER_CACHE``. The folder may not exist yet."""
    overridden = os.environ.get(_ENV_CACHE_ROOT)
    if overridden:
        return Path(os.path.abspath(overridden))
    return app_data_root() / "server"


def _sanitize_name(kind: str, value: str) -> str:
    """*value* when it is safe as one folder name; refuses path tricks.

    Letters, digits, ``.``, ``-``, ``+`` and ``_`` only, and not ``.`` or
    ``..``: the rule of the plugins' ``TryllServerCache.Sanitize``.
    """
    if not value:
        raise ValueError(f"{kind} is empty")
    for char in value:
        if not (char.isalpha() or char.isdecimal() or char in ".-+_"):
            raise ValueError(f"{kind} '{value}' has an unsafe character '{char}'")
    if value in (".", ".."):
        raise ValueError(f"{kind} '{value}' is not a folder name")
    return value


def variant_dir(version: str, variant: str) -> Path:
    """``<cache_root>/<version>/<variant>``: where that server is installed.

    Raises:
        ValueError: *version* or *variant* is not usable as a folder name.
    """
    return (cache_root() / _sanitize_name("version", version)
            / _sanitize_name("variant", variant))


class InstalledServer(NamedTuple):
    """A server in the cache: the path of its executable, its version and its
    variant (``full`` or ``lite``)."""

    exe: Path
    version: str
    variant: str


def find_installed_server(
    version: str | None = None,
    variant: str | None = None,
) -> InstalledServer | None:
    """The installed server for *version*, or ``None``.

    Only looks at the disk; it does not check the licence acceptance.

    Args:
        version: Server version. Default: the version the pin names; without
            a pin (a source checkout) the result is ``None``.
        variant: ``full`` or ``lite``. Default: ``full`` when it is
            installed, else ``lite``.
    """
    if version is None:
        pin = load_pin()
        if pin is None:
            return None
        version = pin.version
    exe_name = _server_exe_name()
    for candidate in (variant,) if variant else _VARIANTS_BY_PREFERENCE:
        try:
            exe = variant_dir(version, candidate) / exe_name
        except ValueError:
            return None
        if exe.is_file():
            return InstalledServer(exe=exe, version=version, variant=candidate)
    return None


# ── Licence ──────────────────────────────────────────────────────────────────


def licence_path() -> Path | None:
    """Path of the Tryll licence text in this install
    (``tryll_client/LICENSE.md``), or ``None`` in a source checkout."""
    path = _PACKAGE_DIR / _LICENCE_FILE_NAME
    return path if path.is_file() else None


def _licence_version_of(text: str) -> str:
    """``sha256:`` and the first 16 hex digits of the SHA-256 of *text* as
    UTF-8, after dropping a BOM, turning CRLF and CR into LF and trimming
    trailing whitespace. The value the Unity package stores."""
    normalized = (text.lstrip("﻿").replace("\r\n", "\n").replace("\r", "\n")
                  .rstrip(_DOTNET_WHITESPACE))
    return "sha256:" + hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]


def licence_version() -> str | None:
    """The version of the licence text in this install: a hash of the text,
    so any change to it asks for a new acceptance. ``None`` without a licence
    file. Line endings do not change the value."""
    path = licence_path()
    if path is None:
        return None
    try:
        text = path.read_bytes().decode("utf-8", errors="replace")
    except OSError as ex:
        _log.warning("Could not read the licence '%s': %s", path, ex)
        return None
    return _licence_version_of(text)


def _acceptance_path() -> Path:
    return app_data_root() / _ACCEPTANCE_FILE_NAME


def is_licence_accepted() -> bool:
    """True when the licence text of this install was accepted on this
    machine, by this user: ``<app_data_root>/licence-accepted.json`` holds its
    :func:`licence_version`."""
    current = licence_version()
    if current is None:
        return False
    try:
        stored = json.loads(_acceptance_path().read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    return isinstance(stored, dict) and stored.get("version") == current


def accept_licence() -> str:
    """Record that the person accepted the licence text of this install.

    Call it only after the person has read the licence
    (:func:`licence_path`) and agreed. Telemetry is part of the licence.
    Writes ``<app_data_root>/licence-accepted.json``.

    Returns:
        The accepted :func:`licence_version`.

    Raises:
        ServerInstallError: ``no_licence`` when this install has no licence
            text (a source checkout).
        OSError: The file cannot be written.
    """
    return _store_acceptance()


def _store_acceptance() -> str:
    current = licence_version()
    if current is None:
        raise ServerInstallError(
            "no_licence",
            "This install of tryll-client has no licence text "
            f"({_LICENCE_FILE_NAME}); a source checkout has none. Nothing was accepted.")
    path = _acceptance_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "version": current,
        "accepted_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "client": f"tryll-client-python/{__version__}",
    }
    temp = path.with_name(f"{path.name}.{secrets.token_hex(4)}.tmp")
    try:
        temp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
        os.replace(temp, path)
    finally:
        _try_delete(temp)
    return current


def _licence_not_accepted(action: str) -> LicenceNotAcceptedError:
    path = licence_path()
    where = f"'{path}' or {_LICENCE_URL}" if path is not None else _LICENCE_URL
    return LicenceNotAcceptedError(
        f"The Tryll licence is not accepted, so {action}. Read it ({where}); "
        "to accept it, run `tryll-client licence --accept` "
        "(or `python -m tryll_client licence --accept`).")


# ── Finding the executable to start ──────────────────────────────────────────


def resolve_server_exe(exe: Path | str | None = None) -> Path:
    """The server executable ``ManagedServer`` starts. Downloads nothing.

    Order: *exe* when given; else the environment variable
    ``TRYLL_SERVER_EXE``; else the server in the cache for the version the
    pin names (``full`` before ``lite``).

    Args:
        exe: Path to ``tryll_server[.exe]``, or ``None`` to look for one. A
            given path is returned as it is, without a check.

    Returns:
        The path of the executable.

    Raises:
        FileNotFoundError: No executable was given and none is installed, or
            ``TRYLL_SERVER_EXE`` names a file that does not exist. The
            message says what to run, or that there is no server for this
            machine.
        LicenceNotAcceptedError: The server would come from the cache and the
            licence is not accepted. *exe* and ``TRYLL_SERVER_EXE`` are not
            checked.
    """
    if exe is not None:
        return Path(exe)
    from_env = os.environ.get(_ENV_SERVER_EXE)
    if from_env:
        path = Path(from_env).expanduser()
        if not path.is_file():
            raise FileNotFoundError(
                f"{_ENV_SERVER_EXE} names '{from_env}', which does not exist. "
                "Correct it, or unset it to use the installed server.")
        return path
    pin = load_pin()
    if pin is None:
        raise FileNotFoundError(
            "No server executable: this tryll-client names no server build (a "
            f"source checkout has no server pin). Pass exe=, or set {_ENV_SERVER_EXE} "
            "to the path of tryll_server. In a released tryll-client, "
            "`tryll-client install` downloads the server.")
    found = find_installed_server(pin.version)
    if found is None:
        no_server = _no_server_here(pin)
        if no_server is not None:
            # `tryll-client install` cannot work here, so it is not named.
            raise FileNotFoundError(
                f"No server executable: {no_server} To start a server of your own "
                f"on this machine, pass exe= or set {_ENV_SERVER_EXE}.")
        raise FileNotFoundError(
            f"The Tryll server {pin.version} is not installed. Run `tryll-client "
            "install` (or `python -m tryll_client install`) once, or pass exe=, or "
            f"set {_ENV_SERVER_EXE} to the path of tryll_server.")
    if not is_licence_accepted():
        raise _licence_not_accepted(f"the installed server '{found.exe}' was not started")
    return found.exe


# ── Install ──────────────────────────────────────────────────────────────────


def _no_pin_error() -> ServerInstallError:
    return ServerInstallError(
        "no_pin",
        "This tryll-client names no server build: a source checkout has no "
        f"server pin. Start your own build with exe= or {_ENV_SERVER_EXE}, or "
        "install a released tryll-client.")


def _no_variant_error(name: str) -> ServerInstallError:
    return ServerInstallError(
        "no_pin", f"This tryll-client names no '{name}' server build for {platform_id()}.")


def _check_installable(
    pin: ServerPin | None,
    variant: str | None = None,
    *,
    has_zip: bool = False,
) -> ServerPin:
    """The checks an install needs before it asks for the licence: nobody is
    asked to accept it, and no acceptance is stored, for an install that
    cannot work.

    *variant* and *has_zip* are what :func:`install_server` was given: a
    download needs the pin to name that variant (``lite`` by default) for
    this machine; a zip on disk without a variant is matched by its hash
    later.

    Raises:
        ServerInstallError: ``no_pin``, ``unsupported_platform`` or
            ``protocol_mismatch``.
    """
    if pin is None:
        raise _no_pin_error()
    no_server = _no_server_here(pin)
    if no_server is not None:
        raise no_server
    if pin.protocol_version != PROTOCOL_VERSION:
        raise ServerInstallError(
            "protocol_mismatch",
            f"The server pin names protocol {pin.protocol_version}, but this client "
            f"speaks protocol {PROTOCOL_VERSION}. The package is broken; install "
            "tryll-client again.")
    name = variant or (None if has_zip else _LITE_VARIANT)
    if name is not None and pin.find(name) is None:
        raise _no_variant_error(name)
    return pin


def install_server(
    variant: str | None = None,
    *,
    from_zip: Path | str | None = None,
    base_url: str | None = None,
    accept_licence: bool = False,
    progress: Callable[[int, int], None] | None = None,
) -> InstalledServer:
    """Install the server the pin names into the per-user cache.

    Downloads the zip (or takes *from_zip*), checks its size and SHA-256
    against the pin before anything is unpacked, unpacks it next to the
    target folder and moves it in place. An older install of the same version
    and variant is replaced; a server that runs from it is not (``busy``).
    The downloaded zip and the unpacking folder are deleted when the call
    ends. What an install that was killed left in the cache is deleted by the
    next install or remove of that version.

    Args:
        variant: ``lite`` or ``full``. Default for a download: ``lite``.
            Default with *from_zip*: the pinned variant with the zip's
            SHA-256. macOS has ``lite`` only.
        from_zip: A server zip already on disk (an offline install). It must
            be one of the zips the pin names; nothing is downloaded.
        base_url: Folder URL to download from; replaces the pin's URL and
            ``TRYLL_SERVER_BASE_URL``. Must be ``https``; ``http`` is allowed
            for ``127.0.0.1`` and ``localhost`` only.
        accept_licence: ``True`` records the acceptance of the Tryll licence
            (:func:`accept_licence`). Pass it only after the person has read
            the licence and agreed. Not needed when it is accepted already.
        progress: Called during a download as ``progress(bytes_done,
            bytes_total)``; ``bytes_total`` is 0 when the size is unknown.

    Returns:
        The installed server.

    Raises:
        ServerInstallError: See its ``code``.
        LicenceNotAcceptedError: The licence is not accepted and
            *accept_licence* is false. Nothing was downloaded.
    """
    pin = _check_installable(load_pin(), variant, has_zip=from_zip is not None)
    if accept_licence:
        _store_acceptance()
    elif not is_licence_accepted():
        raise _licence_not_accepted("no server was installed")
    if not _install_lock.acquire(blocking=False):
        raise ServerInstallError("busy", "A server install is already running.")
    try:
        try:
            version_dir = cache_root() / _sanitize_name("version", pin.version)
        except ValueError as ex:
            raise ServerInstallError("extract_failed", str(ex)) from ex
        if from_zip is None:
            pinned = pin.find(variant or _LITE_VARIANT)
            if pinned is None:
                raise _no_variant_error(variant or _LITE_VARIANT)
            overridden = base_url or os.environ.get(_ENV_BASE_URL) or ""
            folder_url = overridden or pin.base_url
            if not folder_url:
                raise ServerInstallError(
                    "no_pin",
                    "This tryll-client has no download location. Install from a zip "
                    "(from_zip, or `tryll-client install --from-zip`).")
            if not folder_url.endswith("/"):
                folder_url += "/"
            # http is for an explicit local override only (tests, the CI smoke).
            allow_loopback_http = bool(overridden) and _is_loopback_http(folder_url)
            _check_download_url(folder_url, allow_loopback_http=allow_loopback_http)

        try:
            # Held for the download too: a second install of this version
            # fails at once and does not fetch the same zip.
            with _VersionLock(version_dir):
                _sweep_leftovers(version_dir)
                if from_zip is not None:
                    return _install_zip(pin, Path(from_zip), variant)

                from urllib.parse import quote
                # In the cache, not in the temp folder: when this process is
                # killed, the next install finds the file and deletes it.
                temp_zip = version_dir / f"{pinned.name}.download-{_temp_suffix()}"
                try:
                    _download_to_file(
                        folder_url + quote(pinned.file, safe=""), temp_zip, pinned.size,
                        allow_loopback_http=allow_loopback_http, progress=progress)
                    return _install_zip(pin, temp_zip, pinned.name)
                finally:
                    _try_delete(temp_zip)
        except OSError as ex:
            raise ServerInstallError(
                "extract_failed",
                f"Could not use the server cache '{version_dir}': {ex}") from ex
    except KeyboardInterrupt:
        raise ServerInstallError("cancelled", "Install cancelled.") from None
    finally:
        _install_lock.release()


def _install_zip(pin: ServerPin, zip_path: Path, expected_variant: str | None) -> InstalledServer:
    """Verify *zip_path* against *pin* and unpack it into the cache.

    With *expected_variant* ``None`` (a zip the person picked) the variant is
    the pinned zip with the same SHA-256.
    """
    if not zip_path.is_file():
        raise ServerInstallError("extract_failed", f"File not found: {zip_path}")
    try:
        size = zip_path.stat().st_size
        sha = _sha256_file(zip_path)
    except OSError as ex:
        raise ServerInstallError("extract_failed", f"Could not read '{zip_path}': {ex}") from ex
    variant = pin.find(expected_variant) if expected_variant else pin.find_by_sha256(sha)
    if (variant is None or variant.sha256.lower() != sha
            or (variant.size > 0 and variant.size != size)):
        raise ServerInstallError(
            "hash_mismatch",
            "The server zip does not match this tryll-client. It was not installed.")

    try:
        dest = variant_dir(pin.version, variant.name)
    except ValueError as ex:
        raise ServerInstallError("extract_failed", str(ex)) from ex
    staging = dest.with_name(f"{dest.name}.partial-{_temp_suffix()}")
    exe_name = _server_exe_name()
    try:
        _extract_safely(zip_path, staging)
        if not (staging / exe_name).is_file():
            raise ServerInstallError("extract_failed", f"The zip has no {exe_name}.")
        _make_server_executables(staging)
        _replace_directory(staging, dest)
    except OSError as ex:
        raise ServerInstallError("extract_failed", str(ex)) from ex
    finally:
        _remove_tree(staging)
    return InstalledServer(exe=dest / exe_name, version=pin.version, variant=variant.name)


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(_CHUNK_BYTES), b""):
            digest.update(chunk)
    return digest.hexdigest()


# ── Download ─────────────────────────────────────────────────────────────────


def _user_agent() -> str:
    return f"TryllPython/{__version__}"


def _redact(url: str) -> str:
    """*url* without its query string: a storage URL carries a signature there."""
    return url.split("?", 1)[0]


def _is_loopback_http(url: str) -> bool:
    from urllib.parse import urlsplit
    parts = urlsplit(url)
    return parts.scheme == "http" and parts.hostname in _LOOPBACK_HOSTS


def _check_download_url(url: str, *, allow_loopback_http: bool) -> None:
    """Refuse a URL that is not https. *allow_loopback_http* also lets
    ``http://127.0.0.1`` and ``http://localhost`` through."""
    from urllib.parse import urlsplit
    scheme = urlsplit(url).scheme
    if scheme == "https" or (allow_loopback_http and _is_loopback_http(url)):
        return
    raise ServerInstallError(
        "network",
        f"Refusing to download from {_redact(url)}: only https is allowed "
        "(http only for a base URL you set to http://127.0.0.1 or http://localhost).")


def _build_opener(url: str, redirects: Any) -> Any:
    """An opener with the given redirect handler. A loopback URL (an explicit
    local override) is never sent through a proxy."""
    import urllib.request
    handlers = [redirects]
    if _is_loopback_http(url):
        handlers.append(urllib.request.ProxyHandler({}))
    return urllib.request.build_opener(*handlers)


def _network_reason(ex: BaseException) -> str:
    reason = getattr(ex, "reason", None)
    return str(reason if reason is not None else ex) or type(ex).__name__


def _download_to_file(
    url: str,
    path: Path,
    expected_size: int,
    *,
    allow_loopback_http: bool,
    progress: Callable[[int, int], None] | None,
) -> None:
    """Download *url* into *path* in 1 MiB chunks.

    Redirects are followed to https only (or to a loopback http URL when
    *allow_loopback_http*). The token of the private path is used for the
    GitHub API lookup and is not sent with this request.
    """
    import http.client
    import urllib.error
    import urllib.request

    class _CheckedRedirects(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
            _check_download_url(newurl, allow_loopback_http=allow_loopback_http)
            return super().redirect_request(req, fp, code, msg, headers, newurl)

    direct = url
    token = os.environ.get(_ENV_TOKEN)
    if token:
        direct = _resolve_private_asset_url(url, token)
    _check_download_url(direct, allow_loopback_http=allow_loopback_http)

    opener = _build_opener(direct, _CheckedRedirects())
    request = urllib.request.Request(direct, headers={"User-Agent": _user_agent()})
    done = 0
    try:
        with opener.open(request, timeout=_READ_TIMEOUT_S) as response, \
                open(path, "wb") as output:
            try:
                total = int(response.headers.get("Content-Length") or 0)
            except ValueError:
                total = 0  # not a number; it only feeds the progress
            total = total or expected_size
            while True:
                chunk = response.read(_CHUNK_BYTES)
                if not chunk:
                    break
                done += len(chunk)
                if 0 < expected_size < done:
                    raise ServerInstallError(
                        "hash_mismatch",
                        "The download is larger than the server zip this tryll-client "
                        "names. It was not installed.")
                output.write(chunk)
                if progress is not None:
                    progress(done, total)
    except urllib.error.HTTPError as ex:
        ex.close()
        raise ServerInstallError("network", f"HTTP {ex.code} for {_redact(url)}") from None
    except (OSError, http.client.HTTPException) as ex:
        # URLError and the socket's TimeoutError are both OSError.
        raise ServerInstallError(
            "network", f"Download failed for {_redact(url)}: {_network_reason(ex)}") from None
    if done < expected_size:
        raise ServerInstallError(
            "network",
            f"The download ended early ({done} of {expected_size} bytes) for {_redact(url)}.")


def _github_api_get(url: str, token: str, accept: str) -> tuple[int, Any, bytes]:
    """One GitHub API request with the token. Redirects are not followed, so
    the token cannot reach another host. Returns ``(status, headers, body)``."""
    import http.client
    import urllib.error
    import urllib.request

    # The one place the token is used: it must never go anywhere else.
    if not url.startswith(_GITHUB_API + "/"):
        raise ServerInstallError("network", f"Refusing to send the token to {_redact(url)}.")

    class _NoRedirects(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: ANN001
            return None

    opener = _build_opener(url, _NoRedirects())
    request = urllib.request.Request(url, headers={
        "User-Agent": _user_agent(),
        "Authorization": f"Bearer {token}",
        "Accept": accept,
    })
    try:
        with opener.open(request, timeout=_GITHUB_API_TIMEOUT_S) as response:
            return response.status, response.headers, response.read(_GITHUB_API_BODY_LIMIT)
    except urllib.error.HTTPError as ex:
        # Every status that is not 2xx arrives here, the asset's 302 included.
        with ex:
            return ex.code, ex.headers, b""
    except (OSError, http.client.HTTPException) as ex:
        raise ServerInstallError("network", f"GitHub API: {_network_reason(ex)}") from None


def _find_asset_id(release_json: bytes, file_name: str) -> int:
    """The id of the asset called *file_name* in a GitHub release JSON, or 0."""
    try:
        release = json.loads(release_json)
    except ValueError:
        return 0
    assets = release.get("assets") if isinstance(release, dict) else None
    for asset in assets if isinstance(assets, list) else []:
        if isinstance(asset, dict) and asset.get("name") == file_name:
            asset_id = asset.get("id")
            if isinstance(asset_id, int) and not isinstance(asset_id, bool):
                return asset_id
    return 0


def _resolve_private_asset_url(url: str, token: str) -> str:
    """The direct URL of a release asset in a private GitHub repository.

    A private repository serves release assets only through the API, with a
    token. The asset is looked up there, and its one redirect is read but not
    followed, so the token is never sent to the storage host the redirect
    names. A URL that is not a GitHub release asset comes back unchanged, and
    no token is sent for it.
    """
    from urllib.parse import quote, unquote, urljoin

    match = _GITHUB_RELEASE_ASSET.match(url)
    if match is None:
        return url
    tag = unquote(match["tag"])
    file_name = unquote(match["file"])
    api_repo = f"{_GITHUB_API}/repos/{match['owner']}/{match['repo']}"

    status, _headers, body = _github_api_get(
        f"{api_repo}/releases/tags/{quote(tag, safe='')}", token, "application/vnd.github+json")
    if status != 200:
        raise ServerInstallError("network", f"GitHub API: HTTP {status} for release {tag}")
    asset_id = _find_asset_id(body, file_name)
    if asset_id <= 0:
        raise ServerInstallError("network", f"Release {tag} has no asset named {file_name}")

    status, headers, _body = _github_api_get(
        f"{api_repo}/releases/assets/{asset_id}", token, "application/octet-stream")
    location = headers.get("Location") if headers is not None else None
    if status in (301, 302) and location:
        return urljoin(_GITHUB_API + "/", location)
    raise ServerInstallError(
        "network", f"GitHub API: expected a redirect for asset {file_name}, got HTTP {status}")


# ── Verify and extract ───────────────────────────────────────────────────────


def _escape_error(name: str) -> ServerInstallError:
    return ServerInstallError(
        "extract_failed", f"zip entry escapes the install folder: {name}")


def _safe_member_parts(name: str) -> tuple[str, ...]:
    """The path segments of zip entry *name* under the install folder; empty
    for an entry to skip (an empty name, ``./``).

    A backslash counts as a separator. Refused: an absolute path, a colon (a
    drive letter, an NTFS stream), any ``..``, a control character, a segment
    of dots and spaces only (Windows drops them, so it would name the parent
    or the folder itself) and a Windows device name.

    Raises:
        ServerInstallError: ``extract_failed`` for a refused entry.
    """
    normalized = name.replace("\\", "/")
    if not normalized:
        return ()
    if normalized.startswith("/") or ":" in normalized:
        raise _escape_error(name)
    if any(ord(char) < 32 for char in normalized):
        raise _escape_error(name)
    parts: list[str] = []
    for segment in normalized.split("/"):
        if segment in ("", "."):
            continue
        if segment == ".." or not segment.rstrip(". "):
            raise _escape_error(name)
        if segment.split(".", 1)[0].rstrip(" ").upper() in _WINDOWS_RESERVED_NAMES:
            raise _escape_error(name)
        parts.append(segment)
    if not parts and not normalized.endswith("/"):
        raise _escape_error(name)
    return tuple(parts)


def _extract_safely(zip_path: Path, dest_dir: Path) -> None:
    """Unpack *zip_path* into the new folder *dest_dir*, and nowhere else.

    Every entry is checked before anything is written: one that would land
    outside *dest_dir* (a "zip slip"), a symbolic link or another special
    file fails the whole install.

    Raises:
        ServerInstallError: ``extract_failed``.
    """
    import zipfile
    import zlib

    root = Path(os.path.abspath(dest_dir))
    try:
        with zipfile.ZipFile(zip_path) as archive:
            plan: list[tuple[zipfile.ZipInfo, Path, bool]] = []
            for info in archive.infolist():
                # orig_filename is the name as stored; zipfile rewrites filename.
                name = getattr(info, "orig_filename", None) or info.filename
                kind = stat.S_IFMT(info.external_attr >> 16)
                if kind not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise ServerInstallError(
                        "extract_failed",
                        f"zip entry is a link or a special file: {name}")
                parts = _safe_member_parts(name)
                if not parts:
                    continue
                target = root.joinpath(*parts)
                if os.path.commonpath([root, os.path.abspath(target)]) != str(root):
                    raise _escape_error(name)
                plan.append((info, target, name.replace("\\", "/").endswith("/")))

            # Not exist_ok: the staging folder is new, so nothing in it is a
            # link that an entry could be written through.
            root.mkdir(parents=True)
            for info, target, is_dir in plan:
                if is_dir:
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                target.parent.mkdir(parents=True, exist_ok=True)
                # "x": two entries with one name are refused, not overwritten.
                with archive.open(info) as source, open(target, "xb") as output:
                    shutil.copyfileobj(source, output, _CHUNK_BYTES)
    except ServerInstallError:
        raise
    except (zipfile.BadZipFile, zlib.error, EOFError, RuntimeError,
            NotImplementedError, ValueError, OSError) as ex:
        raise ServerInstallError(
            "extract_failed", f"The zip could not be unpacked: {ex}") from ex


def _make_server_executables(folder: Path) -> None:
    """macOS: mark the server executables 0755 again. No-op on Windows."""
    if sys.platform == "win32":
        return
    for name in _POSIX_EXECUTABLES:
        path = folder / name
        if path.is_file():
            os.chmod(path, 0o755)


def _temp_suffix() -> str:
    """The end of a temporary name of this client (see ``_OWN_LEFTOVER``)."""
    return "py" + secrets.token_hex(3)


def _windows_process_images() -> list[str]:
    """The executable path of every process that may be looked at (Windows).

    Raises:
        OSError, AttributeError: The process list cannot be read.
    """
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]
    enum_processes = kernel32.K32EnumProcesses
    enum_processes.argtypes = [
        ctypes.POINTER(wintypes.DWORD), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    enum_processes.restype = wintypes.BOOL
    open_process = kernel32.OpenProcess
    open_process.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    open_process.restype = wintypes.HANDLE
    query_image_name = kernel32.QueryFullProcessImageNameW
    query_image_name.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    query_image_name.restype = wintypes.BOOL
    close_handle = kernel32.CloseHandle
    close_handle.argtypes = [wintypes.HANDLE]
    close_handle.restype = wintypes.BOOL

    capacity = 4096
    while True:
        ids = (wintypes.DWORD * capacity)()
        used = wintypes.DWORD()
        if not enum_processes(ids, ctypes.sizeof(ids), ctypes.byref(used)):
            raise OSError("EnumProcesses failed")
        count = used.value // ctypes.sizeof(wintypes.DWORD)
        if count < capacity:
            break
        capacity *= 4  # the list was cut off

    images: list[str] = []
    name = ctypes.create_unicode_buffer(32768)
    for index in range(count):
        # PROCESS_QUERY_LIMITED_INFORMATION; refused for a few system processes.
        handle = open_process(0x1000, False, ids[index])
        if not handle:
            continue
        try:
            size = wintypes.DWORD(len(name))
            if query_image_name(handle, 0, name, ctypes.byref(size)):
                images.append(name.value)
        finally:
            close_handle(handle)
    return images


def _posix_process_images() -> list[str]:
    """The executable path of every process, as ``ps`` prints it (macOS
    prints the full path).

    Raises:
        OSError, subprocess.SubprocessError: ``ps`` cannot be run.
    """
    import subprocess
    listing = subprocess.run(
        ["ps", "-axww", "-o", "comm="],
        capture_output=True, text=True, timeout=10, check=False).stdout
    return [line.strip() for line in listing.splitlines() if line.strip().startswith("/")]


def _running_server_in(folder: Path) -> Path | None:
    """The server executable in *folder* that a process runs right now, or
    ``None`` (also when that cannot be found out).

    The rename of the folder does not tell: Windows refuses it only while a
    process has a handle in the folder (its working directory), and macOS
    never does. Asking for write access to the executable does not tell
    either: a virus scanner that reads the file is refused the same way. So
    the list of running processes is read.
    """
    import subprocess
    names = _WINDOWS_EXECUTABLES if os.name == "nt" else _POSIX_EXECUTABLES
    try:
        installed = [folder / name for name in names if (folder / name).is_file()]
        if not installed:
            return None
        images = _windows_process_images() if os.name == "nt" else _posix_process_images()
    except (OSError, AttributeError, ValueError, subprocess.SubprocessError):
        return None
    wanted = {os.path.normcase(name) for name in names}
    for image in images:
        if os.path.normcase(os.path.basename(image)) not in wanted:
            continue
        for exe in installed:
            try:
                if os.path.samefile(image, exe):
                    return exe
            except OSError:
                continue
    return None


def _move_aside(folder: Path) -> Path:
    """Rename the installed *folder* to a ``<folder>.old-`` name.

    Raises:
        ServerInstallError: ``busy``. A server runs from the folder, or the
            rename fails (Windows refuses it while a process has the folder
            as its working directory).
    """
    running = _running_server_in(folder)
    if running is not None:
        raise ServerInstallError(
            "busy",
            f"The Tryll server '{running}' is running. Stop the Tryll server "
            "and try again.")
    aside = folder.with_name(f"{folder.name}.old-{_temp_suffix()}")
    try:
        os.rename(folder, aside)
    except OSError as ex:
        raise ServerInstallError(
            "busy",
            f"Could not replace the server in '{folder}' ({ex}). Stop the Tryll "
            "server that runs from it and try again.") from ex
    return aside


# A virus scanner can hold the files it has just seen written for a moment,
# and Windows then refuses to rename their folder.
_MOVE_IN_ATTEMPTS = 5
_MOVE_IN_RETRY_S = 0.3


def _replace_directory(staging: Path, dest: Path) -> None:
    """Swap *staging* in as *dest*. An existing *dest* is moved aside first
    and deleted when the new folder is in place; it is put back when not,
    also when Ctrl+C ends the wait for another try."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    aside = _move_aside(dest) if os.path.lexists(dest) else None
    try:
        for attempt in range(1, _MOVE_IN_ATTEMPTS + 1):
            try:
                os.rename(staging, dest)
                break
            except PermissionError:
                if attempt == _MOVE_IN_ATTEMPTS:
                    raise
                time.sleep(_MOVE_IN_RETRY_S * attempt)
            except OSError as ex:
                if not (isinstance(ex, FileExistsError)
                        or ex.errno in (errno.ENOTEMPTY, errno.EEXIST)):
                    raise
                # A plugin does not take this client's lock, so its install
                # can put a server there in the same moment.
                raise ServerInstallError(
                    "busy",
                    f"Another program put a server in '{dest}' at the same moment. "
                    "Run `tryll-client where` to see it, or install again.") from ex
    except BaseException:
        # KeyboardInterrupt too: a cancelled reinstall keeps the old server.
        if aside is not None:
            try:
                os.rename(aside, dest)
            except OSError:
                pass  # the old install stays in the .old- folder
        raise
    if aside is not None:
        _remove_tree(aside)


def _is_link(path: Path) -> bool:
    is_junction = getattr(os.path, "isjunction", None)  # Python 3.12
    return os.path.islink(path) or bool(is_junction and is_junction(path))


def _remove_tree(path: Path) -> None:
    """Delete *path* with everything in it (best effort). A folder link is
    removed as a link; the folder it points to keeps its files."""
    if not os.path.lexists(path):
        return
    if _is_link(path):
        for unlink in (os.unlink, os.rmdir):
            try:
                unlink(path)
                return
            except OSError:
                continue
        return

    def _retry_writable(function, failed_path, _error):  # noqa: ANN001
        # A read-only file stops rmtree on Windows.
        try:
            os.chmod(failed_path, stat.S_IWRITE | stat.S_IREAD)
            function(failed_path)
        except OSError:
            pass

    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_retry_writable)
    else:
        shutil.rmtree(path, onerror=_retry_writable)


def _try_delete(path: Path) -> None:
    try:
        os.unlink(path)
    except OSError:
        pass  # already gone, or a temp file the OS cleans up


# ── The lock of a version folder, and what a killed install left ─────────────


class _VersionLock:
    """Holds ``<version folder>/.install.lock`` locked while an install or a
    remove works in that folder, so two ``tryll-client`` processes (or
    threads) never do it at the same time. It does not wait.

    The plugins do not take it. The lock file is deleted at the end, and so
    is the folder when this lock created it and nothing was installed.

    Raises:
        ServerInstallError: ``busy`` when the lock is held.
        OSError: The folder or the lock file cannot be created.
    """

    def __init__(self, version_dir: Path) -> None:
        self._dir = version_dir
        self._path = version_dir / _LOCK_FILE_NAME
        self._fd = -1
        self._created_dir = False

    def _busy(self) -> ServerInstallError:
        return ServerInstallError(
            "busy",
            f"Another install or remove of the Tryll server works in '{self._dir}'. "
            "Wait until it has ended and try again.")

    def __enter__(self) -> "_VersionLock":
        self._created_dir = not self._dir.exists()
        for attempt in range(1, _LOCK_ATTEMPTS + 1):
            try:
                self._dir.mkdir(parents=True, exist_ok=True)
                fd = os.open(self._path, os.O_RDWR | os.O_CREAT, 0o644)
            except (PermissionError, FileNotFoundError):
                # The last holder is deleting its lock file (Windows) or the
                # folder it created right now.
                if attempt == _LOCK_ATTEMPTS:
                    raise
                time.sleep(0.05)
                continue
            try:
                if os.name == "nt":
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                else:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                os.close(fd)
                raise self._busy() from None
            if os.name == "nt":
                # Windows does not delete an open file: this is the lock file.
                self._fd = fd
                return self
            # Elsewhere the last holder deleted its file at the end, perhaps
            # after this process opened it. The lock counts only on the file
            # the name leads to now.
            try:
                current = os.path.samestat(os.fstat(fd), os.stat(self._path))
            except OSError:
                current = False
            if current:
                self._fd = fd
                return self
            os.close(fd)
        raise self._busy()

    def __exit__(self, *_exc_info: object) -> None:
        if os.name == "nt":
            try:
                msvcrt.locking(self._fd, msvcrt.LK_UNLCK, 1)
            except OSError:
                pass  # closing the file unlocks it too
            os.close(self._fd)
            _try_delete(self._path)
        else:
            # Deleted while it is still locked; see __enter__.
            _try_delete(self._path)
            os.close(self._fd)
        self._fd = -1
        if self._created_dir:
            try:
                self._dir.rmdir()  # only when nothing was installed into it
            except OSError:
                pass


def _is_older_than(path: Path, seconds: float) -> bool:
    try:
        return time.time() - os.lstat(path).st_mtime > seconds
    except OSError:
        return False


def _sweep_leftovers(version_dir: Path, variants: tuple[str, ...] | None = None) -> bool:
    """Delete what an install that was killed left in *version_dir*: staging
    and ``.old-`` folders and downloaded zips, of *variants* (default: all).
    Call it with the folder's :class:`_VersionLock` held.

    A plugin's install may be running, without the lock; a folder with a
    plugin's name is deleted only when it is older than an hour.

    Returns:
        True when something was deleted.
    """
    try:
        children = sorted(version_dir.iterdir())
    except OSError:
        return False
    swept = False
    for child in children:
        own = _OWN_LEFTOVER.match(child.name)
        leftover = own or _PLUGIN_LEFTOVER.match(child.name)
        if leftover is None or (variants is not None and leftover["variant"] not in variants):
            continue
        if own is None and not _is_older_than(child, _PLUGIN_LEFTOVER_AGE_S):
            continue
        if _is_link(child) or child.is_dir():
            _remove_tree(child)
        else:
            _try_delete(child)
        swept = True
    return swept


# ── Remove ───────────────────────────────────────────────────────────────────


def remove_server(
    version: str | None = None,
    variant: str | None = None,
    *,
    all_versions: bool = False,
) -> list[Path]:
    """Delete installed servers from the cache.

    The plugins share the cache, so the default removes only the server of
    the version this client pins. Only folders that hold a server executable
    are deleted, with what an install that was killed left next to them. A
    leftover that a plugin's install may still be working in (its staging
    folder, less than an hour old) stays.

    Args:
        version: Server version. Default: the version the pin names.
        variant: ``full`` or ``lite``. Default: both.
        all_versions: Remove every version in the cache; *version* is
            ignored. A Unity, Unreal or Godot project that uses one of them
            must install it again.

    Returns:
        The folders that were deleted; empty when nothing was installed.

    Raises:
        ServerInstallError: ``no_pin`` when no version is given and this
            install has no pin; ``busy`` when a server runs from a folder,
            or another install or remove works in it.
        ValueError: *version* or *variant* is not usable as a folder name.
        OSError: The cache folder cannot be written.
    """
    root = cache_root()
    if variant is not None:
        _sanitize_name("variant", variant)
    if all_versions:
        version_dirs = sorted(p for p in root.iterdir() if p.is_dir()) if root.is_dir() else []
    else:
        if version is None:
            pin = load_pin()
            if pin is None:
                raise _no_pin_error()
            version = pin.version
        version_dirs = [root / _sanitize_name("version", version)]
    variants = (variant,) if variant else _VARIANTS_BY_PREFERENCE

    def _holds_a_server(folder: Path) -> bool:
        return any((folder / exe).is_file() for exe in (_WINDOWS_EXE_NAME, _POSIX_EXE_NAME))

    def _has_leftovers(version_dir: Path) -> bool:
        for child in version_dir.iterdir():
            leftover = _OWN_LEFTOVER.match(child.name) or _PLUGIN_LEFTOVER.match(child.name)
            if leftover is not None and leftover["variant"] in variants:
                return True
        return False

    removed: list[Path] = []
    for version_dir in version_dirs:
        if not version_dir.is_dir() or _is_link(version_dir):
            continue
        # A folder with nothing of ours in it is not touched, not even locked.
        if not (any(_holds_a_server(version_dir / name) for name in variants)
                or _has_leftovers(version_dir)):
            continue
        touched = False
        with _VersionLock(version_dir):
            for name in variants:
                target = version_dir / name
                if not _holds_a_server(target):
                    continue
                _remove_tree(_move_aside(target))
                removed.append(target)
                touched = True
            touched = _sweep_leftovers(version_dir, variants) or touched
        if touched:
            try:
                version_dir.rmdir()  # only when it is empty now
            except OSError:
                pass
    return removed
