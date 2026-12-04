"""
Seed script: creates a realistic Indian family (Sharma family) with 6 months of data.
Run: python seed_data.py
Login: vinod.sharma@example.com / Password@123
"""

import uuid
from datetime import date
from decimal import Decimal

from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.modules.accounts.models import Account
from app.modules.budgets.models import Budget, BudgetCategory
from app.modules.categories.models import ExpenseCategory
from app.modules.expenses.models import Expense
from app.modules.family.models import FamilyMember
from app.modules.income.models import IncomeTransaction
from app.modules.insurance.models import InsurancePolicy
from app.modules.investments.models import Investment
from app.modules.loans.models import Loan
from app.modules.mutual_funds.models import MFTransaction, MutualFundFolio, SIP
from app.modules.savings_goals.models import GoalContribution, SavingsGoal
from app.modules.transfers.models import Transfer
from app.modules.users.models import User
from app.modules.workspaces.models import Workspace, WorkspaceMember

pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")


def d(s: str) -> date:
    return date.fromisoformat(s)


def run(db: Session):
    # ------------------------------------------------------------------ #
    # User + Workspace
    # ------------------------------------------------------------------ #
    user = User(
        id=uuid.uuid4(),
        email="vinod.sharma@example.com",
        password_hash=pwd_ctx.hash("Password@123"),
        full_name="Vinod Sharma",
        timezone="Asia/Kolkata",
        currency="INR",
        is_active=True,
    )
    db.add(user)

    ws = Workspace(
        id=uuid.uuid4(),
        name="Sharma Family",
        type="family",
        owner_id=user.id,
        currency="INR",
        timezone="Asia/Kolkata",
    )
    db.add(ws)

    wm = WorkspaceMember(
        id=uuid.uuid4(),
        workspace_id=ws.id,
        user_id=user.id,
        role="owner",
        member_relation="self",
        status="active",
    )
    db.add(wm)
    db.flush()

    # ------------------------------------------------------------------ #
    # Family Members
    # ------------------------------------------------------------------ #
    vinod = FamilyMember(id=uuid.uuid4(), workspace_id=ws.id, user_id=user.id,
                         workspace_member_id=wm.id, name="Vinod Sharma",
                         relation="self", status="active")
    priya = FamilyMember(id=uuid.uuid4(), workspace_id=ws.id,
                         name="Priya Sharma", relation="spouse", status="active")
    arjun = FamilyMember(id=uuid.uuid4(), workspace_id=ws.id,
                         name="Arjun Sharma", relation="child", status="active")
    ananya = FamilyMember(id=uuid.uuid4(), workspace_id=ws.id,
                          name="Ananya Sharma", relation="child", status="active")
    db.add_all([vinod, priya, arjun, ananya])
    db.flush()

    # ------------------------------------------------------------------ #
    # Accounts
    # ------------------------------------------------------------------ #
    hdfc = Account(id=uuid.uuid4(), workspace_id=ws.id, owner_member_id=vinod.id,
                   name="HDFC Savings", institution="HDFC Bank",
                   account_type="savings", opening_balance=Decimal("150000"),
                   current_balance=Decimal("245000"), masked_identifier="xxxx4821", status="active")

    sbi_sal = Account(id=uuid.uuid4(), workspace_id=ws.id, owner_member_id=vinod.id,
                      name="SBI Salary Account", institution="State Bank of India",
                      account_type="salary", opening_balance=Decimal("50000"),
                      current_balance=Decimal("82000"), masked_identifier="xxxx7731", status="active")

    icici = Account(id=uuid.uuid4(), workspace_id=ws.id, owner_member_id=priya.id,
                    name="ICICI Savings – Priya", institution="ICICI Bank",
                    account_type="savings", opening_balance=Decimal("80000"),
                    current_balance=Decimal("135000"), masked_identifier="xxxx2290", status="active")

    cash = Account(id=uuid.uuid4(), workspace_id=ws.id, owner_member_id=vinod.id,
                   name="Cash Wallet", account_type="cash_wallet",
                   opening_balance=Decimal("5000"), current_balance=Decimal("8500"), status="active")

    db.add_all([hdfc, sbi_sal, icici, cash])
    db.flush()

    # ------------------------------------------------------------------ #
    # Categories (look up pre-seeded defaults; create if missing)
    # ------------------------------------------------------------------ #
    def cat(name: str) -> ExpenseCategory:
        c = db.query(ExpenseCategory).filter_by(workspace_id=ws.id, name=name).first()
        if not c:
            c = ExpenseCategory(id=uuid.uuid4(), workspace_id=ws.id,
                                name=name, is_default=False, status="active")
            db.add(c)
            db.flush()
        return c

    c_food   = cat("Food & Groceries")
    c_rent   = cat("Rent")
    c_trans  = cat("Transport")
    c_util   = cat("Utilities")
    c_health = cat("Health & Medical")
    c_edu    = cat("Education")
    c_dine   = cat("Dining Out")
    c_ent    = cat("Entertainment")
    c_cloth  = cat("Clothing")
    c_misc   = cat("Miscellaneous")

    # ------------------------------------------------------------------ #
    # Income Transactions — last 6 months
    # ------------------------------------------------------------------ #
    inc_rows = []
    for m in range(7, 13):
        dt = d(f"2026-{m:02d}-01")
        lbl = f"2026-{m:02d}"
        inc_rows.append(IncomeTransaction(
            id=uuid.uuid4(), workspace_id=ws.id,
            received_by_member_id=vinod.id,
            name=f"Monthly Salary – {lbl}", income_type="salary",
            amount=Decimal("95000"), status="received",
            account_id=sbi_sal.id, received_date=dt, expected_date=dt,
        ))
        inc_rows.append(IncomeTransaction(
            id=uuid.uuid4(), workspace_id=ws.id,
            received_by_member_id=priya.id,
            name=f"Priya Salary – {lbl}", income_type="salary",
            amount=Decimal("55000"), status="received",
            account_id=icici.id, received_date=dt, expected_date=dt,
        ))
    # Freelance
    inc_rows.append(IncomeTransaction(
        id=uuid.uuid4(), workspace_id=ws.id,
        received_by_member_id=vinod.id,
        name="Freelance Web Project", income_type="freelance",
        amount=Decimal("35000"), status="received",
        account_id=hdfc.id, received_date=d("2026-09-15"),
    ))
    # Rental income
    inc_rows.append(IncomeTransaction(
        id=uuid.uuid4(), workspace_id=ws.id,
        received_by_member_id=priya.id,
        name="Rental Income – Nov 2026", income_type="rental",
        amount=Decimal("12000"), status="received",
        account_id=icici.id, received_date=d("2026-11-05"),
    ))
    db.add_all(inc_rows)

    # ------------------------------------------------------------------ #
    # Expenses — 6 months realistic
    # ------------------------------------------------------------------ #
    exp_rows = []

    for m in range(7, 13):
        exp_rows += [
            Expense(id=uuid.uuid4(), workspace_id=ws.id,
                    paid_by_member_id=vinod.id, category_id=c_rent.id,
                    description="House Rent", amount=Decimal("22000"),
                    status="paid", account_id=hdfc.id,
                    expense_date=d(f"2026-{m:02d}-01")),
            Expense(id=uuid.uuid4(), workspace_id=ws.id,
                    paid_by_member_id=priya.id, category_id=c_food.id,
                    description="Monthly Groceries", amount=Decimal("8500"),
                    status="paid", account_id=icici.id,
                    expense_date=d(f"2026-{m:02d}-05")),
            Expense(id=uuid.uuid4(), workspace_id=ws.id,
                    paid_by_member_id=vinod.id, category_id=c_util.id,
                    description="Electricity Bill", amount=Decimal("2800"),
                    status="paid", account_id=sbi_sal.id,
                    expense_date=d(f"2026-{m:02d}-10")),
            Expense(id=uuid.uuid4(), workspace_id=ws.id,
                    paid_by_member_id=vinod.id, category_id=c_util.id,
                    description="Internet + Mobile", amount=Decimal("1200"),
                    status="paid", account_id=sbi_sal.id,
                    expense_date=d(f"2026-{m:02d}-10")),
            Expense(id=uuid.uuid4(), workspace_id=ws.id,
                    paid_by_member_id=vinod.id, category_id=c_trans.id,
                    description="Fuel & Commute", amount=Decimal("3500"),
                    status="paid", account_id=cash.id,
                    expense_date=d(f"2026-{m:02d}-15")),
            Expense(id=uuid.uuid4(), workspace_id=ws.id,
                    paid_by_member_id=vinod.id, category_id=c_dine.id,
                    description="Family Dining Out", amount=Decimal("2200"),
                    status="paid", account_id=hdfc.id,
                    expense_date=d(f"2026-{m:02d}-20")),
        ]

    # Quarterly school fees
    for m, q in [(7, "Q3"), (10, "Q4")]:
        exp_rows += [
            Expense(id=uuid.uuid4(), workspace_id=ws.id,
                    paid_by_member_id=vinod.id, beneficiary_member_id=arjun.id,
                    category_id=c_edu.id, description=f"Arjun School Fees {q}",
                    amount=Decimal("18000"), status="paid",
                    account_id=hdfc.id, expense_date=d(f"2026-{m:02d}-10")),
            Expense(id=uuid.uuid4(), workspace_id=ws.id,
                    paid_by_member_id=vinod.id, beneficiary_member_id=ananya.id,
                    category_id=c_edu.id, description=f"Ananya School Fees {q}",
                    amount=Decimal("15000"), status="paid",
                    account_id=hdfc.id, expense_date=d(f"2026-{m:02d}-10")),
        ]

    exp_rows += [
        Expense(id=uuid.uuid4(), workspace_id=ws.id,
                paid_by_member_id=priya.id, category_id=c_health.id,
                description="Doctor Consultation", amount=Decimal("1500"),
                status="paid", account_id=icici.id, expense_date=d("2026-08-20")),
        Expense(id=uuid.uuid4(), workspace_id=ws.id,
                paid_by_member_id=vinod.id, category_id=c_health.id,
                description="Medicine & Pharmacy", amount=Decimal("800"),
                status="paid", account_id=cash.id, expense_date=d("2026-10-12")),
        Expense(id=uuid.uuid4(), workspace_id=ws.id,
                paid_by_member_id=vinod.id, category_id=c_ent.id,
                description="OTT Subscriptions", amount=Decimal("800"),
                status="paid", account_id=sbi_sal.id, expense_date=d("2026-07-01")),
        Expense(id=uuid.uuid4(), workspace_id=ws.id,
                paid_by_member_id=vinod.id, category_id=c_ent.id,
                description="Movie Tickets", amount=Decimal("1600"),
                status="paid", account_id=hdfc.id, expense_date=d("2026-08-14")),
        Expense(id=uuid.uuid4(), workspace_id=ws.id,
                paid_by_member_id=priya.id, category_id=c_cloth.id,
                description="Diwali Shopping", amount=Decimal("12000"),
                status="paid", account_id=icici.id, expense_date=d("2026-10-25")),
        Expense(id=uuid.uuid4(), workspace_id=ws.id,
                paid_by_member_id=vinod.id, category_id=c_cloth.id,
                description="Kids School Uniforms", amount=Decimal("3500"),
                status="paid", account_id=cash.id, expense_date=d("2026-07-02")),
        Expense(id=uuid.uuid4(), workspace_id=ws.id,
                paid_by_member_id=vinod.id, category_id=c_misc.id,
                description="Home Repair", amount=Decimal("6500"),
                status="paid", account_id=hdfc.id, expense_date=d("2026-09-18")),
        Expense(id=uuid.uuid4(), workspace_id=ws.id,
                paid_by_member_id=priya.id, category_id=c_misc.id,
                description="Gift – Sister's Wedding", amount=Decimal("5000"),
                status="paid", account_id=icici.id, expense_date=d("2026-11-15")),
        # Upcoming planned
        Expense(id=uuid.uuid4(), workspace_id=ws.id,
                paid_by_member_id=vinod.id, category_id=c_rent.id,
                description="House Rent – Jan 2027", amount=Decimal("22000"),
                status="planned", expense_date=d("2027-01-01")),
    ]
    db.add_all(exp_rows)

    # ------------------------------------------------------------------ #
    # Budget for Dec 2026
    # ------------------------------------------------------------------ #
    budget = Budget(
        id=uuid.uuid4(), workspace_id=ws.id,
        name="December 2026 Budget",
        period_type="month", period_start=d("2026-12-01"),
        overall_limit=Decimal("150000"),
        alert_thresholds=[70, 90, 100],
        status="active",
    )
    db.add(budget)
    db.flush()

    budget_cats = [
        (c_food,   Decimal("10000")),
        (c_rent,   Decimal("22000")),
        (c_trans,  Decimal("4000")),
        (c_util,   Decimal("4500")),
        (c_dine,   Decimal("2000")),
        (c_ent,    Decimal("1500")),
        (c_health, Decimal("3000")),
        (c_edu,    Decimal("5000")),
    ]
    for cat_obj, limit in budget_cats:
        db.add(BudgetCategory(
            id=uuid.uuid4(), workspace_id=ws.id,
            budget_id=budget.id, category_id=cat_obj.id,
            limit_amount=limit,
        ))

    # ------------------------------------------------------------------ #
    # Loans
    # ------------------------------------------------------------------ #
    home_loan = Loan(
        id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
        lender="HDFC Bank", loan_name="Home Loan – Powai Flat",
        loan_type="home", reference_number="HL2021004512",
        original_principal=Decimal("4500000"),
        current_rate=Decimal("8.65"), rate_type="floating",
        tenure_months=240, start_date=d("2021-04-01"),
        first_emi_date=d("2021-05-05"), emi_due_day=5,
        emi_amount=Decimal("39800"),
        outstanding_principal=Decimal("3820000"),
        status="active",
    )
    car_loan = Loan(
        id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
        lender="ICICI Bank", loan_name="Car Loan – Honda City",
        loan_type="car", reference_number="CL2023008811",
        original_principal=Decimal("800000"),
        current_rate=Decimal("9.20"), rate_type="fixed",
        tenure_months=60, start_date=d("2023-06-01"),
        first_emi_date=d("2023-07-10"), emi_due_day=10,
        emi_amount=Decimal("16600"),
        outstanding_principal=Decimal("534000"),
        status="active",
    )
    edu_loan = Loan(
        id=uuid.uuid4(), workspace_id=ws.id, member_id=arjun.id,
        lender="SBI", loan_name="Education Loan – Arjun Engineering",
        loan_type="education", reference_number="EL2024001234",
        original_principal=Decimal("600000"),
        current_rate=Decimal("8.15"), rate_type="fixed",
        tenure_months=84, start_date=d("2024-08-01"),
        first_emi_date=d("2024-09-01"), emi_due_day=1,
        emi_amount=Decimal("9400"),
        outstanding_principal=Decimal("528000"),
        status="active",
    )
    db.add_all([home_loan, car_loan, edu_loan])

    # ------------------------------------------------------------------ #
    # Insurance
    # ------------------------------------------------------------------ #
    policies = [
        InsurancePolicy(
            id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
            provider="LIC India", policy_name="LIC Jeevan Anand",
            policy_type="lic", reference_number="LIC123456789",
            sum_assured=Decimal("2000000"), premium_amount=Decimal("58000"),
            premium_frequency="yearly", premium_due_date=4,
            start_date=d("2015-04-01"), end_date=d("2035-04-01"),
            nominee_name="Priya Sharma", nominee_relationship="Spouse",
            status="active", payment_account_id=hdfc.id,
        ),
        InsurancePolicy(
            id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
            provider="HDFC Life", policy_name="Term Life – 1 Cr",
            policy_type="term", reference_number="HDFC-TL-9988",
            sum_assured=Decimal("10000000"), premium_amount=Decimal("14200"),
            premium_frequency="yearly", premium_due_date=6,
            start_date=d("2020-06-01"), end_date=d("2050-06-01"),
            nominee_name="Priya Sharma", nominee_relationship="Spouse",
            status="active", payment_account_id=hdfc.id,
        ),
        InsurancePolicy(
            id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
            provider="Star Health", policy_name="Family Floater Health",
            policy_type="health", reference_number="SH-FAM-77231",
            coverage_amount=Decimal("1000000"), premium_amount=Decimal("28500"),
            premium_frequency="yearly", premium_due_date=1,
            start_date=d("2026-01-15"), end_date=d("2027-01-15"),
            status="active", payment_account_id=hdfc.id,
            notes="Covers Vinod, Priya, Arjun, Ananya",
        ),
        InsurancePolicy(
            id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
            provider="Bajaj Allianz", policy_name="Car Insurance – Honda City",
            policy_type="vehicle", reference_number="BA-CAR-2024-55",
            coverage_amount=Decimal("800000"), premium_amount=Decimal("12800"),
            premium_frequency="yearly", premium_due_date=6,
            start_date=d("2024-06-01"), end_date=d("2027-06-01"),
            status="active", payment_account_id=sbi_sal.id,
        ),
    ]
    db.add_all(policies)

    # ------------------------------------------------------------------ #
    # Investments
    # ------------------------------------------------------------------ #
    investments = [
        Investment(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                   investment_name="PPF Account – Vinod", institution="SBI",
                   investment_type="ppf", reference_number="PPF-SBI-20134",
                   invested_amount=Decimal("650000"), current_value=Decimal("812000"),
                   purchase_date=d("2018-04-01"), maturity_date=d("2033-04-01"),
                   interest_rate=Decimal("7.1"), status="active"),
        Investment(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                   investment_name="HDFC FD – 1 Year", institution="HDFC Bank",
                   investment_type="fd", reference_number="FD-HDFC-55221",
                   invested_amount=Decimal("200000"), current_value=Decimal("214400"),
                   purchase_date=d("2026-01-10"), maturity_date=d("2027-01-10"),
                   interest_rate=Decimal("7.2"), status="active"),
        Investment(id=uuid.uuid4(), workspace_id=ws.id, member_id=priya.id,
                   investment_name="PPF Account – Priya", institution="Post Office",
                   investment_type="ppf", reference_number="PPF-PO-88234",
                   invested_amount=Decimal("420000"), current_value=Decimal("524000"),
                   purchase_date=d("2020-04-01"), maturity_date=d("2035-04-01"),
                   interest_rate=Decimal("7.1"), status="active"),
        Investment(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                   investment_name="Infosys Shares", institution="Zerodha",
                   investment_type="stock", reference_number="INFY",
                   invested_amount=Decimal("150000"), current_value=Decimal("198000"),
                   purchase_date=d("2022-03-15"), status="active"),
        Investment(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                   investment_name="Gold ETF – 50g", institution="HDFC Securities",
                   investment_type="gold", invested_amount=Decimal("250000"),
                   current_value=Decimal("318000"), purchase_date=d("2021-09-01"),
                   status="active"),
        Investment(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                   investment_name="EPF – Vinod", institution="EPFO",
                   investment_type="epf", reference_number="MHBAN00123456",
                   invested_amount=Decimal("980000"), current_value=Decimal("1125000"),
                   purchase_date=d("2012-04-01"), interest_rate=Decimal("8.15"),
                   status="active"),
        Investment(id=uuid.uuid4(), workspace_id=ws.id, member_id=priya.id,
                   investment_name="SBI FD – 2 Year", institution="SBI",
                   investment_type="fd", invested_amount=Decimal("100000"),
                   current_value=Decimal("100000"), purchase_date=d("2026-06-01"),
                   maturity_date=d("2028-06-01"), interest_rate=Decimal("7.0"),
                   status="active"),
        Investment(id=uuid.uuid4(), workspace_id=ws.id, member_id=ananya.id,
                   investment_name="Sukanya Samriddhi – Ananya",
                   institution="Post Office", investment_type="other",
                   reference_number="SSY-2019-45678",
                   invested_amount=Decimal("150000"), current_value=Decimal("208000"),
                   purchase_date=d("2019-05-01"), maturity_date=d("2033-05-01"),
                   interest_rate=Decimal("8.2"), status="active"),
    ]
    db.add_all(investments)
    db.flush()

    # ------------------------------------------------------------------ #
    # Mutual Fund Folios + SIPs + Transactions
    # ------------------------------------------------------------------ #
    folio1 = MutualFundFolio(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                              fund_name="Mirae Asset Large Cap Fund – Direct Growth",
                              amfi_code="118989", folio_number="MIR/123456",
                              fund_type="equity", status="active")
    folio2 = MutualFundFolio(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                              fund_name="Parag Parikh Flexi Cap Fund – Direct Growth",
                              amfi_code="122639", folio_number="PPFAS/789012",
                              fund_type="equity", status="active")
    folio3 = MutualFundFolio(id=uuid.uuid4(), workspace_id=ws.id, member_id=priya.id,
                              fund_name="HDFC Mid Cap Opportunities – Direct Growth",
                              amfi_code="118825", folio_number="HDFC/334455",
                              fund_type="equity", status="active")
    folio4 = MutualFundFolio(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                              fund_name="ICICI Prudential Liquid Fund – Direct Growth",
                              amfi_code="120625", folio_number="ICICI/667788",
                              fund_type="liquid", status="active")
    db.add_all([folio1, folio2, folio3, folio4])
    db.flush()

    mf_txns = []
    for m in range(7, 13):
        nav1 = Decimal(str(round(117.80 + m * 0.9, 4)))
        nav2 = Decimal(str(round(248.00 + m * 1.5, 4)))
        nav3 = Decimal(str(round(195.40 + m * 1.2, 4)))
        mf_txns += [
            MFTransaction(id=uuid.uuid4(), folio_id=folio1.id, workspace_id=ws.id,
                          account_id=sbi_sal.id, transaction_date=d(f"2026-{m:02d}-05"),
                          transaction_type="purchase", units=Decimal("42.5500"),
                          nav=nav1, amount=Decimal("5000"), status="recorded"),
            MFTransaction(id=uuid.uuid4(), folio_id=folio2.id, workspace_id=ws.id,
                          account_id=sbi_sal.id, transaction_date=d(f"2026-{m:02d}-05"),
                          transaction_type="purchase", units=Decimal("20.1200"),
                          nav=nav2, amount=Decimal("5000"), status="recorded"),
            MFTransaction(id=uuid.uuid4(), folio_id=folio3.id, workspace_id=ws.id,
                          account_id=icici.id, transaction_date=d(f"2026-{m:02d}-10"),
                          transaction_type="purchase", units=Decimal("15.3800"),
                          nav=nav3, amount=Decimal("3000"), status="recorded"),
        ]
    mf_txns += [
        MFTransaction(id=uuid.uuid4(), folio_id=folio4.id, workspace_id=ws.id,
                      account_id=hdfc.id, transaction_date=d("2026-08-15"),
                      transaction_type="purchase", units=Decimal("2890.1200"),
                      nav=Decimal("346.0100"), amount=Decimal("1000000"), status="recorded"),
        MFTransaction(id=uuid.uuid4(), folio_id=folio4.id, workspace_id=ws.id,
                      account_id=hdfc.id, transaction_date=d("2026-11-01"),
                      transaction_type="redemption", units=Decimal("1440.6000"),
                      nav=Decimal("349.1500"), amount=Decimal("502000"), status="recorded"),
    ]
    db.add_all(mf_txns)

    sips = [
        SIP(id=uuid.uuid4(), folio_id=folio1.id, workspace_id=ws.id,
            account_id=sbi_sal.id, amount=Decimal("5000"), frequency="monthly",
            start_date=d("2024-04-05"), sip_date=5, status="active"),
        SIP(id=uuid.uuid4(), folio_id=folio2.id, workspace_id=ws.id,
            account_id=sbi_sal.id, amount=Decimal("5000"), frequency="monthly",
            start_date=d("2024-04-05"), sip_date=5, status="active"),
        SIP(id=uuid.uuid4(), folio_id=folio3.id, workspace_id=ws.id,
            account_id=icici.id, amount=Decimal("3000"), frequency="monthly",
            start_date=d("2025-01-10"), sip_date=10, status="active"),
    ]
    db.add_all(sips)

    # ------------------------------------------------------------------ #
    # Savings Goals + Contributions
    # ------------------------------------------------------------------ #
    goal_europe = SavingsGoal(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                               goal_name="Europe Family Vacation",
                               target_amount=Decimal("350000"), target_date=d("2027-05-01"),
                               status="active",
                               description="Summer 2027 – Paris, Rome, Switzerland")
    goal_car = SavingsGoal(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                            goal_name="New Car Down Payment",
                            target_amount=Decimal("200000"), target_date=d("2027-03-01"),
                            status="active", description="Upgrade to Hyundai Creta 2027")
    goal_edu = SavingsGoal(id=uuid.uuid4(), workspace_id=ws.id, member_id=arjun.id,
                            goal_name="Arjun Higher Education Fund",
                            target_amount=Decimal("1500000"), target_date=d("2030-06-01"),
                            status="active", description="Corpus for MBA or MS abroad")
    goal_emerg = SavingsGoal(id=uuid.uuid4(), workspace_id=ws.id, member_id=vinod.id,
                              goal_name="Emergency Fund (6 months)",
                              target_amount=Decimal("600000"), target_date=d("2027-12-31"),
                              status="active", description="6× monthly expenses as liquid buffer")
    db.add_all([goal_europe, goal_car, goal_edu, goal_emerg])
    db.flush()

    contribs = []
    for m in range(7, 12):
        contribs.append(GoalContribution(
            id=uuid.uuid4(), goal_id=goal_europe.id, workspace_id=ws.id,
            account_id=hdfc.id, contribution_date=d(f"2026-{m:02d}-25"),
            amount=Decimal("15000"), status="recorded"))
    for m in range(10, 13):
        contribs.append(GoalContribution(
            id=uuid.uuid4(), goal_id=goal_car.id, workspace_id=ws.id,
            account_id=hdfc.id, contribution_date=d(f"2026-{m:02d}-25"),
            amount=Decimal("10000"), status="recorded"))
    for m in range(7, 11):
        contribs.append(GoalContribution(
            id=uuid.uuid4(), goal_id=goal_edu.id, workspace_id=ws.id,
            account_id=sbi_sal.id, contribution_date=d(f"2026-{m:02d}-28"),
            amount=Decimal("8000"), status="recorded"))
    for m in range(7, 13):
        contribs.append(GoalContribution(
            id=uuid.uuid4(), goal_id=goal_emerg.id, workspace_id=ws.id,
            account_id=hdfc.id, contribution_date=d(f"2026-{m:02d}-25"),
            amount=Decimal("20000"), status="recorded"))
    db.add_all(contribs)

    # ------------------------------------------------------------------ #
    # Transfers
    # ------------------------------------------------------------------ #
    transfers = [
        Transfer(id=uuid.uuid4(), workspace_id=ws.id,
                 from_account_id=sbi_sal.id, to_account_id=hdfc.id,
                 amount=Decimal("40000"), transfer_date=d("2026-07-03"),
                 description="Salary transfer to savings", status="completed"),
        Transfer(id=uuid.uuid4(), workspace_id=ws.id,
                 from_account_id=sbi_sal.id, to_account_id=hdfc.id,
                 amount=Decimal("40000"), transfer_date=d("2026-08-03"),
                 description="Salary transfer to savings", status="completed"),
        Transfer(id=uuid.uuid4(), workspace_id=ws.id,
                 from_account_id=sbi_sal.id, to_account_id=hdfc.id,
                 amount=Decimal("40000"), transfer_date=d("2026-09-03"),
                 description="Salary transfer to savings", status="completed"),
        Transfer(id=uuid.uuid4(), workspace_id=ws.id,
                 from_account_id=hdfc.id, to_account_id=cash.id,
                 amount=Decimal("5000"), transfer_date=d("2026-07-01"),
                 description="Monthly cash withdrawal", status="completed"),
        Transfer(id=uuid.uuid4(), workspace_id=ws.id,
                 from_account_id=hdfc.id, to_account_id=cash.id,
                 amount=Decimal("5000"), transfer_date=d("2026-10-01"),
                 description="Monthly cash withdrawal", status="completed"),
        Transfer(id=uuid.uuid4(), workspace_id=ws.id,
                 from_account_id=icici.id, to_account_id=hdfc.id,
                 amount=Decimal("25000"), transfer_date=d("2026-11-20"),
                 description="Priya contribution – savings", status="completed"),
    ]
    db.add_all(transfers)

    db.commit()
    print("\n✓ Seed complete!")
    print(f"  Login     : vinod.sharma@example.com")
    print(f"  Password  : Password@123")
    print(f"  Workspace : Sharma Family ({ws.id})")
    print(f"\n  Family members : Vinod, Priya, Arjun, Ananya")
    print(f"  Accounts       : 4 (HDFC, SBI Salary, ICICI Priya, Cash)")
    print(f"  Income txns    : {len(inc_rows)}")
    print(f"  Expense txns   : {len(exp_rows)}")
    print(f"  Loans          : 3 (Home, Car, Education)")
    print(f"  Insurance      : 4 policies")
    print(f"  Investments    : 8")
    print(f"  MF Folios      : 4 (3 SIPs active)")
    print(f"  Savings Goals  : 4")
    print(f"  Transfers      : {len(transfers)}")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        run(db)
    except Exception as e:
        db.rollback()
        raise e
    finally:
        db.close()
