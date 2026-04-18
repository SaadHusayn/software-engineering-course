"""
these are all the automated testcases for this question
test_splitwise.py — Automated Test Suite (unittest)
Run: python -m pytest test_splitwise.py -v   OR   python -m unittest test_splitwise -v
"""

import sys
import os
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from models import SplitType, User, Group, Expense, Settlement
from engine import ExpenseSharingSystem, SplitCalculator, BalanceEngine, DebtSimplifier


# ─────────────────────────────────────────────────────────────────────────────
# Unit Tests — User Management
# ─────────────────────────────────────────────────────────────────────────────
class TestUserManagement(unittest.TestCase):

    def setUp(self):
        self.sys = ExpenseSharingSystem()

    # TC-01
    def test_create_user_success(self):
        """Valid user creation should return a User with matching fields."""
        user = self.sys.create_user("Ali", "ali@test.com", ["0300-0000001"])
        self.assertEqual(user.name, "Ali")
        self.assertEqual(user.email, "ali@test.com")
        self.assertIn("0300-0000001", user.phone_numbers)
        self.assertIn(user.user_id, self.sys.users)

    # TC-02
    def test_duplicate_email_rejected(self):
        """Registering the same email twice must raise ValueError."""
        self.sys.create_user("Ali", "ali@test.com")
        with self.assertRaises(ValueError):
            self.sys.create_user("Ali Clone", "ali@test.com")

    # TC-03
    def test_invalid_email_rejected(self):
        """Malformed emails must be rejected."""
        with self.assertRaises(ValueError):
            self.sys.create_user("Bob", "not-an-email")

    # TC-04
    def test_empty_name_rejected(self):
        """Empty or whitespace-only names must be rejected."""
        with self.assertRaises(ValueError):
            self.sys.create_user("   ", "valid@email.com")

    # TC-05
    def test_add_multiple_phones(self):
        """A user should be able to hold multiple phone numbers."""
        user = self.sys.create_user("Sara", "sara@test.com")
        self.sys.add_phone_to_user(user.user_id, "0311-1111111")
        self.sys.add_phone_to_user(user.user_id, "0321-2222222")
        self.assertEqual(len(self.sys.users[user.user_id].phone_numbers), 2)

    # TC-06
    def test_duplicate_phone_not_added(self):
        """Adding the same phone number twice should only store it once."""
        user = self.sys.create_user("Ahmed", "ahmed@test.com", ["0333-9999999"])
        self.sys.add_phone_to_user(user.user_id, "0333-9999999")
        self.assertEqual(len(self.sys.users[user.user_id].phone_numbers), 1)


# ─────────────────────────────────────────────────────────────────────────────
# Unit Tests — Group Management
# ─────────────────────────────────────────────────────────────────────────────
class TestGroupManagement(unittest.TestCase):

    def setUp(self):
        self.sys = ExpenseSharingSystem()
        self.ali = self.sys.create_user("Ali", "ali@test.com")
        self.sara = self.sys.create_user("Sara", "sara@test.com")
        self.ahmed = self.sys.create_user("Ahmed", "ahmed@test.com")
        self.group = self.sys.create_group("Trip", self.ali.user_id)

    # TC-07
    def test_group_creator_is_admin(self):
        """Group creator should automatically have 'admin' role."""
        self.assertEqual(self.group.members[self.ali.user_id], "admin")

    # TC-08
    def test_add_and_remove_member(self):
        """Admin should be able to add and then remove a member."""
        self.sys.add_member_to_group(self.group.group_id, self.sara.user_id)
        self.assertIn(self.sara.user_id, self.group.members)
        self.sys.remove_member_from_group(
            self.group.group_id, self.sara.user_id, self.ali.user_id
        )
        self.assertNotIn(self.sara.user_id, self.group.members)

    # TC-09
    def test_non_admin_cannot_remove_member(self):
        """A regular member must not be able to remove others."""
        self.sys.add_member_to_group(self.group.group_id, self.sara.user_id)
        self.sys.add_member_to_group(self.group.group_id, self.ahmed.user_id)
        with self.assertRaises(PermissionError):
            self.sys.remove_member_from_group(
                self.group.group_id, self.ahmed.user_id, self.sara.user_id
            )

    # TC-10
    def test_promote_member_to_admin(self):
        """An admin should be able to promote another member to admin."""
        self.sys.add_member_to_group(self.group.group_id, self.sara.user_id)
        self.sys.promote_member(self.group.group_id, self.sara.user_id, self.ali.user_id)
        self.assertEqual(self.group.members[self.sara.user_id], "admin")


# ─────────────────────────────────────────────────────────────────────────────
# Unit Tests — Expense Splitting Algorithms
# ─────────────────────────────────────────────────────────────────────────────
class TestSplitCalculator(unittest.TestCase):

    def _make_expense(self, amount, split_type, participants, custom=None):
        return Expense("Test", amount, participants[0], "grp1",
                       split_type, participants, custom)

    # TC-11
    def test_equal_split_three_people(self):
        """3000 split equally among 3 people → 1000 each."""
        participants = ["u1", "u2", "u3"]
        exp = self._make_expense(3000, SplitType.EQUAL, participants)
        shares = SplitCalculator.calculate(exp)
        self.assertEqual(shares["u1"], 1000.0)
        self.assertEqual(shares["u2"], 1000.0)
        self.assertEqual(shares["u3"], 1000.0)

    # TC-12
    def test_equal_split_rounding_correction(self):
        """100 split among 3 people: rounding difference absorbed correctly."""
        participants = ["u1", "u2", "u3"]
        exp = self._make_expense(100, SplitType.EQUAL, participants)
        shares = SplitCalculator.calculate(exp)
        total = round(sum(shares.values()), 2)
        self.assertAlmostEqual(total, 100.0, places=2)

    # TC-13
    def test_exact_split_valid(self):
        """Exact split should assign shares as provided."""
        custom = {"u1": 1500.0, "u2": 900.0, "u3": 600.0}
        exp = self._make_expense(3000, SplitType.EXACT, list(custom.keys()), custom)
        shares = SplitCalculator.calculate(exp)
        self.assertEqual(shares["u1"], 1500.0)
        self.assertEqual(shares["u2"], 900.0)
        self.assertEqual(shares["u3"], 600.0)

    # TC-14
    def test_exact_split_mismatch_raises(self):
        """Exact split whose values don't sum to total should raise ValueError."""
        custom = {"u1": 1000.0, "u2": 500.0}      # sums to 1500, not 3000
        exp = self._make_expense(3000, SplitType.EXACT, list(custom.keys()), custom)
        with self.assertRaises(ValueError):
            SplitCalculator.calculate(exp)

    # TC-15
    def test_percentage_split_valid(self):
        """1500 split 50/30/20% → 750, 450, 300."""
        custom = {"u1": 50.0, "u2": 30.0, "u3": 20.0}
        exp = self._make_expense(1500, SplitType.PERCENTAGE, list(custom.keys()), custom)
        shares = SplitCalculator.calculate(exp)
        self.assertAlmostEqual(shares["u1"], 750.0, places=2)
        self.assertAlmostEqual(shares["u2"], 450.0, places=2)
        self.assertAlmostEqual(shares["u3"], 300.0, places=2)

    # TC-16
    def test_percentage_not_100_raises(self):
        """Percentages summing to ≠ 100 must raise ValueError."""
        custom = {"u1": 60.0, "u2": 30.0}           # sums to 90
        exp = self._make_expense(1000, SplitType.PERCENTAGE, list(custom.keys()), custom)
        with self.assertRaises(ValueError):
            SplitCalculator.calculate(exp)

    # TC-17 — Boundary: zero amount
    def test_zero_amount_expense_rejected(self):
        """An expense of zero must be rejected by the system."""
        sys = ExpenseSharingSystem()
        ali = sys.create_user("Ali", "ali@t.com")
        grp = sys.create_group("G", ali.user_id)
        with self.assertRaises(ValueError):
            sys.add_expense(grp.group_id, "Zero", 0, ali.user_id,
                            SplitType.EQUAL, [ali.user_id])

    # TC-18 — Boundary: negative amount
    def test_negative_amount_expense_rejected(self):
        """A negative expense amount must be rejected by the system."""
        sys = ExpenseSharingSystem()
        ali = sys.create_user("Ali", "ali@t.com")
        grp = sys.create_group("G", ali.user_id)
        with self.assertRaises(ValueError):
            sys.add_expense(grp.group_id, "Negative", -100, ali.user_id,
                            SplitType.EQUAL, [ali.user_id])


# ─────────────────────────────────────────────────────────────────────────────
# Integration Tests — Balance Engine & Debt Simplifier
# ─────────────────────────────────────────────────────────────────────────────
class TestIntegration(unittest.TestCase):

    def setUp(self):
        self.sys = ExpenseSharingSystem()
        self.ali = self.sys.create_user("Ali", "ali@t.com")
        self.sara = self.sys.create_user("Sara", "sara@t.com")
        self.ahmed = self.sys.create_user("Ahmed", "ahmed@t.com")
        self.group = self.sys.create_group("Trip", self.ali.user_id)
        self.sys.add_member_to_group(self.group.group_id, self.sara.user_id)
        self.sys.add_member_to_group(self.group.group_id, self.ahmed.user_id)
        self.members = [self.ali.user_id, self.sara.user_id, self.ahmed.user_id]

    # TC-19
    def test_assignment_example_balances(self):
        """
        Ali pays 3000 (dinner, equal), Sara pays 1500 (fuel, equal).
        Expected net: Ali +1000, Sara +0, Ahmed -1000.
        Each person's share per expense = 1000 and 500.
        Ali is owed: (1000+1000) - 1000 = 1000 by others minus his own share
        Let's compute manually:
          Dinner: Each owes 1000. Sara owes Ali 1000, Ahmed owes Ali 1000.
          Fuel:   Each owes 500.  Ali owes Sara 500, Ahmed owes Sara 500.
          Net Ali   = +2000 (from dinner) - 500 (to Sara) = +1500? Let me re-check.
          Actually the balance engine: for each expense, payer is credited for
          what OTHERS owe (not their own share). So:
          Dinner: Ali paid 3000, each owes 1000. Sara owes Ali 1000, Ahmed owes Ali 1000.
                  → Ali: +2000, Sara: -1000, Ahmed: -1000
          Fuel: Sara paid 1500, each owes 500. Ali owes Sara 500, Ahmed owes Sara 500.
                  → Sara: +1000, Ali: -500, Ahmed: -500
          Net: Ali=+1500, Sara=0, Ahmed=-1500
        """
        self.sys.add_expense(self.group.group_id, "Dinner", 3000,
                             self.ali.user_id, SplitType.EQUAL, self.members)
        self.sys.add_expense(self.group.group_id, "Fuel", 1500,
                             self.sara.user_id, SplitType.EQUAL, self.members)
        balances = self.sys.get_group_balances(self.group.group_id)
        self.assertAlmostEqual(balances[self.ali.user_id], 1500.0, places=2)
        self.assertAlmostEqual(balances[self.sara.user_id], 0.0, places=2)
        self.assertAlmostEqual(balances[self.ahmed.user_id], -1500.0, places=2)

    # TC-20
    def test_debt_simplification_reduces_transactions(self):
        """Debt simplifier should produce the minimum payments needed."""
        self.sys.add_expense(self.group.group_id, "Dinner", 3000,
                             self.ali.user_id, SplitType.EQUAL, self.members)
        self.sys.add_expense(self.group.group_id, "Fuel", 1500,
                             self.sara.user_id, SplitType.EQUAL, self.members)
        debts = self.sys.get_simplified_debts(self.group.group_id)
        # With Ali=+1500 and Ahmed=-1500, Sara=0, only one transaction is needed
        self.assertEqual(len(debts), 1)
        debtor, creditor, amount = debts[0]
        self.assertEqual(debtor, self.ahmed.user_id)
        self.assertEqual(creditor, self.ali.user_id)
        self.assertAlmostEqual(amount, 1500.0, places=2)

    # TC-21
    def test_settlement_updates_balances(self):
        """Recording a settlement should reduce the outstanding debt."""
        self.sys.add_expense(self.group.group_id, "Dinner", 3000,
                             self.ali.user_id, SplitType.EQUAL, self.members)
        # Ahmed owes Ali 1000 (one-third of 3000 dinner with Sara also owing 1000).
        # Let's record Ahmed paying Ali 1000.
        self.sys.record_settlement(
            self.group.group_id, self.ahmed.user_id, self.ali.user_id, 1000.0
        )
        balances = self.sys.get_group_balances(self.group.group_id)
        # Ahmed balance was -1000, after settling he should be 0
        self.assertAlmostEqual(balances[self.ahmed.user_id], 0.0, places=2)

    # TC-22
    def test_non_member_cannot_be_added_to_expense(self):
        """A user outside the group cannot be a participant in its expense."""
        outsider = self.sys.create_user("Outsider", "out@t.com")
        with self.assertRaises(ValueError):
            self.sys.add_expense(
                self.group.group_id, "Dinner", 1000,
                self.ali.user_id, SplitType.EQUAL,
                [self.ali.user_id, outsider.user_id]
            )

    # TC-23
    def test_circular_debt_resolves_correctly(self):
        """
        Circular debt scenario: Ali→Sara, Sara→Ahmed, Ahmed→Ali.
        Net of each should be zero, and simplifier should yield no transactions.
        Simulate by having each person pay equally so all net balances → 0.
        """
        # Each person pays one expense, all three split equally
        # Each ends up paying and receiving equal amounts → net 0
        self.sys.add_expense(self.group.group_id, "A", 300,
                             self.ali.user_id, SplitType.EQUAL, self.members)
        self.sys.add_expense(self.group.group_id, "B", 300,
                             self.sara.user_id, SplitType.EQUAL, self.members)
        self.sys.add_expense(self.group.group_id, "C", 300,
                             self.ahmed.user_id, SplitType.EQUAL, self.members)
        balances = self.sys.get_group_balances(self.group.group_id)
        for bal in balances.values():
            self.assertAlmostEqual(bal, 0.0, places=2)
        debts = self.sys.get_simplified_debts(self.group.group_id)
        self.assertEqual(len(debts), 0)

    # TC-24
    def test_invalid_settlement_same_user(self):
        """A user should not be able to settle with themselves."""
        with self.assertRaises(ValueError):
            self.sys.record_settlement(
                self.group.group_id, self.ali.user_id, self.ali.user_id, 500
            )

    # TC-25
    def test_unknown_group_raises_key_error(self):
        """Fetching balances for a non-existent group should raise KeyError."""
        with self.assertRaises(KeyError):
            self.sys.get_group_balances("invalid-group-id")


# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()
    suite.addTests(loader.loadTestsFromTestCase(TestUserManagement))
    suite.addTests(loader.loadTestsFromTestCase(TestGroupManagement))
    suite.addTests(loader.loadTestsFromTestCase(TestSplitCalculator))
    suite.addTests(loader.loadTestsFromTestCase(TestIntegration))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
