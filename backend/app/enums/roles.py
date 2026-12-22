from typing import Literal

Role = Literal["admin", "manager", "editor", "viewer"]
AssignableRole = Literal["manager", "editor", "viewer"]
RANK: dict[Role, int] = {"viewer": 0, "editor": 1, "manager": 2, "admin": 3}
