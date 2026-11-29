from enum import Enum


class Role(str, Enum):
    ADMIN = "admin"
    ANALYST = "analyst"
    VIEWER = "viewer"


class Classification(str, Enum):
    PUBLIC = "public"
    INTERNAL = "internal"
    RESTRICTED = "restricted"


ALLOWED_READ: dict[str, set[str]] = {
    Role.ADMIN.value: {"public", "internal", "restricted"},
    Role.ANALYST.value: {"public", "internal"},
    Role.VIEWER.value: {"public"},
}

