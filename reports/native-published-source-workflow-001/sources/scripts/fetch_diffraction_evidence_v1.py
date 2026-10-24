"""Fetch pinned public XRD data and four small ZIP members; execute no remote code.

The three versioned JSON fixtures are the exact retained API/range receipts used
for admission. They are historical metadata, not freshly fetched API statistics.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import struct
import sys
import urllib.request
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.diffraction_evidence_import_v1 import DEFAULT_SOURCE, INPUT_PINS, AIF_URL, verified_input


FIXTURE_DIR = ROOT/"tests/fixtures/diffraction-evidence-v1"
RETAINED_METADATA = ("aif-record.json", "precursor-genome-record.json", "aif-selected-html-members.json")


def fetch(url, expected_bytes, *, byte_range=None):
    headers = {"User-Agent": "autolab-pinned-diffraction-evidence-v1"}
    if byte_range is not None:
        headers["Range"] = f"bytes={byte_range[0]}-{byte_range[1]}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=90) as response:
        if byte_range is not None:
            expected_range = f"bytes {byte_range[0]}-{byte_range[1]}/308588553"
            if response.status != 206 or response.headers.get("Content-Range") != expected_range:
                raise ValueError("Server did not return the exact bounded AIF ZIP byte range")
        elif response.status != 200:
            raise ValueError("Direct source request did not succeed")
        data = response.read(expected_bytes+1)
        if len(data) != expected_bytes:
            raise ValueError("Source request has wrong or unbounded length")
        return data, dict(url=url, byte_range=byte_range, status=response.status,
                          response_headers=dict(response.headers), bytes=len(data),
                          sha256=hashlib.sha256(data).hexdigest())


def decompress_member(compressed, receipt):
    """Bounded DEFLATE parsing of an exact source ZIP member, not extraction."""
    expected_size = receipt["size_bytes"]
    if expected_size > 6_000_000 or len(compressed) > 2_000_000:
        raise ValueError("AIF member exceeds this version's bounds")
    inflater = zlib.decompressobj(-15)
    data = inflater.decompress(compressed, expected_size+1)
    if (len(data) != expected_size or not inflater.eof or inflater.unused_data
            or inflater.unconsumed_tail or f"{zlib.crc32(data)&0xffffffff:08x}" != receipt["crc32"]):
        raise ValueError("AIF member decompression, size or CRC failed")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT/DEFAULT_SOURCE)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists():
        # Idempotent verification never overwrites a partial/changed source.
        for name in INPUT_PINS:
            verified_input(output, name)
        print(json.dumps(dict(status="already_checksum_verified", inputs=len(INPUT_PINS), output=str(output))))
        return 0
    output.mkdir(parents=True)
    retrievals = []
    for name in RETAINED_METADATA:
        source = FIXTURE_DIR/name
        if source.stat().st_size != INPUT_PINS[name][0] or hashlib.sha256(source.read_bytes()).hexdigest() != INPUT_PINS[name][1]:
            raise ValueError("Retained metadata fixture changed")
        shutil.copy2(source, output/name)
        retrievals.append(dict(name=name, kind="retained_original_metadata_fixture", source=str(source.relative_to(ROOT)), sha256=INPUT_PINS[name][1]))
    for name in ["pg-raw-scans.zip", "pg-ledger.json", "pg-license.txt", "pg-schema.py.txt"]:
        size, digest, url = INPUT_PINS[name]
        data, receipt = fetch(url, size)
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("Public source checksum differs from the admitted version")
        (output/name).write_bytes(data)
        retrievals.append(dict(name=name, kind="direct_pinned_download", **receipt))
    members = json.loads((output/"aif-selected-html-members.json").read_text())
    for selection in members:
        name = selection["local_path"]
        if name not in INPUT_PINS or not name.endswith(".html"):
            raise ValueError("Unadmitted AIF extraction name")
        member = selection["member"]
        offset = member["local_header_offset"]
        header, head_receipt = fetch(AIF_URL, 30, byte_range=(offset, offset+29))
        fields = struct.unpack("<4s5H3I2H", header)
        if fields[0] != b"PK\x03\x04" or fields[2] & 1 or fields[3] != 8:
            raise ValueError("Unexpected or encrypted ZIP member header")
        filename_bytes, extra_bytes = fields[-2:]
        if not 0 < filename_bytes <= 1024 or extra_bytes > 65535:
            raise ValueError("Unsupported ZIP local metadata")
        filename, filename_receipt = fetch(AIF_URL, filename_bytes, byte_range=(offset+30, offset+29+filename_bytes))
        if filename.decode("utf-8") != member["path"] or Path(member["path"]).name != name:
            raise ValueError("ZIP member filename differs from the retained directory")
        start = offset+30+filename_bytes+extra_bytes
        size = member["compressed_size"]
        compressed, body_receipt = fetch(AIF_URL, size, byte_range=(start, start+size-1))
        data = decompress_member(compressed, member)
        if hashlib.sha256(data).hexdigest() != INPUT_PINS[name][1] or len(data) != INPUT_PINS[name][0]:
            raise ValueError("AIF member differs from the admitted content SHA256")
        (output/name).write_bytes(data)
        retrievals.append(dict(name=name, kind="CRC_and_SHA_verified_bounded_ZIP_member", ranges=[head_receipt, filename_receipt, body_receipt], sha256=INPUT_PINS[name][1]))
    for name in INPUT_PINS:
        verified_input(output, name)
    (output/"fetch-receipt.json").write_text(json.dumps(dict(schema_version="diffraction-source-fetch-v1", recorded_utc=datetime.now(timezone.utc).isoformat(),
        scope="Public source retrieval only. Retained metadata is historical; no HTML/Python/pickle execution, fitting or new measurement.",
        whole_AIF_archive_downloaded=False, retrievals=retrievals), indent=2)+"\n")
    print(json.dumps(dict(status="checksum_verified", inputs=len(INPUT_PINS), output=str(output))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
