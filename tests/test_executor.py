import pandas as pd
import json
from unittest.mock import patch

from executor import (
    read_difference_files,
    map_hadolint_rules,
    execute_hadolint,
    generate_csv
)



def test_read_difference_files(tmp_path):

    file1 = tmp_path / "element_names.txt"
    file2 = tmp_path / "element_requirements.txt"

    file1.write_text(
        "Container User",
        encoding="utf-8"
    )

    file2.write_text(
        "Container User,Run containers as non-root.",
        encoding="utf-8"
    )

    names, requirements = read_difference_files(
        file1, file2
    )

    assert names == "Container User"

    assert requirements == (
        "Container User,Run containers as non-root."
    )



def test_map_hadolint_rules(tmp_path):

    filename = tmp_path / "hadolint_rules.txt"

    # Case 1: Matching rule
    result = map_hadolint_rules(
        "Container User",
        "Run containers as non-root.",
        filename
    )

    assert result == "DL3002"
    assert filename.exists()

    # Case 2: No differences
    result = map_hadolint_rules(
        "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES",
        "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS",
        filename
    )

    assert result == "NO DIFFERENCES FOUND"

    # Case 3: No matching rules
    result = map_hadolint_rules(
        "Host Auditing",
        "Enable host auditing.",
        filename
    )

    assert result == "NO MAPPING FOUND"

    assert filename.read_text(
        encoding="utf-8"
    ) == result



def test_execute_hadolint(tmp_path):

    rules_file = tmp_path / "hadolint_rules.txt"

    rules_file.write_text(
        "DL3006",
        encoding="utf-8"
    )

    dockerfiles = tmp_path / "dockerfiles"
    dockerfiles.mkdir()

    dockerfile = dockerfiles / "Dockerfile"

    dockerfile.write_text(
        "FROM ubuntu",
        encoding="utf-8"
    )

    executable = tmp_path / "hadolint.exe"
    executable.touch()

    # Simulate Hadolint violations
    violations = [
        {
            "file": str(dockerfile),
            "level": "warning",
            "code": "DL3006"
        },
        {
            "file": str(dockerfile),
            "level": "warning",
            "code": "DL3006"
        },
        {
            "file": str(dockerfile),
            "level": "info",
            "code": "DL3059"
        }
    ]

    with patch("executor.subprocess.run") as mock_run:

        mock_run.return_value.returncode = 0
        mock_run.return_value.stdout = json.dumps(
            violations
        )

        result = execute_hadolint(
            rules_file,
            dockerfiles,
            hadolint_path=executable
        )

        mock_run.assert_called_once()

    assert isinstance(result, pd.DataFrame)

    assert len(result) == 1

    assert result.iloc[0]["RULEID"] == "DL3006"

    assert result.iloc[0]["COUNT"] == 2

    assert result.iloc[0]["DefaultSeverity"] == "warning"



def test_generate_csv(tmp_path):

    dataframe = pd.DataFrame([
        {
            "FilePath": "Dockerfile",
            "DefaultSeverity": "warning",
            "RULEID": "DL3006",
            "COUNT": 2
        }
    ])

    filename = tmp_path / "scan_results.csv"

    result = generate_csv(
        dataframe,
        filename
    )

    assert result == filename
    assert filename.exists()

    saved_data = pd.read_csv(filename)

    assert list(saved_data.columns) == [
        "FilePath",
        "DefaultSeverity",
        "RULEID",
        "COUNT"
    ]

    assert len(saved_data) == 1

    assert saved_data.iloc[0]["RULEID"] == "DL3006"

    assert saved_data.iloc[0]["COUNT"] == 2
