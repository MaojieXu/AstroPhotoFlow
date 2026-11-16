"""Register confirmed equipment in order, with a durable result for each item."""

from uuid import UUID

from sqlalchemy.orm import Session

from astrophotoflow.contracts.equipment import EquipmentRegistrationBatch, EquipmentRegistrationReceipt
from astrophotoflow.core.config import ConfigurationError, Settings
from astrophotoflow.core.errors import ApiError, not_found
from astrophotoflow.core.localization import error_fields, localized_error, workspace_locale
from astrophotoflow.modules.data.calibration.service import get_image_calibration_operation, replay_operation, save_operation

from .service import create_equipment, get_equipment

_OPERATION = 'register_equipment_batch'


def register_equipment_batch(session: Session, settings: Settings, body: EquipmentRegistrationBatch) -> EquipmentRegistrationReceipt:
    payload = body.model_dump(mode='json', exclude_unset=True)
    previous = replay_operation(session, body.request_id, _OPERATION, payload)
    if previous is not None:
        return EquipmentRegistrationReceipt.model_validate(previous['result'], strict=False)
    try:
        locale = workspace_locale(settings.workspace)
    except ConfigurationError:
        locale = 'en'
    items = []
    for index, item in enumerate(body.items):
        try:
            if item.action == 'create':
                equipment = create_equipment(session, item.device)
            else:
                equipment = get_equipment(session, item.equipment_id)
                if equipment.status != 'active':
                    raise ApiError(422, 'INVALID_REFERENCE', 'Only active equipment may be reused.',
                                   message_key='equipment_batch_reuse_active')
                if equipment.revision != item.expected_revision:
                    raise ApiError(409, 'REVISION_CONFLICT', 'Read the equipment again before reusing it.',
                                   message_key='another_window_changed_the_configuration_read_it_again_before_saving')
        except ApiError as exc:
            detail = localized_error(locale, exc.code, exc.message_key, parameters=exc.message_params,
                                     fields=error_fields(locale, exc))
            items.append({'index': index, 'status': 'failed', 'error': detail.model_dump(mode='json')})
        else:
            items.append({'index': index, 'status': 'created' if item.action == 'create' else 'reused',
                          'equipment': equipment.model_dump(mode='json')})
    result = {'request_id': str(body.request_id), 'items': items}
    save_operation(session, body.request_id, _OPERATION, payload, result, message='Equipment registration processed.')
    return EquipmentRegistrationReceipt.model_validate(result, strict=False)


def get_equipment_registration(session: Session, request_id: UUID) -> EquipmentRegistrationReceipt:
    receipt = get_image_calibration_operation(session, request_id)
    if receipt['operation'] != _OPERATION:
        raise not_found()
    return EquipmentRegistrationReceipt.model_validate(receipt['result'], strict=False)
