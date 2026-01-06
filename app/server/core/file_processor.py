import json
import pandas as pd
import sqlite3
import io
import re
from typing import Dict, Any, List
from .sql_security import (
    execute_query_safely,
    validate_identifier,
    SQLSecurityError
)
from .constants import NESTED_FIELD_DELIMITER, ARRAY_INDEX_PREFIX

def sanitize_table_name(table_name: str) -> str:
    """
    Sanitize table name for SQLite by removing/replacing bad characters
    and validating against SQL injection
    """
    # Remove file extension if present
    if '.' in table_name:
        table_name = table_name.rsplit('.', 1)[0]
    
    # Replace bad characters with underscores
    sanitized = re.sub(r'[^a-zA-Z0-9_]', '_', table_name)
    
    # Ensure it starts with a letter or underscore
    if sanitized and not sanitized[0].isalpha() and sanitized[0] != '_':
        sanitized = '_' + sanitized
    
    # Ensure it's not empty
    if not sanitized:
        sanitized = 'table'
    
    # Validate the sanitized name
    try:
        validate_identifier(sanitized, "table")
    except SQLSecurityError:
        # If validation fails, use a safe default
        sanitized = f"table_{hash(table_name) % 100000}"
    
    return sanitized

def flatten_json_object(obj: Any, parent_key: str = "", delimiter: str = NESTED_FIELD_DELIMITER) -> Dict[str, Any]:
    """
    Recursively flatten a nested JSON object into a flat dictionary.

    Nested dictionaries are flattened by concatenating keys with the delimiter (default: '__').
    Arrays are flattened by creating keys with index suffixes (e.g., 'items_0', 'items_1').

    Args:
        obj: The object to flatten (can be dict, list, or primitive type)
        parent_key: The parent key path for nested structures
        delimiter: The delimiter to use for concatenating nested keys

    Returns:
        A flat dictionary with concatenated keys

    Examples:
        >>> flatten_json_object({"user": {"name": "John", "age": 30}})
        {'user__name': 'John', 'user__age': 30}

        >>> flatten_json_object({"tags": ["python", "sql"]})
        {'tags_0': 'python', 'tags_1': 'sql'}

        >>> flatten_json_object({"user": {"address": {"city": "NYC"}}})
        {'user__address__city': 'NYC'}
    """
    items = {}

    if isinstance(obj, dict):
        # Recursively flatten dictionaries
        for key, value in obj.items():
            new_key = f"{parent_key}{delimiter}{key}" if parent_key else key
            items.update(flatten_json_object(value, new_key, delimiter))
    elif isinstance(obj, list):
        # Flatten arrays with index suffixes
        for i, item in enumerate(obj):
            new_key = f"{parent_key}{ARRAY_INDEX_PREFIX}{i}"
            items.update(flatten_json_object(item, new_key, delimiter))
    else:
        # Base case: primitive values (str, int, float, bool, None)
        items[parent_key] = obj

    return items

def convert_csv_to_sqlite(csv_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert CSV file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Read CSV into pandas DataFrame
        df = pd.read_csv(io.BytesIO(csv_content))
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting CSV to SQLite: {str(e)}")

def convert_json_to_sqlite(json_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSON file content to SQLite table
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)
        
        # Parse JSON
        data = json.loads(json_content.decode('utf-8'))
        
        # Ensure it's a list of objects
        if not isinstance(data, list):
            raise ValueError("JSON must be an array of objects")
        
        if not data:
            raise ValueError("JSON array is empty")
        
        # Convert to pandas DataFrame
        df = pd.DataFrame(data)
        
        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]
        
        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")
        
        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        
        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()
        
        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type
        
        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]
        
        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]
        
        conn.close()
        
        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }
        
    except Exception as e:
        raise Exception(f"Error converting JSON to SQLite: {str(e)}")

def convert_jsonl_to_sqlite(jsonl_content: bytes, table_name: str) -> Dict[str, Any]:
    """
    Convert JSONL (JSON Lines) file content to SQLite table.

    JSONL files contain one JSON object per line. This function:
    1. Reads all lines and collects all possible fields across all records
    2. Flattens nested objects using '__' delimiter (e.g., address__city)
    3. Flattens arrays using index suffixes (e.g., tags_0, tags_1)
    4. Creates a complete schema that includes all fields from all lines
    5. Converts to a pandas DataFrame and writes to SQLite

    Args:
        jsonl_content: The JSONL file content as bytes
        table_name: The name for the SQLite table

    Returns:
        Dictionary containing table_name, schema, row_count, and sample_data

    Raises:
        Exception: If file is empty, contains no valid JSON, or other errors occur
    """
    try:
        # Sanitize table name
        table_name = sanitize_table_name(table_name)

        # Decode bytes to string and split by lines
        content = jsonl_content.decode('utf-8')
        lines = content.strip().split('\n')

        # Parse each line as JSON and flatten
        flattened_records = []
        all_fields = set()

        for line_num, line in enumerate(lines, start=1):
            # Skip empty lines
            if not line.strip():
                continue

            try:
                # Parse JSON object
                json_obj = json.loads(line)

                # Flatten the JSON object
                flattened = flatten_json_object(json_obj)

                # Collect all field names
                all_fields.update(flattened.keys())

                # Add to records
                flattened_records.append(flattened)

            except json.JSONDecodeError as e:
                # Log error but continue processing other lines
                print(f"Warning: Invalid JSON on line {line_num}: {str(e)}")
                continue

        # Check if we have any valid records
        if not flattened_records:
            raise ValueError("No valid JSON objects found in JSONL file")

        # Create DataFrame from flattened records
        # pandas automatically handles missing fields with NaN/None
        df = pd.DataFrame(flattened_records)

        # Clean column names
        df.columns = [col.lower().replace(' ', '_').replace('-', '_') for col in df.columns]

        # Connect to SQLite database
        conn = sqlite3.connect("db/database.db")

        # Write DataFrame to SQLite
        df.to_sql(table_name, conn, if_exists='replace', index=False)

        # Get schema information using safe query execution
        cursor_info = execute_query_safely(
            conn,
            "PRAGMA table_info({table})",
            identifier_params={'table': table_name}
        )
        columns_info = cursor_info.fetchall()

        schema = {}
        for col in columns_info:
            schema[col[1]] = col[2]  # column_name: data_type

        # Get sample data using safe query execution
        cursor_sample = execute_query_safely(
            conn,
            "SELECT * FROM {table} LIMIT 5",
            identifier_params={'table': table_name}
        )
        sample_rows = cursor_sample.fetchall()
        column_names = [col[1] for col in columns_info]
        sample_data = [dict(zip(column_names, row)) for row in sample_rows]

        # Get row count using safe query execution
        cursor_count = execute_query_safely(
            conn,
            "SELECT COUNT(*) FROM {table}",
            identifier_params={'table': table_name}
        )
        row_count = cursor_count.fetchone()[0]

        conn.close()

        return {
            'table_name': table_name,
            'schema': schema,
            'row_count': row_count,
            'sample_data': sample_data
        }

    except Exception as e:
        raise Exception(f"Error converting JSONL to SQLite: {str(e)}")