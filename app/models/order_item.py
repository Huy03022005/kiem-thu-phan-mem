"""Model chi tiết đơn hàng (một dòng sản phẩm trong đơn)."""
from dataclasses import dataclass
from typing import Optional


@dataclass
class OrderItem:
    id: int
    order_id: int
    book_id: Optional[int]  # None khi sách đã bị xóa khỏi hệ thống
    book_title: str
    unit_price: int
    quantity: int

    @classmethod
    def from_row(cls, row):
        if row is None:
            return None
        return cls(
            id=row["id"],
            order_id=row["order_id"],
            book_id=row["book_id"],
            book_title=row["book_title"],
            unit_price=row["unit_price"],
            quantity=row["quantity"],
        )

    @property
    def subtotal(self):
        """Thành tiền của dòng = đơn giá lúc mua x số lượng."""
        return self.unit_price * self.quantity
