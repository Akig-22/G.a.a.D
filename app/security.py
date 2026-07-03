from datetime import datetime, timedelta, timezone
from jose import jwt
import os

# Récupération des variables d'environnement injectées par Docker
SECRET_KEY = os.getenv("SECRET_KEY", "clef_temporaire_super_secrete_123")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 30))

def create_access_token(data: dict):
    to_encode = data.copy()
    # Calcul de la date d'expiration du token
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    
    # Encodage et signature du JWT
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt