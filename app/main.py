import os
import shutil
import uuid
from fastapi import FastAPI, Depends, HTTPException, status, File, UploadFile
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from sqlalchemy.sql import text
from typing import List
from uuid import UUID
from jose import jwt, JWTError

from .database import engine, Base, get_db
from .models import UserModel, ArtistModel, TrackModel
from .schemas import (
    UserCreate, UserResponse, Token, 
    ArtistCreate, ArtistResponse, ArtistWithTracksResponse,
    TrackCreate, TrackResponse
)
from .utils import hash_password, verify_password
from .security import create_access_token, SECRET_KEY, ALGORITHM

# Création des tables dans la base de données
Base.metadata.create_all(bind=engine)

app = FastAPI(title="G.a.a.D - Gospel Artist And Art Discovery API")

# Configuration du dossier pour stocker les images uploadees
UPLOAD_DIR = "static/images"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Montage du dossier static pour qu'il soit accessible publiquement via HTTP
app.mount("/static", StaticFiles(directory="static"), name="static")

# Indique à Swagger de cibler la route /login pour l'authentification par jeton
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

# Fonction utilitaire pour protéger les routes et obtenir l'utilisateur connecté
def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Impossible de valider les identifiants.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        # Décodage du Token JWT
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    # Récupération de l'utilisateur complet en base de données
    user = db.query(UserModel).filter(UserModel.email == email).first()
    if user is None:
        raise credentials_exception
    return user


# =====================================================================
# 🌐 AUTHENTIFICATION & CONFIGURATION DE BASE
# =====================================================================

@app.get("/", tags=["Configuration"])
def health_check():
    return {"message": "Bienvenue sur l'API G.a.a.D. L'infrastructure est opérationnelle !"}

@app.get("/db-test", tags=["Configuration"])
def test_database_connection(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "success", "database": "Connexion établie !"}
    except Exception as e:
        return {"status": "error", "message": str(e)}

# 🚀 ROUTE : INSCRIPTION D'UN UTILISATEUR
@app.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED, tags=["Authentification"])
def signup(user_data: UserCreate, db: Session = Depends(get_db)):
    # 1. Vérifier si l'email ou le username existe déjà
    existing_user = db.query(UserModel).filter(
        (UserModel.email == user_data.email) | (UserModel.username == user_data.username)
    ).first()
    
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cet email ou ce nom d'utilisateur est déjà enregistré."
        )

    # 2. Hacher le mot de passe pour la sécurité
    hashed_pwd = hash_password(user_data.password)

    # 3. Créer l'enregistrement pour la base de données
    new_user = UserModel(
        email=user_data.email,
        username=user_data.username,
        password_hash=hashed_pwd,
        country=user_data.country
    )

    # 4. Sauvegarder en base
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

# 🔑 ROUTE : CONNEXION & GÉNÉRATION DE TOKEN JWT
@app.post("/login", response_model=Token, tags=["Authentification"])
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    # 1. Rechercher l'utilisateur par son email (form_data.username prendra l'email saisi dans Swagger)
    user = db.query(UserModel).filter(UserModel.email == form_data.username).first()
    
    # 2. Vérifier l'existence et valider le mot de passe
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email ou mot de passe incorrect",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # 3. Générer le jeton JWT d'accès
    access_token = create_access_token(data={"sub": user.email})
    
    # 4. Retourner le token conforme au schéma
    return {"access_token": access_token, "token_type": "bearer"}


# =====================================================================
# 👤 ENDPOINTS : UTILISATEURS
# =====================================================================

@app.post("/users/me/avatar", tags=["Utilisateurs"])
def upload_avatar(
    file: UploadFile = File(...), 
    db: Session = Depends(get_db), 
    current_user: UserModel = Depends(get_current_user)
):
    # 1. Validation de l'extension du fichier (Sécurité de base)
    allowed_extensions = ["jpg", "jpeg", "png", "webp"]
    file_ext = file.filename.split(".")[-1].lower()
    
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail=f"Format de fichier non supporté. Extensions autorisées : {allowed_extensions}"
        )

    # 2. Générer un nom de fichier unique avec UUID pour éviter les écrasements
    unique_filename = f"{uuid.uuid4()}.{file_ext}"
    file_path = os.path.join(UPLOAD_DIR, unique_filename)

    # 3. Sauvegarder le fichier physiquement dans le conteneur
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=f"Erreur lors de l'enregistrement du fichier : {str(e)}"
        )
    finally:
        file.file.close()

    # 4. Définir l'URL relative de l'image pour le stockage en base
    avatar_url = f"/static/images/{unique_filename}"

    # 5. Mettre à jour l'utilisateur connecté
    current_user.avatar_url = avatar_url
    db.commit()
    db.refresh(current_user)

    return {
        "message": "Avatar mis à jour avec succès !",
        "avatar_url": avatar_url
    }


# =====================================================================
# 🎤 ENDPOINTS : ARTISTES GOSPEL
# =====================================================================

@app.post("/artists", response_model=ArtistResponse, status_code=status.HTTP_201_CREATED, tags=["Artistes"])
def create_artist_profile(artist_data: ArtistCreate, db: Session = Depends(get_db)):
    # 1. Vérifier si l'utilisateur existe
    user = db.query(UserModel).filter(UserModel.id == artist_data.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")

    # 2. Vérifier si l'utilisateur a déjà un profil artiste (relation 1:1)
    existing_artist = db.query(ArtistModel).filter(ArtistModel.user_id == artist_data.user_id).first()
    if existing_artist:
        raise HTTPException(
            status_code=400, 
            detail="Cet utilisateur possède déjà un profil d'artiste."
        )

    # 3. Création du profil
    new_artist = ArtistModel(
        user_id=artist_data.user_id,
        stage_name=artist_data.stage_name,
        bio=artist_data.bio,
        testimony=artist_data.testimony,
        social_media=artist_data.social_media
    )
    db.add(new_artist)
    db.commit()
    db.refresh(new_artist)
    return new_artist

@app.get("/artists", response_model=List[ArtistWithTracksResponse], tags=["Artistes"])
def list_all_artists(db: Session = Depends(get_db)):
    # Récupère tous les artistes avec leurs morceaux associés inclus automatiquement
    return db.query(ArtistModel).all()


# =====================================================================
# 🎵 ENDPOINTS : ŒUVRES / MUSIQUES
# =====================================================================

@app.post("/tracks", response_model=TrackResponse, status_code=status.HTTP_201_CREATED, tags=["Musiques"])
def add_track_to_artist(track_data: TrackCreate, db: Session = Depends(get_db)):
    # 1. Vérifier si l'artiste cible existe bien
    artist = db.query(ArtistModel).filter(ArtistModel.id == track_data.artist_id).first()
    if not artist:
        raise HTTPException(status_code=404, detail="Artiste introuvable.")

    # 2. Ajouter le morceau
    new_track = TrackModel(
        title=track_data.title,
        album=track_data.album,
        listen_link=track_data.listen_link,
        artist_id=track_data.artist_id
    )
    db.add(new_track)
    db.commit()
    db.refresh(new_track)
    return new_track


# =====================================================================
# 🔒 ENDPOINTS : FAVORIS & SÉCURITÉ (Sécurisés par JWT)
# =====================================================================

@app.get("/protected-route", tags=["Sécurité"])
def test_security(current_user: UserModel = Depends(get_current_user)):
    return {"message": f"Si tu vois ce message, c'est que ton Token JWT est valide ! Bienvenue {current_user.username}."}

@app.post("/users/me/favorites/{artist_id}", status_code=status.HTTP_200_OK, tags=["Favoris"])
def add_artist_to_favorites(
    artist_id: UUID, 
    db: Session = Depends(get_db), 
    current_user: UserModel = Depends(get_current_user)
):
    artist = db.query(ArtistModel).filter(ArtistModel.id == artist_id).first()

    if not artist:
        raise HTTPException(status_code=404, detail="Artiste introuvable.")

    # Vérifier si l'artiste est déjà dans les favoris
    if artist in current_user.favorites:
        return {"message": f"L'artiste '{artist.stage_name}' est déjà dans tes favoris !"}

    # Ajouter à la relation Many-to-Many
    current_user.favorites.append(artist)
    db.commit()
    return {"message": f"L'artiste '{artist.stage_name}' a été ajouté à tes favoris avec succès !"}

@app.get("/users/me/favorites", response_model=List[ArtistResponse], tags=["Favoris"])
def get_my_favorite_artists(current_user: UserModel = Depends(get_current_user)):
    return current_user.favorites