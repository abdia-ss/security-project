# zero-shot


Identify the key data element associated with
each numbered Docker security recommendation.

Return a YAML dictionary mapping each
recommendation ID to a short element name.

Use consistent names for related recommendations.
Include every ID exactly once.
Do not invent IDs.
Return only YAML.

Document:
[DOCUMENT CONTENT]

# few-shot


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
[DOCUMENT CONTENT]

# chain-of-thought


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
[DOCUMENT CONTENT]