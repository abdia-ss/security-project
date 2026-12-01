from pathlib import Path
import yaml

output = Path("outputs/normalized")
output.mkdir(parents=True, exist_ok=True)

sources = {
    "v0": "outputs/v0-v1/docker-cis-v0-input1-kdes.yaml",
    "v1": "outputs/v0-v1/docker-cis-v1-input2-kdes.yaml",
    "v2": "outputs/v0-v2/docker-cis-v2-input2-kdes.yaml"
}

reference_names = {}

for version, filename in sources.items():

    with open(filename, encoding="utf-8") as file:
        data = yaml.safe_load(file)

    grouped = {}
    changed = 0

    for element in data.values():

        original_name = element["name"].strip()

        for requirement in element["requirements"]:

            requirement = requirement.strip()

            if requirement not in reference_names:
                reference_names[requirement] = original_name

            name = reference_names[requirement]

            if name != original_name:
                changed += 1

            if name not in grouped:
                grouped[name] = []

            if requirement not in grouped[name]:
                grouped[name].append(requirement)

    normalized = {}

    for index, (name, requirements) in enumerate(
        grouped.items(), start=1
    ):
        normalized[f"element{index}"] = {
            "name": name,
            "requirements": requirements
        }

    destination = output / f"docker-cis-{version}.yaml"

    with destination.open("w", encoding="utf-8") as file:
        yaml.safe_dump(
            normalized,
            file,
            sort_keys=False
        )

    print(f"Document: {version}")
    print(f"Elements: {len(normalized)}")
    print(f"Requirements: {sum(len(r) for r in grouped.values())}")
    print(f"Names normalized: {changed}")
    print(f"Saved: {destination}")
    print()