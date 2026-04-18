

import uuid
from datetime import datetime
from enum import Enum
from typing import List, Dict, Optional


class SplitType(Enum):
    EQUAL = "equal"
    EXACT = "exact"
    PERCENTAGE = "percentage"


class User:
    def __init__(self, name: str, email: str, phone_numbers: List[str] = None):
        self.user_id: str = str(uuid.uuid4())[:8]
        self.name: str = name
        self.email: str = email.lower().strip()
        self.phone_numbers: List[str] = phone_numbers if phone_numbers else []
        self.created_at: datetime = datetime.now()

    def add_phone(self, phone: str) -> None:
        """Add a contact number if not already present."""
        if phone.strip() and phone not in self.phone_numbers:
            self.phone_numbers.append(phone.strip())

    def __repr__(self) -> str:
        return f"User(id={self.user_id}, name={self.name}, email={self.email})"


class Group:
    def __init__(self, name: str, creator_id: str):
        self.group_id: str = str(uuid.uuid4())[:8]
        self.name: str = name
        self.members: Dict[str, str] = {}          # user_id -> role ("admin"/"member")
        self.members[creator_id] = "admin"
        self.created_at: datetime = datetime.now()

    def add_member(self, user_id: str, role: str = "member") -> None:
        if user_id not in self.members:
            self.members[user_id] = role

    def remove_member(self, target_id: str, requester_id: str) -> None:
        if self.members.get(requester_id) != "admin":
            raise PermissionError("Only an admin can remove members.")
        if target_id not in self.members:
            raise KeyError("Target user is not a member of this group.")
        if target_id == requester_id:
            raise ValueError("Admin cannot remove themselves from the group.")
        del self.members[target_id]

    def promote_to_admin(self, target_id: str, requester_id: str) -> None:
        if self.members.get(requester_id) != "admin":
            raise PermissionError("Only an admin can promote members.")
        if target_id not in self.members:
            raise KeyError("Target user is not a member of this group.")
        self.members[target_id] = "admin"

    def is_member(self, user_id: str) -> bool:
        return user_id in self.members

    def __repr__(self) -> str:
        return f"Group(id={self.group_id}, name={self.name}, members={len(self.members)})"


class Expense:
    def __init__(
        self,
        description: str,
        amount: float,
        paid_by: str,
        group_id: str,
        split_type: SplitType,
        participants: List[str],
        custom_shares: Optional[Dict[str, float]] = None,
    ):
        self.expense_id: str = str(uuid.uuid4())[:8]
        self.description: str = description
        self.amount: float = round(amount, 2)
        self.paid_by: str = paid_by
        self.group_id: str = group_id
        self.split_type: SplitType = split_type
        self.participants: List[str] = participants
        self.custom_shares: Dict[str, float] = custom_shares if custom_shares else {}
        self.shares: Dict[str, float] = {}          # populated by SplitCalculator
        self.created_at: datetime = datetime.now()

    def __repr__(self) -> str:
        return (f"Expense(id={self.expense_id}, desc={self.description!r}, "
                f"amount={self.amount}, paid_by={self.paid_by})")


class Settlement:
    def __init__(self, payer_id: str, payee_id: str, amount: float, group_id: str):
        self.settlement_id: str = str(uuid.uuid4())[:8]
        self.payer_id: str = payer_id
        self.payee_id: str = payee_id
        self.amount: float = round(amount, 2)
        self.group_id: str = group_id
        self.timestamp: datetime = datetime.now()

    def __repr__(self) -> str:
        return (f"Settlement(id={self.settlement_id}, payer={self.payer_id}, "
                f"payee={self.payee_id}, amount={self.amount})")
