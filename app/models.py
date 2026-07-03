import uuid
from sqlalchemy import Column, String, Boolean, ForeignKey, Text, DateTime, Table
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from .database import Base

# 1. Table d'association pour les favoris (Many-to-Many entre Utilisateurs et Artistes)
user_favorite_artists = Table(
    "user_favorite_artists",
    Base.metadata,
    Column("user_id", UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    Column("artist_id", UUID(as_uuid=True), ForeignKey("artists.id", ondelete="CASCADE"), primary_key=True)
)

class UserModel(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    username = Column(String(50), unique=True, nullable=False)
    avatar_url = Column(String(512), nullable=True)
    country = Column(String(50), nullable=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relations
    favorites = relationship("ArtistModel", secondary=user_favorite_artists, back_populates="favorited_by")


class ArtistModel(Base):
    __tablename__ = "artists"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    stage_name = Column(String(100), nullable=False)
    bio = Column(Text, nullable=True)
    testimony = Column(Text, nullable=True)
    
    # Ajout des réseaux sociaux (stockés sous forme de chaîne ou JSON textuel)
    social_media = Column(Text, nullable=True) 

    # Relations
    tracks = relationship("TrackModel", back_populates="artist", cascade="all, delete-orphan")
    favorited_by = relationship("UserModel", secondary=user_favorite_artists, back_populates="favorites")


# 2. Nouveau modèle pour les Œuvres / Musiques
class TrackModel(Base):
    __tablename__ = "tracks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False, index=True)
    album = Column(String(255), nullable=True)
    listen_link = Column(String(512), nullable=True) # Lien YouTube, Spotify...
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Clé étrangère vers l'artiste
    artist_id = Column(UUID(as_uuid=True), ForeignKey("artists.id", ondelete="CASCADE"), nullable=False)
    
    # Relation vers l'artiste
    artist = relationship("ArtistModel", back_populates="tracks")