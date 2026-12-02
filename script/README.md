# Université M'Hamed Bougara de Boumerdès (UMBB) — portail d'annonces

Application Flask + PostgreSQL pour le portail d'annonces de l'UMBB.

## Structure
```
app.py  requirements.txt  Dockerfile  docker-compose.yml  render.yaml
database/init.sql   templates/*.html   static/style.css
.env.example (local)   .env.docker.example (Docker)
```

## Environnement 1 — Docker dans la VM Ubuntu
```bash
cp .env.docker.example .env.docker      # puis modifier les mots de passe
python3 -c "import secrets; print(secrets.token_hex(32))"   # valeur pour SECRET_KEY
docker compose up -d --build
docker compose ps
```
Depuis l'hôte : `http://IP_DE_LA_VM:8080` (connexion admin : voir `.env.docker`).

### Test de persistance
```bash
# 1. Ajouter une annonce via /admin, puis vérifier dans PostgreSQL :
docker exec -it univ-db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT id, title FROM announcements;"'
# 2. Supprimer et recréer UNIQUEMENT le conteneur de la base (le volume est conservé) :
docker compose rm -sf db
docker compose up -d db
# 3. Revérifier : l'annonce est toujours là.
docker volume ls
```
Attention : `docker compose down -v` supprime aussi le volume (donc les données).

## Environnement 2 — Render
Dépôt Git avec `render.yaml` à la racine → Render : New > Blueprint.
Renseigner `ADMIN_USERNAME` et `ADMIN_PASSWORD` quand Render les demande.

## Exécution locale (optionnel)
```bash
cp .env.example .env
pip install -r requirements.txt
python -c "from app import init_db; init_db()"
python app.py
```
