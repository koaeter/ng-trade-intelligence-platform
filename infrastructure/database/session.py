from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from infrastructure.database.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionFactory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

# Security audit events can use a separate, least-privilege database identity.
# Local development may omit the URL and reuse the application connection.
security_audit_engine = create_engine(
    settings.security_audit_database_url or settings.database_url,
    pool_pre_ping=True,
)
SecurityAuditSessionFactory = sessionmaker(
    bind=security_audit_engine,
    autoflush=False,
    expire_on_commit=False,
)


def get_session() -> Generator[Session, None, None]:
    with SessionFactory() as session:
        yield session
