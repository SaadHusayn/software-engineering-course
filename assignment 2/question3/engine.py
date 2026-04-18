

from typing import Dict, List, Tuple
from models import Expense, Group, Settlement, SplitType, User


# ─────────────────────────────────────────────────────────────────────────────
# ALGORITHM 1 — Expense Split Calculator
# Splits a total expense among participants using equal, exact, or percentage
# logic.  Handles floating-point rounding by correcting on the first participant.
# ─────────────────────────────────────────────────────────────────────────────
class SplitCalculator:

    @staticmethod
    def calculate(expense: Expense) -> Dict[str, float]:
        """Return a mapping of user_id -> amount each participant owes."""
        if not expense.participants:
            raise ValueError("Expense must have at least one participant.")

        n = len(expense.participants)
        shares: Dict[str, float] = {}

        if expense.split_type == SplitType.EQUAL:
            per_head = round(expense.amount / n, 2)
            rounding_gap = round(expense.amount - per_head * n, 2)
            for idx, uid in enumerate(expense.participants):
                shares[uid] = per_head
            # Absorb tiny rounding difference on the first participant
            first = expense.participants[0]
            shares[first] = round(shares[first] + rounding_gap, 2)

        elif expense.split_type == SplitType.EXACT:
            if not expense.custom_shares:
                raise ValueError("Exact split requires custom_shares.")
            total = round(sum(expense.custom_shares.values()), 2)
            if abs(total - expense.amount) > 0.01:
                raise ValueError(
                    f"Exact shares sum ({total}) must equal expense amount ({expense.amount})."
                )
            shares = {uid: round(v, 2) for uid, v in expense.custom_shares.items()}

        elif expense.split_type == SplitType.PERCENTAGE:
            if not expense.custom_shares:
                raise ValueError("Percentage split requires custom_shares.")
            total_pct = round(sum(expense.custom_shares.values()), 2)
            if abs(total_pct - 100.0) > 0.01:
                raise ValueError(
                    f"Percentages must sum to 100, got {total_pct}."
                )
            shares = {
                uid: round((pct / 100.0) * expense.amount, 2)
                for uid, pct in expense.custom_shares.items()
            }

        else:
            raise ValueError(f"Unsupported split type: {expense.split_type}")

        return shares


# ─────────────────────────────────────────────────────────────────────────────
# ALGORITHM 2 — Net Balance Calculator
# Iterates through all group expenses and settlements to produce a net balance
# per user.  Positive = owed money;  Negative = owes money.
# ─────────────────────────────────────────────────────────────────────────────
class BalanceEngine:

    @staticmethod
    def compute_net(
        expenses: List[Expense],
        settlements: List[Settlement],
        user_ids: List[str],
    ) -> Dict[str, float]:
        """Compute net balance for each user across expenses and settlements."""
        balances: Dict[str, float] = {uid: 0.0 for uid in user_ids}

        for exp in expenses:
            for uid, owed in exp.shares.items():
                if uid == exp.paid_by:
                    continue
                # Payer gains credit; participant goes negative
                balances[uid] = round(balances[uid] - owed, 2)
                if exp.paid_by in balances:
                    balances[exp.paid_by] = round(balances[exp.paid_by] + owed, 2)

        for settle in settlements:
            # A settlement reduces the payer's debt and the payee's credit
            if settle.payer_id in balances:
                balances[settle.payer_id] = round(balances[settle.payer_id] + settle.amount, 2)
            if settle.payee_id in balances:
                balances[settle.payee_id] = round(balances[settle.payee_id] - settle.amount, 2)

        return balances


# ─────────────────────────────────────────────────────────────────────────────
# ALGORITHM 3 — Debt Simplification (Greedy Min-Transactions)
# Given net balances, compute the minimum number of payments needed to clear
# all debts.  Uses a greedy two-pointer approach on sorted creditor/debtor lists.
# Handles circular debts automatically since they collapse into net values.
# ─────────────────────────────────────────────────────────────────────────────
class DebtSimplifier:

    @staticmethod
    def simplify(
        net_balances: Dict[str, float],
    ) -> List[Tuple[str, str, float]]:
        """
        Returns a list of (debtor_id, creditor_id, amount) representing the
        minimum number of transactions needed to settle all debts.
        """
        creditors: List[List] = [
            [uid, round(bal, 2)] for uid, bal in net_balances.items() if bal > 0.01
        ]
        debtors: List[List] = [
            [uid, round(-bal, 2)] for uid, bal in net_balances.items() if bal < -0.01
        ]

        # Sort descending by amount for greedy matching
        creditors.sort(key=lambda x: x[1], reverse=True)
        debtors.sort(key=lambda x: x[1], reverse=True)

        result: List[Tuple[str, str, float]] = []
        c_idx, d_idx = 0, 0

        while c_idx < len(creditors) and d_idx < len(debtors):
            creditor_id, credit = creditors[c_idx]
            debtor_id, debt = debtors[d_idx]

            payment = min(credit, debt)
            result.append((debtor_id, creditor_id, round(payment, 2)))

            creditors[c_idx][1] = round(credit - payment, 2)
            debtors[d_idx][1] = round(debt - payment, 2)

            if creditors[c_idx][1] < 0.01:
                c_idx += 1
            if debtors[d_idx][1] < 0.01:
                d_idx += 1

        return result


# ─────────────────────────────────────────────────────────────────────────────
# Main System Facade
# ─────────────────────────────────────────────────────────────────────────────
class ExpenseSharingSystem:
    """
    Coordinates all modules: User Management, Group Management,
    Expense Management, Balance Calculation, and Settlement.
    """

    def __init__(self) -> None:
        self.users: Dict[str, User] = {}
        self.groups: Dict[str, Group] = {}
        self.expenses: List[Expense] = []
        self.settlements: List[Settlement] = []
        self._email_index: set = set()           # For unique email validation

    # ── User Management ─────────────────────────────────────────────────────

    def create_user(self, name: str, email: str, phones: List[str] = None) -> User:
        name = name.strip()
        email = email.strip().lower()
        if not name:
            raise ValueError("User name cannot be empty.")
        if "@" not in email or "." not in email.split("@")[-1]:
            raise ValueError(f"Invalid email address: '{email}'.")
        if email in self._email_index:
            raise ValueError(f"Email '{email}' is already registered.")

        user = User(name, email, phones)
        self.users[user.user_id] = user
        self._email_index.add(email)
        return user

    def add_phone_to_user(self, user_id: str, phone: str) -> None:
        self._require_user(user_id).add_phone(phone)

    # ── Group Management ─────────────────────────────────────────────────────

    def create_group(self, name: str, creator_id: str) -> Group:
        self._require_user(creator_id)
        group = Group(name.strip(), creator_id)
        self.groups[group.group_id] = group
        return group

    def add_member_to_group(self, group_id: str, user_id: str, role: str = "member") -> None:
        self._require_user(user_id)
        self._require_group(group_id).add_member(user_id, role)

    def remove_member_from_group(self, group_id: str, target_id: str, requester_id: str) -> None:
        self._require_group(group_id).remove_member(target_id, requester_id)

    def promote_member(self, group_id: str, target_id: str, requester_id: str) -> None:
        self._require_group(group_id).promote_to_admin(target_id, requester_id)

    # ── Expense Management ───────────────────────────────────────────────────

    def add_expense(
        self,
        group_id: str,
        description: str,
        amount: float,
        paid_by: str,
        split_type: SplitType,
        participants: List[str],
        custom_shares: Dict[str, float] = None,
    ) -> Expense:
        if amount <= 0:
            raise ValueError("Expense amount must be greater than zero.")
        if not description.strip():
            raise ValueError("Expense description cannot be empty.")

        group = self._require_group(group_id)
        self._require_user(paid_by)

        for uid in participants:
            if not group.is_member(uid):
                raise ValueError(f"User '{uid}' is not a member of group '{group_id}'.")

        if paid_by not in participants:
            raise ValueError("The payer must be included in the participant list.")

        expense = Expense(
            description.strip(), amount, paid_by,
            group_id, split_type, participants, custom_shares,
        )
        expense.shares = SplitCalculator.calculate(expense)
        self.expenses.append(expense)
        return expense

    # ── Balance & Settlement ─────────────────────────────────────────────────

    def get_group_balances(self, group_id: str) -> Dict[str, float]:
        group = self._require_group(group_id)
        grp_expenses = [e for e in self.expenses if e.group_id == group_id]
        grp_settlements = [s for s in self.settlements if s.group_id == group_id]
        return BalanceEngine.compute_net(
            grp_expenses, grp_settlements, list(group.members.keys())
        )

    def get_simplified_debts(self, group_id: str) -> List[Tuple[str, str, float]]:
        net = self.get_group_balances(group_id)
        return DebtSimplifier.simplify(net)

    def record_settlement(
        self, group_id: str, payer_id: str, payee_id: str, amount: float
    ) -> Settlement:
        if amount <= 0:
            raise ValueError("Settlement amount must be greater than zero.")
        self._require_group(group_id)
        self._require_user(payer_id)
        self._require_user(payee_id)
        if payer_id == payee_id:
            raise ValueError("Payer and payee cannot be the same user.")

        settlement = Settlement(payer_id, payee_id, amount, group_id)
        self.settlements.append(settlement)
        return settlement

    # ── Private Helpers ──────────────────────────────────────────────────────

    def _require_user(self, uid: str) -> User:
        if uid not in self.users:
            raise KeyError(f"User with id '{uid}' not found.")
        return self.users[uid]

    def _require_group(self, gid: str) -> Group:
        if gid not in self.groups:
            raise KeyError(f"Group with id '{gid}' not found.")
        return self.groups[gid]
