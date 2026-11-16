"""Review explicitly selected sources before an import changes workspace state."""

from collections import Counter
from pathlib import Path

from sqlalchemy import select

from astrophotoflow.modules.data.equipment.models import Equipment

from .explicit import _dump, _merge_metadata, _selected_entries, group_classification_issues, import_selection_token
from .inspection import _hints, read_manifest
from .metadata import current_classification

_PARAMETERS = (
    'exposure_seconds', 'binning_x', 'binning_y', 'gain', 'sensor_temperature_c',
    'camera_name', 'filter_name', 'readout_mode',
)


def _values(entry, metadata):
    observed = entry['observed']
    manual_classification = metadata.get('classification', {})
    header_classification = observed.get('classification', {})
    manual_parameters = metadata.get('parameters', {})
    classification, sources = current_classification(manual_classification, header_classification, {})
    source_label = {'file': 'header', 'manual': 'user', 'unknown': 'unknown'}
    return {
        **{key: {'value': value, 'source': source_label[sources[f'classification.{key}']]}
           for key, value in classification.items()},
        **{
        key: {'value': manual_parameters[key], 'source': 'user'} if key in manual_parameters else
        {'value': observed[key], 'source': 'header'} if observed.get(key) is not None else
        {'value': None, 'source': 'unknown'}
        for key in _PARAMETERS
        },
    }


def _channel(label, aliases):
    return aliases.get(label.strip().casefold(), label.strip()) if label and label.strip() else None


def _group_key(group_by, values, channel):
    if group_by == 'filter_name':
        return channel
    if group_by == 'binning':
        x, y = (values[key]['value'] for key in ('binning_x', 'binning_y'))
        return f'{x}×{y}' if x is not None and y is not None else None
    return values[group_by]['value']


def _candidate_index(session, aliases):
    index = {}
    devices = session.scalars(select(Equipment).where(
        Equipment.status == 'active', Equipment.kind.in_(('camera', 'filter')),
    ).order_by(Equipment.name, Equipment.id))
    for device in devices:
        labels = [('name', device.name), ('model', device.model)]
        if device.kind == 'filter':
            labels.append(('channel', _channel(device.specs.get('channel'), aliases)))
        for field, label in labels:
            if label and label.strip():
                index.setdefault((device.kind, field, label.strip().casefold()), []).append({
                    'equipment_id': device.id, 'kind': device.kind, 'name': device.name,
                    'matched_field': field, 'registered_value': label,
                })
    return index


def _candidates(entry, index, aliases):
    candidates = []
    for kind in ('camera', 'filter'):
        key = f'{kind}_name'
        label = entry['observed'].get(key)
        if not label or not label.strip():
            continue
        for field in ('name', 'model', 'channel') if kind == 'filter' else ('name', 'model'):
            match = _channel(label, aliases) if field == 'channel' else label.strip()
            candidates.extend({**candidate, 'observed_field': key, 'observed_value': label, 'source': 'header'}
                              for candidate in index.get((kind, field, match.casefold()), ()))
    return candidates


def preview_image_import(session, settings, body):
    manifest = read_manifest(settings, body.scan_id)
    by_id = {entry['id']: entry for entry in manifest['files']}
    aliases = {label.strip().casefold(): channel.strip() for label, channel in body.filter_aliases.items()}
    index = _candidate_index(session, aliases) if body.detail_limit else {}
    groups, details, suggestions = [], [], []
    position = 0
    for group_index, group in enumerate(body.groups):
        request = {**_dump(group), 'scan_id': str(body.scan_id)}
        entries = _selected_entries(settings, request, entries=by_id)
        defaults = request.get('defaults', {})
        fields = {}
        channels = Counter()
        partitions = {}
        for file, entry in zip(request['files'], entries, strict=True):
            values = _values(entry, _merge_metadata(defaults.get('metadata'), file.get('metadata')))
            for key, observation in values.items():
                fields.setdefault(key, Counter())[(observation['value'], observation['source'])] += 1
            channel = _channel(values['filter_name']['value'], aliases)
            if channel is not None:
                channels[channel] += 1
            if body.group_by is not None:
                key = _group_key(body.group_by, values, channel)
                partitions.setdefault(key, []).append(entry['id'])
            if body.detail_offset <= position < body.detail_offset + body.detail_limit:
                details.append({
                    'group_index': group_index, 'file_id': entry['id'], 'path': entry['path'], 'values': values,
                    'filename_hints': _hints(Path(Path(entry['path']).name)),
                    'equipment_candidates': _candidates(entry, index, aliases),
                })
            position += 1
        groups.append({
            'destination': request['destination'], 'file_count': len(entries),
            'source_bytes': sum(entry['source_stamp']['size'] for entry in entries),
            'defaults': defaults, 'subframe_issues': group_classification_issues(request, entries),
            'filter_channels': dict(channels),
            'fields': {key: [{'value': value, 'source': source, 'files': count}
                             for (value, source), count in counts.most_common()]
                       for key, counts in fields.items()},
        })
        if body.group_by is not None:
            name = request['destination'].get('name') or f'Selection {group_index + 1}'
            suggestions.extend({'group_index': group_index, 'name': f"{name} · {key if key is not None else 'Unknown'}",
                                'key': key, 'files': files} for key, files in partitions.items())
    return {'scan_id': str(body.scan_id), 'file_count': position,
            'source_bytes': sum(group['source_bytes'] for group in groups), 'groups': groups,
            'details': details, 'detail_offset': body.detail_offset, 'suggested_groups': suggestions,
            'review_token': import_selection_token(body)}
