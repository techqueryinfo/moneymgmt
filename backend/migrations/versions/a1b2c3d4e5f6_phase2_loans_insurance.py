"""phase2_loans_insurance

Revision ID: a1b2c3d4e5f6
Revises: 40c8492b8ff1
Create Date: 2026-12-02

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = "a1b2c3d4e5f6"
down_revision = "40c8492b8ff1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "loans",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("workspace_id", UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), nullable=False, index=True),
        sa.Column("member_id", UUID(as_uuid=True), sa.ForeignKey("family_members.id"), nullable=True),
        sa.Column("lender", sa.String(255), nullable=False),
        sa.Column("loan_name", sa.String(255), nullable=False),
        sa.Column("loan_type", sa.String(32), nullable=False),
        sa.Column("reference_number", sa.String(100), nullable=True),
        sa.Column("original_principal", sa.Numeric(18, 2), nullable=False),
        sa.Column("disbursed_amount", sa.Numeric(18, 2), nullable=True),
        sa.Column("current_rate", sa.Numeric(6, 4), nullable=False),
        sa.Column("rate_type", sa.String(16), nullable=False),
        sa.Column("tenure_months", sa.Integer, nullable=False),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("first_emi_date", sa.Date, nullable=True),
        sa.Column("emi_due_day", sa.Integer, nullable=True),
        sa.Column("emi_amount", sa.Numeric(18, 2), nullable=True),
        sa.Column("processing_fee", sa.Numeric(18, 2), nullable=True),
        sa.Column("outstanding_principal", sa.Numeric(18, 2), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="active"),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "loan_rate_changes",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("loan_id", UUID(as_uuid=True), sa.ForeignKey("loans.id"), nullable=False, index=True),
        sa.Column("workspace_id", UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), nullable=False),
        sa.Column("old_rate", sa.Numeric(6, 4), nullable=False),
        sa.Column("new_rate", sa.Numeric(6, 4), nullable=False),
        sa.Column("effective_date", sa.Date, nullable=False),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "loan_payments",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("loan_id", UUID(as_uuid=True), sa.ForeignKey("loans.id"), nullable=False, index=True),
        sa.Column("workspace_id", UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), nullable=False),
        sa.Column("account_id", UUID(as_uuid=True), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("payment_date", sa.Date, nullable=False),
        sa.Column("total_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("principal_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("interest_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="recorded"),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "loan_prepayments",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("loan_id", UUID(as_uuid=True), sa.ForeignKey("loans.id"), nullable=False, index=True),
        sa.Column("workspace_id", UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), nullable=False),
        sa.Column("account_id", UUID(as_uuid=True), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("payment_date", sa.Date, nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="recorded"),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "loan_balance_overrides",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("loan_id", UUID(as_uuid=True), sa.ForeignKey("loans.id"), nullable=False, index=True),
        sa.Column("workspace_id", UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), nullable=False),
        sa.Column("effective_date", sa.Date, nullable=False),
        sa.Column("balance", sa.Numeric(18, 2), nullable=False),
        sa.Column("source", sa.String(255), nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "insurance_policies",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("workspace_id", UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), nullable=False, index=True),
        sa.Column("member_id", UUID(as_uuid=True), sa.ForeignKey("family_members.id"), nullable=True),
        sa.Column("insured_member_ids", JSONB, nullable=False, server_default="[]"),
        sa.Column("provider", sa.String(255), nullable=False),
        sa.Column("policy_name", sa.String(255), nullable=False),
        sa.Column("policy_type", sa.String(32), nullable=False),
        sa.Column("reference_number", sa.String(100), nullable=True),
        sa.Column("sum_assured", sa.Numeric(18, 2), nullable=True),
        sa.Column("coverage_amount", sa.Numeric(18, 2), nullable=True),
        sa.Column("premium_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("premium_frequency", sa.String(16), nullable=False),
        sa.Column("premium_due_date", sa.Integer, nullable=True),
        sa.Column("start_date", sa.Date, nullable=False),
        sa.Column("end_date", sa.Date, nullable=True),
        sa.Column("nominee_name", sa.String(255), nullable=True),
        sa.Column("nominee_relationship", sa.String(100), nullable=True),
        sa.Column("payment_account_id", UUID(as_uuid=True), sa.ForeignKey("accounts.id"), nullable=True),
        sa.Column("status", sa.String(16), nullable=False, server_default="active"),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "policy_payments",
        sa.Column("id", UUID(as_uuid=True), primary_key=True),
        sa.Column("policy_id", UUID(as_uuid=True), sa.ForeignKey("insurance_policies.id"), nullable=False, index=True),
        sa.Column("workspace_id", UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), nullable=False),
        sa.Column("account_id", UUID(as_uuid=True), sa.ForeignKey("accounts.id"), nullable=False),
        sa.Column("payment_date", sa.Date, nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("period_from", sa.Date, nullable=True),
        sa.Column("period_to", sa.Date, nullable=True),
        sa.Column("status", sa.String(16), nullable=False, server_default="recorded"),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("policy_payments")
    op.drop_table("insurance_policies")
    op.drop_table("loan_balance_overrides")
    op.drop_table("loan_prepayments")
    op.drop_table("loan_payments")
    op.drop_table("loan_rate_changes")
    op.drop_table("loans")
