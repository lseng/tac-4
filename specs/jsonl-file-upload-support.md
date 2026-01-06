# Feature: JSONL File Upload Support

## Feature Description
Add support for uploading JSONL (JSON Lines) files to the Natural Language SQL Interface application. JSONL files contain one JSON object per line, making them ideal for streaming large datasets. This feature will automatically detect all possible fields across all lines in the file, flatten nested objects and arrays using a delimiter-based naming convention, and create a single SQLite table from the JSONL data - following the same pattern as existing CSV and JSON uploads.

## User Story
As a data analyst or developer
I want to upload JSONL files to query with natural language
So that I can work with line-delimited JSON data without manual conversion

## Problem Statement
The application currently supports only CSV and JSON array uploads. JSONL (JSON Lines) is a widely-used format for large datasets, streaming data, and log files where each line contains a valid JSON object. Users working with JSONL data must manually convert their files to JSON arrays before uploading, which is inefficient and error-prone, especially for large files. Additionally, the current JSON handler doesn't properly flatten nested objects and arrays, limiting the ability to work with complex hierarchical data structures.

## Solution Statement
Implement JSONL file upload support by:
1. Creating a configurable delimiter constant (`NESTED_FIELD_DELIMITER = "__"`) for flattening nested structures
2. Adding a new `convert_jsonl_to_sqlite()` function that reads the entire file line-by-line to collect all possible fields across all records
3. Implementing field flattening logic that concatenates nested object keys with `__` and array items with `_0`, `_1`, etc.
4. Updating the server upload endpoint to accept `.jsonl` files
5. Updating the frontend UI to indicate `.jsonl` support in file upload components
6. Creating comprehensive test JSONL files with various nested structures for validation

## Relevant Files
Use these files to implement the feature:

### Backend Files
- **`app/server/core/file_processor.py`** - Contains CSV and JSON conversion logic; will add `convert_jsonl_to_sqlite()` function here. This is the primary file for implementing the core JSONL processing logic.
- **`app/server/core/constants.py`** (NEW) - Will store the nested field delimiter constant (`NESTED_FIELD_DELIMITER = "__"`) to make it configurable and centralized.
- **`app/server/server.py`** - Contains the `/api/upload` endpoint that validates file types; needs to accept `.jsonl` extension and route to the new converter function.
- **`app/server/core/data_models.py`** - Contains Pydantic models for API responses; no changes needed as existing `FileUploadResponse` model works for JSONL.

### Frontend Files
- **`app/client/index.html`** - Contains the file upload UI with file type hints in the drop zone and file input; needs to show `.jsonl` alongside `.csv` and `.json`.
- **`app/client/src/main.ts`** - Contains file upload handling logic; may need minor updates if file validation is present client-side.

### Test Files
- **`app/server/tests/core/test_file_processor.py`** - Contains tests for CSV and JSON conversion; will add comprehensive tests for JSONL conversion including nested objects, arrays, mixed structures, and edge cases.
- **`app/server/tests/assets/`** - Contains test data files; will create multiple JSONL test files with various structures.

### New Files

#### Test Assets
- **`app/server/tests/assets/test_simple.jsonl`** - Simple JSONL with flat objects for basic validation
- **`app/server/tests/assets/test_nested_objects.jsonl`** - JSONL with nested objects to test field flattening with `__` delimiter
- **`app/server/tests/assets/test_nested_arrays.jsonl`** - JSONL with arrays to test array item indexing with `_0`, `_1`, etc.
- **`app/server/tests/assets/test_mixed_fields.jsonl`** - JSONL where different lines have different fields to test schema detection across all lines
- **`app/server/tests/assets/test_complex.jsonl`** - JSONL with deeply nested objects and arrays to test complex flattening scenarios

## Implementation Plan

### Phase 1: Foundation
Create the constants file to store the delimiter configuration and implement the core field flattening logic. This establishes the foundational utilities needed for processing JSONL files with nested structures.

### Phase 2: Core Implementation
Implement the `convert_jsonl_to_sqlite()` function that reads JSONL files line-by-line, collects all possible fields, flattens nested structures, and converts the data to a pandas DataFrame for SQLite insertion. This phase includes comprehensive error handling and validation.

### Phase 3: Integration
Update the server endpoint to accept JSONL files and route them to the new converter. Update the frontend to indicate JSONL support to users. Create test files and comprehensive test cases to validate all functionality.

## Step by Step Tasks

### Create Constants File
- Create `app/server/core/constants.py` with the nested field delimiter constant
- Define `NESTED_FIELD_DELIMITER = "__"` for concatenating nested object keys
- Define `ARRAY_INDEX_PREFIX = "_"` for denoting array items (e.g., `items_0`, `items_1`)
- Add docstring explaining the delimiter usage and examples

### Implement Field Flattening Utility
- In `app/server/core/file_processor.py`, add `from .constants import NESTED_FIELD_DELIMITER, ARRAY_INDEX_PREFIX` import
- Create helper function `flatten_json_object(obj: dict, parent_key: str = "", delimiter: str = NESTED_FIELD_DELIMITER) -> dict` that:
  - Recursively flattens nested dictionaries by concatenating keys with `__`
  - Flattens arrays by creating keys like `fieldname_0`, `fieldname_1` for each array item
  - Handles primitive values (strings, numbers, booleans, None) directly
  - Returns a flat dictionary with all nested paths as keys
- Add comprehensive docstring with examples of input/output transformations

### Implement JSONL Converter Function
- In `app/server/core/file_processor.py`, create `convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]` function
- Sanitize the table name using existing `sanitize_table_name()` function
- Decode bytes to string and split by newlines to get individual JSON lines
- Parse each line as JSON (skip empty lines and invalid JSON with error logging)
- Flatten each JSON object using the `flatten_json_object()` helper
- Collect all flattened records in a list
- Extract all unique field names across all records to build complete schema
- Create pandas DataFrame from flattened records (this auto-handles missing fields with NaN/None)
- Clean column names (lowercase, replace spaces/hyphens with underscores) using existing pattern
- Connect to SQLite database and write DataFrame using `to_sql()` with `if_exists='replace'`
- Query table schema, sample data, and row count using existing secure query pattern
- Return dictionary with table_name, schema, row_count, and sample_data
- Wrap in try-except to raise Exception with descriptive error message

### Update Server Upload Endpoint
- In `app/server/server.py`, update the `/api/upload` endpoint's file type validation
- Change the file extension check from `('.csv', '.json')` to `('.csv', '.json', '.jsonl')`
- Add elif condition to handle `.jsonl` files: `elif file.filename.endswith('.jsonl'): result = convert_jsonl_to_sqlite(content, table_name)`
- Ensure proper import of `convert_jsonl_to_sqlite` from `core.file_processor`
- Test that the endpoint properly routes JSONL files to the new converter

### Update Frontend UI for JSONL Support
- In `app/client/index.html`, update line 80 to change file input accept attribute from `accept=".csv,.json"` to `accept=".csv,.json,.jsonl"`
- Update line 80 drop zone text from "Drag and drop .csv or .json files here" to "Drag and drop .csv, .json, or .jsonl files here"
- Update the README.md file to reflect JSONL support in the features list (line 8) and usage instructions (line 86)

### Create Test JSONL Files
- Create `app/server/tests/assets/test_simple.jsonl` with 3 simple flat objects (e.g., user records with id, name, email)
- Create `app/server/tests/assets/test_nested_objects.jsonl` with 3 records containing nested objects (e.g., user with address.city, address.state)
- Create `app/server/tests/assets/test_nested_arrays.jsonl` with 3 records containing arrays (e.g., user with tags array)
- Create `app/server/tests/assets/test_mixed_fields.jsonl` with 4 records where each record has different fields to test schema inference
- Create `app/server/tests/assets/test_complex.jsonl` with 2 records having deeply nested structures (3+ levels) and mixed arrays/objects

### Write Unit Tests for JSONL Processing
- In `app/server/tests/core/test_file_processor.py`, add test class or section for JSONL tests
- Write `test_convert_jsonl_to_sqlite_simple()` that loads test_simple.jsonl and validates basic conversion
- Write `test_convert_jsonl_to_sqlite_nested_objects()` that verifies nested objects are flattened with `__` delimiter
- Write `test_convert_jsonl_to_sqlite_nested_arrays()` that verifies arrays are flattened with `_0`, `_1` indexing
- Write `test_convert_jsonl_to_sqlite_mixed_fields()` that verifies schema inference across all lines (all fields collected)
- Write `test_convert_jsonl_to_sqlite_complex()` that tests deeply nested structures
- Write `test_convert_jsonl_to_sqlite_invalid_json_line()` that tests graceful handling of invalid JSON on a line
- Write `test_convert_jsonl_to_sqlite_empty_file()` that tests handling of empty JSONL file
- Write `test_convert_jsonl_to_sqlite_column_name_cleaning()` that verifies column names are cleaned per existing pattern
- Ensure all tests use the test database fixture pattern from existing tests

### End-to-End Validation
- Run the validation commands to ensure zero regressions and full functionality
- Manually test uploading each test JSONL file through the UI
- Verify that nested objects are properly flattened in the resulting table schema
- Verify that arrays are properly indexed in column names
- Verify that mixed fields across lines create a complete schema
- Test natural language queries on uploaded JSONL tables to ensure full integration

## Testing Strategy

### Unit Tests
- **Basic JSONL Parsing**: Test simple JSONL with flat objects converts correctly
- **Nested Object Flattening**: Test that `{"user": {"name": "John"}}` becomes `user__name` column
- **Array Flattening**: Test that `{"tags": ["python", "sql"]}` becomes `tags_0` and `tags_1` columns
- **Mixed Fields**: Test that JSONL where line 1 has fields A,B and line 2 has fields B,C results in schema with A,B,C
- **Deep Nesting**: Test objects nested 3+ levels deep flatten correctly
- **Column Name Cleaning**: Test that field names with spaces, hyphens, and special characters are sanitized
- **Invalid JSON Line**: Test that invalid JSON on one line doesn't fail entire upload (logs error, skips line)
- **Empty File**: Test empty JSONL file raises appropriate error
- **Large File**: Test JSONL with 1000+ lines processes efficiently

### Integration Tests
- **Server Endpoint**: Test `/api/upload` accepts `.jsonl` files and returns proper `FileUploadResponse`
- **Database Creation**: Test that JSONL upload creates queryable SQLite table with correct schema
- **Query Integration**: Test that natural language queries work on JSONL-created tables
- **Schema Endpoint**: Test that `/api/schema` correctly returns schema for JSONL-created tables
- **Frontend Upload**: Test that frontend accepts and uploads JSONL files without errors

### Edge Cases
- **Empty Lines**: JSONL with blank lines between valid JSON objects
- **Inconsistent Types**: Same field has different types across lines (string in line 1, number in line 2)
- **Very Deep Nesting**: Objects nested 5-10 levels deep
- **Large Arrays**: Arrays with 100+ items
- **Unicode Characters**: JSON with emoji, Chinese characters, special Unicode
- **Null and Empty Values**: JSON objects with null values, empty strings, empty objects/arrays
- **Mixed Nested Structures**: Objects containing arrays containing objects
- **Field Name Conflicts**: Nested structure creates field name that conflicts with existing field after flattening
- **Extremely Large Fields**: JSON objects with very long string values (10KB+ in single field)

## Acceptance Criteria
- [ ] JSONL files can be uploaded through the web interface
- [ ] Server endpoint accepts `.jsonl` file extension
- [ ] Frontend displays `.jsonl` in supported file types
- [ ] `convert_jsonl_to_sqlite()` function successfully converts JSONL to SQLite table
- [ ] Nested objects are flattened with `__` delimiter (e.g., `address__city`)
- [ ] Arrays are flattened with index suffix (e.g., `tags_0`, `tags_1`)
- [ ] Delimiter constants are stored in centralized constants file
- [ ] All fields across all JSONL lines are detected and included in schema
- [ ] Column names are cleaned and sanitized following existing conventions
- [ ] Uploaded JSONL data is queryable via natural language interface
- [ ] All existing tests continue to pass (zero regressions)
- [ ] New tests cover simple, nested, array, mixed, and complex JSONL scenarios
- [ ] Error handling gracefully manages invalid JSON lines, empty files, and malformed data
- [ ] Test assets include at least 5 different JSONL files covering various structures
- [ ] README.md updated to mention JSONL support
- [ ] Sample data and schema information displayed correctly in UI after upload

## Validation Commands
Execute every command to validate the feature works correctly with zero regressions.

- `cd app/server && uv run pytest tests/core/test_file_processor.py -v` - Run file processor tests to validate JSONL conversion logic
- `cd app/server && uv run pytest tests/ -v` - Run all server tests to ensure zero regressions
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestFileProcessor::test_convert_jsonl_to_sqlite_simple -v` - Test simple JSONL conversion
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestFileProcessor::test_convert_jsonl_to_sqlite_nested_objects -v` - Test nested object flattening
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestFileProcessor::test_convert_jsonl_to_sqlite_nested_arrays -v` - Test array flattening
- `cd app/server && uv run pytest tests/core/test_file_processor.py::TestFileProcessor::test_convert_jsonl_to_sqlite_mixed_fields -v` - Test mixed field schema inference
- `./scripts/start.sh` - Start the application and manually test JSONL upload through UI
- Manual validation: Upload `test_simple.jsonl` through UI and verify table creation and schema
- Manual validation: Upload `test_nested_objects.jsonl` and verify `__` delimiter in column names
- Manual validation: Upload `test_nested_arrays.jsonl` and verify `_0`, `_1` indexing in column names
- Manual validation: Upload `test_mixed_fields.jsonl` and verify complete schema with all fields
- Manual validation: Run natural language query on JSONL-created table to ensure end-to-end functionality
- Manual validation: Check that UI shows ".jsonl" in file upload hints

## Notes

### Implementation Considerations
- Use standard library `json` module - no new dependencies needed per requirements
- The flattening strategy uses double underscore `__` to minimize collision risk with existing field names
- Array flattening uses underscore + index (e.g., `_0`) which is concise and readable
- The two-pass approach (first pass collects all fields, second pass creates rows) ensures complete schema detection even when fields appear in later lines
- pandas `DataFrame` handles missing fields gracefully with NaN/None values
- Consider memory usage for very large JSONL files - current approach loads all lines into memory. For production use with multi-GB files, consider streaming approach with chunking

### Design Decisions
- **Delimiter Choice**: Using `__` (double underscore) is a common convention in Python and SQL for nested field names, reducing collision risk compared to single underscore or dot notation
- **Array Indexing**: Using `_0`, `_1` format is concise and sorts naturally in alphabetical order
- **Schema Inference**: Reading all lines before creating table ensures complete schema, preventing data loss from fields that appear only in later records
- **Column Cleaning**: Following existing CSV/JSON pattern for consistency across all upload types
- **Error Handling**: Invalid JSON lines are skipped with logging rather than failing entire upload, providing better user experience for files with occasional malformed lines

### Future Enhancements
- Add configuration option for custom delimiter (currently hardcoded to `__`)
- Support for streaming very large JSONL files (100MB+) with chunked processing
- Optional array handling strategies (e.g., JSON string instead of flattening, separate related table)
- Type inference improvements for mixed-type fields
- Compression support for `.jsonl.gz` files
- Progress indicator for large file uploads
- Preview mode that shows first N flattened records before full import
