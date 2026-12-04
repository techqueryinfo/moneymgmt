# Aggregates all SQLAlchemy models so Base.metadata is fully populated.
from app.modules.accounts.models import Account, AccountBalanceSnapshot  # noqa: F401
from app.modules.audit.models import AuditLog  # noqa: F401
from app.modules.budgets.models import Budget, BudgetCategory  # noqa: F401
from app.modules.categories.models import ExpenseCategory  # noqa: F401
from app.modules.expenses.models import Expense, ExpenseAllocation  # noqa: F401
from app.modules.family.models import FamilyMember  # noqa: F401
from app.modules.income.models import IncomeSource, IncomeTransaction  # noqa: F401
from app.modules.transfers.models import Transfer  # noqa: F401
from app.modules.loans.models import Loan, LoanRateChange, LoanPayment, LoanPrepayment, LoanBalanceOverride  # noqa: F401
from app.modules.insurance.models import InsurancePolicy, PolicyPayment  # noqa: F401
from app.modules.mutual_funds.models import MutualFundFolio, MFTransaction, MFNavHistory, SIP  # noqa: F401
from app.modules.investments.models import Investment  # noqa: F401
from app.modules.savings_goals.models import SavingsGoal, GoalContribution  # noqa: F401
from app.modules.documents.models import Document  # noqa: F401
from app.modules.notifications.models import DismissedNotification  # noqa: F401
from app.modules.users.models import User  # noqa: F401
from app.modules.workspaces.models import (  # noqa: F401
    Workspace,
    WorkspaceInvitation,
    WorkspaceMember,
)
