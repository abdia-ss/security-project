
from comparator import (
    read_yaml_files,
    compare_element_names,
    compare_element_requirements
)

data1, data2 = read_yaml_files(
    "outputs/docker-cis-v0-input1-kdes.yaml",
    "outputs/docker-cis-v1-input2-kdes.yaml"
)

names = compare_element_names(data1, data2)

requirements = compare_element_requirements(
    data1, data2
)

print("Different element names:", len(names))
print("Different requirements:", len(requirements))

print("Comparison completed successfully.")
