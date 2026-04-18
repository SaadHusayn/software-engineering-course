# Question 3 — Smart Expense Sharing System
## Part 2: Manual Test Cases  |  Part 4: Test Report

---

## PART 2 — Manual Test Cases

### Category A: Functional Testing

| TC ID | Description | Input | Expected Output | Observed Output | Status |
|-------|-------------|-------|-----------------|-----------------|--------|
| FT-01 | Create a valid user | name="Ali", email="ali@test.com", phones=["0300-0000001"] | User created with unique ID, email stored in lowercase, phone list populated | As expected | PASS |
| FT-02 | Create user with no phones | name="Sara", email="sara@test.com", phones=None | User created successfully; phone_numbers=[] | As expected | PASS |
| FT-03 | Reject duplicate email | Register "ali@test.com" twice | Second call raises ValueError: "Email already registered" | As expected | PASS |
| FT-04 | Add phone number to existing user | user_id=valid, phone="0321-9999999" | Phone appended to user's list | As expected | PASS |
| FT-05 | Add same phone twice to a user | Add "0321-9999999" twice | Phone stored only once (deduplication) | As expected | PASS |
| FT-06 | Create group with creator as admin | creator_id=valid | Group created; creator's role = "admin" | As expected | PASS |
| FT-07 | Add a member to a group | group_id=valid, user_id=valid | Member appears in group.members with role "member" | As expected | PASS |
| FT-08 | Admin removes a member | requester=admin, target=member | Member removed from group.members | As expected | PASS |
| FT-09 | Non-admin tries to remove member | requester=member, target=member | PermissionError raised | As expected | PASS |
| FT-10 | Promote member to admin | requester=admin, target=member | target's role updated to "admin" | As expected | PASS |
| FT-11 | Add expense with equal split | amount=3000, participants=[Ali,Sara,Ahmed] | Each participant assigned Rs.1000 | As expected | PASS |
| FT-12 | Add expense with exact split | amount=3000, shares={Ali:1500,Sara:900,Ahmed:600} | Shares assigned exactly as given | As expected | PASS |
| FT-13 | Add expense with percentage split | amount=1500, pct={Ali:50,Sara:30,Ahmed:20} | Ali=750, Sara=450, Ahmed=300 | As expected | PASS |
| FT-14 | View group balances after two expenses | Dinner(Ali pays 3000), Fuel(Sara pays 1500) | Ali=+1500, Sara=0, Ahmed=-1500 | As expected | PASS |
| FT-15 | Simplified debts for above scenario | Net: Ali=+1500, Ahmed=-1500 | Ahmed pays Ali Rs.1500 (1 transaction) | As expected | PASS |
| FT-16 | Record a settlement payment | payer=Ahmed, payee=Ali, amount=1500 | Settlement stored; Ahmed's balance becomes 0 | As expected | PASS |
| FT-17 | Non-member added to expense | outsider user added as participant | ValueError: user not member of group | As expected | PASS |
| FT-18 | Invalid exact split (sum ≠ total) | shares sum to 1500, expense=3000 | ValueError raised | As expected | PASS |
| FT-19 | Invalid percentage split (sum ≠ 100) | percentages sum to 90 | ValueError raised | As expected | PASS |
| FT-20 | Circular debts resolve to zero | Each person pays one equal expense | All net balances = 0; no transactions needed | As expected | PASS |

---

### Category B: Boundary Testing

| TC ID | Description | Input | Expected Output | Observed Output | Status |
|-------|-------------|-------|-----------------|-----------------|--------|
| BT-01 | Expense amount = 0 | amount=0 | ValueError: "amount must be greater than zero" | As expected | PASS |
| BT-02 | Expense amount < 0 | amount=-500 | ValueError raised | As expected | PASS |
| BT-03 | Settlement amount = 0 | amount=0 | ValueError: "Settlement amount must be greater than zero" | As expected | PASS |
| BT-04 | Settlement amount < 0 | amount=-100 | ValueError raised | As expected | PASS |
| BT-05 | Expense with 1 participant (self) | participants=[Ali], Ali pays 1000 | Ali owes 1000 to himself — net effect = 0 | As expected | PASS |
| BT-06 | Rounding: 100 split among 3 | amount=100, 3 participants | Total of all shares = exactly 100.00 | As expected | PASS |
| BT-07 | Large amount: 1,000,000 split 3 ways | amount=1000000, 3 participants | Each gets 333333.33/333333.34; total = 1000000 | As expected | PASS |
| BT-08 | Percentage split exactly at 100% | pct={u1:100} | u1 gets full amount | As expected | PASS |

---

### Category C: Equivalence Partitioning

| TC ID | Description | Input Class | Representative Input | Expected Output | Status |
|-------|-------------|-------------|----------------------|-----------------|--------|
| EP-01 | Valid email format | Valid class | "user@domain.com" | User created | PASS |
| EP-02 | Email missing @ | Invalid class | "userdomain.com" | ValueError | PASS |
| EP-03 | Email missing domain dot | Invalid class | "user@domain" | ValueError | PASS |
| EP-04 | Empty email string | Invalid class | "" | ValueError | PASS |
| EP-05 | Valid split: equal | Valid split type | SplitType.EQUAL | Shares computed | PASS |
| EP-06 | Valid split: exact | Valid split type | SplitType.EXACT | Shares assigned | PASS |
| EP-07 | Valid split: percentage | Valid split type | SplitType.PERCENTAGE | Shares computed | PASS |
| EP-08 | Fetch balance for valid group | Valid group ID | existing group_id | Balances dict returned | PASS |
| EP-09 | Fetch balance for invalid group | Invalid group ID | "xyz-invalid" | KeyError raised | PASS |
| EP-10 | User with non-empty name | Valid name | "Ali" | User created | PASS |
| EP-11 | User with whitespace-only name | Invalid name | "   " | ValueError | PASS |

---

## PART 4 — Test Report

### 1. Approach and Understanding of the Problem

The system models a Splitwise-like application where groups of users track shared expenses. The core challenge lies in correctly computing net balances across multiple expenses and settlements, then minimizing the number of transactions required to clear all debts. 

Three algorithms were identified as the most complex and critical to implement correctly:

- **Algorithm 1 (SplitCalculator):** Handles three split modes (equal, exact, percentage). The equal split includes a floating-point rounding correction so that shares always sum precisely to the expense total.
- **Algorithm 2 (BalanceEngine):** Iterates through all expenses and settlements per group to produce a net balance per user. Credits are tracked from the payer's perspective, and settlements update the ledger in real time.
- **Algorithm 3 (DebtSimplifier):** Implements a greedy two-pointer algorithm on sorted creditor/debtor lists to produce the minimum number of payment transactions. Circular debts are handled automatically since they cancel in the net balance step before simplification runs.

The testing strategy was designed bottom-up: unit tests first for isolated components, then integration tests for end-to-end flows.

---

### 2. Why Specific Test Cases Were Chosen

Test cases were selected to maximize coverage over the most failure-prone areas:

- **Equal split rounding (TC-12, BT-06, BT-07):** Float division in Python can produce imprecise results. These cases confirm the rounding-correction mechanism keeps totals exact.
- **Assignment example (TC-19):** Directly validates the scenario from the assignment brief (Ali/Sara/Ahmed dinner and fuel) to confirm the core logic matches the expected output.
- **Circular debt (TC-23):** A classic edge case for debt systems. When each person pays one equal expense, all net balances should be zero, and the simplifier should return no transactions.
- **Permission checks (TC-09, FT-09):** Access control failures are security-critical; a non-admin removing members must always be rejected.
- **Boundary values (BT-01–BT-04):** Zero and negative amounts test the guards at system entry points and ensure no corrupted data reaches the balance engine.
- **Equivalence classes (EP-01–EP-11):** One representative per valid/invalid input class keeps the suite lean while still exercising all branches.

---

### 3. Challenges in Testing the Logic

**Floating-point precision:** Python's `float` arithmetic causes issues when dividing amounts that are not evenly divisible. For example, `100 / 3 = 33.333...` and multiplied back gives `99.999...`. The rounding correction on the first participant's share resolves this, but writing tests to catch it required using `assertAlmostEqual` rather than strict equality.

**Circular debt detection:** True circular debts (A owes B, B owes C, C owes A) are naturally resolved by the net balance step — each person's credits and debits cancel. Testing this required constructing a symmetric scenario where every person's net is exactly zero, then confirming the simplifier returns an empty list.

**State isolation across tests:** Each test class instantiates a fresh `ExpenseSharingSystem` in `setUp`, preventing state leakage between cases. Without this, email uniqueness checks would cause false failures across different test methods.

**Settlement sequencing:** Testing that settlements correctly update balances required calculating the expected balance manually before writing the assertion, because the balance depends on the entire history of both expenses and settlements.

---

### 4. Manual vs Automated Testing — Comparison

| Dimension | Manual Testing | Automated Testing |
|-----------|---------------|-------------------|
| **Speed** | Slow — each case is verified by hand | Fast — 25 tests complete in < 0.01 seconds |
| **Repeatability** | Low — human error can cause inconsistent results | High — deterministic, same result every run |
| **Coverage** | Limited by tester's time and attention | Can be scaled to hundreds of cases with little effort |
| **Exploratory value** | High — testers can catch unexpected UI/UX issues not in the spec | Low — only tests what was explicitly written |
| **Regression safety** | None — must re-run manually after every change | Immediate — catch regressions the moment code changes |
| **Documentation** | Test case table documents intent clearly for stakeholders | Code serves as technical documentation but less readable to non-developers |
| **Best used for** | Verifying user flows, UI behavior, acceptance criteria | Unit correctness, regression, CI/CD pipeline gates |
| **Conclusion** | Manual testing was essential for defining equivalence classes and edge cases that informed the automated suite | Automated testing ensures those cases remain enforced throughout the project lifecycle |

The two approaches are complementary: manual testing defines *what* to test and validates business understanding; automated testing ensures *it keeps working* as the codebase evolves.
