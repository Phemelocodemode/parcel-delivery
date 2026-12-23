"""Copy new or changed files to the `landing` container. A file that is already there is skipped.

python pipeline/upload.py --until 2026-05    only the files up to that month
"""
import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor

from azure.storage.blob import ContentSettings

from generate import RAW
from lake import box


def main():
    landing = box("landing")
    there = {b.name: bytes(b.content_settings.content_md5 or b"") for b in landing.list_blobs()}
    until = sys.argv[sys.argv.index("--until") + 1] if "--until" in sys.argv else "9999-12"
    todo = []
    for f in sorted(RAW.rglob("*.gz")):
        name, md5 = f.relative_to(RAW).as_posix(), hashlib.md5(f.read_bytes()).digest()
        if f.name[:7] <= until and there.get(name) != md5:
            todo.append((name, f, md5))
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(lambda j: landing.upload_blob(j[0], j[1].read_bytes(), overwrite=True, content_settings=ContentSettings(content_md5=bytearray(j[2]))), todo))
    print(f"upload: {len(todo)} files sent, {len(there)} were already in the cloud folder")


if __name__ == "__main__":
    main()
