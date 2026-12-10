"""Stage quality policies shared by the two independently installed skills."""
import hashlib
import json
from pathlib import Path
from decimal import Decimal, InvalidOperation


def snapshot(state, row):
    """Bind review to stage, contract and exact producer artifacts, excluding the review itself."""
    fields = {key: row[key] for key in ('id', 'inputs', 'evidence')}
    for key in ('measurements', 'targets', 'producer_id', 'gate_basis', 'actual_executor', 'figure1', 'figure1_inventory', 'artifact_dir'):
        if key in row:
            fields[key] = row[key]
    fields.update({key: state[key] for key in ('pipeline', 'contract_version', 'contract')})
    for key in ('execution_profile', 'profile', 'authorization', 'top_venue_study', 'study_omission'):
        if key in state:
            fields[key] = state[key]
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()


def number(raw):
    if type(raw) not in (int, float, str):
        raise ValueError("expected a numeric measurement")
    try:
        value = Decimal(str(raw))
    except InvalidOperation as exc:
        raise ValueError("invalid numeric measurement") from exc
    if not value.is_finite():
        raise ValueError("non-finite measurement")
    return value


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def source_value(source, paths):
    result = read_json(paths[source['source']])
    keys = source['keys']
    if not isinstance(keys, list) or any(type(key) not in (str, int) for key in keys):
        raise ValueError("JSON selector keys must be a list of strings or integers")
    for key in keys:
        result = result[key]
    return result


def check_measurement(rule, paths):
    actual = source_value(rule['actual'], paths)
    expected = source_value(rule['expected_from'], paths) if 'expected_from' in rule else rule.get('expected')
    operation = rule['op']
    if operation != 'empty':
        if ('expected_from' in rule) == ('expected' in rule):
            raise ValueError("provide exactly one expected value or source")
        if rule.get('expected_from') == rule['actual']:
            raise ValueError("a measurement cannot be compared with itself")
    if operation == 'covers':
        if not isinstance(actual, list) or not isinstance(expected, list) or not expected:
            raise ValueError("coverage requires observed and nonempty required ID lists")
        return set(expected).issubset(actual)
    if operation == 'empty':
        if not isinstance(actual, list):
            raise ValueError("empty requires a violation list from a checker")
        return len(actual) == 0
    if operation == 'eq':
        return type(actual) is type(expected) and actual == expected
    if operation == 'ge':
        return number(actual) >= number(expected)
    if operation == 'le':
        return number(actual) <= number(expected)
    raise ValueError(f"unknown check operation: {operation}")


def validate_gate(state, row, root, policy, read_artifact):
    stage = row['id']
    evidence = {item['path']: read_artifact(item) for item in row['evidence']}
    inputs = {item['path']: read_artifact(item) for item in row['inputs']}
    artifact_dir = Path(row.get('artifact_dir', '.'))
    if artifact_dir.is_absolute() or '..' in artifact_dir.parts:
        raise ValueError("artifact_dir must be a run-relative version directory")
    required_files = [str(artifact_dir / path) for path in policy['files']]
    errors = [f"missing stage evidence {path}" for path in required_files if path not in evidence]
    metrics = {}
    if policy['zero'] or 'measurements' in row or (stage == 'P5' and state.get('execution_profile', 'empirical') == 'empirical'):
        metrics = read_json(evidence[row['measurements']])
        if row['measurements'] in inputs:
            raise ValueError('measurements must be separate from their sources')
        paths = inputs | {key: path for key, path in evidence.items() if key != row['measurements']}
        checks = metrics['checks']
        if not set(policy['zero']).issubset(checks):
            errors.append("missing required source-backed measurements")
        for key, rules in checks.items():
            if not isinstance(rules, list) or not rules:
                raise ValueError(f"{key}: at least one source-backed rule required")
            for rule in rules:
                if key.endswith('exit_code') and (rule['op'] != 'eq' or type(rule.get('expected')) is not int
                                                  or rule['expected'] != 0 or 'expected_from' in rule):
                    raise ValueError(f"{key}: require integer exit code 0")
                if not check_measurement(rule, paths):
                    errors.append(f"{key}: {rule['op']} failed for {rule['actual']!r}")
    if stage in ('P8', 'P18') and state.get('execution_profile', 'empirical') == 'empirical':
        image = evidence[row['figure1']]
        if image.suffix.lower() not in {'.png', '.jpg', '.jpeg', '.webp', '.pdf', '.tif', '.tiff'}:
            errors.append("Figure 1 must be a generated image asset or its publication export")
        inventory = read_json(evidence[row['figure1_inventory']])
        if inventory['image_sha256'] != next(item['sha256'] for item in row['evidence'] if item['path'] == row['figure1']):
            errors.append("Figure 1 inventory is stale")
        equations = inventory['display_equations']
        if (not isinstance(equations, list) or len(equations) > 1
                or any(not isinstance(expression, str) or not expression.strip() for expression in equations)):
            errors.append("Figure 1 permits at most one short displayed equation")
    if stage == 'P1A' and state.get('execution_profile', 'empirical') == 'empirical':
        if row['targets'] not in {item['path'] for item in state['contract']}:
            errors.append("strong targets must be frozen in the execution contract")
        targets = read_json(inputs[row['targets']])['targets']
        if not isinstance(targets, dict) or not targets:
            raise ValueError("at least one binding strong target required")
        for key, target in targets.items():
            number(target['threshold'])
            if not key.strip() or not target['metric'].strip() or not target['unit'].strip() or target['op'] not in ('ge', 'le', 'eq'):
                errors.append(f"{key}: invalid binding strong target")
    if stage == 'P5' and state.get('execution_profile', 'empirical') == 'empirical':
        targets = read_json(inputs[row['targets']])['targets']
        observations = metrics['observations']
        if row['targets'] not in {item['path'] for item in state['contract']}:
            errors.append("strong targets must be frozen in the execution contract")
        lock = next(item for item in state['stages'] if item['id'] == 'P1A')
        if row['targets'] != lock.get('targets'):
            errors.append("strong targets differ from the P1A lock")
        if not targets or set(observations) != set(targets):
            errors.append("strong-target and observation IDs must match exactly")
        for key, target in targets.items():
            observation = observations[key]
            if observation['metric'] != target['metric'] or observation['unit'] != target['unit']:
                errors.append(f"{key}: metric or unit mismatch")
            value = number(source_value(observation, paths))
            threshold = number(target['threshold'])
            comparisons = {'ge': value >= threshold, 'le': value <= threshold,
                           'eq': value == threshold}
            if not comparisons[target['op']]:
                errors.append(f"{key}: expected_strong failed ({value} {target['op']} {threshold})")
    if state['pipeline'] == 'f-guidance-builder-v1' and stage in ('validation', 'handoff'):
        from validate_guidance import PACKET_FILES, STUDY_FILES, validate, validate_packet, validate_top_venue_study

        profile = state.get('execution_profile', 'empirical')
        guidance = evidence[str(artifact_dir / 'guidance.md')]
        errors.extend(validate(guidance.read_text(encoding='utf-8'), strict=True, study_mode=profile))
        packet = artifact_dir / 'ccfa-startup-packet'
        if profile == 'empirical':
            packet_files = [str(packet / name) for name in (*PACKET_FILES, 'feasibility-contract.json')]
            if set(packet_files).issubset(evidence):
                errors.extend(validate_packet(root / packet))
            else:
                errors.append("validation requires hash-bound CCFA packet files")
        study = state.get('top_venue_study', 'required')
        if study == 'required':
            # Fresh studies live in the startup packet; revisions archive them alongside guidance.
            candidates = (artifact_dir / 'top-venue-study', packet / 'top-venue-study')
            for directory in candidates:
                if all(str(directory / name) in evidence for name in STUDY_FILES):
                    errors.extend(validate_top_venue_study(root / directory))
                    break
            else:
                errors.append("validation requires the six hash-bound top-venue study artifacts")
        elif study != 'user-omitted' or not state.get('study_omission'):
            errors.append("study may only be omitted with recorded user authorization")
        else:
            omission = state['study_omission']
            if omission not in state['contract']:
                errors.append("study omission authorization must be bound to the contract")
    if policy['review']:
        receipt = row['review_receipt']
        if receipt['path'] in evidence or receipt['path'] in inputs:
            errors.append("review receipt must be separate from producer artifacts")
        review = read_json(read_artifact(receipt))
        if review['input_digest'] != snapshot(state, row):
            errors.append("review snapshot is stale")
        actor = row['producer_id']
        reviewer = review['agent_id']
        if not all(isinstance(value, str) and value.strip() for value in (actor, reviewer, review['execution_ref'])):
            errors.append("producer, reviewer and native execution reference are required")
        if actor == reviewer or review['execution'] != 'independent-agent':
            errors.append("independent reviewer required")
        criteria = review['criteria']
        if set(criteria) != set(policy['review']):
            errors.append("independent review must cover the exact rubric")
        for key, verdict in criteria.items():
            if verdict['verdict'] != 'pass' or not verdict['finding'].strip():
                errors.append(f"{key}: independent review did not substantiate a pass")
            refs = verdict['evidence']
            if not isinstance(refs, list) or not refs or any(ref not in evidence and ref not in inputs for ref in refs):
                errors.append(f"{key}: review must cite frozen stage artifacts")
    return errors
