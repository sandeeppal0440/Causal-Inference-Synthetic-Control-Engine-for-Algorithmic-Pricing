"""Utilities for recording reproducible workflow runs."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any


WORKFLOW_VERSION = "v1"


class WorkflowManifestError(ValueError):
    """Raised when workflow manifest data is invalid."""


def _sha256_file(path: Path) -> str:
    """Return the SHA-256 hash of a file."""
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def build_workflow_manifest(
    input_path: str | Path,
    configuration: dict[str, Any],
    output_paths: dict[str, str | Path],
    output_version: str = WORKFLOW_VERSION,
) -> dict[str, Any]:
    """Build a reproducibility manifest for a workflow run."""
    input_path = Path(input_path)

    if not input_path.is_file():
        raise WorkflowManifestError(
            f"Input dataset does not exist: {input_path}"
        )

    if not isinstance(configuration, dict) or not configuration:
        raise WorkflowManifestError(
            "Configuration must be a non-empty dictionary."
        )

    if not isinstance(output_paths, dict) or not output_paths:
        raise WorkflowManifestError(
            "Output paths must be a non-empty dictionary."
        )

    if not output_version or not isinstance(output_version, str):
        raise WorkflowManifestError(
            "Output version must be a non-empty string."
        )

    outputs = {}

    for name, path_value in output_paths.items():
        if not isinstance(name, str) or not name.strip():
            raise WorkflowManifestError(
                "Output names must be non-empty strings."
            )

        path = Path(path_value)

        if not path.is_file():
            raise WorkflowManifestError(
                f"Output file does not exist: {path}"
            )

        outputs[name] = {
            "path": str(path),
            "sha256": _sha256_file(path),
        }

    return {
        "workflow_version": WORKFLOW_VERSION,
        "output_version": output_version,
        "input": {
            "path": str(input_path),
            "sha256": _sha256_file(input_path),
        },
        "configuration": configuration,
        "outputs": outputs,
    }


def save_workflow_manifest(
    manifest: dict[str, Any],
    output_dir: str | Path,
    version: str = WORKFLOW_VERSION,
) -> Path:
    """Save a workflow manifest as a versioned JSON file."""
    if not isinstance(manifest, dict) or not manifest:
        raise WorkflowManifestError(
            "Manifest must be a non-empty dictionary."
        )

    if not version or not isinstance(version, str):
        raise WorkflowManifestError(
            "Version must be a non-empty string."
        )

    invalid_characters = r'\/:*?"<>|'
    if any(character in version for character in invalid_characters):
        raise WorkflowManifestError(
            "Version must be a valid filename component."
        )

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = output_dir / f"workflow_manifest_{version}.json"

    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    return manifest_path