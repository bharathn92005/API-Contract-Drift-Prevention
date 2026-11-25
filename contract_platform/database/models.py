"""Database models for the Contract Verification Platform."""
from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Boolean, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
import enum
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///contract_platform.db")

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False}, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class VerificationStatus(str, enum.Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"
    ERROR = "ERROR"


class Severity(str, enum.Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class Service(Base):
    __tablename__ = "services"
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), unique=True, nullable=False)
    service_type = Column(String(50), nullable=False)  # provider / consumer
    base_url = Column(String(255))
    api_version = Column(String(20), default="1.0.0")
    created_at = Column(DateTime, default=datetime.utcnow)


class Contract(Base):
    __tablename__ = "contracts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    consumer_name = Column(String(100), nullable=False)
    provider_name = Column(String(100), nullable=False)
    contract_file = Column(String(500))
    contract_version = Column(String(20), default="1.0.0")
    created_at = Column(DateTime, default=datetime.utcnow)


class VerificationRun(Base):
    __tablename__ = "verification_runs"
    id = Column(Integer, primary_key=True, autoincrement=True)
    verification_id = Column(String(50), unique=True, nullable=False)
    consumer_name = Column(String(100), nullable=False)
    provider_name = Column(String(100), nullable=False)
    endpoint = Column(String(255))
    status = Column(String(20), nullable=False)  # PASSED / FAILED / ERROR
    contract_version = Column(String(20))
    report_path = Column(String(500))
    error_message = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    breaking_changes = relationship("BreakingChange", back_populates="verification_run")


class BreakingChange(Base):
    __tablename__ = "breaking_changes"
    id = Column(Integer, primary_key=True, autoincrement=True)
    verification_run_id = Column(Integer, ForeignKey("verification_runs.id"), nullable=False)
    change_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(String(20), default="HIGH")
    affected_endpoint = Column(String(255))
    recommendation = Column(Text)
    detected_at = Column(DateTime, default=datetime.utcnow)
    verification_run = relationship("VerificationRun", back_populates="breaking_changes")


def init_db():
    """Create all tables."""
    Base.metadata.create_all(bind=engine)
    # Seed default services
    session = SessionLocal()
    try:
        if session.query(Service).count() == 0:
            session.add_all([
                Service(name="UserService", service_type="provider", base_url="http://localhost:8001", api_version="1.0.0"),
                Service(name="OrderService", service_type="consumer", base_url="http://localhost:8002", api_version="1.0.0"),
            ])
            session.commit()
    except Exception:
        session.rollback()
    finally:
        session.close()


def get_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
