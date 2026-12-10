"""Regression checks for source-backed and independent stage acceptance."""
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from test_theory_mode import THEORY_GUIDANCE

SKILLS = Path(__file__).resolve().parents[1] / "skills"


def load(skill, name):
    spec = importlib.util.spec_from_file_location(name, SKILLS / skill / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


quality = load("f-research-v1", "pipeline_quality")
builder = load("f-guidance-builder-v1", "validate_guidance")


def artifact(root, name, content):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content if isinstance(content, str) else json.dumps(content))
    return {"path": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


@pytest.mark.parametrize("versioned", [False, True])
def test_builder_reads_bound_study_at_documented_locations(tmp_path, versioned):
    directory = Path("revisions/v2" if versioned else ".")
    study = directory / ("top-venue-study" if versioned else "ccfa-startup-packet/top-venue-study")
    # Expand the existing fixture to satisfy strict minimum section lengths.
    guidance = THEORY_GUIDANCE.replace("\n## ", "\n" + "Substantive fixture text. " * 4 + "\n## ")
    guidance += "Substantive fixture text. " * 4
    evidence = [artifact(tmp_path, str(directory / "guidance.md"), guidance)]
    evidence.extend(artifact(tmp_path, str(study / name), "Study fixture") for name in builder.STUDY_FILES)
    state = {"pipeline": "f-guidance-builder-v1", "execution_profile": "theory-only"}
    row = {"id": "validation", "artifact_dir": str(directory), "inputs": [], "evidence": evidence}
    policy = {"files": ["guidance.md"], "zero": [], "review": []}
    with patch.dict(sys.modules, {"validate_guidance": builder}):
        validate = lambda: quality.validate_gate(state, row, tmp_path, policy, lambda item: tmp_path / item["path"])
        assert validate() == []
        evidence.pop()
        assert any("hash-bound top-venue" in error for error in validate())


def test_p5_reloads_measured_result_against_locked_threshold(tmp_path):
    target = artifact(tmp_path, "targets.json", {"targets": {
        "claim": {"metric": "accuracy", "unit": "fraction", "op": "ge", "threshold": 0.83}
    }})
    result = artifact(tmp_path, "results.json", {"accuracy": 0.82})
    measurements = artifact(tmp_path, "checks.json", {
        "checks": {},
        "observations": {"claim": {"metric": "accuracy", "unit": "fraction",
                                  "source": result["path"], "keys": ["accuracy"]}},
    })
    row = {"id": "P5", "inputs": [target], "evidence": [result, measurements],
           "measurements": measurements["path"], "targets": target["path"]}
    state = {"pipeline": "f-research-v1", "contract": [target],
             "stages": [{"id": "P1A", "targets": target["path"]}, row]}
    policy = {"files": [], "zero": [], "review": []}

    def validate():
        return quality.validate_gate(state, row, tmp_path, policy, lambda item: tmp_path / item["path"])

    assert any("expected_strong failed" in error for error in validate())
    row["evidence"][0] = artifact(tmp_path, "results.json", {"accuracy": 0.83})
    assert validate() == []
    state["stages"][0]["targets"] = "different-lock.json"
    assert any("differ from the P1A lock" in error for error in validate())


def test_builder_review_cannot_be_reused_for_another_revision(tmp_path):
    builder_quality = load("f-guidance-builder-v1", "pipeline_quality")
    policy = {"files": [], "zero": [], "review": ["story"]}
    scope = artifact(tmp_path, "contract.md", "Authorized scope")
    state = {"pipeline": "f-guidance-builder-v1", "contract_version": "v1", "contract": [scope]}
    evidence = artifact(tmp_path, "story.md", "Story evidence")
    row = {"id": "G8", "inputs": [scope], "evidence": [evidence],
           "artifact_dir": "revisions/v1", "producer_id": "producer"}
    row["review_receipt"] = artifact(tmp_path, "review.json", {
        "input_digest": builder_quality.snapshot(state, row),
        "execution": "independent-agent",
        "execution_ref": "fixture-review",
        "agent_id": "reviewer",
        "criteria": {"story": {"verdict": "pass", "finding": "Linked story evidence", "evidence": ["story.md"]}},
    })

    def validate():
        return builder_quality.validate_gate(state, row, tmp_path, policy, lambda item: tmp_path / item["path"])

    assert validate() == []
    row["artifact_dir"] = "revisions/v2"
    assert "review snapshot is stale" in validate()
