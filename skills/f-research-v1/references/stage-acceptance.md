# Executable stage acceptance

Load this contract at startup and on resume. `assets/pipeline-definition.json` fixes the required evidence files, measurement IDs (`zero`), and review criteria for every stage and profile. The stage description and authorized run contract define their substantive meaning. Every applicable gate must pass. A later stage, a producer's verdict, or a generic completion report cannot waive a failed or missing check.

## Measurements

Prepare reproducible checks as part of the stage protocol, before inspecting the outcome. Use the project's local Conda environment. Use established validators and the actual tools' structured outputs first. Where a tool provides only text, save that original output and a deterministic parser/checker, then produce a JSON measurement source. Record the checker version, invocation, exit status and hashes of source artifacts in the stage evidence. Use real counts, IDs, exit codes, and limits from the underlying inputs. Do not type a zero or empty list to summarize a judgment. Cover secondary checks from the stage description in the same measurement file or in the independent review if they require judgment.

Use `row.artifact_dir` for immutable versioned copies (for example `revisions/v2`); required named artifacts are relative to this directory.

Set `row.measurements` to the run-relative path of the registered JSON artifact. A measurement file has a `checks` object keyed by the required metric IDs. Each key maps to one or more rules, all of which must pass. Extra run-specific checks also use named rule lists and are evaluated. Each source selector has `source` (a registered, hashed stage input or evidence path) and `keys` (JSON object keys or array indices; an empty array selects the root). Use `eq` for typed equality, `le` and `ge` for finite numeric comparisons, `covers` for coverage of predeclared IDs, and `empty` for diagnostics emitted by an actual checker. Use `expected_from` to read an approved requirement from an input artifact or `expected` for a known fixed limit. Example:

```json
{
  "checks": {
    "unfinished_experiments": [
      {
        "op": "covers",
        "actual": {"source": "results/batch-index.json", "keys": ["completed_ids"]},
        "expected_from": {"source": "protocol.json", "keys": ["required_ids"]}
      }
    ],
    "build_exit_code": [
      {
        "op": "eq",
        "actual": {"source": "build.json", "keys": ["returncode"]},
        "expected": 0
      }
    ]
  }
}
```

For each stage, select fields that actually measure the named property. Examples include direct fetch/probe outcomes against approved dataset IDs, seed and rerun coverage against the experiment plan, numeric comparison with baseline results, AST or TeX section checks, citation identifier matching, and source/PDF/archive hash or extracted-text comparisons. Save quantitative report outputs from genuine builds and clean extraction. Optional studies, journal requirements and theory-only exceptions follow the versioned contract; encode an empty expected violation list only after the corresponding applicability and diagnostic logic ran.

For empirical P5, at P1A and P5 register the same binding target file in both `state.contract` and the stage inputs and set `row.targets` to its path. Before starting experiments, translate every binding strong target into a stable ID and a record in `{"targets":{"id":{"metric":"accuracy","unit":"fraction","op":"ge","threshold":0.83}}}`. Use `ge`, `le` or `eq`. For relative targets and uncertainty bounds, derive the agreed statistic with a reproducible checker from the approved comparator, split and seed results. Use separate IDs for conjunctive criteria. Set `measurements.observations` to an object keyed by exactly these IDs, with each value supplying `metric`, `unit`, `source` and `keys` pointing to the actual numeric value. The independent P1A and P5 reviewers verify complete coverage of binding targets and the match between source statistics and the scientific contract.

For empirical P8 and P18, register the actual Figure 1 image and its JSON inventory as immutable stage evidence. Set `row.figure1` and `row.figure1_inventory` to their run-relative paths. The inventory contains `image_sha256` and `display_equations` (an array of literal transcriptions, empty by default). The gate checks hash linkage and the maximum count. The independent reviewer compares the transcription and visible labels to the rendered figure, checks whether any expression is essential, and at P18 verifies the publication-size embedding.

Builder validation and handoff re-run the installed guidance, feasibility-packet, and study validators. Register the full packet and study files as hashed evidence in both stages. Initial study files live at `ccfa-startup-packet/top-venue-study/`; revisions may store them in `top-venue-study/` beside the versioned guidance. To honor an explicit user omission, set `state.top_venue_study` to `user-omitted` and set `state.study_omission` to that authorization file's path/hash entry from `state.contract`. The theory profile uses proof obligations and its own structural validation.

## Independent review

For each nonempty review rubric, launch a fresh, read-only independent subagent via the runtime's supported delegation path. Use the user's delegation settings where available. Supply the frozen stage inputs and outputs, the versioned contract, criteria from the pipeline definition and substantive stage description, measurement source/checker, and evidence access. Withhold the producer's desired verdict. The reviewer must inspect the actual deliverables/source materials, check measurement applicability and detect omitted requirements or artificially favorable rules. For each criterion return pass or block, specific evidence, and repair conditions for any block. Existing CCFA and writing reviews are inputs. If performed independently with this rubric and evidence, they can supply the receipt without duplicate review. If independent review capacity is unavailable, the stage remains blocked.

Set `row.producer_id` to the actual producer execution identity and calculate `input_digest` with `pipeline_state.py STATE --review-digest STAGE`. Preserve the independent tool's returned review and native execution reference. Set `row.review_receipt` to the review JSON's relative path/SHA-256 entry, separate from producer evidence. Receipt format:

```json
{
  "input_digest": "digest from --review-digest",
  "agent_id": "actual distinct reviewer identity",
  "execution": "independent-agent",
  "execution_ref": "actual delegation run reference",
  "criteria": {
    "criterion_from_definition": {
      "verdict": "pass",
      "finding": "concrete checked finding",
      "evidence": ["registered/stage-artifact.md"]
    }
  }
}
```

The validator checks receipt shape, artifact hashes, role separation and rubric coverage. Host execution records establish that delegation actually occurred. The execution agent must preserve the real reference and must never create a simulated review. Freeze producer evidence before review. Preserve failed reviews, repair and recheck the current snapshot, and reopen the downstream suffix when previously accepted evidence changes. Migrate existing JSON ledgers by reaccepting old stages with real reusable evidence and current checks; keep original records as history.

## Stage transition

Register candidate inputs, measurements, evidence, and any review receipt. Record a pass and history event only when validation succeeds. Use a run-local candidate state beside the actual state file for validation before replacing the accepted ledger. A blocked stage retains its diagnostics. Before next-stage execution and delivery the same state validator rechecks every accepted stage.
