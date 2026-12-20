"""One-time optional local model download, pinned by SHA256."""

import hashlib, urllib.request, shutil
from pathlib import Path

url = "https://huggingface.co/Qwen/Qwen2.5-Coder-3B-Instruct-GGUF/resolve/main/qwen2.5-coder-3b-instruct-q4_k_m.gguf"
target = Path("model.gguf")
tmp = Path("model.gguf.part")
if not target.exists():
    print("Downloading 2.1 GB. Check the Qwen model card for license terms.")
    with urllib.request.urlopen(url, timeout=180) as src, tmp.open("wb") as out:
        shutil.copyfileobj(src, out)
else:
    tmp = target
with tmp.open("rb") as f:
    if (
        hashlib.file_digest(f, "sha256").hexdigest()
        != "724fb256bec1ff062b2f65e4569e871ad2e95ab2a3989723d1769c54294730b7"
    ):
        raise ValueError("Unexpected model digest")
tmp.replace(target)
print("Verified", target)
