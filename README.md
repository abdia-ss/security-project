# Docker Security Requirements Analyzer

## Team Members

- Name: Abdias Salas, Bryan Mai
- University Email: aes0233, blm0070

## Project Overview

This project was developed to automatically identify differences between two versions of Docker security requirements documents. The program uses a large language model to extract key data elements and their associated security requirements. It then compares the extracted information and uses Hadolint to analyze Dockerfiles based on the identified differences.

## LLM Used

- Model: Google Gemma 3 1B Instruct
- Hugging Face model: `google/gemma-3-1b-it`
- Prompting techniques: Zero-shot, few-shot, and chain-of-thought

## Project Components

### Task 1 - Extractor

Reads the input PDF documents and identifies numbered security
recommendations. Gemma classifies the recommendations into key
data elements using zero-shot, few-shot, and chain-of-thought
prompting.

LLM responses are validated to detect missing, duplicate, or
invented recommendation IDs. Invalid responses are retried.
Checkpointing is used to save valid responses and avoid
unnecessary repeated model execution.

The original recommendation titles are preserved in the
generated YAML files.

### Task 2 — Comparator

Compares the generated YAML files to identify differences between element names and their associated security requirements.

### Task 3 — Executor

Maps the identified differences to applicable Hadolint rules, scans Dockerfiles, and generates a CSV containing the detected violations.

### Task 4 — Repository Organization

Contains the project documentation, dependencies, automated tests, and execution instructions.

## Environment Setup

Create a Python virtual environment:

```powershell
python -m venv .venv
```

Activate the environment on Windows:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the required dependencies:

```powershell
python -m pip install -r requirements.txt
```

Authenticate with Hugging Face:

```powershell
hf auth login
```

Download Hadolint and place the executable in the project directory as `hadolint.exe`.

Place the input PDF documents inside the `inputs` directory and extract the Dockerfile dataset into `inputs/dockerfiles`.

## Running the Program

```powershell
python main.py inputs/docker-cis-v0.pdf inputs/docker-cis-v1.pdf
```

For development and testing, the program supports limiting the number of document chunks and Dockerfiles processed:

```powershell
python main.py inputs/docker-cis-v0.pdf inputs/docker-cis-v1.pdf --max-chunks 1 --max-files 100
```

Previously generated YAML files can also be reused with the `--reuse-yaml` argument.

## Running the Executable

A Windows executable was created using PyInstaller.

Display the available command-line arguments:

```powershell
.\dist\SecurityProject\SecurityProject.exe --help
```

Run the executable using previously generated YAML files:

```powershell
.\dist\SecurityProject\SecurityProject.exe inputs/docker-cis-v0.pdf inputs/docker-cis-v1.pdf --reuse-yaml --max-files 100
```

The executable requires the accompanying _internal directory,
input documents, and Hadolint executable.

## Running Automated Tests

```powershell
python -m pytest tests -v
```

The project contains 13 unit tests covering the Extractor, Comparator, and Executor.

## Output Files

Generated results are stored in the `outputs` directory.

- YAML files containing the extracted security requirements
- `llm_output.txt`
- `element_names.txt`
- `element_requirements.txt`
- `hadolint_rules.txt`
- `scan_results.csv`

The CSV output contains the following columns:

`FilePath`, `DefaultSeverity`, `RULEID`, `COUNT`

## Experimental Results

All three Docker security documents were processed using
Gemma with GPU acceleration through Google Colab.

| Document | Extracted Recommendation Titles |
|---|---:|
| docker-cis-v0 | 117 |
| docker-cis-v1 | 117 |
| docker-cis-v2 | 118 |
| Total | 352 |

All five input combinations were successfully executed using
100 Dockerfiles per combination.

| Input Combination | Element Differences | Requirement Differences | Hadolint Mapping |
|---|---:|---:|---|
| v0 vs v1 | 0 | 2 | NO MAPPING FOUND |
| v0 vs v2 | 125 | 143 | DL3006 |
| v1 vs v2 | 125 | 141 | DL3006 |
| v1 vs v1 | 0 | 0 | NO DIFFERENCES FOUND |
| v2 vs v2 | 0 | 0 | NO DIFFERENCES FOUND |

An independent comparison of the original recommendation
titles identified two underlying changes:

- docker.socket was changed to docker.sock.
- A recommendation prohibiting the devicemapper storage
  driver was added in v2.

All 13 automated tests passed locally. The packaged executable
was also successfully tested using previously generated YAML
files and 100 Dockerfiles.

## Current Limitations

The following limitations were identified during development
and testing:

- The extractor focuses on numbered recommendation titles
  rather than every requirement in the supporting paragraphs.

- Gemma sometimes assigns different element names to identical
  requirements, resulting in additional reported differences.

- Keyword-based Hadolint mapping may produce false positives.
  For example, DL3006 does not directly address the devicemapper
  storage driver requirement.

- Rule-specific execution currently filters reported violations
  rather than disabling unrelated rules during execution.

- Full-document recommendation extraction was completed.
  However, the archived experimental reports currently cover
  100 Dockerfiles per input combination rather than the
  complete dataset.

- Fresh LLM extraction through the packaged executable has
  not been independently verified.

- Processing large datasets and running LLM inference can
  require considerable time and computing resources.

## Final Comparison Results

During testing, the LLM assigned different element names to identical security requirements across document versions. This resulted in more reported differences than expected.

To resolve this issue, a normalization script was developed to assign consistent element names to identical requirements, using v0 as the initial reference. The original LLM-generated results were preserved.

| Comparison | Element Differences | Requirement Differences |
|---|---:|---:|
| v0 vs v1 | 0 | 2 |
| v0 vs v2 | 1 | 3 |
| v1 vs v2 | 1 | 1 |
| v1 vs v1 | 0 | 0 |
| v2 vs v2 | 0 | 0 |

The identified changes concern Docker socket auditing and the devicemapper storage driver. Neither has a directly applicable Hadolint rule in the implemented mapping.

The normalized results are available in `outputs/final/`. Normalization is performed separately from the original LLM extraction and does not independently validate the semantic accuracy of every element classification.


## Full Dataset Scan Results

The complete Dockerfile archive was extracted and processed using Hadolint 2.15.1. The original archive contained 795,135 files, including 397,568 macOS metadata files. These metadata files were excluded from the final results.

| Metric | Result |
|---|---:|
| Total extracted files | 795,135 |
| Metadata files excluded | 397,568 |
| Non-metadata files attempted | 397,567 |
| Non-metadata files processed without crashing | 397,565 |
| Files causing internal Hadolint errors | 2 |
| Aggregated violation records | 1,207,383 |
| Processing rate without crashes | 99.9995% |

### Error Handling

During the initial scan, Hadolint encountered an internal error associated with rule DL3000. The scanning script was modified to split failed batches into smaller batches, isolate problematic Dockerfiles, and record errors without terminating the entire scan.

Previously completed batches were preserved through a checkpoint system, allowing execution to resume without repeating completed work.

Two Dockerfiles caused internal Hadolint errors and were excluded from the violation results. These failures are documented in `outputs/scan_errors.txt`.

### Final Results

The cleaned scan results are available in `outputs/clean_scan_results.zip`. Extracting this archive produces a CSV containing the following columns:

- FilePath
- DefaultSeverity
- RULEID
- COUNT

The uncompressed CSV is approximately 95.28 MiB, while the compressed archive is approximately 8.28 MiB.

Processing a file without crashing does not necessarily indicate that the Dockerfile is syntactically valid or free of security violations.


### Comparison Scenario Results

All five final comparison scenarios (v0-v1, v0-v2, v1-v1, v1-v2, and v2-v2) use the complete Hadolint rule set. Therefore, a single full-dataset scan was used to produce the shared results rather than repeating five identical scans.

Each comparison directory under `outputs/final/` contains its individual comparison results, Hadolint mapping, and a reference to the shared compressed CSV. This avoids unnecessary computation and duplicate storage while preserving the results for each comparison scenario.