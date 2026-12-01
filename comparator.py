
from pathlib import Path
import yaml


def read_yaml_files(file1, file2):

    documents = []

    for filename in [file1, file2]:

        path = Path(filename)

        if not path.is_file():
            raise FileNotFoundError(
                f"File not found: {filename}"
            )

        if path.suffix.lower() not in [".yaml", ".yml"]:
            raise ValueError("Input must be a YAML file.")

        with open(path, "r", encoding="utf-8") as file:
            data = yaml.safe_load(file)

        if not isinstance(data, dict):
            raise ValueError("Invalid YAML structure.")

        documents.append(data)

    return documents[0], documents[1]



def compare_element_names(data1, data2,
                          output_file="outputs/element_names.txt"):

    names1 = set()
    names2 = set()

    for element in data1.values():
        names1.add(element["name"].strip().lower())

    for element in data2.values():
        names2.add(element["name"].strip().lower())

    # Find names that exist in only one document
    differences = names1.symmetric_difference(names2)

    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:

        if not differences:
            file.write(
                "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES"
            )

        else:
            for name in sorted(differences):
                file.write(name + "\n")

    return differences



def compare_element_requirements(
        data1, data2,
        output_file="outputs/element_requirements.txt"):

    requirements1 = set()
    requirements2 = set()

    for element in data1.values():

        name = element["name"].strip().lower()

        for requirement in element["requirements"]:
            requirements1.add(
                (name, requirement.strip())
            )

    for element in data2.values():

        name = element["name"].strip().lower()

        for requirement in element["requirements"]:
            requirements2.add(
                (name, requirement.strip())
            )

    differences = requirements1.symmetric_difference(
        requirements2
    )

    path = Path(output_file)
    path.parent.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as file:

        if not differences:
            file.write(
                "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS"
            )

        else:
            for name, requirement in sorted(differences):
                file.write(f"{name},{requirement}\n")

    return differences
