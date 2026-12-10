"""Append-only audit records and a separately keyed checkpoint."""
import hmac
import json
import os
import secrets
from pathlib import Path
from threading import Lock
from time import sleep

from verify_chain import GENESIS, digest, verify

FIELDS = ("case_id", "time", "actor", "action", "evidence", "policy_rule", "policy_version",
          "model_version", "prompt_version", "stage", "confidence", "outcome")


class AuditLog:
    def __init__(self, path="audit.jsonl", security_dir=None):
        self.path = Path(path)
        self.security_dir = Path(security_dir or self.path.parent / "audit_private")
        self.checkpoint = self.security_dir / (self.path.name + ".checkpoint")
        self.key_file = self.security_dir / (self.path.name + ".key")
        self.lock = Lock()
        self.key = None
        self.count = 0
        self.head = GENESIS
        self.failed = False
        try:
            self.security_dir.mkdir(mode=0o700 if os.name != "nt" else 0o777, parents=True, exist_ok=True)
            if not self.key_file.exists():
                with os.fdopen(os.open(self.key_file, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb") as f:
                    f.write(secrets.token_bytes(32))
            self.key = self.key_file.read_bytes()
            lines = self.lines()
            self.failed = self._verify(lines) is not None
            self.count = len(lines)
            if lines and not self.failed:
                self.head = json.loads(lines[-1])["hash"]
        except OSError:
            self.failed = True

    def lines(self):
        try:
            return self.path.read_text(encoding="utf-8").splitlines()
        except FileNotFoundError:
            return []

    def _verify(self, lines):
        stamp = self.checkpoint.read_text() if self.checkpoint.exists() else ""
        return verify(lines, stamp, self.key) if stamp or lines else None

    def token(self, value):
        if not self.key:
            raise OSError("audit token key unavailable")
        return hmac.new(self.key, str(value).encode(), "sha256").hexdigest()[:32]

    def append(self, **record):
        with self.lock:
            if self.failed:
                raise OSError("audit unavailable")
            full = {field: record.get(field) for field in FIELDS}
            full["prev_hash"] = self.head
            full["hash"] = digest(full)
            line = json.dumps(full, ensure_ascii=False, allow_nan=False) + "\n"
            payload = f"{self.count + 1} {full['hash']}"
            sig = hmac.new(self.key, payload.encode(), "sha256").hexdigest()
            try:
                with self.path.open("a", encoding="utf-8") as f:
                    f.write(line)
                    f.flush()
                    os.fsync(f.fileno())
                temporary = self.checkpoint.with_suffix(".tmp")
                with temporary.open("w", encoding="ascii") as f:
                    f.write(f"{payload} {sig}\n")
                    f.flush()
                    os.fsync(f.fileno())
                for retry in range(8):
                    try:
                        temporary.replace(self.checkpoint)
                        break
                    except PermissionError:
                        if retry == 7:
                            raise
                        sleep(.015 * (retry + 1))
            except OSError:
                self.failed = True
                raise
            self.count += 1
            self.head = full["hash"]

    def export(self, case_id=None):
        with self.lock:
            lines = self.lines()
        return "".join(line + "\n" for line in lines
                       if case_id is None or json.loads(line)["case_id"] == case_id)

    def verify(self):
        with self.lock:
            try:
                broken = self._verify(self.lines())
            except (OSError, ValueError):
                broken = 1
        if broken is not None:
            self.failed = True
        return {"ok": False, "first_broken_record": broken} if broken is not None else {"ok": not self.failed}
