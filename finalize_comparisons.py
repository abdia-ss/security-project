from pathlib import Path
import shutil

from comparator import (
    read_yaml_files,
    compare_element_names,
    compare_element_requirements
)

from executor import (
    read_difference_files,
    map_hadolint_rules
)

combinations = [
    ("v0", "v1"),
    ("v0", "v2"),
    ("v1", "v2"),
    ("v1", "v1"),
    ("v2", "v2")
]

for v1, v2 in combinations:

    folder = Path(f"outputs/final/{v1}-{v2}")
    folder.mkdir(parents=True, exist_ok=True)

    source1 = f"outputs/normalized/docker-cis-{v1}.yaml"
    source2 = f"outputs/normalized/docker-cis-{v2}.yaml"

    file1 = folder / f"docker-cis-{v1}-input1-kdes.yaml"
    file2 = folder / f"docker-cis-{v2}-input2-kdes.yaml"

    shutil.copyfile(source1, file1)
    shutil.copyfile(source2, file2)

    a, b = read_yaml_files(file1, file2)

    names_file = folder / "element_names.txt"
    requirements_file = folder / "element_requirements.txt"
    rules_file = folder / "hadolint_rules.txt"

    name_diff = compare_element_names(a, b, names_file)

    req_diff = compare_element_requirements(
        a, b, requirements_file
    )

    names, requirements = read_difference_files(
        names_file, requirements_file
    )

    rules = map_hadolint_rules(
        names, requirements, rules_file
    )

    print(f"\nComparison: {v1} vs {v2}")
    print("Element differences:", len(name_diff))
    print("Requirement differences:", len(req_diff))
    print("Hadolint rules:", rules)

print("\nAll five comparison reports generated.")