import uuid
from datetime import datetime

from sqlalchemy import (
    Column, String, Integer, Boolean, DateTime, Float, Text, ForeignKey, BigInteger
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    plan = Column(String(50), default="free")
    credits_remaining = Column(BigInteger, default=500)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    stripe_customer_id = Column(String(255), nullable=True)
    stripe_subscription_id = Column(String(255), nullable=True)

    api_keys = relationship("APIKey", back_populates="user", cascade="all, delete-orphan")
    crawl_jobs = relationship("CrawlJob", back_populates="user", cascade="all, delete-orphan")


class APIKey(Base):
    __tablename__ = "api_keys"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name = Column(String(255), default="default")
    key_hash = Column(String(255), nullable=False, unique=True, index=True)
    key_prefix = Column(String(10), nullable=False)
    is_active = Column(Boolean, default=True)
    last_used = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="api_keys")


class CrawlJob(Base):
    __tablename__ = "crawl_jobs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    url = Column(Text, nullable=False)
    status = Column(String(20), default="pending")
    config = Column(Text, nullable=True)
    max_pages = Column(Integer, default=50)
    max_depth = Column(Integer, default=3)
    pages_scraped = Column(Integer, default=0)
    pages_found = Column(Integer, default=0)
    credits_used = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    webhook_url = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="crawl_jobs")
    results = relationship("CrawlResult", back_populates="job", cascade="all, delete-orphan")


class CrawlResult(Base):
    __tablename__ = "crawl_results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id = Column(UUID(as_uuid=True), ForeignKey("crawl_jobs.id"), nullable=False)
    url = Column(Text, nullable=False)
    markdown = Column(Text, nullable=True)
    extracted_data = Column(Text, nullable=True)
    content_hash = Column(String(64), nullable=True)
    status_code = Column(Integer, nullable=True)
    strategy_used = Column(String(20), nullable=True)
    elapsed_ms = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    job = relationship("CrawlJob", back_populates="results")


class UsageLog(Base):
    __tablename__ = "usage_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    endpoint = Column(String(100), nullable=False)
    credits_used = Column(Integer, default=0)
    url = Column(Text, nullable=True)
    status = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
