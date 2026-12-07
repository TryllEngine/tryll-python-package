"""cli — the ``tryll-client`` command (also ``python -m tryll_client``).

It installs, finds and removes the Tryll server this client starts, through
:mod:`tryll_client.server_install`::

    tryll-client install [--variant lite|full] [--from-zip PATH]
                         [--base-url URL] [--accept-licence]
    tryll-client where
    tryll-client remove [--variant lite|full] [--all-versions]
    tryll-client licence [--accept]

``install`` asks before it downloads: the server is under the Tryll licence,
and telemetry is part of it. Without a terminal it needs ``--accept-licence``.

Exit codes:

* ``0``: done. For ``where``: a server would be started.
* ``1``: failed (download, verification, unpacking, a server runs from the
  folder, another install works in it). For ``where``: no server would be
  started.
* ``2``: wrong arguments, or the licence was not accepted.
* ``3``: not possible in this install or on this machine: no server pin (a
  source checkout), no licence file, no server build for the platform.
* ``130``: cancelled with Ctrl+C.

Only :func:`main` is public.
"""

from __future__ import annotations

import argparse
import os
import sys
from typing import Sequence, TextIO

from tryll_client import server_install
from tryll_client._version import __version__
from tryll_client.protocol import PROTOCOL_VERSION
from tryll_client.server_install import LicenceNotAcceptedError, ServerInstallError

__all__ = ["main"]

_EXIT_OK = 0
_EXIT_FAILED = 1
_EXIT_USAGE = 2
_EXIT_UNAVAILABLE = 3
_EXIT_CANCELLED = 130

# ServerInstallError.code -> exit code; every other code is _EXIT_FAILED.
_EXIT_BY_ERROR_CODE = {
    "no_pin": _EXIT_UNAVAILABLE,
    "no_licence": _EXIT_UNAVAILABLE,
    "unsupported_platform": _EXIT_UNAVAILABLE,
    "protocol_mismatch": _EXIT_UNAVAILABLE,
    "cancelled": _EXIT_CANCELLED,
}

_EXIT_CODES_HELP = """\
exit codes:
  0    done ('where': a server would be started)
  1    failed: download, verification, unpacking, a server runs from the
       folder, or another install works in it ('where': no server would be
       started)
  2    wrong arguments, or the licence was not accepted
  3    not possible here: no server pin in this install (a source checkout),
       no licence file, or no server build for this platform
  130  cancelled with Ctrl+C
"""


def _error(message: str) -> None:
    print(f"tryll-client: {message}", file=sys.stderr)


def _megabytes(size: int) -> str:
    return f"{size / (1 << 20):.0f} MB"


class _Progress:
    """Download progress on *stream*: one updating line on a terminal, one
    line for every 10 percent elsewhere (a CI log)."""

    def __init__(self, stream: TextIO) -> None:
        self._stream = stream
        self._terminal = bool(getattr(stream, "isatty", lambda: False)())
        self._last = -1
        self._open_line = False

    def __call__(self, done: int, total: int) -> None:
        if total <= 0:
            return
        percent = min(100, done * 100 // total)
        if self._terminal:
            if percent == self._last:
                return
            self._stream.write(
                f"\r  {percent:3d}%  {_megabytes(done)} of {_megabytes(total)}")
            self._open_line = True
        else:
            if percent // 10 == self._last // 10 and self._last >= 0:
                return
            self._stream.write(f"  {percent:3d}%\n")
        self._stream.flush()
        self._last = percent

    def finish(self) -> None:
        if self._open_line:
            self._stream.write("\n")
            self._stream.flush()
            self._open_line = False


def _stdin_is_terminal() -> bool:
    return sys.stdin is not None and sys.stdin.isatty()


def _ask_for_the_licence() -> bool:
    """Show where the licence is and ask ``[y/N]``. False without a terminal."""
    path = server_install.licence_path()
    print("The Tryll server is under the Tryll licence. Telemetry is part of it.")
    print(f"  Licence: {path}")
    print(f"  Online:  {server_install._LICENCE_URL}")
    no_terminal = (
        "the licence is not accepted and there is no terminal to ask on. "
        "Read it, then run the command again with --accept-licence.")
    if not _stdin_is_terminal():
        _error(no_terminal)
        return False
    try:
        answer = input("Do you accept the licence? [y/N] ")
    except EOFError:
        # Windows reports the NUL device as a terminal; reading it ends here.
        print()
        _error(no_terminal)
        return False
    if answer.strip().lower() in ("y", "yes"):
        return True
    _error("the licence was not accepted. Nothing was installed.")
    return False


def _cmd_install(args: argparse.Namespace) -> int:
    # The checks that need no answer come before the question.
    pin = server_install._check_installable(
        server_install.load_pin(), args.variant, has_zip=args.from_zip is not None)
    accept = bool(args.accept_licence)
    if not accept and not server_install.is_licence_accepted():
        if server_install.licence_path() is None:
            raise ServerInstallError(
                "no_licence", "This tryll-client has no licence file; it cannot install a server.")
        if not _ask_for_the_licence():
            return _EXIT_USAGE
        accept = True

    if args.from_zip is not None:
        print(f"Installing the Tryll server {pin.version} from {args.from_zip} ...")
    else:
        name = args.variant or server_install._LITE_VARIANT
        pinned = pin.find(name)
        if pinned is not None:  # else install_server says what is missing
            size = f", {_megabytes(pinned.size)}" if pinned.size >= (1 << 20) else ""
            print(f"Downloading the Tryll server {pin.version} ({name}{size}) ...")
    progress = _Progress(sys.stderr)
    try:
        installed = server_install.install_server(
            args.variant, from_zip=args.from_zip, base_url=args.base_url,
            accept_licence=accept, progress=progress)
    finally:
        progress.finish()
    print(f"Installed the Tryll server {installed.version} ({installed.variant}):")
    print(f"  {installed.exe}")
    print("TryllClient.run_and_connect() and ManagedServer.start() start it "
          "when no exe= is given.")
    return _EXIT_OK


def _cmd_where(_args: argparse.Namespace) -> int:
    pin = server_install.load_pin()
    print(f"tryll-client {__version__} (protocol {PROTOCOL_VERSION})")
    if pin is None:
        print("Server pin:  none. A source checkout names no server build.")
    else:
        variants = ", ".join(f"{v.name} ({v.platform})" for v in pin.variants)
        print(f"Server pin:  {pin.version}: {variants}")
    print(f"Cache:       {server_install.cache_root()}")
    if pin is not None:
        installed = [
            found for name in server_install._VARIANTS_BY_PREFERENCE
            if (found := server_install.find_installed_server(pin.version, name)) is not None
        ]
        for found in installed:
            print(f"Installed:   {found.exe} ({found.variant})")
        if not installed and server_install._no_server_here(pin) is not None:
            # The reason is the error below.
            print(f"Installed:   no server {pin.version}, and none can be "
                  "installed on this machine.")
        elif not installed:
            print(f"Installed:   no server {pin.version}. Run `tryll-client install`.")
    from_env = os.environ.get(server_install._ENV_SERVER_EXE)
    if from_env:
        print(f"{server_install._ENV_SERVER_EXE}: {from_env}")
    if server_install.licence_path() is None:
        print("Licence:     no licence file in this install")
    else:
        accepted = "accepted" if server_install.is_licence_accepted() else "not accepted"
        print(f"Licence:     {accepted}")
    try:
        exe = server_install.resolve_server_exe()
    except (FileNotFoundError, LicenceNotAcceptedError) as ex:
        print("Starts:      nothing.")
        _error(str(ex))
        return _EXIT_FAILED
    print(f"Starts:      {exe}")
    return _EXIT_OK


def _cmd_remove(args: argparse.Namespace) -> int:
    removed = server_install.remove_server(
        variant=args.variant, all_versions=args.all_versions)
    for folder in removed:
        print(f"Removed {folder}")
    if not removed:
        print(f"Nothing to remove in {server_install.cache_root()}.")
    return _EXIT_OK


def _cmd_licence(args: argparse.Namespace) -> int:
    path = server_install.licence_path()
    if path is None:
        raise ServerInstallError(
            "no_licence",
            "This tryll-client has no licence file (a source checkout has none). "
            f"The licence is at {server_install._LICENCE_URL}")
    if args.accept:
        server_install.accept_licence()
    accepted = server_install.is_licence_accepted()
    print(f"Licence:  {path}")
    print(f"Online:   {server_install._LICENCE_URL}")
    print(f"Version:  {server_install.licence_version()}")
    print(f"Accepted: {'yes' if accepted else 'no'} ({server_install._acceptance_path()})")
    if not accepted:
        print("Read it. To accept it, run: tryll-client licence --accept")
    return _EXIT_OK


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tryll-client",
        description="Install, find and remove the Tryll server that tryll_client starts.",
        epilog=_EXIT_CODES_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"tryll-client {__version__}")
    commands = parser.add_subparsers(dest="command", metavar="<command>")
    variant_choices = [server_install._LITE_VARIANT, server_install._FULL_VARIANT]

    install = commands.add_parser(
        "install",
        help="download the server this client needs into the per-user cache",
        description="Download the server this client names, check its size and SHA-256, "
                    "and unpack it into the per-user cache. Asks for the Tryll licence first.",
        epilog=_EXIT_CODES_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    install.add_argument(
        "--variant", choices=variant_choices,
        help="lite (CPU + Vulkan; on macOS CPU + Metal) or full (adds CUDA, Windows "
             "only). Default: lite; with --from-zip, the variant the zip is.")
    install.add_argument(
        "--from-zip", metavar="PATH",
        help="install from a server zip on disk, without a download (offline). "
             "It must be the zip this client names.")
    install.add_argument(
        "--base-url", metavar="URL",
        help="folder URL to download from (a mirror). https only; http is "
             "allowed for 127.0.0.1 and localhost.")
    install.add_argument(
        "--accept-licence", "--accept-license", action="store_true", dest="accept_licence",
        help="accept the Tryll licence without the question. Needed when "
             "there is no terminal.")
    install.set_defaults(handler=_cmd_install)

    where = commands.add_parser(
        "where",
        help="show which server would be started, and where the cache is",
        description="Show the server pin, the cache, the installed servers and the "
                    "executable that run_and_connect() would start.",
        epilog=_EXIT_CODES_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    where.set_defaults(handler=_cmd_where)

    remove = commands.add_parser(
        "remove",
        help="delete the installed server from the per-user cache",
        description="Delete the installed server of the version this client names. "
                    "The cache is shared with the Unity, Unreal and Godot plugins.",
        epilog=_EXIT_CODES_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    remove.add_argument("--variant", choices=variant_choices,
                        help="remove this variant only. Default: both.")
    remove.add_argument(
        "--all-versions", action="store_true",
        help="remove the servers of every version, also the ones a Unity, "
             "Unreal or Godot project installed.")
    remove.set_defaults(handler=_cmd_remove)

    licence = commands.add_parser(
        "licence", aliases=["license"],
        help="show the Tryll licence, its version and whether it is accepted",
        description="Show the path of the Tryll licence, the version (a hash of the "
                    "text) and whether it is accepted on this machine.",
        epilog=_EXIT_CODES_HELP,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    licence.add_argument("--accept", action="store_true",
                         help="accept the licence, after reading it.")
    licence.set_defaults(handler=_cmd_licence)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the ``tryll-client`` command line.

    Args:
        argv: The arguments without the program name. Default: ``sys.argv[1:]``.

    Returns:
        The exit code (see the module docstring). Wrong arguments end in
        ``SystemExit(2)``, as argparse does.
    """
    for stream in (sys.stdout, sys.stderr):
        # A path with a character the console cannot encode must not end
        # the command with a traceback.
        try:
            stream.reconfigure(errors="backslashreplace")  # type: ignore[union-attr]
        except (AttributeError, ValueError, OSError):
            pass
    parser = _build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help(sys.stderr)
        return _EXIT_USAGE
    try:
        return handler(args)
    except LicenceNotAcceptedError as ex:
        _error(str(ex))
        return _EXIT_USAGE
    except ServerInstallError as ex:
        _error(f"{ex} [{ex.code}]")
        return _EXIT_BY_ERROR_CODE.get(ex.code, _EXIT_FAILED)
    except KeyboardInterrupt:
        _error("cancelled.")
        return _EXIT_CANCELLED
    except (OSError, ValueError) as ex:
        _error(str(ex))
        return _EXIT_FAILED
