from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine.url import make_url
from app.core.config import settings

# Parse the URL to extract components
url = make_url(settings.DATABASE_URL)

# Bypass psycopg3 URI parsing by passing all arguments as kwargs
engine = create_engine(
    "postgresql+psycopg://", 
    pool_pre_ping=True,
    connect_args={
        "host": url.host,
        "port": url.port,
        "user": url.username,
        "password": url.password,
        "dbname": url.database
    }
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
