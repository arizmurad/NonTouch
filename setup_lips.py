"""Optional English model for local non-commercial research."""
import hashlib
from pathlib import Path
from urllib.request import urlopen

BASE = "https://huggingface.co/eschmechel/auto-avsr-lrs3-vsr-int8-onnx/resolve/main/"
FILES = {
    "lipread_ctc.int8.onnx":"da02d72ee472eb3d7d50f7dd309bfe81973acb4cac8bb770dd86aa97872f195b",
    "tokens.json":"97f0f20cfebadaf51f7cdb9e7a26835fa0fbd6a956701434e899a4f9934d979c",
}


def verified(path, expected):
    if not path.exists():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == expected


if __name__ == "__main__":
    cache = Path(__file__).resolve().parent/".venv"
    cache.mkdir(exist_ok=True)
    for name,checksum in FILES.items():
        dest = cache/name
        if not verified(dest, checksum):
            part = dest.with_suffix(".part")
            with urlopen(BASE+name,timeout=90) as source, part.open("wb") as out:
                while block := source.read(1024*1024):
                    out.write(block)
            if not verified(part,checksum):
                raise IOError("Model checksum mismatch")
            part.replace(dest)
        print(name, "OK")
