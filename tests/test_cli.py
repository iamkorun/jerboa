"""Tests for jerboa.cli."""

import os
import subprocess
import sys
import tempfile

import pytest

from jerboa.cli import main


class TestCLIWithFile:
    def test_csv_to_json(self, tmp_path):
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("name,age\nAlice,30\nBob,25\n")
        result = _run_jerboa([str(csv_file), "--to", "json"])
        assert result.returncode == 0
        assert "Alice" in result.stdout

    def test_json_to_yaml(self, tmp_path):
        json_file = tmp_path / "data.json"
        json_file.write_text('[{"name": "Alice"}]')
        result = _run_jerboa([str(json_file), "--to", "yaml"])
        assert result.returncode == 0
        assert "name: Alice" in result.stdout

    def test_yaml_to_toml(self, tmp_path):
        yaml_file = tmp_path / "data.yaml"
        yaml_file.write_text("name: jerboa\nversion: 1\n")
        result = _run_jerboa([str(yaml_file), "--to", "toml"])
        assert result.returncode == 0
        assert 'name = "jerboa"' in result.stdout

    def test_explicit_from_format(self, tmp_path):
        data_file = tmp_path / "data.txt"
        data_file.write_text("name,age\nAlice,30\n")
        result = _run_jerboa([str(data_file), "--from", "csv", "--to", "json"])
        assert result.returncode == 0
        assert "Alice" in result.stdout

    def test_file_not_found(self):
        result = _run_jerboa(["/nonexistent/file.csv", "--to", "json"])
        assert result.returncode == 1
        assert "error" in result.stderr.lower()

    def test_missing_to_flag(self, tmp_path):
        csv_file = tmp_path / "data.csv"
        csv_file.write_text("a,b\n1,2\n")
        result = _run_jerboa([str(csv_file)])
        assert result.returncode != 0


class TestCLIWithStdin:
    def test_pipe_csv_to_json(self):
        result = _run_jerboa_stdin("name,age\nAlice,30\n", ["--to", "json"])
        assert result.returncode == 0
        assert "Alice" in result.stdout

    def test_pipe_json_to_csv(self):
        result = _run_jerboa_stdin('[{"name": "Alice", "age": "30"}]', ["--to", "csv"])
        assert result.returncode == 0
        assert "name" in result.stdout

    def test_pipe_with_from_flag(self):
        result = _run_jerboa_stdin(
            "name,age\nAlice,30\n", ["--from", "csv", "--to", "yaml"]
        )
        assert result.returncode == 0
        assert "name: Alice" in result.stdout

    def test_pipe_ndjson_to_json(self):
        result = _run_jerboa_stdin('{"a": 1}\n{"a": 2}\n', ["--to", "json"])
        assert result.returncode == 0

    def test_pipe_ndjson_to_ndjson(self):
        result = _run_jerboa_stdin(
            '{"a": 1}\n{"a": 2}\n', ["--from", "ndjson", "--to", "ndjson"]
        )
        assert result.returncode == 0
        lines = result.stdout.strip().splitlines()
        assert len(lines) == 2

    def test_pipe_toml_to_json(self):
        result = _run_jerboa_stdin(
            'name = "jerboa"\nversion = 1\n', ["--from", "toml", "--to", "json"]
        )
        assert result.returncode == 0
        assert "jerboa" in result.stdout


class TestCLIErrors:
    def test_bad_json_input(self, tmp_path):
        f = tmp_path / "bad.json"
        f.write_text("not valid json{{{")
        result = _run_jerboa([str(f), "--to", "csv"])
        assert result.returncode == 1
        assert "error" in result.stderr.lower()

    def test_version_flag(self):
        result = _run_jerboa(["--version"])
        assert "0.1.0" in result.stdout or "0.1.0" in result.stderr


# --- Helpers ---


def _run_jerboa(args: list[str]) -> subprocess.CompletedProcess:
    """Run jerboa as a subprocess."""
    return subprocess.run(
        [sys.executable, "-m", "jerboa", *args],
        capture_output=True,
        text=True,
        timeout=10,
    )


def _run_jerboa_stdin(
    stdin_data: str, args: list[str]
) -> subprocess.CompletedProcess:
    """Run jerboa with stdin piped."""
    return subprocess.run(
        [sys.executable, "-m", "jerboa", *args],
        input=stdin_data,
        capture_output=True,
        text=True,
        timeout=10,
    )
