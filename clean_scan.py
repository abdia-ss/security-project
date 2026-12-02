
import csv
from pathlib import Path

source = Path("outputs/full_scan_results.csv")
destination = Path("outputs/clean_scan_results.csv")

kept = 0
removed = 0

with source.open(
    "r", encoding="utf-8", newline=""
) as input_file:

    with destination.open(
        "w", encoding="utf-8", newline=""
    ) as output_file:

        reader = csv.DictReader(input_file)

        writer = csv.DictWriter(
            output_file,
            fieldnames=reader.fieldnames
        )

        writer.writeheader()

        for row in reader:

            path = row["FilePath"]

            if "__MACOSX" in path or Path(path).name.startswith("._"):
                removed += 1
                continue

            writer.writerow(row)
            kept += 1

print("Rows retained:", kept)
print("Metadata rows removed:", removed)
print("Clean CSV saved:", destination)
print("Size (MiB):", round(
    destination.stat().st_size / (1024 ** 2), 2
))
