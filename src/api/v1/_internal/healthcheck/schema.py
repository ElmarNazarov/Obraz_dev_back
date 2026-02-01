from typing import Literal, TypeAlias

from pydantic import BaseModel

StatusType: TypeAlias = Literal["healthy", "unhealthy"]
HealthCheckName: TypeAlias = str
HealthCheckType: TypeAlias = dict[HealthCheckName, "HealthCheckStatus"]


class HealthCheckStatus(BaseModel):
    status: StatusType
    error: str | None = None


class HealthCheckResponse(BaseModel):
    status: StatusType
    checks: HealthCheckType
