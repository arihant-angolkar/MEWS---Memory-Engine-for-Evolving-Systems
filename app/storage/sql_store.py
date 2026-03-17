from sqlalchemy import create_engine, Column, String, Float, DateTime, JSON, Text
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.types import TypeDecorator, CHAR
import uuid
import json
import os
from typing import List, Optional
from datetime import datetime
from app.models.episode import Episode, EpisodeContext, SourceType
from app.models.collaboration import MemoryScope

# Logic to handle both SQLite (CHAR(36)) and Postgres (UUID)
class GUID(TypeDecorator):
    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(PG_UUID())
        else:
            return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        return str(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        if not isinstance(value, uuid.UUID):
            return uuid.UUID(value)
        return value

Base = declarative_base()

class EpisodeModel(Base):
    __tablename__ = 'episodes'
    
    episode_id = Column(GUID, primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime, default=datetime.utcnow)
    source_type = Column(String(50))
    actors = Column(JSON) # List of strings
    raw_text = Column(Text)
    metadata_json = Column(JSON)
    confidence = Column(Float)
    scope = Column(String(50), default="GLOBAL")
    author_agent_id = Column(String(100), nullable=True)

class SQLEpisodeStore:
    def __init__(self, db_url: str = None):
        # Default to SQLite if not provided, allowing "demo safe" run
        # Implementation allows connection string injection for Postgres
        if not db_url:
            db_url = os.getenv("DATABASE_URL", "sqlite:///./mews.db")
            
        self.engine = create_engine(db_url, connect_args={"check_same_thread": False} if "sqlite" in db_url else {})
        Base.metadata.create_all(self.engine)
        self.Session = sessionmaker(bind=self.engine)

    def write_episode(self, episode: Episode):
        """Append-only write."""
        session = self.Session()
        try:
            db_obj = EpisodeModel(
                episode_id=episode.episode_id,
                timestamp=episode.timestamp,
                source_type=episode.source_type.value,
                actors=episode.actors,
                raw_text=episode.context.raw_text,
                metadata_json=episode.context.metadata,
                confidence=episode.confidence,
                scope=episode.scope.value if hasattr(episode.scope, 'value') else str(episode.scope),
                author_agent_id=episode.author_agent_id
            )
            session.add(db_obj)
            session.commit()
        except Exception as e:
            session.rollback()
            raise e
        finally:
            session.close()

    def get_episode(self, episode_id: uuid.UUID) -> Optional[Episode]:
        session = self.Session()
        try:
            res = session.query(EpisodeModel).filter_by(episode_id=episode_id).first()
            if not res:
                return None
            return self._to_domain(res)
        finally:
            session.close()

    def list_episodes(self, limit: int = 100) -> List[Episode]:
        session = self.Session()
        try:
            results = session.query(EpisodeModel).order_by(EpisodeModel.timestamp.desc()).limit(limit).all()
            return [self._to_domain(r) for r in results]
        finally:
            session.close()
            
    def read_all(self) -> List[Episode]:
        # For legacy compatibility / brute force tasks
        session = self.Session()
        try:
            results = session.query(EpisodeModel).all()
            return [self._to_domain(r) for r in results]
        finally:
            session.close()

    def _to_domain(self, db_obj: EpisodeModel) -> Episode:
        return Episode(
            episode_id=db_obj.episode_id,
            timestamp=db_obj.timestamp,
            source_type=SourceType(db_obj.source_type),
            actors=db_obj.actors if db_obj.actors else [],
            context=EpisodeContext(
                raw_text=db_obj.raw_text,
                metadata=db_obj.metadata_json or {}
            ),
            confidence=db_obj.confidence,
            scope=MemoryScope(db_obj.scope) if db_obj.scope else MemoryScope.GLOBAL,
            author_agent_id=db_obj.author_agent_id
        )
