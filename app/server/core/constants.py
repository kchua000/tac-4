"""
Configuration constants for the application.

This module contains constants used throughout the application,
particularly for data processing and field name formatting.
"""

# Delimiter for nested object field names
# Example: {"user": {"name": "John"}} -> "user__name"
NESTED_FIELD_DELIMITER = "__"

# Delimiter for list item indices
# Example: {"items": ["a", "b", "c"]} -> "items_0", "items_1", "items_2"
LIST_INDEX_DELIMITER = "_"
