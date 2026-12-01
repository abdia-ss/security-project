from pathlib import Path
from pypdf import PdfReader
import torch
import yaml
import re
from transformers import AutoTokenizer, AutoModelForCausalLM
import hashlib



YAML_FORMAT = (
    "\nReturn only valid YAML.\n"
    "Map each recommendation ID to an element name.\n"
    "Do not invent or repeat recommendation IDs.\n"
)




def read_documents(file1, file2):
    documents = []

    for filename in [file1, file2]:
        path = Path(filename)

        if not path.is_file():
            raise FileNotFoundError(f"File not found: {filename}")

        if path.suffix.lower() != ".pdf":
            raise ValueError("Input must be a PDF file.")

        reader = PdfReader(path)

        if reader.is_encrypted:
            raise ValueError("PDF cannot be encrypted.")

        text = ""

        for page in reader.pages:
            text += (page.extract_text() or "") + "\n"

        if not text.strip():
            raise ValueError("PDF contains no readable text.")

        documents.append(text)

    return documents[0], documents[1]




def zero_shot_prompt(text):
    return """
Identify the key data element associated with
each numbered Docker security recommendation.

Return a YAML dictionary mapping each
recommendation ID to a short element name.

Use consistent names for related recommendations.
Include every ID exactly once.
Do not invent IDs.
Return only YAML.

Document:
""" + text


def few_shot_prompt(text):
    return """
Identify the key data elements using these examples.

Example input:
9.9.1 Enable network encryption
9.9.2 Restrict network traffic

Example output:
"9.9.1": "Network Security"
"9.9.2": "Network Security"

Follow the same format for the actual document.
Do not include the example IDs.
Include every actual ID exactly once.
Use consistent names for related recommendations.
Return only YAML.

Document:
""" + text


def chain_of_thought_prompt(text):
    return """
Analyze each Docker security recommendation.

For each recommendation:
1. Identify its recommendation ID.
2. Determine its main security-related element.
3. Assign a short, descriptive element name.
4. Use the same name for closely related elements.
5. Verify that every ID has an element name.

Return a YAML dictionary.

Each key must be a recommendation ID.
Each value must be an element name.

Required output format:
"recommendation ID": "element name"

Do not return a list of IDs.
Do not return explanations.
Do not invent IDs.
Return only the final YAML dictionary.

Document:
""" + text




def save_llm_output(model_name, prompt, prompt_type,
                    response, filename):

    with open(filename, "a", encoding="utf-8") as file:
        file.write("*LLM Name*\n")
        file.write(model_name + "\n\n")

        file.write("*Prompt Used*\n")
        file.write(prompt + "\n\n")

        file.write("*Prompt Type*\n")
        file.write(prompt_type + "\n\n")

        file.write("*LLM Output*\n")
        file.write(response + "\n\n")

        file.write("-" * 50 + "\n\n")



def extract_recommendations(text):

    pattern = (
        r"(?m)^[ \t]*(\d+(?:\.\d+)+)[ \t]+"
        r"((?:(?!\n[ \t]*\d+(?:\.\d+)+[ \t]).)*?)"
        r"\s*\((?:Manual|Automated)\)"
    )

    matches = re.findall(
        pattern,
        text,
        re.DOTALL
    )

    recommendations = {}

    for number, title in matches:

        title = " ".join(title.split())

        recommendations[number] = title

    if not recommendations:
        raise ValueError(
            "No security recommendations found."
        )

    return recommendations



class UniqueKeyLoader(yaml.SafeLoader):
    pass


def check_duplicate_keys(loader, node):

    mapping = {}

    for key_node, value_node in node.value:

        key = loader.construct_scalar(key_node)

        if key in mapping:
            raise ValueError(
                f"Duplicate YAML key: {key}"
            )

        mapping[key] = loader.construct_object(value_node)

    return mapping


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG,
    check_duplicate_keys
)



def validate_response(response, expected_ids):

    clean = re.sub(
        r"```(?:yaml|yml)?",
        "",
        response
    ).strip()

    try:
        data = yaml.load(
            clean,
            Loader=UniqueKeyLoader
        )

    except (yaml.YAMLError, ValueError, TypeError):
        return None

    if not isinstance(data, dict):
        return None

    validated = {}

    for recommendation_id, name in data.items():

        recommendation_id = str(recommendation_id)

        if recommendation_id in validated:
            return None

        if not isinstance(name, str):
            return None

        name = name.strip()

        if not name:
            return None

        validated[recommendation_id] = name

    if set(validated.keys()) != set(expected_ids):
        return None

    return validated



def extract_kdes(file1, file2, max_chunks=None,
                 generator=None, output_dir="outputs"):

    model_name = "google/gemma-3-1b-it"

    doc1, doc2 = read_documents(file1, file2)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    checkpoint_dir = output_dir / "checkpoints"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)

    log_file = output_dir / "llm_output.txt"
    log_file.write_text("", encoding="utf-8")

    # Load Gemma only once
    if generator is None:
        print("Loading Gemma model...")

        tokenizer = AutoTokenizer.from_pretrained(model_name)

        device = "cuda" if torch.cuda.is_available() else "cpu"

        model = AutoModelForCausalLM.from_pretrained(
            model_name,
            dtype=torch.float16 if device == "cuda" else torch.float32
        )

        model = model.to(device)
        model.eval()

        def generator(prompt):
            messages = [
                {"role": "user", "content": prompt}
            ]

            inputs = tokenizer.apply_chat_template(
                messages,
                add_generation_prompt=True,
                tokenize=True,
                return_dict=True,
                return_tensors="pt"
            ).to(device)

            with torch.no_grad():
                outputs = model.generate(
                    **inputs,
                    max_new_tokens=768,
                    do_sample=False,
                    repetition_penalty=1.1
                )

            return tokenizer.decode(
                outputs[0][inputs["input_ids"].shape[1]:],
                skip_special_tokens=True
            )

    # Store the three prompting techniques
    prompts = [
        ("zero-shot", zero_shot_prompt),
        ("few-shot", few_shot_prompt),
        ("chain-of-thought", chain_of_thought_prompt)
    ]

    documents = [
        (file1, doc1),
        (file2, doc2)
    ]

    results = {}

    for position, (filename, text) in enumerate(documents, 1):

        document_name = Path(filename).stem

        print("\nProcessing:", document_name)

        # Reuse results for identical documents
        if position == 2 and doc1 == doc2:
            results[position] = results[1]

        else:
            elements = {}

            
            
            # Extract numbered security recommendations
            recommendations = extract_recommendations(text)

            print(
                "Recommendations found:",
                len(recommendations)
            )

            recommendation_ids = list(recommendations.keys())

            # Process five recommendations at a time
            chunk_size = 5

            chunks = []

            for i in range(
                0, len(recommendation_ids), chunk_size
            ):

                batch_ids = recommendation_ids[i:i + chunk_size]

                batch = {}

                for recommendation_id in batch_ids:
                    batch[recommendation_id] = (
                        recommendations[recommendation_id]
                    )

                chunks.append(batch)



            if max_chunks is not None:
                chunks = chunks[:max_chunks]

            
            
            for index, chunk in enumerate(chunks, 1):

                chunk_text = "\n".join(
                    f"{number} {title}"
                    for number, title in chunk.items()
                )

                expected_ids = set(chunk.keys())

                valid_responses = {}

                for prompt_type, prompt_function in prompts:

                    print(
                        f"Chunk {index}/{len(chunks)} "
                        f"- {prompt_type}",
                        flush=True
                    )

                    prompt = prompt_function(chunk_text)

                    validated = None

                    # Allow up to three attempts
                    for attempt in range(3):

                        current_prompt = prompt

                        if attempt > 0:
                            current_prompt += (
                                "\nReturn a dictionary containing "
                                "exactly these IDs: "
                                + ", ".join(sorted(expected_ids))
                                + "\nEach ID must have an element name."
                                + f"\nCorrection attempt: {attempt}"
                            )

                        checkpoint_id = hashlib.sha256(
                            (
                                model_name
                                + "|id-based-v1|"
                                + current_prompt
                            ).encode("utf-8")
                        ).hexdigest()

                        checkpoint_file = checkpoint_dir / (
                            checkpoint_id + ".txt"
                        )

                        if checkpoint_file.exists():

                            print("Using saved response.")

                            response = checkpoint_file.read_text(
                                encoding="utf-8"
                            )

                        else:
                            response = generator(current_prompt)

                        save_llm_output(
                            model_name,
                            current_prompt,
                            prompt_type,
                            response,
                            log_file
                        )

                        validated = validate_response(
                            response,
                            expected_ids
                        )

                        if validated is not None:

                            temp_file = checkpoint_file.with_suffix(
                                ".tmp"
                            )

                            temp_file.write_text(
                                response,
                                encoding="utf-8"
                            )

                            temp_file.replace(checkpoint_file)

                            print("Valid response.")
                            break

                        else:

                            print(
                                f"Invalid response. "
                                f"Attempt {attempt + 1}/3"
                            )

                            if checkpoint_file.exists():
                                checkpoint_file.unlink()

                    if validated is not None:
                        valid_responses[prompt_type] = validated

                # Stop if every prompting technique failed
                if not valid_responses:
                    raise ValueError(
                        f"All prompts failed for chunk {index}"
                    )

                # Prefer chain-of-thought, then few-shot,
                # then zero-shot
                selected = None

                for technique in [
                    "chain-of-thought",
                    "few-shot",
                    "zero-shot"
                ]:

                    if technique in valid_responses:
                        selected = valid_responses[technique]
                        break

                # Reconstruct original requirements
                for recommendation_id, name in selected.items():

                    key = name.lower().strip()

                    if key not in elements:

                        elements[key] = {
                            "name": name,
                            "requirements": []
                        }

                    requirement = chunk[recommendation_id]

                    if requirement not in elements[key]["requirements"]:

                        elements[key]["requirements"].append(
                            requirement
                        )


            # Create the required nested dictionary
            final_data = {}

            for number, element in enumerate(
                elements.values(), 1
            ):
                final_data[f"element{number}"] = element

            if not final_data:
                raise ValueError(
                    f"No valid KDEs extracted from {filename}"
                )

            results[position] = final_data

        # Save the YAML file
        output_file = output_dir / (
            f"{document_name}-input{position}-kdes.yaml"
        )

        with open(output_file, "w", encoding="utf-8") as file:
            yaml.safe_dump(
                results[position],
                file,
                sort_keys=False,
                allow_unicode=True
            )

        print("Saved:", output_file)

    return results[1], results[2]


