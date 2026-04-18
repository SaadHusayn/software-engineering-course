import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import ExpenseSharingSystem
from models import SplitType


def separator(char="─", width=55):
    print(char * width)


def print_header(title: str):
    separator("═")
    print(f"  {title}")
    separator("═")


def display_menu():
    separator()
    print("  SMART EXPENSE SHARING SYSTEM")
    separator()
    print("  USER MANAGEMENT")
    print("  [1]  Create User")
    print("  [2]  Add Phone to User")
    separator()
    print("  GROUP MANAGEMENT")
    print("  [3]  Create Group")
    print("  [4]  Add Member to Group")
    print("  [5]  Remove Member from Group")
    print("  [6]  Promote Member to Admin")
    separator()
    print("  EXPENSE MANAGEMENT")
    print("  [7]  Add Expense (Equal Split)")
    print("  [8]  Add Expense (Exact Split)")
    print("  [9]  Add Expense (Percentage Split)")
    separator()
    print("  BALANCES & SETTLEMENTS")
    print("  [10] View Group Balances")
    print("  [11] View Simplified Debts")
    print("  [12] Record Settlement")
    separator()
    print("  INFO")
    print("  [13] List All Users")
    print("  [14] List All Groups")
    print("  [0]  Exit")
    separator()


def get_input(prompt: str, required: bool = True) -> str:
    while True:
        val = input(f"  {prompt}: ").strip()
        if val or not required:
            return val
        print("  [!] This field is required.")


def get_float(prompt: str) -> float:
    while True:
        try:
            return float(get_input(prompt))
        except ValueError:
            print("  [!] Please enter a valid number.")


def pick_user(system: ExpenseSharingSystem, label="User") -> str:
    if not system.users:
        print("  [!] No users exist yet.")
        return ""
    print(f"\n  Select {label}:")
    uid_list = list(system.users.keys())
    for i, uid in enumerate(uid_list):
        u = system.users[uid]
        print(f"  [{i+1}] {u.name} ({u.email})  id={uid}")
    while True:
        try:
            idx = int(get_input("Enter number")) - 1
            if 0 <= idx < len(uid_list):
                return uid_list[idx]
        except ValueError:
            pass
        print("  [!] Invalid selection.")


def pick_group(system: ExpenseSharingSystem) -> str:
    if not system.groups:
        print("  [!] No groups exist yet.")
        return ""
    print("\n  Select Group:")
    gid_list = list(system.groups.keys())
    for i, gid in enumerate(gid_list):
        g = system.groups[gid]
        print(f"  [{i+1}] {g.name}  id={gid}  members={len(g.members)}")
    while True:
        try:
            idx = int(get_input("Enter number")) - 1
            if 0 <= idx < len(gid_list):
                return gid_list[idx]
        except ValueError:
            pass
        print("  [!] Invalid selection.")


def pick_members(system: ExpenseSharingSystem, group_id: str, label="Participants") -> list:
    group = system.groups[group_id]
    member_ids = list(group.members.keys())
    print(f"\n  Select {label} (comma-separated numbers):")
    for i, uid in enumerate(member_ids):
        u = system.users.get(uid)
        name = u.name if u else uid
        print(f"  [{i+1}] {name}  id={uid}")
    while True:
        raw = get_input("Selections")
        try:
            indices = [int(x.strip()) - 1 for x in raw.split(",")]
            selected = []
            for idx in indices:
                if 0 <= idx < len(member_ids):
                    selected.append(member_ids[idx])
            if selected:
                return selected
        except ValueError:
            pass
        print("  [!] Invalid selection.")


def run_demo(system: ExpenseSharingSystem):
    """Run the example from the assignment: Ali, Sara, Ahmed."""
    print_header("RUNNING ASSIGNMENT DEMO")

    ali = system.create_user("Ali", "ali@example.com", ["0300-1111111"])
    sara = system.create_user("Sara", "sara@example.com", ["0311-2222222"])
    ahmed = system.create_user("Ahmed", "ahmed@example.com", ["0333-3333333"])

    trip = system.create_group("Trip Group", ali.user_id)
    system.add_member_to_group(trip.group_id, sara.user_id)
    system.add_member_to_group(trip.group_id, ahmed.user_id)

    members = [ali.user_id, sara.user_id, ahmed.user_id]

    # Ali pays 3000 for dinner — split equally
    system.add_expense(
        trip.group_id, "Dinner", 3000,
        ali.user_id, SplitType.EQUAL, members
    )

    # Sara pays 1500 for fuel — split equally
    system.add_expense(
        trip.group_id, "Fuel", 1500,
        sara.user_id, SplitType.EQUAL, members
    )

    print("\n  Users Created: Ali, Sara, Ahmed")
    print("  Group Created: Trip Group")
    print("  Expenses Added:")
    print("    • Ali paid Rs.3000 for Dinner (equal split)")
    print("    • Sara paid Rs.1500 for Fuel (equal split)")

    balances = system.get_group_balances(trip.group_id)
    print("\n  ── Net Balances ──────────────────────────────")
    name_map = {
        ali.user_id: "Ali",
        sara.user_id: "Sara",
        ahmed.user_id: "Ahmed",
    }
    for uid, bal in balances.items():
        status = "is owed" if bal > 0 else "owes" if bal < 0 else "settled"
        print(f"  {name_map[uid]:<10} {status}  Rs.{abs(bal):.2f}")

    debts = system.get_simplified_debts(trip.group_id)
    print("\n  ── Who Pays Whom (Simplified) ─────────────────")
    for debtor, creditor, amount in debts:
        print(f"  {name_map[debtor]} → {name_map[creditor]}  Rs.{amount:.2f}")
    separator()


# ─────────────────────────────────────────────────────────────────────────────

def main():
    system = ExpenseSharingSystem()

    print_header("SMART EXPENSE SHARING SYSTEM")
    run_demo_choice = input("  Run assignment demo first? (y/n): ").strip().lower()
    if run_demo_choice == "y":
        run_demo(system)

    while True:
        print()
        display_menu()
        choice = get_input("Select option", required=False)

        if choice == "0":
            print("\n  Goodbye!\n")
            break

        elif choice == "1":
            name = get_input("Full Name")
            email = get_input("Email")
            phones_raw = get_input("Phone numbers (comma-separated, or leave blank)", required=False)
            phones = [p.strip() for p in phones_raw.split(",") if p.strip()] if phones_raw else []
            try:
                u = system.create_user(name, email, phones)
                print(f"\n  ✓ User created → id={u.user_id}, name={u.name}")
            except Exception as e:
                print(f"\n  [!] Error: {e}")

        elif choice == "2":
            uid = pick_user(system)
            if not uid:
                continue
            phone = get_input("Phone Number")
            system.add_phone_to_user(uid, phone)
            print(f"\n  ✓ Phone added to {system.users[uid].name}")

        elif choice == "3":
            name = get_input("Group Name")
            uid = pick_user(system, "Creator (Admin)")
            if not uid:
                continue
            try:
                g = system.create_group(name, uid)
                print(f"\n  ✓ Group created → id={g.group_id}, name={g.name}")
            except Exception as e:
                print(f"\n  [!] Error: {e}")

        elif choice == "4":
            gid = pick_group(system)
            if not gid:
                continue
            uid = pick_user(system, "Member to Add")
            if not uid:
                continue
            try:
                system.add_member_to_group(gid, uid)
                print(f"\n  ✓ {system.users[uid].name} added to group.")
            except Exception as e:
                print(f"\n  [!] Error: {e}")

        elif choice == "5":
            gid = pick_group(system)
            if not gid:
                continue
            target = pick_user(system, "Member to Remove")
            requester = pick_user(system, "Your Account (Requester)")
            if not target or not requester:
                continue
            try:
                system.remove_member_from_group(gid, target, requester)
                print(f"\n  ✓ Member removed successfully.")
            except Exception as e:
                print(f"\n  [!] Error: {e}")

        elif choice == "6":
            gid = pick_group(system)
            if not gid:
                continue
            target = pick_user(system, "Member to Promote")
            requester = pick_user(system, "Your Account (Current Admin)")
            if not target or not requester:
                continue
            try:
                system.promote_member(gid, target, requester)
                print(f"\n  ✓ {system.users[target].name} promoted to admin.")
            except Exception as e:
                print(f"\n  [!] Error: {e}")

        elif choice in ("7", "8", "9"):
            gid = pick_group(system)
            if not gid:
                continue
            description = get_input("Description")
            amount = get_float("Total Amount (Rs.)")
            payer = pick_user(system, "Who Paid")
            if not payer:
                continue
            participants = pick_members(system, gid)

            custom = None
            split_type = SplitType.EQUAL
            if choice == "8":
                split_type = SplitType.EXACT
                custom = {}
                print(f"\n  Enter exact amount each participant owes (total must = {amount}):")
                for uid in participants:
                    name = system.users[uid].name
                    custom[uid] = get_float(f"  {name}'s share")
            elif choice == "9":
                split_type = SplitType.PERCENTAGE
                custom = {}
                print("\n  Enter percentage for each participant (must total 100):")
                for uid in participants:
                    name = system.users[uid].name
                    custom[uid] = get_float(f"  {name}'s % share")
            try:
                exp = system.add_expense(gid, description, amount, payer,
                                         split_type, participants, custom)
                print(f"\n  ✓ Expense added → id={exp.expense_id}")
                print("    Shares breakdown:")
                for uid, owed in exp.shares.items():
                    uname = system.users[uid].name
                    print(f"      {uname:<12} Rs.{owed:.2f}")
            except Exception as e:
                print(f"\n  [!] Error: {e}")

        elif choice == "10":
            gid = pick_group(system)
            if not gid:
                continue
            try:
                balances = system.get_group_balances(gid)
                print(f"\n  ── Balances for '{system.groups[gid].name}' ──────────────")
                for uid, bal in balances.items():
                    uname = system.users.get(uid, type("X", (), {"name": uid})()).name
                    label = "owed to them" if bal > 0 else "they owe" if bal < 0 else "settled"
                    print(f"  {uname:<14} Rs.{abs(bal):.2f}  ({label})")
            except Exception as e:
                print(f"\n  [!] Error: {e}")

        elif choice == "11":
            gid = pick_group(system)
            if not gid:
                continue
            try:
                debts = system.get_simplified_debts(gid)
                print(f"\n  ── Simplified Debts for '{system.groups[gid].name}' ───────")
                if not debts:
                    print("  All settled! No outstanding debts.")
                for debtor, creditor, amount in debts:
                    d_name = system.users.get(debtor, type("X", (), {"name": debtor})()).name
                    c_name = system.users.get(creditor, type("X", (), {"name": creditor})()).name
                    print(f"  {d_name} → {c_name}  Rs.{amount:.2f}")
            except Exception as e:
                print(f"\n  [!] Error: {e}")

        elif choice == "12":
            gid = pick_group(system)
            if not gid:
                continue
            payer = pick_user(system, "Who is Paying")
            payee = pick_user(system, "Who is Receiving")
            if not payer or not payee:
                continue
            amount = get_float("Settlement Amount (Rs.)")
            try:
                s = system.record_settlement(gid, payer, payee, amount)
                pname = system.users[payer].name
                cname = system.users[payee].name
                print(f"\n  ✓ Settlement recorded: {pname} paid {cname} Rs.{amount:.2f}  (id={s.settlement_id})")
            except Exception as e:
                print(f"\n  [!] Error: {e}")

        elif choice == "13":
            if not system.users:
                print("\n  No users yet.")
            else:
                print("\n  ── All Users ──────────────────────────────────")
                for u in system.users.values():
                    phones = ", ".join(u.phone_numbers) if u.phone_numbers else "N/A"
                    print(f"  {u.user_id}  {u.name:<15} {u.email:<25} {phones}")

        elif choice == "14":
            if not system.groups:
                print("\n  No groups yet.")
            else:
                print("\n  ── All Groups ─────────────────────────────────")
                for g in system.groups.values():
                    print(f"  {g.group_id}  {g.name:<20}  Members: {len(g.members)}")
                    for uid, role in g.members.items():
                        uname = system.users.get(uid, type("X", (), {"name": uid})()).name
                        print(f"    └─ {uname:<15} [{role}]")

        else:
            print("\n  [!] Invalid option. Please try again.")


if __name__ == "__main__":
    main()
