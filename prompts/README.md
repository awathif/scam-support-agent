# Prompt inventory

[`intent-advisory-1.txt`](intent-advisory-1.txt) is the optional Responses API classifier's instruction. [`src/model.py`](../src/model.py) loads it by version, submits a language and allowlisted feature tags, and validates the resulting intent. [`src/replies.py`](../src/replies.py) contains the English, Malay and Manglish customer templates. The audit uses `customer-templates-1` alone in local-only mode and appends `intent-advisory-1` when model advice is enabled.
