
import argparse
from pathlib import Path

from extractor import extract_kdes

from comparator import (
    read_yaml_files,
    compare_element_names,
    compare_element_requirements
)

from executor import (
    read_difference_files,
    map_hadolint_rules,
    execute_hadolint,
    generate_csv
)


def main():

    parser = argparse.ArgumentParser(
        description="Docker Security Requirements Analyzer"
    )

    parser.add_argument("file1")
    parser.add_argument("file2")

    parser.add_argument(
        "--dockerfiles",
        default="inputs/dockerfiles"
    )

    parser.add_argument(
        "--hadolint",
        default="hadolint.exe"
    )

    parser.add_argument(
        "--max-chunks",
        type=int,
        default=None
    )

    parser.add_argument(
        "--max-files",
        type=int,
        default=None
    )

    parser.add_argument(
        "--reuse-yaml",
        action="store_true"
    )

    args = parser.parse_args()

    output_dir = Path("outputs")
    output_dir.mkdir(exist_ok=True)

    yaml1 = output_dir / (
        Path(args.file1).stem + "-input1-kdes.yaml"
    )

    yaml2 = output_dir / (
        Path(args.file2).stem + "-input2-kdes.yaml"
    )

    print("\nTASK 1: EXTRACTOR")

    if args.reuse_yaml:

        print("Using previously generated YAML files.")

    else:

        extract_kdes(
            args.file1,
            args.file2,
            max_chunks=args.max_chunks
        )

    print("\nTASK 2: COMPARATOR")

    data1, data2 = read_yaml_files(yaml1, yaml2)

    names = compare_element_names(data1, data2)

    requirements = compare_element_requirements(
        data1, data2
    )

    print("Different element names:", len(names))
    print("Different requirements:", len(requirements))

    print("\nTASK 3: EXECUTOR")

    names, requirements = read_difference_files(
        output_dir / "element_names.txt",
        output_dir / "element_requirements.txt"
    )

    rules = map_hadolint_rules(names, requirements)

    print("Hadolint rules:")
    print(rules)

    dataframe = execute_hadolint(
        output_dir / "hadolint_rules.txt",
        args.dockerfiles,
        hadolint_path=args.hadolint,
        max_files=args.max_files
    )

    generate_csv(dataframe)

    print("\nAll tasks completed successfully.")
    print("Results saved in:", output_dir)


if __name__ == "__main__":
    main()
