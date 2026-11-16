"""Explicit calibration intent, fixed consumers, and safe revision-guarded writes."""
from typing import Annotated, Literal
from pydantic import MISSING, Field, field_validator, model_validator
from astrophotoflow.contracts.calibration import CalibrationTarget, CalibrationUnconfigured
from astrophotoflow.contracts.common import JsonObject, PageMetadata, StrictModel, UuidInput
from astrophotoflow.contracts.image_management import ImageName, PageLimit, PageOffset, Revision
CalibrationSlot = Literal['bias', 'dark', 'flat', 'dark_flat']

class CalibrationDisabled(StrictModel):
    mode: Literal['disabled']

class CalibrationFixedTarget(StrictModel):
    mode: Literal['target']
    target: CalibrationTarget
CalibrationChoice = Annotated[CalibrationUnconfigured | CalibrationDisabled | CalibrationFixedTarget, Field(discriminator='mode')]

class CalibrationPatch(StrictModel):
    bias: CalibrationChoice | MISSING = MISSING
    dark: CalibrationChoice | MISSING = MISSING
    flat: CalibrationChoice | MISSING = MISSING
    dark_flat: CalibrationChoice | MISSING = MISSING

class AssetCalibrationConsumer(StrictModel):
    kind: Literal['asset']
    asset_id: UuidInput

class DatasetCalibrationConsumer(StrictModel):
    kind: Literal['dataset']
    dataset_id: UuidInput
    member_asset_ids: list[UuidInput] | None = Field(default=None, min_length=1)

    @field_validator('member_asset_ids')
    @classmethod
    def unique_members(cls, value):
        if value is not None and len(value) != len(set(value)):
            raise ValueError('Member asset IDs must be unique.')
        return value
CalibrationConsumer = Annotated[AssetCalibrationConsumer | DatasetCalibrationConsumer, Field(discriminator='kind')]

class CalibrationCheckProposal(StrictModel):
    changes: CalibrationPatch | MISSING = MISSING

class CalibrationSearch(StrictModel):
    text: str | None = None
    target_kind: Literal['master'] | None = None
    limit: PageLimit = 50
    offset: PageOffset = 0

class CalibrationSearchRequest(StrictModel):
    slot: CalibrationSlot
    consumer: CalibrationConsumer | None = None
    query: CalibrationSearch | None = None

class CalibrationCheckRequest(StrictModel):
    consumer: CalibrationConsumer
    proposal: CalibrationCheckProposal | None = None
    limit: PageLimit = 50
    offset: PageOffset = 0

class ImageCalibrationUpdate(StrictModel):
    request_id: UuidInput
    expected_revision: Revision
    changes: CalibrationPatch
    accept_unknown: bool = False

class DatasetCalibrationUpdate(StrictModel):
    request_id: UuidInput
    expected_revision: Revision
    changes: CalibrationPatch
    accept_unknown: bool = False

class DatasetCalibrationSelection(StrictModel):
    dataset_id: UuidInput
    expected_revision: Revision
    changes: CalibrationPatch
    member_token: str = Field(pattern='^[a-f0-9]{64}$')
    target_revisions: dict[UuidInput, Revision] = Field(default_factory=dict)
    accept_unknown: bool = False

    @model_validator(mode='after')
    def exact_targets(self):
        choices = self.changes.model_dump()
        ids = {choice['target']['id'] for choice in choices.values() if choice['mode'] == 'target'}
        if ids != set(self.target_revisions):
            raise ValueError('Provide the current revision of every proposed Master asset.')
        return self

class DatasetCalibrationBatch(StrictModel):
    request_id: UuidInput
    groups: list[DatasetCalibrationSelection] = Field(min_length=1, max_length=25)

    @field_validator('groups')
    @classmethod
    def unique_groups(cls, value):
        if len({group.dataset_id for group in value}) != len(value):
            raise ValueError('Specify each dataset at most once.')
        return value

class DatasetCalibrationPlanRequest(StrictModel):
    dataset_ids: list[UuidInput] = Field(min_length=1, max_length=25)
    slots: list[CalibrationSlot] = Field(default_factory=lambda: ['dark', 'flat'], min_length=1, max_length=4)
    candidate_limit: int = Field(default=5, ge=1, le=20)
    search_text: str | None = None

    @model_validator(mode='after')
    def unique_selection(self):
        if len(set(self.dataset_ids)) != len(self.dataset_ids) or len(set(self.slots)) != len(self.slots):
            raise ValueError('Choose distinct datasets and slots.')
        return self

class DatasetMemberInput(StrictModel):
    asset_id: UuidInput

class ImageDatasetCreate(StrictModel):
    project_id: UuidInput | None = None
    project_base_revision: Revision | None = None
    request_id: UuidInput
    name: ImageName
    members: list[DatasetMemberInput] = Field(min_length=1)
    calibration: CalibrationPatch | MISSING = MISSING
    notes: str | None = None
    accept_unknown: bool = False

    @model_validator(mode='after')
    def valid_members(self):
        if (self.project_id is None) != (self.project_base_revision is None):
            raise ValueError('Project association requires both project_id and project_base_revision.')
        ids = [item.asset_id for item in self.members]
        if len(ids) != len(set(ids)):
            raise ValueError('Member asset IDs must be unique.')
        return self

class ImageDatasetEditMembers(StrictModel):
    request_id: UuidInput
    expected_revision: Revision
    add: list[DatasetMemberInput] | MISSING = Field(default=MISSING, min_length=1)
    remove: list[UuidInput] | MISSING = Field(default=MISSING, min_length=1)
    accept_unknown: bool = False

    @model_validator(mode='after')
    def valid_edits(self):
        added = [] if self.add is MISSING else [item.asset_id for item in self.add]
        removed = [] if self.remove is MISSING else self.remove
        if not added and (not removed):
            raise ValueError('Specify at least one member to add or remove.')
        if len(added) != len(set(added)) or len(removed) != len(set(removed)):
            raise ValueError('Member edits must be unique.')
        if set(added) & set(removed):
            raise ValueError('Cannot add and remove the same member.')
        return self

class CalibrationTargetDetail(StrictModel):
    in_trash: bool = False
    target: CalibrationTarget
    asset_id: UuidInput | None = None
    dataset_id: UuidInput | None = None
    name: str
    target_kind: Literal['master']
    master_required: Literal[False]

class CalibrationSlotDetail(StrictModel):
    choice: CalibrationChoice
    source: Literal['standalone', 'dataset']
    status: Literal['unconfigured', 'disabled', 'target', 'not_applicable']
    target_detail: CalibrationTargetDetail | None = None
    check_state: Literal['not_checked', 'compatible', 'warning', 'unknown', 'conflict'] = 'not_checked'

class ImageCalibrationOut(StrictModel):
    diagnostics: list[JsonObject] = Field(default_factory=list)
    asset_id: UuidInput
    asset_revision: Revision
    bindings: dict[CalibrationSlot, CalibrationChoice]
    slots: dict[CalibrationSlot, CalibrationSlotDetail]
    message: str

class DatasetCalibrationOut(StrictModel):
    diagnostics: list[JsonObject] = Field(default_factory=list)
    dataset_id: UuidInput
    revision: Revision
    calibration: dict[CalibrationSlot, CalibrationChoice]
    slots: dict[CalibrationSlot, CalibrationSlotDetail]
    issue_summary: list['CalibrationIssueSummary'] = Field(default_factory=list)
CalibrationCheckState = Literal['compatible', 'warning', 'unknown', 'conflict']

class CalibrationCheckItem(StrictModel):
    asset_id: UuidInput
    slot: CalibrationSlot
    target: CalibrationTarget
    state: CalibrationCheckState
    master_required: Literal[False]
    diagnostics: list[JsonObject]
    binding_source: Literal['standalone', 'dataset', 'proposal', 'dependency'] = 'proposal'
    dependency_path: list[CalibrationTarget] = Field(default_factory=list)
    source_asset_revision: int | None = None
    source_metadata_basis: Literal['current_metadata', 'frozen_capture_snapshot'] | None = None
    source_availability: str | None = None
    target_asset_revision: int | None = None
    target_availability: Literal['available', 'missing', 'changed', 'unknown', 'mixed'] = 'unknown'
    applicable: bool = False

class CalibrationIssueSummary(StrictModel):
    master_id: UuidInput
    slot: CalibrationSlot
    field: str
    code: str
    severity: Literal['conflict', 'unknown', 'warning']
    affected_files: int = Field(ge=1)

class CalibrationCheckPage(PageMetadata):
    state: CalibrationCheckState
    checked_bindings: int = Field(ge=0)
    conflict_count: int = Field(ge=0)
    unknown_count: int = Field(ge=0)
    warning_count: int = Field(default=0, ge=0)
    master_required_count: int = Field(ge=0)
    items: list[CalibrationCheckItem]
    issue_summary: list[CalibrationIssueSummary] = Field(default_factory=list)

class CalibrationPlanCandidate(StrictModel):
    target: CalibrationTarget
    name: str
    revision: Revision | None = None
    state: CalibrationCheckState
    affected_files: int = Field(ge=0)
    requires_unknown_confirmation: bool
    issue_summary: list[CalibrationIssueSummary]
    matches: list[JsonObject]

class CalibrationPlanSlot(StrictModel):
    slot: CalibrationSlot
    considered: int = Field(ge=0)
    total: int = Field(ge=0)
    candidates: list[CalibrationPlanCandidate]

class CalibrationPlanGroup(StrictModel):
    dataset_id: UuidInput
    revision: Revision
    name: str
    member_count: int = Field(ge=0)
    member_token: str
    slots: list[CalibrationPlanSlot]

class DatasetCalibrationPlan(StrictModel):
    groups: list[CalibrationPlanGroup]

class CalibrationCandidate(StrictModel):
    target: CalibrationTarget
    name: str
    frame_type: CalibrationSlot
    member_count: int = Field(ge=0)
    target_kind: Literal['master']
    check: JsonObject | None = None

class CalibrationCandidatePage(PageMetadata):
    items: list[CalibrationCandidate]

class ImageOperationOut(StrictModel):
    request_id: UuidInput
    operation: str
    result: JsonObject
    message: str
