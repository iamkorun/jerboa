"""Tests for jerboa.converter."""

import json

import pytest

from jerboa.converter import (
    convert,
    detect_format_from_content,
    detect_format_from_extension,
    read_csv,
    read_json,
    read_ndjson,
    read_toml,
    read_tsv,
    read_yaml,
    write_csv,
    write_json,
    write_ndjson,
    write_toml,
    write_tsv,
    write_yaml,
)


# --- Format detection ---


class TestDetectFormatFromExtension:
    def test_csv(self):
        assert detect_format_from_extension("data.csv") == "csv"

    def test_tsv(self):
        assert detect_format_from_extension("data.tsv") == "tsv"

    def test_json(self):
        assert detect_format_from_extension("data.json") == "json"

    def test_ndjson(self):
        assert detect_format_from_extension("data.ndjson") == "ndjson"

    def test_jsonl(self):
        assert detect_format_from_extension("data.jsonl") == "ndjson"

    def test_yaml(self):
        assert detect_format_from_extension("data.yaml") == "yaml"

    def test_yml(self):
        assert detect_format_from_extension("data.yml") == "yaml"

    def test_toml(self):
        assert detect_format_from_extension("data.toml") == "toml"

    def test_unknown(self):
        assert detect_format_from_extension("data.txt") is None

    def test_no_extension(self):
        assert detect_format_from_extension("data") is None


class TestDetectFormatFromContent:
    def test_json_object(self):
        assert detect_format_from_content('{"key": "value"}') == "json"

    def test_json_array(self):
        assert detect_format_from_content('[{"a": 1}]') == "json"

    def test_ndjson(self):
        content = '{"a": 1}\n{"a": 2}\n{"a": 3}\n'
        assert detect_format_from_content(content) == "ndjson"

    def test_yaml_with_separator(self):
        assert detect_format_from_content("---\nkey: value\n") == "yaml"

    def test_yaml_key_value(self):
        assert detect_format_from_content("name: jerboa\nversion: 1\n") == "yaml"

    def test_toml(self):
        assert detect_format_from_content('key = "value"\n') == "toml"

    def test_toml_section(self):
        assert detect_format_from_content("[section]\nkey = 1\n") == "toml"

    def test_csv(self):
        assert detect_format_from_content("a,b,c\n1,2,3\n") == "csv"

    def test_tsv(self):
        assert detect_format_from_content("a\tb\tc\n1\t2\t3\n") == "tsv"


# --- Readers ---


class TestReaders:
    def test_read_csv(self):
        data = read_csv("name,age\nAlice,30\nBob,25\n")
        assert data == [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"}]

    def test_read_tsv(self):
        data = read_tsv("name\tage\nAlice\t30\nBob\t25\n")
        assert data == [{"name": "Alice", "age": "30"}, {"name": "Bob", "age": "25"}]

    def test_read_json_object(self):
        data = read_json('{"key": "value"}')
        assert data == {"key": "value"}

    def test_read_json_array(self):
        data = read_json('[{"a": 1}, {"a": 2}]')
        assert data == [{"a": 1}, {"a": 2}]

    def test_read_ndjson(self):
        data = read_ndjson('{"a": 1}\n{"a": 2}\n')
        assert data == [{"a": 1}, {"a": 2}]

    def test_read_ndjson_blank_lines(self):
        data = read_ndjson('{"a": 1}\n\n{"a": 2}\n')
        assert data == [{"a": 1}, {"a": 2}]

    def test_read_yaml(self):
        data = read_yaml("name: jerboa\nversion: 1\n")
        assert data == {"name": "jerboa", "version": 1}

    def test_read_yaml_list(self):
        data = read_yaml("- a\n- b\n- c\n")
        assert data == ["a", "b", "c"]

    def test_read_toml(self):
        data = read_toml('name = "jerboa"\nversion = 1\n')
        assert data == {"name": "jerboa", "version": 1}


# --- Writers ---


class TestWriters:
    def test_write_csv(self):
        output = write_csv([{"name": "Alice", "age": 30}])
        assert "name,age" in output
        assert "Alice,30" in output

    def test_write_tsv(self):
        output = write_tsv([{"name": "Alice", "age": 30}])
        assert "name\tage" in output
        assert "Alice\t30" in output

    def test_write_json(self):
        output = write_json({"key": "value"})
        assert json.loads(output) == {"key": "value"}

    def test_write_ndjson(self):
        output = write_ndjson([{"a": 1}, {"a": 2}])
        lines = [json.loads(l) for l in output.strip().splitlines()]
        assert lines == [{"a": 1}, {"a": 2}]

    def test_write_yaml(self):
        output = write_yaml({"name": "jerboa"})
        assert "name: jerboa" in output

    def test_write_toml(self):
        output = write_toml({"name": "jerboa", "version": 1})
        assert 'name = "jerboa"' in output

    def test_write_toml_list_wraps(self):
        output = write_toml([{"a": 1}])
        assert "items" in output

    def test_write_csv_empty(self):
        assert write_csv([]) == ""

    def test_write_csv_single_dict(self):
        output = write_csv({"name": "Alice", "age": 30})
        assert "name,age" in output


# --- End-to-end conversions ---


class TestConvert:
    def test_csv_to_json(self):
        result = convert("name,age\nAlice,30\n", "csv", "json")
        data = json.loads(result)
        assert data == [{"name": "Alice", "age": "30"}]

    def test_json_to_yaml(self):
        result = convert('[{"name": "Alice"}]', "json", "yaml")
        assert "name: Alice" in result

    def test_yaml_to_toml(self):
        result = convert("name: jerboa\nversion: 1\n", "yaml", "toml")
        assert 'name = "jerboa"' in result

    def test_toml_to_csv(self):
        result = convert('name = "jerboa"\nversion = 1\n', "toml", "csv")
        assert "name" in result
        assert "jerboa" in result

    def test_ndjson_to_json(self):
        result = convert('{"a": 1}\n{"a": 2}\n', "ndjson", "json")
        data = json.loads(result)
        assert len(data) == 2

    def test_json_to_ndjson(self):
        result = convert('[{"a": 1}, {"a": 2}]', "json", "ndjson")
        lines = result.strip().splitlines()
        assert len(lines) == 2

    def test_csv_to_tsv(self):
        result = convert("a,b\n1,2\n", "csv", "tsv")
        assert "a\tb" in result
        assert "1\t2" in result

    def test_tsv_to_csv(self):
        result = convert("a\tb\n1\t2\n", "tsv", "csv")
        assert "a,b" in result

    def test_yaml_to_json(self):
        result = convert("items:\n  - a\n  - b\n", "yaml", "json")
        data = json.loads(result)
        assert data == {"items": ["a", "b"]}

    def test_json_to_toml(self):
        result = convert('{"name": "test", "count": 5}', "json", "toml")
        assert 'name = "test"' in result

    def test_unsupported_input_format(self):
        with pytest.raises(ValueError, match="Unsupported input format"):
            convert("data", "xml", "json")

    def test_unsupported_output_format(self):
        with pytest.raises(ValueError, match="Unsupported output format"):
            convert('{"a": 1}', "json", "xml")

    def test_nested_json_to_csv_flattens(self):
        result = convert('[{"a": {"b": 1}}]', "json", "csv")
        assert "a.b" in result

    def test_nested_single_dict_to_csv_flattens(self):
        result = convert('{"name": "test", "nested": {"a": 1, "b": 2}}', "json", "csv")
        assert "nested.a" in result
        assert "nested.b" in result

    def test_ndjson_to_ndjson(self):
        result = convert('{"a": 1}\n{"a": 2}\n', "ndjson", "ndjson")
        lines = result.strip().splitlines()
        assert len(lines) == 2

    def test_csv_roundtrip(self):
        original = "name,age\nAlice,30\nBob,25\n"
        result = convert(convert(original, "csv", "json"), "json", "csv")
        assert "Alice" in result
        assert "Bob" in result
