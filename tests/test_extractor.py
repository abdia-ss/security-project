from pathlib import Path
import yaml

from extractor import (
    read_documents,
    zero_shot_prompt,
    few_shot_prompt,
    chain_of_thought_prompt,
    extract_kdes,
    save_llm_output
)


def test_read_documents():
    doc1, doc2 = read_documents(
        "inputs/docker-cis-v0.pdf",
        "inputs/docker-cis-v1.pdf"
    )

    assert isinstance(doc1, str)
    assert isinstance(doc2, str)

    assert len(doc1) > 0
    assert len(doc2) > 0

    assert "CIS Docker Benchmark" in doc1
    assert "CIS Docker Benchmark" in doc2



def test_zero_shot_prompt():
    text = "Use trusted Docker images."
    result = zero_shot_prompt(text)

    assert isinstance(result, str)
    assert text in result
    assert "recommendation ID" in result
    assert "YAML dictionary" in result


def test_few_shot_prompt():
    text = "Do not run containers as root."
    result = few_shot_prompt(text)

    assert isinstance(result, str)
    assert text in result
    assert "Example input:" in result
    assert "Example output:" in result
    assert "9.9.1" in result


def test_chain_of_thought_prompt():
    text = "Remove unnecessary Docker packages."
    result = chain_of_thought_prompt(text)

    assert isinstance(result, str)
    assert text in result
    assert "1. Identify" in result
    assert "5. Verify" in result
    assert "YAML dictionary" in result



def test_extract_kdes(tmp_path):

    def fake_generator(prompt):
        return """
1.1.1: Container Partition
1.1.2: Trusted User Control
1.1.3: Docker Daemon Auditing
1.1.4: Docker File Auditing
1.1.5: Docker File Auditing
"""

    result1, result2 = extract_kdes(
        "inputs/docker-cis-v0.pdf",
        "inputs/docker-cis-v1.pdf",
        max_chunks=1,
        generator=fake_generator,
        output_dir=tmp_path
    )

    assert isinstance(result1, dict)
    assert isinstance(result2, dict)

    assert len(result1) == 4
    assert len(result2) == 4

    assert result1 == result2

    assert result1["element1"]["name"] == (
        "Container Partition"
    )

    assert result1["element1"]["requirements"] == [
        "Ensure a separate partition for containers has been created"
    ]

    assert len(result1["element4"]["requirements"]) == 2

    assert (
        tmp_path / "docker-cis-v0-input1-kdes.yaml"
    ).exists()

    assert (
        tmp_path / "docker-cis-v1-input2-kdes.yaml"
    ).exists()

    assert (
        tmp_path / "llm_output.txt"
    ).exists()


def test_save_llm_output(tmp_path):

    filename = tmp_path / "llm_output.txt"

    save_llm_output(
        "google/gemma-3-1b-it",
        "Extract security requirements.",
        "zero-shot",
        "Example LLM response.",
        filename
    )

    assert filename.exists()

    content = filename.read_text(encoding="utf-8")

    assert "*LLM Name*" in content
    assert "*Prompt Used*" in content
    assert "*Prompt Type*" in content
    assert "*LLM Output*" in content

    assert "google/gemma-3-1b-it" in content
    assert "Extract security requirements." in content
    assert "zero-shot" in content
    assert "Example LLM response." in content
