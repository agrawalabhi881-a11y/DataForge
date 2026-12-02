import csv
import io
import json
import shutil
from pathlib import Path
from typing import Mapping, Optional
from urllib.request import Request, urlopen


def download_resource(
    url: str,
    output_file: Path,
    *,
    headers: Optional[Mapping[str, str]] = None,
    max_records: Optional[int] = None,
    timeout: int = 120,
    chunk_size: int = 1024 * 1024,
) -> Optional[int]:
    """Stream a resource; with max_records, stop reading after that many rows."""
    output_file = Path(output_file)
    output_file.parent.mkdir(parents=True, exist_ok=True)
    partial_file = output_file.with_name(output_file.name + ".part")

    if max_records is not None:
        if isinstance(max_records, bool) or int(max_records) < 1:
            raise ValueError("max_records must be a positive integer.")
        max_records = int(max_records)

    suffix = output_file.suffix.lower()
    if max_records is not None and suffix not in {".csv", ".tsv", ".jsonl", ".ndjson"}:
        raise ValueError(
            f"Bounded acquisition is not supported for '{suffix or 'unknown'}' files. "
            "Refusing to download the complete resource."
        )

    request = Request(
        url,
        headers=dict(headers or {"User-Agent": "DataForge-Acquisition-Engine/1.0"}),
    )

    try:
        with urlopen(request, timeout=timeout) as response:
            if max_records is None:
                with open(partial_file, "wb") as output:
                    shutil.copyfileobj(response, output, length=chunk_size)
                if partial_file.stat().st_size == 0:
                    raise ValueError("Downloaded resource is empty.")
                partial_file.replace(output_file)
                return None

            written = 0
            if suffix in {".csv", ".tsv"}:
                delimiter = "\t" if suffix == ".tsv" else ","
                text_stream = io.TextIOWrapper(response, encoding="utf-8-sig", newline="")
                reader = csv.reader(text_stream, delimiter=delimiter)
                header = next(reader, None)
                if not header:
                    raise ValueError("The remote tabular resource has no header row.")
                with open(partial_file, "w", encoding="utf-8", newline="") as output:
                    writer = csv.writer(output, delimiter=delimiter)
                    writer.writerow(header)
                    for row in reader:
                        if not row or not any(str(value).strip() for value in row):
                            continue
                        writer.writerow(row)
                        written += 1
                        if written >= max_records:
                            break
            else:
                with open(partial_file, "w", encoding="utf-8", newline="") as output:
                    for raw_line in response:
                        line = raw_line.decode("utf-8-sig").strip()
                        if not line:
                            continue
                        json.loads(line)
                        output.write(line + "\n")
                        written += 1
                        if written >= max_records:
                            break

            if written == 0:
                raise ValueError("The remote resource contained no data records.")
            partial_file.replace(output_file)
            return written
    except Exception:
        partial_file.unlink(missing_ok=True)
        raise


def count_records(file_path: Path) -> Optional[int]:
    """Count records in supported tabular text files without loading them into memory."""
    path = Path(file_path)
    suffix = path.suffix.lower()
    if suffix in {".csv", ".tsv"}:
        delimiter = "\t" if suffix == ".tsv" else ","
        with open(path, "r", encoding="utf-8-sig", newline="") as source:
            reader = csv.reader(source, delimiter=delimiter)
            next(reader, None)
            return sum(
                1 for row in reader
                if row and any(str(value).strip() for value in row)
            )
    if suffix in {".jsonl", ".ndjson"}:
        with open(path, "r", encoding="utf-8") as source:
            return sum(1 for line in source if line.strip())
    return None
