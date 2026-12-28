"""Safety checks independent of the GUI. Never execute a selected binary to identify it."""
import json
import os
from pathlib import Path
import subprocess
import sys

VERSION = "1.1.0"
CLI_NAME = "windscribe-cli.exe"
APP_NAME = "Windscribe.exe"


class InstallationError(ValueError):
    pass


def verify_publisher(path):
    """Use Windows Authenticode, failing closed on errors or unknown publishers."""
    if sys.platform != "win32":
        raise InstallationError("Windscribe control currently requires Windows.")
    powershell = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    script = r"""
$ErrorActionPreference = 'Stop'
$sig = Get-AuthenticodeSignature -LiteralPath $env:ARM_VERIFY_FILE
if ($sig.Status -ne 'Valid' -or $null -eq $sig.SignerCertificate) { exit 1 }
$publisher = $sig.SignerCertificate.GetNameInfo([System.Security.Cryptography.X509Certificates.X509NameType]::SimpleName, $false)
if ($publisher -notin @('Windscribe Limited', 'Windscribe Inc.')) { exit 2 }
exit 0
"""
    env = os.environ.copy()
    env["ARM_VERIFY_FILE"] = str(path)
    try:
        result = subprocess.run(
            [str(powershell), "-NoProfile", "-NonInteractive", "-Command", script],
            env=env, capture_output=True, timeout=30,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise InstallationError("Unable to verify the Windscribe publisher.") from exc
    if result.returncode:
        raise InstallationError("Select an official, validly signed Windscribe installation.")


def validate_installation(selected, verifier=None):
    if sys.platform != "win32":
        raise InstallationError("Windscribe control currently requires Windows.")
    verifier = verifier or verify_publisher
    path = Path(selected).expanduser()
    if path.is_file():
        if path.name.lower() != CLI_NAME.lower():
            raise InstallationError(f"Select {CLI_NAME}, not another file.")
        path = path.parent
    try:
        folder = path.resolve(strict=True)
        cli, app = folder / CLI_NAME, folder / APP_NAME
        for binary in (cli, app):
            if not binary.is_file() or binary.is_symlink():
                raise InstallationError(f"Missing or linked file: {binary.name}")
            verifier(binary)
    except OSError as exc:
        raise InstallationError("The Windscribe installation is unavailable.") from exc
    return folder


def installation_candidates():
    if sys.platform != "win32":
        return []
    import winreg
    candidates = []
    for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                                0, winreg.KEY_READ | view) as root:
                for index in range(winreg.QueryInfoKey(root)[0]):
                    try:
                        with winreg.OpenKey(root, winreg.EnumKey(root, index)) as key:
                            name = winreg.QueryValueEx(key, "DisplayName")[0]
                            if name == "Windscribe":
                                candidates.append(Path(winreg.QueryValueEx(key, "InstallLocation")[0]))
                    except OSError:
                        continue
        except OSError:
            continue
    for key in ("ProgramW6432", "ProgramFiles", "ProgramFiles(x86)"):
        if os.environ.get(key):
            candidates.append(Path(os.environ[key]) / "Windscribe")
    return list(dict.fromkeys(candidates))


def discover_installation(saved=None):
    for candidate in ([saved] if saved else []) + installation_candidates():
        try:
            return validate_installation(candidate)
        except InstallationError:
            continue
    raise InstallationError("Install the official Windscribe desktop app, then select its signed CLI file.")


def sanitize_data(data):
    """Passwords are session-only. Bound and validate untrusted local JSON."""
    if not isinstance(data, dict):
        return {"accounts": []}
    accounts = data.get("accounts", [])
    if not isinstance(accounts, list):
        accounts = []
    return {
        "cli_folder": data.get("cli_folder", "") if isinstance(data.get("cli_folder", ""), str) else "",
        "accounts": [
            {key: row.get(key, "")[:1024] if isinstance(row.get(key, ""), str) else ""
             for key in ("user", "email")}
            for row in accounts[:100] if isinstance(row, dict)
        ],
    }


def save_config(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as handle:
        json.dump(sanitize_data(data), handle, indent=2)
    temporary.replace(path)


def config_path():
    if sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
    elif sys.platform == "darwin":
        root = Path.home() / "Library/Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return root / "ARM" / "arm_data.json"
