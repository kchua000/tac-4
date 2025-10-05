import pytest
import json
import pandas as pd
import sqlite3
import os
import io
from pathlib import Path
from unittest.mock import patch
from core.file_processor import (
    convert_csv_to_sqlite,
    convert_json_to_sqlite,
    convert_jsonl_to_sqlite,
    flatten_dict,
    discover_all_fields
)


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


class TestJsonlProcessor:

    def test_flatten_dict_simple(self):
        """Test flattening a simple flat dictionary (no-op)"""
        data = {"id": 1, "name": "Alice", "active": True}
        result = flatten_dict(data)

        assert result == data
        assert result['id'] == 1
        assert result['name'] == "Alice"
        assert result['active'] == True

    def test_flatten_dict_nested_object(self):
        """Test flattening nested objects with __ delimiter"""
        data = {
            "id": 1,
            "user": {
                "name": "Alice",
                "email": "alice@example.com"
            }
        }
        result = flatten_dict(data)

        assert result['id'] == 1
        assert result['user__name'] == "Alice"
        assert result['user__email'] == "alice@example.com"
        assert 'user' not in result

    def test_flatten_dict_nested_list(self):
        """Test flattening lists with _N notation"""
        data = {
            "id": 1,
            "tags": ["admin", "developer", "user"]
        }
        result = flatten_dict(data)

        assert result['id'] == 1
        assert result['tags_0'] == "admin"
        assert result['tags_1'] == "developer"
        assert result['tags_2'] == "user"
        assert 'tags' not in result

    def test_flatten_dict_complex(self):
        """Test deeply nested structure with objects and lists"""
        data = {
            "id": 1,
            "user": {
                "name": "Alice",
                "address": {
                    "city": "Seattle",
                    "state": "WA"
                }
            },
            "tags": ["admin", "developer"],
            "metadata": {
                "created": "2024-01-01"
            }
        }
        result = flatten_dict(data)

        assert result['id'] == 1
        assert result['user__name'] == "Alice"
        assert result['user__address__city'] == "Seattle"
        assert result['user__address__state'] == "WA"
        assert result['tags_0'] == "admin"
        assert result['tags_1'] == "developer"
        assert result['metadata__created'] == "2024-01-01"

    def test_flatten_dict_empty_list(self):
        """Test flattening empty lists"""
        data = {
            "id": 1,
            "tags": []
        }
        result = flatten_dict(data)

        assert result['id'] == 1
        assert 'tags' not in result

    def test_flatten_dict_list_of_objects(self):
        """Test flattening lists containing objects"""
        data = {
            "id": 1,
            "items": [
                {"name": "item1", "price": 10},
                {"name": "item2", "price": 20}
            ]
        }
        result = flatten_dict(data)

        assert result['id'] == 1
        assert result['items_0__name'] == "item1"
        assert result['items_0__price'] == 10
        assert result['items_1__name'] == "item2"
        assert result['items_1__price'] == 20

    def test_flatten_dict_none_values(self):
        """Test handling None values"""
        data = {
            "id": 1,
            "name": "Alice",
            "email": None
        }
        result = flatten_dict(data)

        assert result['id'] == 1
        assert result['name'] == "Alice"
        assert result['email'] is None

    def test_discover_all_fields(self):
        """Test field discovery across inconsistent records"""
        records = [
            {"id": 1, "name": "Alice", "email": "alice@example.com"},
            {"id": 2, "name": "Bob", "age": 30},
            {"id": 3, "name": "Charlie", "email": "charlie@example.com", "city": "Seattle"}
        ]

        fields = discover_all_fields(records)

        assert "id" in fields
        assert "name" in fields
        assert "email" in fields
        assert "age" in fields
        assert "city" in fields
        assert len(fields) == 5

    def test_discover_all_fields_empty_list(self):
        """Test field discovery with empty list"""
        records = []
        fields = discover_all_fields(records)

        assert len(fields) == 0

    def test_convert_jsonl_to_sqlite_simple(self, test_db, test_assets_dir):
        """Test simple JSONL file conversion"""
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

        # Verify row count
        assert result['row_count'] == 5

        # Verify schema has expected columns
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'email' in result['schema']
        assert 'active' in result['schema']

        # Verify sample data content
        alice_data = next((item for item in result['sample_data'] if item['name'] == 'Alice Johnson'), None)
        assert alice_data is not None
        assert alice_data['id'] == 1
        assert alice_data['email'] == 'alice@example.com'
        assert alice_data['active'] == 1  # SQLite stores boolean as integer

    def test_convert_jsonl_to_sqlite_nested(self, test_db, test_assets_dir):
        """Test complex nested JSONL conversion"""
        jsonl_file = test_assets_dir / "test_nested.jsonl"
        with open(jsonl_file, 'rb') as f:
            jsonl_data = f.read()

        table_name = "nested_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify return structure
        assert result['table_name'] == table_name
        assert result['row_count'] == 4

        # Verify flattened columns exist
        assert 'id' in result['schema']
        assert 'user__name' in result['schema']
        assert 'user__address__city' in result['schema']
        assert 'user__address__state' in result['schema']
        assert 'tags_0' in result['schema']
        assert 'metadata__created' in result['schema']

        # Verify sample data with flattened structure
        alice_data = next((item for item in result['sample_data'] if item['user__name'] == 'Alice Johnson'), None)
        assert alice_data is not None
        assert alice_data['user__address__city'] == 'Seattle'
        assert alice_data['user__address__state'] == 'WA'
        assert alice_data['tags_0'] == 'admin'
        assert alice_data['tags_1'] == 'developer'

    def test_convert_jsonl_to_sqlite_column_naming(self, test_db):
        """Verify column name cleaning"""
        jsonl_data = b'{"User Name": "Alice", "E-mail": "alice@example.com"}\n{"User Name": "Bob", "E-mail": "bob@example.com"}'
        table_name = "test_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify columns were cleaned
        assert 'user_name' in result['schema']
        assert 'e_mail' in result['schema']

        # Verify sample data has cleaned column names
        assert 'user_name' in result['sample_data'][0]
        assert 'e_mail' in result['sample_data'][0]

    def test_convert_jsonl_to_sqlite_missing_fields(self, test_db):
        """Test records with different fields"""
        jsonl_data = b'{"id": 1, "name": "Alice", "email": "alice@example.com"}\n{"id": 2, "name": "Bob", "age": 30}\n{"id": 3, "name": "Charlie", "email": "charlie@example.com", "city": "Seattle"}'
        table_name = "inconsistent_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Verify all fields are present in schema
        assert 'id' in result['schema']
        assert 'name' in result['schema']
        assert 'email' in result['schema']
        assert 'age' in result['schema']
        assert 'city' in result['schema']

        # Verify row count
        assert result['row_count'] == 3

        # Verify missing fields are NULL in sample data
        bob_data = next((item for item in result['sample_data'] if item['name'] == 'Bob'), None)
        assert bob_data is not None
        assert bob_data['email'] is None
        assert bob_data['age'] == 30

    def test_convert_jsonl_to_sqlite_invalid_jsonl(self, test_db):
        """Test malformed JSONL handling"""
        jsonl_data = b'{"id": 1, "name": "Alice"}\ninvalid json line\n{"id": 2, "name": "Bob"}'
        table_name = "test_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Should skip the invalid line and process valid ones
        assert result['row_count'] == 2
        assert len(result['sample_data']) == 2

    def test_convert_jsonl_to_sqlite_empty_file(self, test_db):
        """Test empty file handling"""
        jsonl_data = b''
        table_name = "test_users"

        with pytest.raises(Exception) as exc_info:
            convert_jsonl_to_sqlite(jsonl_data, table_name)

        assert "No valid JSON records found" in str(exc_info.value)

    def test_convert_jsonl_to_sqlite_blank_lines(self, test_db):
        """Test JSONL with blank lines"""
        jsonl_data = b'{"id": 1, "name": "Alice"}\n\n{"id": 2, "name": "Bob"}\n\n\n{"id": 3, "name": "Charlie"}'
        table_name = "test_users"
        result = convert_jsonl_to_sqlite(jsonl_data, table_name)

        # Should skip blank lines
        assert result['row_count'] == 3