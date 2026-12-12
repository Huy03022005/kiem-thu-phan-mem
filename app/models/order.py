"""Model đơn hàng và các hằng số trạng thái."""
from dataclasses import dataclass, field
from typing import List

from app.models.base import row_get
from app.models.order_item import OrderItem

STATUS_PENDING = "PENDING"
STATUS_SHIPPING = "SHIPPING"
STATUS_COMPLETED = "COMPLETED"
STATUS_CANCELLED = "CANCELLED"
ORDER_STATUSES = (STATUS_PENDING, STATUS_SHIPPING, STATUS_COMPLETED, STATUS_CANCELLED)

# Quy tắc chuyển trạng thái: COMPLETED và CANCELLED là trạng thái cuối, không đổi được nữa.
ALLOWED_TRANSITIONS = {
    STATUS_PENDING: (STATUS_SHIPPING, STATUS_CANCELLED),
    STATUS_SHIPPING: (STATUS_COMPLETED, STATUS_CANCELLED),
    STATUS_COMPLETED: (),
    STATUS_CANCELLED: (),
}

STATUS_LABELS = {
    STATUS_PENDING: "Chờ xử lý",
    STATUS_SHIPPING: "Đang giao",
    STATUS_COMPLETED: "Hoàn thành",
    STATUS_CANCELLED: "Đã hủy",
}

# Lớp màu Bootstrap cho huy hiệu trạng thái trong giao diện.
STATUS_BADGES = {
    STATUS_PENDING: "warning",
    STATUS_SHIPPING: "primary",
    STATUS_COMPLETED: "success",
    STATUS_CANCELLED: "secondary",
}


@dataclass
class Order:
    id: int
    user_id: int
    receiver_name: str
    phone: str
    address: str
    total_amount: int
    status: str = STATUS_PENDING
    created_at: str = ""
    customer_name: str = ""  # tên hiển thị của người đặt (JOIN users)
    username: str = ""
    items: List[OrderItem] = field(default_factory=list)

    @classmethod
    def from_row(cls, row):
        if row is None:
            return None
        return cls(
            id=row["id"],
            user_id=row["user_id"],
            receiver_name=row["receiver_name"],
            phone=row["phone"],
            address=row["address"],
            total_amount=row["total_amount"],
            status=row["status"],
            created_at=row["created_at"],
            customer_name=row_get(row, "customer_name", ""),
            username=row_get(row, "username", ""),
        )
