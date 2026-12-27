"""Read the studio's API keys from the macOS Keychain.

Keys never live in the repo, a log, a chat or an environment variable. Each key
is a generic-password item in the login Keychain, stored once by hand with the
`security` command (docs/GENVIDEO.md, "Store the keys"). This module reads an
item with `/usr/bin/security find-generic-password -s <service> -w` and keeps
the value in memory only. Every value it hands out is also given to the
redactor, so it is masked if it ever reaches a message or a file.
"""
from __future__ import annotations

import subprocess
import sys
from dataclasses import dataclass
from typing import Callable, Mapping

from .redact import Redactor

SECURITY = "/usr/bin/security"
GUIDE = "docs/GENVIDEO.md, section 'Store the keys'"


@dataclass(frozen=True)
class KeyItem:
    name: str  # short name used in messages
    service: str  # Keychain service name
    label: str  # what it is, for people


GEMINI = KeyItem("gemini", "content-studio.gemini-api-key", "Gemini API key (Nano Banana)")
KLING_ACCESS = KeyItem("kling-access", "content-studio.kling-access-key", "Kling access key")
KLING_SECRET = KeyItem("kling-secret", "content-studio.kling-secret-key", "Kling secret key")
ALL_KEYS = (GEMINI, KLING_ACCESS, KLING_SECRET)


class KeyMissing(RuntimeError):
    """A key could not be read. The message never contains a key."""


Runner = Callable[[list], "subprocess.CompletedProcess[str]"]


def _run(cmd: list) -> "subprocess.CompletedProcess[str]":
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60, check=False)


class KeychainStore:
    """Reads keys with the macOS `security` tool, once per run."""

    def __init__(self, redactor: Redactor, runner: Runner | None = None, platform: str | None = None):
        self._redactor = redactor
        self._runner = runner or _run
        self._platform = platform or sys.platform
        self._cache: dict[str, str] = {}

    def _require_mac(self, item: KeyItem) -> None:
        if self._platform != "darwin":
            raise KeyMissing(
                f"{item.label}: the macOS Keychain is only on a Mac. Live runs need the Mac; "
                "use --fake anywhere else."
            )

    def has(self, item: KeyItem) -> bool:
        """True when the item exists. Reads only its attributes, never the key."""
        self._require_mac(item)
        proc = self._runner([SECURITY, "find-generic-password", "-s", item.service])
        return proc.returncode == 0

    def get(self, item: KeyItem) -> str:
        if item.service in self._cache:
            return self._cache[item.service]
        self._require_mac(item)
        proc = self._runner([SECURITY, "find-generic-password", "-s", item.service, "-w"])
        if proc.returncode != 0:
            raise KeyMissing(
                f"{item.label} is not in the Keychain (service '{item.service}'). "
                f"Store it by hand with the steps in {GUIDE}."
            )
        value = (proc.stdout or "").strip()
        if not value:
            raise KeyMissing(f"{item.label} in the Keychain is empty. Store it again: {GUIDE}.")
        self._redactor.add(value)
        self._cache[item.service] = value
        return value


class StaticKeyStore:
    """Fixed keys for --fake runs and tests. Never holds a real key."""

    def __init__(self, redactor: Redactor, values: Mapping[str, str]):
        self._redactor = redactor
        self._values = dict(values)

    def has(self, item: KeyItem) -> bool:
        return bool(self._values.get(item.service))

    def get(self, item: KeyItem) -> str:
        value = self._values.get(item.service)
        if not value:
            raise KeyMissing(f"{item.label} is missing from the fake key store.")
        self._redactor.add(value)
        return value


FAKE_KEY_VALUES = {
    GEMINI.service: "fake-gemini-key-for-dry-runs",
    KLING_ACCESS.service: "fake-kling-access-for-dry-runs",
    KLING_SECRET.service: "fake-kling-secret-for-dry-runs",
}
