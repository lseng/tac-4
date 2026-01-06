import pytest
import json
import pandas as pd
import sqlite3
import os
import io
from pathlib import Path
from unittest.mock import patch
from core.file_processor import convert_csv_to_sqlite, convert_json_to_sqlite, convert_jsonl_to_sqlite


@pytest.fixture
def test_db():
    """Create an in-memory test database"""
    # Create in-memory database
    conn = sqlite3.connect(':memory:')
    
    # Patch the database connection to use our in-memory database
    with patch('core.file_processor.sqlite3.connect') as mock_connect:
        mock_connect.return_value = conn
        yield conn
    
    conn.close()


@pytest.fixture
def test_assets_dir():
    """Get the path to test assets directory"""
    return Path(__file__).parent.parent / "assets"


class TestFileProcessor:
    
    def test_convert_csv_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real CSV file
        csv_file = test_assets_dir / "test_users.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 4  # 4 users in test file
        assert len(result['sample_data']) <= 5  # Should return up to 5 samples
        
        # Verify schema has expected columns (cleaned names)
        assert 'name' in result['schema']
        assert 'age' in result['schema'] 
        assert 'city' in result['schema']
        assert 'email' in result['schema']
        
        # Verify sample data structure and content
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['age'] == 25
        assert john_data['city'] == 'New York'
        assert john_data['email'] == 'john@example.com'
    
    def test_convert_csv_to_sqlite_column_cleaning(self, test_db, test_assets_dir):
        # Test column name cleaning with real file
        csv_file = test_assets_dir / "column_names.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "test_users"
        result = convert_csv_to_sqlite(csv_data, table_name)
        
        # Verify columns were cleaned in the schema
        assert 'full_name' in result['schema']
        assert 'birth_date' in result['schema']
        assert 'email_address' in result['schema']
        assert 'phone_number' in result['schema']
        
        # Verify sample data has cleaned column names and actual content
        sample = result['sample_data'][0]
        assert 'full_name' in sample
        assert 'birth_date' in sample
        assert 'email_address' in sample
        assert sample['full_name'] == 'John Doe'
        assert sample['birth_date'] == '1990-01-15'
    
    def test_convert_csv_to_sqlite_with_inconsistent_data(self, test_db, test_assets_dir):
        # Test with CSV that has inconsistent row lengths - should raise error
        csv_file = test_assets_dir / "invalid.csv"
        with open(csv_file, 'rb') as f:
            csv_data = f.read()
        
        table_name = "inconsistent_table"
        
        # Pandas will fail on inconsistent CSV data
        with pytest.raises(Exception) as exc_info:
            convert_csv_to_sqlite(csv_data, table_name)
        
        assert "Error converting CSV to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_success(self, test_db, test_assets_dir):
        # Load real JSON file
        json_file = test_assets_dir / "test_products.json"
        with open(json_file, 'rb') as f:
            json_data = f.read()
        
        table_name = "products"
        result = convert_json_to_sqlite(json_data, table_name)
        
        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result
        
        # Test the returned data
        assert result['row_count'] == 3  # 3 products in test file
        assert len(result['sample_data']) == 3
        
        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'price' in result['schema']
        assert 'category' in result['schema']
        assert 'in_stock' in result['schema']
        
        # Verify sample data structure and content
        laptop_data = next((item for item in result['sample_data'] if item['name'] == 'Laptop'), None)
        assert laptop_data is not None
        assert laptop_data['price'] == 999.99
        assert laptop_data['category'] == 'Electronics'
        assert laptop_data['in_stock'] == True
    
    def test_convert_json_to_sqlite_invalid_json(self):
        # Test with invalid JSON
        json_data = b'invalid json'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "Error converting JSON to SQLite" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_not_array(self):
        # Test with JSON that's not an array
        json_data = b'{"name": "John", "age": 25}'
        table_name = "test_table"
        
        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)
        
        assert "JSON must be an array of objects" in str(exc_info.value)
    
    def test_convert_json_to_sqlite_empty_array(self):
        # Test with empty JSON array
        json_data = b'[]'
        table_name = "test_table"

        with pytest.raises(Exception) as exc_info:
            convert_json_to_sqlite(json_data, table_name)

        assert "JSON array is empty" in str(exc_info.value)

    # JSONL Tests

    def test_convert_jsonl_to_sqlite_simple(self, test_db, test_assets_dir):
        """Test simple JSONL with flat objects"""
        jsonl_file = test_assets_dir / "test_simple.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "simple_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert 'schema' in result
        assert 'row_count' in result
        assert 'sample_data' in result

        # Test the returned data
        assert result['row_count'] == 3  # 3 users in test file
        assert len(result['sample_data']) == 3

        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'email' in result['schema']
        assert 'age' in result['schema']

        # Verify sample data structure and content
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['id'] == 1
        assert john_data['email'] == 'john@example.com'
        assert john_data['age'] == 30

    def test_convert_jsonl_to_sqlite_nested_objects(self, test_db, test_assets_dir):
        """Test JSONL with nested objects - verify flattening with __ delimiter"""
        jsonl_file = test_assets_dir / "test_nested_objects.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "nested_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify nested fields are flattened with __ delimiter
        assert 'address__city' in result['schema']
        assert 'address__state' in result['schema']
        assert 'address__zip' in result['schema']

        # Verify sample data has flattened nested values
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['address__city'] == 'New York'
        assert john_data['address__state'] == 'NY'
        assert john_data['address__zip'] == '10001'

    def test_convert_jsonl_to_sqlite_nested_arrays(self, test_db, test_assets_dir):
        """Test JSONL with arrays - verify flattening with _0, _1 indexing"""
        jsonl_file = test_assets_dir / "test_nested_arrays.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "users_with_tags"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify arrays are flattened with index suffixes
        assert 'tags_0' in result['schema']
        assert 'tags_1' in result['schema']
        assert 'tags_2' in result['schema']
        assert 'scores_0' in result['schema']
        assert 'scores_1' in result['schema']

        # Verify sample data has array values
        john_data = next((item for item in result['sample_data'] if item['name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['tags_0'] == 'python'
        assert john_data['tags_1'] == 'javascript'
        assert john_data['tags_2'] == 'sql'
        assert john_data['scores_0'] == 85
        assert john_data['scores_1'] == 90

    def test_convert_jsonl_to_sqlite_mixed_fields(self, test_db, test_assets_dir):
        """Test JSONL with different fields per line - verify schema inference across all lines"""
        jsonl_file = test_assets_dir / "test_mixed_fields.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "mixed_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify all fields from all lines are in schema
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'email' in result['schema']
        assert 'phone' in result['schema']
        assert 'age' in result['schema']
        assert 'city' in result['schema']

        # Verify row count
        assert result['row_count'] == 4

        # Verify that missing fields are handled (should be None/NULL)
        alice_data = next((item for item in result['sample_data'] if item.get('name') == 'Alice Brown'), None)
        assert alice_data is not None
        assert alice_data['name'] == 'Alice Brown'
        assert alice_data['email'] == 'alice@example.com'

    def test_convert_jsonl_to_sqlite_complex(self, test_db, test_assets_dir):
        """Test JSONL with deeply nested structures"""
        jsonl_file = test_assets_dir / "test_complex.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "complex_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify deeply nested objects are flattened
        assert 'user__name' in result['schema']
        assert 'user__profile__bio' in result['schema']
        assert 'user__profile__social__twitter' in result['schema']
        assert 'user__profile__social__github' in result['schema']

        # Verify nested arrays with objects are flattened
        assert 'projects_0__name' in result['schema']
        assert 'projects_0__tags_0' in result['schema']

        # Verify sample data
        john_data = next((item for item in result['sample_data'] if item['user__name'] == 'John Doe'), None)
        assert john_data is not None
        assert john_data['user__profile__bio'] == 'Developer'
        assert john_data['user__profile__social__twitter'] == '@johndoe'
        assert john_data['projects_0__name'] == 'ProjectA'
        assert john_data['projects_0__tags_0'] == 'web'

    def test_convert_jsonl_to_sqlite_invalid_json_line(self, test_db):
        """Test JSONL with invalid JSON on one line - should skip and continue"""
        jsonl_data = b'''{"id": 1, "name": "John"}
invalid json line
{"id": 2, "name": "Jane"}'''

        table_name = "partial_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Should process 2 valid lines and skip the invalid one
        assert result['row_count'] == 2
        assert len(result['sample_data']) == 2

    def test_convert_jsonl_to_sqlite_empty_file(self, test_db):
        """Test empty JSONL file - should raise error"""
        jsonl_data = b''
        table_name = "empty_table"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "Error converting JSONL to SQLite" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_empty_lines(self, test_db):
        """Test JSONL with empty lines between valid JSON"""
        jsonl_data = b'''{"id": 1, "name": "John"}

{"id": 2, "name": "Jane"}

'''

        table_name = "users_with_empty_lines"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Should process 2 valid lines and skip empty lines
        assert result['row_count'] == 2

    def test_convert_jsonl_to_sqlite_column_name_cleaning(self, test_db):
        """Test that column names are cleaned (lowercase, replace spaces/hyphens)"""
        jsonl_data = b'''{"User-ID": 1, "Full Name": "John Doe", "Email Address": "john@example.com"}
{"User-ID": 2, "Full Name": "Jane Smith", "Email Address": "jane@example.com"}'''

        table_name = "cleaned_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify column names are cleaned
        assert 'user_id' in result['schema']
        assert 'full_name' in result['schema']
        assert 'email_address' in result['schema']

        # Verify data is preserved
        john_data = result['sample_data'][0]
        assert john_data['user_id'] == 1
        assert john_data['full_name'] == 'John Doe'