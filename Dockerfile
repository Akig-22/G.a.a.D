FROM python:3.11-slim
WORKDIR /code

# Copie et installation des dépendances
COPY ./requirements.txt /code/requirements.txt
RUN pip install --no-cache-dir --upgrade -r /code/requirements.txt

# Copie TOUT le contenu du dossier actuel dans le conteneur
# C'est la méthode la plus sûre pour inclure app_demo.py et le dossier app
COPY . .

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]