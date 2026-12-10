"""Independent verifier for the documented chain and optional trusted checkpoint."""
import argparse
import hashlib
import hmac
import json
from pathlib import Path

GENESIS = "0" * 64


def digest(record):
    payload = {key: value for key, value in record.items() if key != "hash"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def first_broken_record(lines):
    previous = GENESIS
    for number, line in enumerate(lines, 1):
        try:
            record = json.loads(line)
            if record["prev_hash"] != previous or record["hash"] != digest(record):
                return number
            previous = record["hash"]
        except (ValueError, KeyError, TypeError):
            return number
    return None


def verify(lines, checkpoint=None, key=None):
    broken = first_broken_record(lines)
    if broken is not None or checkpoint is None:
        return broken
    try:
        count, head, signature = checkpoint.split()
        expected = hmac.new(key, f"{count} {head}".encode(), "sha256").hexdigest()
        actual = json.loads(lines[-1])["hash"] if lines else GENESIS
        if not hmac.compare_digest(signature, expected):
            return 1
        if int(count) != len(lines) or head != actual:
            return min(int(count), len(lines)) + int(int(count) != len(lines)) or 1
    except (ValueError, TypeError, KeyError):
        return 1
    return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("file", type=Path)
    parser.add_argument("--checkpoint", type=Path)
    parser.add_argument("--key", type=Path)
    args = parser.parse_args()
    if bool(args.checkpoint) != bool(args.key):
        parser.error("supply both --checkpoint and --key")
    broken = verify(args.file.read_text(encoding="utf-8").splitlines(),
                    args.checkpoint.read_text() if args.checkpoint else None,
                    args.key.read_bytes() if args.key else None)
    print("OK" if broken is None else f"BROKEN at record {broken}")
    raise SystemExit(int(broken is not None))
