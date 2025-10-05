# Feature: JSONL File Upload Support

## Feature Description
Add support for uploading JSONL (JSON Lines) files to the Natural Language SQL Interface application. JSONL files contain newline-delimited JSON objects, where each line is a valid JSON object. This feature will parse JSONL files, flatten nested structures, handle nested lists, and create SQLite tables from the data—following the same pattern as existing CSV and JSON file uploads.

The feature will:
- Parse JSONL files line-by-line to collect all possible fields across all records
- Flatten nested objects using a configurable delimiter (`__` by default)
- Flatten nested lists using index notation (e.g., `items_0`, `items_1`)
- Store the delimiter as a configurable constant
- Update the UI to inform users about JSONL upload support
- Provide test JSONL files for validation

## User Story
As a data analyst
I want to upload JSONL files to the SQL interface
So that I can query newline-delimited JSON data using natural language without manual data transformation

## Problem Statement
Currently, the application only supports CSV and JSON (array format) file uploads. Many data sources export data in JSONL format (newline-delimited JSON), which is more efficient for large datasets and streaming data. Users cannot directly upload and query JSONL files, requiring manual conversion to supported formats.

Additionally, nested JSON structures (common in JSONL data) are not properly flattened, making it difficult to query hierarchical data in SQL.

## Solution Statement
Extend the file processor to support JSONL files by:
1. Adding a `convert_jsonl_to_sqlite()` function that reads the entire file to discover all possible fields
2. Implementing field flattening logic for nested objects and arrays using configurable delimiters
3. Creating a constants module to store the delimiter configuration
4. Updating the server endpoint to accept `.jsonl` files
5. Updating the frontend UI to display JSONL as a supported format
6. Creating comprehensive test JSONL files with various data structures

## Relevant Files
Use these files to implement the feature:

- **app/server/core/file_processor.py** - Contains CSV and JSON conversion logic. Will add `convert_jsonl_to_sqlite()` function here following existing patterns.
- **app/server/server.py** - FastAPI server with `/api/upload` endpoint. Will update file type validation to accept `.jsonl` files (line 77).
- **app/server/tests/core/test_file_processor.py** - Contains tests for file processing. Will add comprehensive JSONL tests.
- **app/server/core/sql_security.py** - Security validation for identifiers. Will be used to validate flattened column names.
- **app/server/core/data_models.py** - Pydantic models for API requests/responses. No changes needed (already supports generic schema).
- **app/client/src/main.ts** - Frontend file upload logic. Will update UI text to mention JSONL support.
- **app/client/index.html** - Main HTML file with upload modal. Will update to display JSONL as supported format.

### New Files
- **app/server/core/constants.py** - New file to store configurable constants including the field delimiter (`__`) and list index delimiter (`_`)
- **app/server/tests/assets/test_simple.jsonl** - Simple JSONL test file with flat structure
- **app/server/tests/assets/test_nested.jsonl** - Complex JSONL test file with nested objects and arrays

## Implementation Plan

### Phase 1: Foundation
Create the constants module and implement the core JSONL parsing and flattening logic. This phase focuses on:
- Setting up the constants file with delimiter configuration
- Building the field discovery and flattening utilities
- Implementing the main JSONL to SQLite conversion function

### Phase 2: Core Implementation
Integrate the JSONL functionality into the existing file upload pipeline:
- Update the server endpoint to accept JSONL files
- Add security validation for flattened column names
- Create comprehensive test files covering various JSONL structures

### Phase 3: Integration
Connect the backend changes to the frontend and validate end-to-end:
- Update UI to inform users about JSONL support
- Run all tests to ensure no regressions
- Test the feature with sample JSONL files through the full upload flow

## Step by Step Tasks

### Create Constants Module
- Create `app/server/core/constants.py` with delimiter constants:
  - `NESTED_FIELD_DELIMITER = "__"` for nested object fields (e.g., `user__address__city`)
  - `LIST_INDEX_DELIMITER = "_"` for list item indices (e.g., `items_0`, `items_1`)
- Add docstring explaining the purpose and usage of these constants
- Export constants for use in other modules

### Implement Field Flattening Utilities
- In `app/server/core/file_processor.py`, create helper function `flatten_dict()` that:
  - Takes a nested dictionary and returns a flat dictionary with concatenated keys
  - Uses `NESTED_FIELD_DELIMITER` to join nested object keys
  - Handles lists by creating separate columns for each index using `LIST_INDEX_DELIMITER` and index number
  - Handles edge cases: None values, empty lists, deeply nested structures
  - Uses recursion to handle arbitrary nesting depth
- Create helper function `discover_all_fields()` that:
  - Takes a list of flattened dictionaries
  - Returns a set of all unique field names across all records
  - Ensures schema consistency even when records have different fields

### Implement JSONL to SQLite Conversion
- In `app/server/core/file_processor.py`, create `convert_jsonl_to_sqlite()` function:
  - Parse JSONL file line-by-line, collecting all JSON objects
  - Handle malformed lines gracefully (skip and log warnings)
  - Flatten each record using `flatten_dict()`
  - Use `discover_all_fields()` to get complete schema
  - Convert to pandas DataFrame with all discovered fields
  - Fill missing fields with None/NULL
  - Clean column names (lowercase, replace spaces/hyphens with underscores)
  - Use `sanitize_table_name()` for table name validation
  - Follow same pattern as `convert_csv_to_sqlite()` and `convert_json_to_sqlite()`
  - Use `execute_query_safely()` for all database operations
  - Return same structure: `{'table_name', 'schema', 'row_count', 'sample_data'}`
- Wrap in try/except and raise clear error messages

### Update Server Endpoint
- In `app/server/server.py`, update the `/api/upload` endpoint:
  - Modify file type validation (line 77) to accept `.jsonl` files: `if not file.filename.endswith(('.csv', '.json', '.jsonl'))`
  - Add conditional logic to route JSONL files to `convert_jsonl_to_sqlite()`
  - Import the new conversion function
  - Ensure error handling covers JSONL processing errors

### Create Test JSONL Files
- Create `app/server/tests/assets/test_simple.jsonl` with:
  - 3-5 records with consistent flat structure
  - Fields: id (int), name (string), email (string), active (boolean)
  - Each line is a valid JSON object
  - No nested structures for baseline testing
- Create `app/server/tests/assets/test_nested.jsonl` with:
  - 3-5 records with nested objects and arrays
  - Include: nested user object (name, address with city/state), tags array, metadata object
  - Test various nesting depths and list lengths
  - Include one record with missing optional fields
  - Include one record with empty list

### Write Comprehensive Tests
- In `app/server/tests/core/test_file_processor.py`, add test class `TestJsonlProcessor`:
  - `test_flatten_dict_simple()` - Test flattening flat dictionary (no-op)
  - `test_flatten_dict_nested_object()` - Test nested object flattening with `__` delimiter
  - `test_flatten_dict_nested_list()` - Test list flattening with `_0`, `_1` notation
  - `test_flatten_dict_complex()` - Test deeply nested structure with objects and lists
  - `test_discover_all_fields()` - Test field discovery across inconsistent records
  - `test_convert_jsonl_to_sqlite_simple()` - Test simple JSONL file conversion
  - `test_convert_jsonl_to_sqlite_nested()` - Test complex nested JSONL conversion
  - `test_convert_jsonl_to_sqlite_column_naming()` - Verify column name cleaning
  - `test_convert_jsonl_to_sqlite_missing_fields()` - Test records with different fields
  - `test_convert_jsonl_to_sqlite_invalid_jsonl()` - Test malformed JSONL handling
  - `test_convert_jsonl_to_sqlite_empty_file()` - Test empty file handling
- Follow existing test patterns using fixtures and real test files
- Use test_db fixture to mock database connections

### Update Frontend UI
- In `app/client/index.html`, locate the upload modal section
- Update the file format text to include JSONL:
  - Change "Drag and drop .csv or .json files" to "Drag and drop .csv, .json, or .jsonl files"
  - Update any other references to supported file types
- In `app/client/src/main.ts`, update the file validation logic:
  - No code changes needed since backend handles validation
  - Verify error messages properly display for unsupported formats

### Run Validation Commands
- Execute `cd app/server && uv run pytest tests/core/test_file_processor.py -v` to validate all file processor tests pass
- Execute `cd app/server && uv run pytest` to validate all tests pass with zero regressions
- Start the application with `./scripts/start.sh`
- Manually test uploading the test JSONL files through the UI
- Verify tables are created with properly flattened columns
- Verify natural language queries work against JSONL-generated tables
- Test edge cases: re-uploading same file, uploading files with different schemas

## Testing Strategy

### Unit Tests
- **Field Flattening Tests**: Test `flatten_dict()` with various nested structures including:
  - Flat objects (no-op)
  - Single-level nested objects
  - Multi-level nested objects (3+ levels deep)
  - Lists of primitives
  - Lists of objects
  - Mixed nesting (objects containing lists containing objects)
  - Edge cases: empty objects, empty lists, None values

- **Field Discovery Tests**: Test `discover_all_fields()` with:
  - Identical records (all same fields)
  - Records with different fields
  - Records with overlapping fields
  - Empty list of records

- **JSONL Conversion Tests**: Test `convert_jsonl_to_sqlite()` with:
  - Valid simple JSONL files
  - Valid complex JSONL files with nesting
  - JSONL with inconsistent schemas
  - Malformed JSONL (invalid JSON lines)
  - Empty files
  - Files with blank lines
  - Files with very long lines

### Integration Tests
- **End-to-End Upload Tests**:
  - Upload test_simple.jsonl through the API endpoint
  - Verify table creation and schema correctness
  - Upload test_nested.jsonl and verify field flattening
  - Verify sample data returned matches expectations
  - Query the created tables using natural language

- **Security Tests**:
  - Verify flattened column names pass security validation
  - Test JSONL files with potentially malicious field names
  - Verify SQL injection protection applies to JSONL-generated tables

### Edge Cases
- **Schema Consistency**: Records with completely different fields across lines
- **Large Files**: JSONL file with thousands of lines
- **Deep Nesting**: Objects nested 5+ levels deep
- **Large Arrays**: Lists with 50+ items
- **Special Characters**: Field names with Unicode, special characters, spaces
- **Mixed Types**: Same field with different types across records (string vs number)
- **Null Handling**: Records with explicit null values vs missing fields
- **Boolean Values**: Ensure booleans are properly handled in SQLite
- **Numeric Precision**: Large numbers, decimals, scientific notation

## Acceptance Criteria
- ✅ Users can upload `.jsonl` files through the drag-and-drop interface
- ✅ JSONL files are parsed line-by-line with complete field discovery
- ✅ Nested objects are flattened using `__` delimiter (e.g., `user__name`)
- ✅ Nested lists are flattened using `_N` notation (e.g., `tags_0`, `tags_1`)
- ✅ Delimiter constants are stored in `app/server/core/constants.py`
- ✅ Records with different fields are handled (NULL for missing fields)
- ✅ Column names are properly sanitized and validated
- ✅ SQLite tables are created successfully from JSONL data
- ✅ Sample data and schema are returned in the upload response
- ✅ UI displays JSONL as a supported file format
- ✅ Test files exist in `app/server/tests/assets/` directory
- ✅ All unit tests pass for JSONL functionality
- ✅ All integration tests pass with no regressions
- ✅ Uploaded JSONL data can be queried using natural language
- ✅ Security validations apply to flattened column names
- ✅ Error messages are clear for malformed JSONL files

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestJsonlProcessor -v` - Run JSONL-specific tests
- `cd app/server && uv run pytest tests/core/test_file_processor.py -v` - Run all file processor tests
- `cd app/server && uv run pytest` - Run server tests to validate the feature works with zero regressions
- `./scripts/start.sh` - Start the application for manual testing
- Manual validation: Upload `test_simple.jsonl` and verify table creation
- Manual validation: Upload `test_nested.jsonl` and verify field flattening
- Manual validation: Run natural language query against JSONL-generated tables
- Manual validation: Verify UI displays correct supported file formats

## Notes

### Implementation Considerations
- **Standard Library Only**: Use only Python standard library for JSONL parsing (use `json.loads()` per line). Already have pandas for DataFrame operations.
- **Memory Efficiency**: Read entire file to discover schema, but consider streaming approach for very large files in future optimization.
- **Field Naming**: Flattened field names must pass existing SQL security validation (`validate_identifier()`).
- **Type Inference**: Let pandas infer types from the data (same as JSON processing).
- **Delimiter Configuration**: Store delimiters in constants file for easy updates if needed.

### Future Enhancements
- Add configuration UI for customizing delimiters
- Support for nested object unpacking (creating related tables)
- Streaming JSONL processing for extremely large files
- Progress indicator for large file uploads
- Schema preview before confirming upload
- Option to skip malformed lines vs fail entire upload

### Technical Debt
None anticipated. Following existing patterns in codebase.

### Related Features
- This feature complements the existing CSV and JSON upload functionality
- Flattening logic could be reused for nested JSON array uploads
- Consider refactoring CSV/JSON/JSONL converters to share common code (DRY principle)
