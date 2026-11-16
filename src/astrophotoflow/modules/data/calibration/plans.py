"""Review or apply independent group bindings through the existing calibration rules."""

from collections import Counter
from hashlib import sha256

from sqlalchemy import select

from astrophotoflow.core.config import ConfigurationError
from astrophotoflow.core.errors import ApiError
from astrophotoflow.core.localization import error_fields, localized_error, workspace_locale
from astrophotoflow.modules.data.assets.models import Asset
from astrophotoflow.modules.data.datasets.bindings import dataset_bindings
from astrophotoflow.modules.data.datasets.calibration import list_calibration_targets

from .checks import CalibrationEvidence, inspect_calibration_bindings, summarize_calibration_issues
from .service import _require_dataset, apply_dataset_calibration, replay_operation, require_image, save_operation

_PLAN_SCAN_LIMIT = 100
_STATE_ORDER = {'compatible': 0, 'warning': 1, 'unknown': 2, 'conflict': 3}


def _member_token(session, ids):
    revisions = dict(session.execute(select(Asset.id, Asset.revision).where(Asset.id.in_(ids))).all())
    return sha256('|'.join(f'{identity}:{revisions.get(identity)}' for identity in ids).encode()).hexdigest()


def _candidate(session, ids, slot, target, current, evidence):
    target_ref = target.target.model_dump(mode='json')
    rows = inspect_calibration_bindings(
        session, ids, {slot: target_ref}, context_bindings={**current, slot: target_ref}, evidence=evidence,
    )
    issues = summarize_calibration_issues(rows)
    pending = any(issue['severity'] == 'unknown' or issue['code'] == 'METADATA_UNKNOWN' for issue in issues)
    state = max((row['state'] for row in rows), key=_STATE_ORDER.__getitem__)
    if pending and state in {'compatible', 'warning'}:
        state = 'unknown'
    master = evidence.facts(str(target.target.id))
    right = master.get('parameters', {})
    matches = Counter()
    for identity in ids:
        source = evidence.facts(identity)
        left = source.get('parameters', {})
        keys = ('binning_x', 'binning_y', 'camera_id')
        keys += ('exposure_seconds',) if slot in {'dark', 'dark_flat'} else ('filter_id',) if slot == 'flat' else ()
        for key in keys:
            if left.get(key) is not None and left[key] == right.get(key):
                matches[(key, left[key], 'current_metadata')] += 1
        if slot == 'flat':
            label, master_label = left.get('filter_name'), right.get('filter_name')
            if label and master_label and label.strip().casefold() == master_label.strip().casefold():
                matches[('filter_name', master_label, 'label_only')] += 1
    return {
        'target': target_ref, 'name': target.name, 'revision': master.get('asset_revision'), 'state': state,
        'affected_files': len(ids), 'requires_unknown_confirmation': pending,
        'issue_summary': issues, 'matches': [{'field': field, 'value': value, 'source': source, 'files': count}
                                            for (field, value, source), count in matches.most_common()],
    }


def _rank(candidate):
    issues = candidate['issue_summary']
    mismatches = sum(item['affected_files'] for item in issues if item['code'] in {
        'METADATA_MISMATCH', 'TEMPERATURE_DIFFERENCE', 'OPTICAL_STATE_MISMATCH',
    })
    unknowns = sum(item['affected_files'] for item in issues if item['severity'] == 'unknown'
                   or item['code'] == 'METADATA_UNKNOWN')
    matches = sum(item['files'] for item in candidate['matches'])
    return (candidate['state'] == 'conflict', mismatches, unknowns, -matches, candidate['name'], candidate['target']['id'])


def plan_dataset_calibration(session, body):
    catalog = {slot: list_calibration_targets(session, limit=_PLAN_SCAN_LIMIT, frame_type=slot, q=body.search_text)
               for slot in body.slots}
    groups = []
    evidence = CalibrationEvidence(session)
    for identity in body.dataset_ids:
        dataset, members = _require_dataset(session, identity)
        ids = [member.asset_id for member in members]
        slots = []
        current = dataset_bindings(dataset)
        for slot, options in catalog.items():
            candidates = [_candidate(session, ids, slot, target, current, evidence) for target in options.items] if ids else []
            slots.append({'slot': slot, 'considered': len(candidates), 'total': options.total,
                          'candidates': sorted(candidates, key=_rank)[:body.candidate_limit]})
        groups.append({'dataset_id': dataset.id, 'revision': dataset.revision, 'name': dataset.name,
                       'member_count': len(ids), 'member_token': _member_token(session, ids), 'slots': slots})
    return {'groups': groups}


def bind_dataset_calibration_batch(session, settings, body):
    payload = body.model_dump(mode='json', exclude_unset=True)
    operation = 'bind_dataset_calibration_batch'
    previous = replay_operation(session, body.request_id, operation, payload)
    if previous is not None:
        return previous
    try:
        locale = workspace_locale(settings.workspace)
    except ConfigurationError:
        locale = 'en'
    results = []
    for group in body.groups:
        try:
            with session.begin_nested():
                _, members = _require_dataset(session, group.dataset_id)
                if _member_token(session, [member.asset_id for member in members]) != group.member_token:
                    raise ApiError(409, 'REVISION_CONFLICT', 'Dataset member facts changed; review the plan again.',
                                   message_key='calibration_plan_members_changed')
                for master_id, expected in group.target_revisions.items():
                    if require_image(session, master_id).revision != expected:
                        raise ApiError(409, 'REVISION_CONFLICT', 'A selected Master changed; review its facts again.',
                                       [{'path': 'target_revisions', 'message': str(master_id)}],
                                       message_key='calibration_plan_master_changed')
                result = apply_dataset_calibration(session, group.dataset_id, group.model_dump(mode='json', exclude_unset=True),
                                                   aggregate=True)
        except ApiError as exc:
            error = localized_error(locale, exc.code, exc.message_key, parameters=exc.message_params,
                                    fields=error_fields(locale, exc))
            results.append({'dataset_id': str(group.dataset_id), 'state': 'failed', 'error': error.model_dump(mode='json')})
        else:
            results.append({**result, 'state': 'bound'})
    return save_operation(session, body.request_id, operation, payload, {'groups': results})
