"""Kurangi file pengujian bawaan dependensi pada lingkungan build Vercel.

Tanpa --apply hanya menampilkan rencana. Lingkungan Python lokal tidak diubah.
"""

import argparse
import csv
from importlib import metadata
import io
import os
from pathlib import Path, PurePosixPath
import sys
import sysconfig


PACKAGES = {"numpy", "pandas", "scipy", "statsmodels", "pyarrow"}


def deployment_only_file(name, relative_path):
    parts = PurePosixPath(relative_path).parts
    if len(parts) < 2 or parts[0] != name or ".." in parts:
        return False
    # Hanya test suite, bukan numpy.testing, pandas._testing, atau modul analisis.
    return "tests" in parts[1:] or (name == "pyarrow" and parts[1] == "include")


def prune_dependencies(site_packages, *, apply=False):
    root = Path(site_packages).resolve()
    results = []
    for dist in metadata.distributions(path=[str(root)]):
        name = dist.metadata["Name"].lower().replace("-", "_")
        if name not in PACKAGES:
            continue
        files = list(dist.files or [])
        record_entry = next((p for p in files if p.name == "RECORD" and p.parent.name.endswith(".dist-info")), None)
        if record_entry is None:
            raise RuntimeError(f"RECORD tidak ditemukan untuk {name}")
        record_path = Path(dist.locate_file(record_entry))
        rows = list(csv.reader(io.StringIO(record_path.read_text(encoding="utf-8"))))
        kept, removed, source_bytes, total_bytes = [], 0, 0, 0
        for row in rows:
            if not row or not deployment_only_file(name, row[0]):
                kept.append(row)
                continue
            path = root / row[0]
            if not path.resolve().is_relative_to(root):
                raise RuntimeError(f"Path di luar site-packages: {path}")
            if path.is_file():
                size = path.stat().st_size
                total_bytes += size
                if path.suffix not in {".pyc", ".pyi"}:
                    source_bytes += size
                removed += 1
                if apply:
                    path.unlink()
        if apply and len(kept) != len(rows):
            # Builder Vercel menghitung ukuran dari RECORD. Perbarui daftar
            # file agar file test yang sudah dilepas tidak tetap terhitung.
            with record_path.open("w", newline="", encoding="utf-8") as handle:
                csv.writer(handle).writerows(kept)
        results.append({"package": name, "files": removed,
                        "source_bytes": source_bytes, "total_bytes": total_bytes})
    missing = PACKAGES - {r["package"] for r in results}
    if missing:
        raise RuntimeError(f"Dependensi belum terpasang: {', '.join(sorted(missing))}")
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="Terapkan hanya di virtualenv build Vercel Linux")
    args = parser.parse_args()
    if args.apply:
        if os.environ.get("VERCEL") != "1" or sys.platform != "linux" or sys.prefix == sys.base_prefix:
            parser.error("--apply hanya diizinkan di virtualenv build Vercel Linux")
    roots = {Path(sysconfig.get_path(key)).resolve() for key in ("purelib", "platlib")}
    results = []
    for root in roots:
        if args.apply and not root.is_relative_to(Path(sys.prefix).resolve()):
            parser.error("site-packages harus berada dalam virtualenv build")
        results.extend(prune_dependencies(root, apply=args.apply))
    for result in results:
        print(f"{result['package']}: {result['files']} file test/header, "
              f"{result['source_bytes'] / 1_000_000:.2f} MB tanpa bytecode")
    total = sum(r["source_bytes"] for r in results)
    mode = "Dikeluarkan dari build" if args.apply else "Rencana pengurangan (tanpa mengubah file)"
    print(f"{mode}: {total / 1_000_000:.2f} MB")


if __name__ == "__main__":
    main()
