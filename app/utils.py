from passlib.context import CryptContext

# On indique à passlib qu'on veut utiliser bcrypt pour hacher les mots de passe
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def hash_password(password: str) -> str:
    """Transforme un mot de passe en clair en empreinte sécurisée (hash)"""
    return pwd_context.hash(password)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Vérifie si le mot de passe en clair correspond à l'empreinte stockée"""
    return pwd_context.verify(plain_password, hashed_password)