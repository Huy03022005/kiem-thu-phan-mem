"""Model người dùng."""
from dataclasses import dataclass
from typing import Optional

ROLE_USER = "USER"
ROLE_ADMIN = "ADMIN"


@dataclass
class User:
    id: int
    username: str
    email: str
    password_hash: str
    role: str = ROLE_USER
    is_active: bool = True
    full_name: str = ""
    session_token: Optional[str] = None
    created_at: str = ""

    @classmethod
    def from_row(cls, row):
        """Tạo User từ một dòng sqlite3.Row; trả về None nếu row là None."""
        if row is None:
            return None
        return cls(
            id=row["id"],
            username=row["username"],
            email=row["email"],
            password_hash=row["password_hash"],
            role=row["role"],
            is_active=bool(row["is_active"]),
            full_name=row["full_name"],
            session_token=row["session_token"],
            created_at=row["created_at"],
        )

    @property
    def is_admin(self):
        return self.role == ROLE_ADMIN

    @property
    def display_name(self):
        return self.full_name or self.username

    def to_public_dict(self):
        """Dữ liệu an toàn để hiển thị: KHÔNG chứa password_hash hay session_token."""
        return {
            "id": self.id,
            "username": self.username,
            "email": self.email,
            "full_name": self.full_name,
            "role": self.role,
            "is_active": self.is_active,
            "created_at": self.created_at,
        }
