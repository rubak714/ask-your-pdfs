"""Download the 1,125-page Apache HTTP Server 2.4 manual that eval/httpd.jsonl asks about."""

import hashlib
import sys
import urllib.request
from pathlib import Path

NAME = "httpd-docs-2.4.33.en.pdf"
URL = f"https://archive.apache.org/dist/httpd/docs/{NAME}"
SHA256 = "6a7ec9230a6457c83efa6724928b5f876bee74fd9ec57fbcca3fb55f9faeb6dd"

target = Path(__file__).parent.parent / "eval" / "corpus" / NAME
if not target.exists():
    with urllib.request.urlopen(URL, timeout=60) as response:
        data = response.read()
    # The questions name page numbers, so they only fit this exact file.
    if hashlib.sha256(data).hexdigest() != SHA256:
        sys.exit("The downloaded file is not the expected version.")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
print(target)
