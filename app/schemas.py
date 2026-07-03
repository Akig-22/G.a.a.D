from pydantic import BaseModel, EmailStr
from typing import Optional, List
from uuid import UUID
from datetime import datetime

# ==========================================
# 👤 SCHÉMAS UTILISATEURS & AUTHENTIFICATION
# ==========================================

# Ce que l'API attend quand quelqu'un s'inscrit
class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str
    country: Optional[str] = None

# Ce que l'API renvoie (on cache le mot de passe, mais on ajoute l'ID et les rôles)
class UserResponse(BaseModel):
    id: UUID
    email: str
    username: str
    avatar_url: Optional[str] = None
    country: Optional[str] = None
    is_admin: bool
    created_at: datetime

    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None


# ==========================================
# 🎵 SCHÉMAS POUR LES MUSIQUES / ŒUVRES
# ==========================================

class TrackBase(BaseModel):
    title: str
    album: Optional[str] = None
    listen_link: Optional[str] = None

# Reçu à la création d'une musique
class TrackCreate(TrackBase):
    artist_id: UUID

# Renvoyé par l'API
class TrackResponse(TrackBase):
    id: UUID
    artist_id: UUID
    created_at: datetime

    class Config:
        from_attributes = True


# ==========================================
# 🎤 SCHÉMAS POUR LES ARTISTES GOSPEL
# ==========================================

class ArtistBase(BaseModel):
    stage_name: str
    bio: Optional[str] = None
    testimony: Optional[str] = None
    social_media: Optional[str] = None

# Reçu à la création d'un profil artiste
class ArtistCreate(ArtistBase):
    user_id: UUID

# Renvoyé par l'API
class ArtistResponse(ArtistBase):
    id: UUID
    user_id: UUID
    
    class Config:
        from_attributes = True


# ==========================================
# 🔄 SCHÉMAS IBRIDES (Pour les relations)
# ==========================================

# Permet d'afficher un artiste avec toutes ses musiques
class ArtistWithTracksResponse(ArtistResponse):
    tracks: List[TrackResponse] = []

    class Config:
        from_attributes = True