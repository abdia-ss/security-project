from concurrent.futures import ThreadPoolExecutor

from pathlib import Path
import subprocess
import json
import pandas as pd


def read_difference_files(file1, file2):

    documents = []

    for filename in [file1, file2]:

        path = Path(filename)

        if not path.is_file():
            raise FileNotFoundError(
                f"File not found: {filename}"
            )

        if path.suffix.lower() != ".txt":
            raise ValueError("Input must be a text file.")

        content = path.read_text(encoding="utf-8")

        documents.append(content.strip())

    return documents[0], documents[1]



def map_hadolint_rules(
        names, requirements,
        output_file="outputs/hadolint_rules.txt"):

    no_names = (
        names.strip() ==
        "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES"
    )

    no_requirements = (
        requirements.strip() ==
        "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS"
    )

    rules = set()

    if no_names and no_requirements:

        result = "NO DIFFERENCES FOUND"

    else:

        text = (names + "\n" + requirements).lower()

        rule_mapping = {
            "DL3000": [
                "absolute workdir",
                "absolute working directory"
            ],
            "DL3002": [
                "non-root",
                "non root",
                "root user"
            ],
            "DL3006": [
                "image version",
                "image tag",
                "pin base image"
            ],
            "DL3007": [
                "latest tag",
                "latest image"
            ],
            "DL3008": [
                "pin apt",
                "apt package version"
            ],
            "DL3009": [
                "remove apt lists",
                "delete apt lists",
                "clean apt lists"
            ],
            "DL3013": [
                "pin pip",
                "pip package version"
            ],
            "DL3018": [
                "pin apk",
                "apk package version"
            ],
            "DL3020": [
                "copy instead of add",
                "copy over add"
            ],
            "DL4006": [
                "pipefail"
            ]
        }

        for rule, keywords in rule_mapping.items():

            for keyword in keywords:

                if keyword in text:
                    rules.add(rule)
                    break

        if not rules:
            result = "NO MAPPING FOUND"

        else:
            result = "\n".join(sorted(rules))

    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(result, encoding="utf-8")

    return result



def execute_hadolint(
        rules_file,
        dockerfiles_dir,
        hadolint_path="hadolint.exe",
        max_files=None,
        batch_size=200,
        workers=2):

    columns = [
        "FilePath",
        "DefaultSeverity",
        "RULEID",
        "COUNT"
    ]

    rules = Path(rules_file).read_text(
        encoding="utf-8"
    ).strip()

    # Determine which rules to report
    if rules in [
        "NO DIFFERENCES FOUND",
        "NO MAPPING FOUND"
    ]:
        selected_rules = None

    else:
        selected_rules = set(rules.split())

    directory = Path(dockerfiles_dir)

    if not directory.is_dir():
        raise FileNotFoundError(
            "Dockerfile directory not found."
        )

    executable = Path(hadolint_path).resolve()

    if not executable.is_file():
        raise FileNotFoundError(
            "Hadolint executable not found."
        )

    if batch_size <= 0:
        raise ValueError("Invalid batch size.")

    # Find input files
    dockerfiles = []

    for path in directory.rglob("*"):

        if path.is_file():
            dockerfiles.append(path)

            if max_files is not None:
                if len(dockerfiles) >= max_files:
                    break

    total = len(dockerfiles)

    print(f"Files to scan: {total}", flush=True)

    
    results = []

    if workers <= 0:
        raise ValueError("Invalid worker count.")

    def process_batch(batch):

        command = [
            str(executable),
            "--format", "json",
            "--no-fail"
        ]

        for path in batch:
            command.append(str(path))

        process = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace"
        )

        if process.returncode != 0:
            raise RuntimeError(process.stderr)

        try:
            violations = json.loads(process.stdout)

        except json.JSONDecodeError as error:
            raise RuntimeError(
                "Invalid Hadolint output."
            ) from error

        batch_results = []

        for violation in violations:

            rule = violation["code"]

            if selected_rules is not None:
                if rule not in selected_rules:
                    continue

            batch_results.append({
                "FilePath": violation["file"],
                "DefaultSeverity": violation["level"],
                "RULEID": rule
            })

        return batch_results

    batches = []

    for index in range(0, total, batch_size):
        batches.append(
            dockerfiles[index:index + batch_size]
        )

    completed = 0

    with ThreadPoolExecutor(max_workers=workers) as pool:

        for batch_results in pool.map(
            process_batch, batches
        ):

            results.extend(batch_results)

            completed = min(
                completed + batch_size,
                total
            )

            if completed % 1000 == 0 or completed == total:

                print(
                    f"Scanned {completed}/{total} files",
                    flush=True
                )


    if not results:
        return pd.DataFrame(columns=columns)

    # Count occurrences of each violation
    dataframe = pd.DataFrame(results)

    dataframe = dataframe.groupby([
        "FilePath",
        "DefaultSeverity",
        "RULEID"
    ]).size().reset_index(name="COUNT")

    return dataframe



def generate_csv(
        dataframe,
        output_file="outputs/scan_results.csv"):

    columns = [
        "FilePath",
        "DefaultSeverity",
        "RULEID",
        "COUNT"
    ]

    path = Path(output_file)

    path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    dataframe.to_csv(
        path,
        columns=columns,
        index=False
    )

    print("CSV saved:", path)

    return path
