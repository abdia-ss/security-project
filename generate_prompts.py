
from extractor import (
    zero_shot_prompt,
    few_shot_prompt,
    chain_of_thought_prompt
)

text = "[DOCUMENT CONTENT]"

with open("PROMPT.md", "w", encoding="utf-8") as file:

    file.write("# zero-shot\n\n")
    file.write(zero_shot_prompt(text))

    file.write("\n\n# few-shot\n\n")
    file.write(few_shot_prompt(text))

    file.write("\n\n# chain-of-thought\n\n")
    file.write(chain_of_thought_prompt(text))

print("PROMPT.md created successfully.")
