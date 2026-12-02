import csv
import json
import subprocess
import time

from pathlib import Path
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

BATCH_SIZE = 200
WORKERS = 4

directory = Path("inputs/dockerfiles")
executable = Path("hadolint.exe").resolve()

checkpoint_dir = Path("outputs/scan_checkpoints")
checkpoint_dir.mkdir(parents=True, exist_ok=True)

manifest = checkpoint_dir / "files.txt"

columns = [
    "FilePath",
    "DefaultSeverity",
    "RULEID",
    "COUNT"
]

start = time.time()

# Create a permanent list of files for this scan.
if not manifest.exists():
    files = sorted(
        str(path)
        for path in directory.rglob("*")
        if path.is_file()
    )

    if len(files) != 795135:
        raise ValueError(
            f"Expected 795135 files, found {len(files)}"
        )

    temporary = manifest.with_suffix(".tmp")
    temporary.write_text(
        "\n".join(files), encoding="utf-8"
    )
    temporary.replace(manifest)

else:
    files = manifest.read_text(
        encoding="utf-8"
    ).splitlines()

total = len(files)

print(f"Total files: {total}", flush=True)



def scan_files(batch):

    command = [
        str(executable),
        "--format", "json",
        "--no-fail"
    ] + batch

    process = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace"
    )

    if process.returncode == 0:
        return json.loads(process.stdout)

    # Split failed batches to isolate problematic files.
    if len(batch) > 1:
        middle = len(batch) // 2

        return (
            scan_files(batch[:middle])
            + scan_files(batch[middle:])
        )

    # Record files that Hadolint cannot process.
    error_file = checkpoint_dir / "scan_errors.txt"

    with error_file.open("a", encoding="utf-8") as log:
        log.write(batch[0] + "\n")
        log.write(process.stderr + "\n\n")

    print(
        f"Skipped problematic file: {batch[0]}",
        flush=True
    )

    return []


def process_batch(index):

    batch = files[index:index + BATCH_SIZE]

    output = checkpoint_dir / f"batch_{index:07d}.csv"

    # Skip previously completed batches.
    if output.exists():
        return len(batch)

    violations = scan_files(batch)

    counts = Counter()

    for violation in violations:
        key = (
            violation["file"],
            violation["level"],
            violation["code"]
        )

        counts[key] += 1

    temporary = output.with_suffix(".tmp")

    with temporary.open(
        "w", newline="", encoding="utf-8"
    ) as file:

        writer = csv.writer(file)

        for key, count in sorted(counts.items()):
            writer.writerow([*key, count])

    temporary.replace(output)

    return len(batch)



completed = 0

with ThreadPoolExecutor(max_workers=WORKERS) as pool:

    for count in pool.map(
        process_batch,
        range(0, total, BATCH_SIZE)
    ):

        completed += count

        if completed % 1000 == 0 or completed == total:

            progress = completed / total * 100

            print(
                f"Scanned {completed}/{total} "
                f"({progress:.2f}%)",
                flush=True
            )


# Combine completed batches into the final CSV.
destination = Path("outputs/full_scan_results.csv")
temporary = destination.with_suffix(".tmp")

with temporary.open(
    "w", newline="", encoding="utf-8"
) as output:

    writer = csv.writer(output)
    writer.writerow(columns)

    for batch_file in sorted(
        checkpoint_dir.glob("batch_*.csv")
    ):

        with batch_file.open(
            encoding="utf-8", newline=""
        ) as source:

            writer.writerows(csv.reader(source))

temporary.replace(destination)

elapsed = time.time() - start

print("Full scan completed.")
print("CSV saved:", destination)
print("Total hours:", round(elapsed / 3600, 2))