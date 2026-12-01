
from executor import (
    read_difference_files,
    map_hadolint_rules,
    execute_hadolint,
    generate_csv
)

names, requirements = read_difference_files(
    "outputs/element_names.txt",
    "outputs/element_requirements.txt"
)

rules = map_hadolint_rules(
    names,
    requirements
)

print("Hadolint rule mapping:")
print(rules)

dataframe = execute_hadolint(
    "outputs/hadolint_rules.txt",
    "inputs/dockerfiles",
    max_files=100
)

print("\nScan results:")
print(dataframe.head(10))

generate_csv(dataframe)

print("\nExecutor completed successfully.")
