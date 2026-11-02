"""Tests for reproducible workflow manifests."""

import json

import pytest

from src.analysis.workflow_manifest import (
    WORKFLOW_VERSION,
    WorkflowManifestError,
    build_workflow_manifest,
    save_workflow_manifest,
)


def test_build_workflow_manifest_records_input_and_outputs(tmp_path):
    input_file = tmp_path / "input.csv"
    input_file.write_text("value\n10\n", encoding="utf-8")

    output_file = tmp_path / "output.csv"
    output_file.write_text("result\n20\n", encoding="utf-8")

    configuration = {
        "covariates": ["demand_index"],
        "estimator": "dml",
    }

    manifest = build_workflow_manifest(
        input_path=input_file,
        configuration=configuration,
        output_paths={"result": output_file},
        output_version="v1",
    )

    assert manifest["workflow_version"] == WORKFLOW_VERSION
    assert manifest["output_version"] == "v1"
    assert manifest["input"]["path"] == str(input_file)
    assert manifest["input"]["sha256"]
    assert manifest["configuration"] == configuration
    assert manifest["outputs"]["result"]["path"] == str(output_file)
    assert manifest["outputs"]["result"]["sha256"]


def test_build_workflow_manifest_rejects_missing_input(tmp_path):
    output_file = tmp_path / "output.csv"
    output_file.write_text("result\n20\n", encoding="utf-8")

    with pytest.raises(
        WorkflowManifestError,
        match="Input dataset does not exist",
    ):
        build_workflow_manifest(
            input_path=tmp_path / "missing.csv",
            configuration={"estimator": "dml"},
            output_paths={"result": output_file},
        )


def test_build_workflow_manifest_rejects_empty_configuration(tmp_path):
    input_file = tmp_path / "input.csv"
    input_file.write_text("value\n10\n", encoding="utf-8")

    output_file = tmp_path / "output.csv"
    output_file.write_text("result\n20\n", encoding="utf-8")

    with pytest.raises(
        WorkflowManifestError,
        match="Configuration must be a non-empty dictionary",
    ):
        build_workflow_manifest(
            input_path=input_file,
            configuration={},
            output_paths={"result": output_file},
        )


def test_build_workflow_manifest_rejects_missing_output(tmp_path):
    input_file = tmp_path / "input.csv"
    input_file.write_text("value\n10\n", encoding="utf-8")

    with pytest.raises(
        WorkflowManifestError,
        match="Output file does not exist",
    ):
        build_workflow_manifest(
            input_path=input_file,
            configuration={"estimator": "dml"},
            output_paths={"result": tmp_path / "missing.csv"},
        )


def test_save_workflow_manifest_creates_versioned_file(tmp_path):
    input_file = tmp_path / "input.csv"
    input_file.write_text("value\n10\n", encoding="utf-8")

    output_file = tmp_path / "output.csv"
    output_file.write_text("result\n20\n", encoding="utf-8")

    manifest = build_workflow_manifest(
        input_path=input_file,
        configuration={"estimator": "dml"},
        output_paths={"result": output_file},
        output_version="v1",
    )

    manifest_path = save_workflow_manifest(
        manifest=manifest,
        output_dir=tmp_path / "runs",
        version="v1",
    )

    assert manifest_path.is_file()
    assert manifest_path.name == "workflow_manifest_v1.json"

    saved_manifest = json.loads(
        manifest_path.read_text(encoding="utf-8")
    )

    assert saved_manifest == manifest


def test_save_workflow_manifest_rejects_empty_manifest(tmp_path):
    with pytest.raises(
        WorkflowManifestError,
        match="Manifest must be a non-empty dictionary",
    ):
        save_workflow_manifest(
            manifest={},
            output_dir=tmp_path,
        )


def test_save_workflow_manifest_rejects_invalid_version(tmp_path):
    with pytest.raises(
        WorkflowManifestError,
        match="valid filename component",
    ):
        save_workflow_manifest(
            manifest={"workflow_version": "v1"},
            output_dir=tmp_path,
            version="v1/test",
        )