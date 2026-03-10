"""Initial schema - users, api_keys, crawl_jobs, crawl_results, usage_logs

Revision ID: 001_initial
Revises: None
Create Date: 2026-03-10
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False, index=True),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("plan", sa.String(50), server_default="free"),
        sa.Column("credits_remaining", sa.BigInteger(), server_default="500"),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("stripe_customer_id", sa.String(255), nullable=True),
        sa.Column("stripe_subscription_id", sa.String(255), nullable=True),
    )

    op.create_table(
        "api_keys",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.String(255), server_default="default"),
        sa.Column("key_hash", sa.String(255), nullable=False, unique=True, index=True),
        sa.Column("key_prefix", sa.String(10), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("last_used", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "crawl_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), server_default="pending"),
        sa.Column("config", sa.Text(), nullable=True),
        sa.Column("max_pages", sa.Integer(), server_default="50"),
        sa.Column("max_depth", sa.Integer(), server_default="3"),
        sa.Column("pages_scraped", sa.Integer(), server_default="0"),
        sa.Column("pages_found", sa.Integer(), server_default="0"),
        sa.Column("credits_used", sa.Integer(), server_default="0"),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("webhook_url", sa.Text(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "crawl_results",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("crawl_jobs.id"), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("markdown", sa.Text(), nullable=True),
        sa.Column("extracted_data", sa.Text(), nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("status_code", sa.Integer(), nullable=True),
        sa.Column("strategy_used", sa.String(20), nullable=True),
        sa.Column("elapsed_ms", sa.Float(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    op.create_table(
        "usage_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("endpoint", sa.String(100), nullable=False),
        sa.Column("credits_used", sa.Integer(), server_default="0"),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("status", sa.String(20), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
    )

    # Performance indexes
    op.create_index("ix_crawl_jobs_user_status", "crawl_jobs", ["user_id", "status"])
    op.create_index("ix_crawl_results_job_id", "crawl_results", ["job_id"])
    op.create_index("ix_usage_logs_user_created", "usage_logs", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_usage_logs_user_created")
    op.drop_index("ix_crawl_results_job_id")
    op.drop_index("ix_crawl_jobs_user_status")
    op.drop_table("usage_logs")
    op.drop_table("crawl_results")
    op.drop_table("crawl_jobs")
    op.drop_table("api_keys")
    op.drop_table("users")
