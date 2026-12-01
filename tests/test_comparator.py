
import yaml

from comparator import (
    read_yaml_files,
    compare_element_names,
    compare_element_requirements
)

data1 = {
    "element1": {
        "name": "Container User",
        "requirements": [
            "Run containers as non-root."
        ]
    },
    "element2": {
        "name": "Base Images",
        "requirements": [
            "Use trusted images."
        ]
    }
}

data2 = {
    "element1": {
        "name": "Container User",
        "requirements": [
            "Run containers as non-root.",
            "Restrict user permissions."
        ]
    },
    "element2": {
        "name": "Logging",
        "requirements": [
            "Enable container logging."
        ]
    }
}



def test_read_yaml_files(tmp_path):

    file1 = tmp_path / "document1.yaml"
    file2 = tmp_path / "document2.yaml"

    with open(file1, "w", encoding="utf-8") as file:
        yaml.safe_dump(data1, file)

    with open(file2, "w", encoding="utf-8") as file:
        yaml.safe_dump(data2, file)

    result1, result2 = read_yaml_files(file1, file2)

    assert isinstance(result1, dict)
    assert isinstance(result2, dict)

    assert result1 == data1
    assert result2 == data2



def test_compare_element_names(tmp_path):

    filename = tmp_path / "element_names.txt"

    result = compare_element_names(
        data1, data2, filename
    )

    expected = {
        "base images",
        "logging"
    }

    assert result == expected
    assert filename.exists()

    content = filename.read_text(encoding="utf-8")

    assert "base images" in content
    assert "logging" in content
    assert "container user" not in content

    # Test identical documents
    result = compare_element_names(
        data1, data1, filename
    )

    assert result == set()

    assert filename.read_text(encoding="utf-8") == (
        "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES"
    )



def test_compare_element_requirements(tmp_path):

    filename = tmp_path / "element_requirements.txt"

    result = compare_element_requirements(
        data1, data2, filename
    )

    expected = {
        ("base images", "Use trusted images."),
        ("logging", "Enable container logging."),
        ("container user", "Restrict user permissions.")
    }

    assert result == expected
    assert filename.exists()

    content = filename.read_text(encoding="utf-8")

    for name, requirement in expected:
        assert f"{name},{requirement}" in content

    assert "Run containers as non-root." not in content

    # Test identical documents
    result = compare_element_requirements(
        data1, data1, filename
    )

    assert result == set()

    assert filename.read_text(encoding="utf-8") == (
        "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS"
    )
