"""
Constants for file processing and data conversion.

This module contains configuration constants used throughout the file processing system,
particularly for handling nested data structures in JSON and JSONL files.
"""

# Delimiter for flattening nested object keys
# Example: {"user": {"name": "John"}} becomes {"user__name": "John"}
NESTED_FIELD_DELIMITER = "__"

# Prefix for array item indexing when flattening arrays
# Example: {"tags": ["python", "sql"]} becomes {"tags_0": "python", "tags_1": "sql"}
ARRAY_INDEX_PREFIX = "_"
