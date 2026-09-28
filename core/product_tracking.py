"""Pure product process-state contract; no persistence, PLC or motion behavior."""
from typing import Literal

from pydantic import ConfigDict, Field, model_validator

from core.models import Inspection, Model


ProductProcessState = Literal[
    'CREATED',
    'INSPECTION_PENDING',
    'NO_ACTION_REQUIRED',
    'ACTION_PENDING',
    'EXCEPTION',
]


class ProductTracking(Model):
    """Software process stage for one stable Product ID.

    Classification remains in Inspection. Routing intent and physical sort
    acknowledgement are deliberately outside this P1B contract.
    """

    model_config = ConfigDict(extra='forbid', allow_inf_nan=False, frozen=True)

    product_id: str = Field(min_length=1, max_length=50, pattern=r'^\S+$')
    state: ProductProcessState = 'CREATED'
    inspection: Inspection | None = None

    @model_validator(mode='after')
    def consistency(self):
        if self.inspection is not None and self.inspection.product_id != self.product_id:
            raise ValueError('Inspection must preserve Product ID')
        if self.inspection is not None and self.inspection.sorted_to != 'UNKNOWN':
            raise ValueError('Process state cannot claim physical sort acknowledgement')

        if self.state in ('CREATED', 'INSPECTION_PENDING'):
            if self.inspection is not None:
                raise ValueError('Inspection result is not valid before completion')
            return self

        if self.inspection is None:
            raise ValueError('Completed process state requires an Inspection')
        expected = {
            'OK': 'NO_ACTION_REQUIRED',
            'NG': 'ACTION_PENDING',
            'ERROR': 'EXCEPTION',
            'TIMEOUT': 'EXCEPTION',
        }[self.inspection.result]
        if self.state != expected:
            raise ValueError('Process state conflicts with Inspection result')
        return self

    def begin_inspection(self):
        if self.state == 'INSPECTION_PENDING':
            return self
        if self.state != 'CREATED':
            raise ValueError('Inspection cannot begin from the current process state')
        return ProductTracking(product_id=self.product_id, state='INSPECTION_PENDING')

    def complete_inspection(self, inspection: Inspection):
        if inspection.product_id != self.product_id:
            raise ValueError('Inspection must preserve Product ID')
        if inspection.sorted_to != 'UNKNOWN':
            raise ValueError('Inspection completion cannot claim physical sort acknowledgement')
        if self.inspection is not None:
            if self.inspection == inspection:
                return self
            raise ValueError('Conflicting Inspection for completed product process')
        if self.state != 'INSPECTION_PENDING':
            raise ValueError('Inspection completion requires INSPECTION_PENDING state')
        target = {
            'OK': 'NO_ACTION_REQUIRED',
            'NG': 'ACTION_PENDING',
            'ERROR': 'EXCEPTION',
            'TIMEOUT': 'EXCEPTION',
        }[inspection.result]
        return ProductTracking(product_id=self.product_id, state=target, inspection=inspection)
