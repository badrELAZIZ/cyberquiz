# 🔐 CyberQuiz — Guide de Déploiement Gratuit

## Démarrage Local

```bash
pip install -r requirements.txt
python app.py
# → http://localhost:5000
```

Comptes démo : `admin@cyberquiz.io / Admin@123` et `hacker@cyberquiz.io / Hack3r!`

---

## ☁️ Option 1 — Railway (RECOMMANDÉ — Le plus simple)

**Gratuit : 5$/mois de crédit offert, suffisant pour un projet perso**

### Étapes :

1. Créer un compte sur [railway.app](https://railway.app)

2. Installer la CLI :
```bash
npm install -g @railway/cli
railway login
```

3. Dans le dossier du projet :
```bash
railway init          # Créer le projet
railway up            # Déployer
railway open          # Ouvrir l'URL publique
```

4. Ajouter la variable d'environnement :
```bash
railway variables set SECRET_KEY="votre-clé-secrète-longue"
```

5. Votre app est live sur `https://cyberquiz-xxx.railway.app` 🎉

> **Note :** Railway persiste le fichier `cyberquiz.db` automatiquement.
> Pour un usage en production, ajoutez un volume persistent via le dashboard.

---

## ☁️ Option 2 — Render.com (Gratuit total)

**Gratuit : plan Free disponible (se met en veille après 15 min d'inactivité)**

### Étapes :

1. Créer un compte sur [render.com](https://render.com)

2. Pusher le code sur GitHub :
```bash
git init
git add .
git commit -m "initial commit"
git remote add origin https://github.com/VOUS/cyberquiz.git
git push -u origin main
```

3. Sur Render.com → **New → Web Service** → connecter le repo GitHub

4. Configurer :
   - **Build Command :** `pip install -r requirements.txt`
   - **Start Command :** `uvicorn app:app --host 0.0.0.0 --port $PORT`
   - **Environment :** Python 3

5. Ajouter les variables d'environnement :
   - `SECRET_KEY` = votre clé secrète

6. Cliquer **Deploy** → URL : `https://cyberquiz.onrender.com`

> **Important :** Sur le plan gratuit, le fichier SQLite est perdu à chaque redémarrage.
> Pour persistance → ajouter un **Disk** (1GB gratuit) monté sur `/app`.
> Modifier `DB_PATH` dans app.py :
> ```python
> DB_PATH = Path("/data/cyberquiz.db")
> ```

---

## ☁️ Option 3 — Fly.io (Gratuit avec limitations)

**Gratuit : 3 VMs partagées, 3GB stockage**

### Étapes :

1. Installer flyctl :
```bash
# Windows (PowerShell admin)
iwr https://fly.io/install.ps1 -useb | iex

# Mac/Linux
curl -L https://fly.io/install.sh | sh
```

2. Se connecter et déployer :
```bash
fly auth login
fly launch          # Détecte automatiquement Python/FastAPI
fly deploy
fly open            # Ouvrir dans le navigateur
```

3. Définir le secret :
```bash
fly secrets set SECRET_KEY="votre-clé-secrète"
```

4. Créer un volume persistant pour la DB :
```bash
fly volumes create cyberquiz_data --size 1 --region cdg
fly deploy          # Redéployer avec le volume
```

5. Modifier `DB_PATH` dans app.py pour pointer vers le volume :
```python
DB_PATH = Path("/app/cyberquiz.db")
```

URL : `https://cyberquiz.fly.dev`

---

## ☁️ Option 4 — Koyeb (Gratuit permanent)

**100% gratuit, pas de carte bancaire requise**

1. Compte sur [koyeb.com](https://koyeb.com)
2. **Create App** → Web Service → GitHub repo
3. Build : `pip install -r requirements.txt`
4. Run : `uvicorn app:app --host 0.0.0.0 --port 8000`
5. Env var : `SECRET_KEY=...`

---

## ⚠️ Préparation avant déploiement

### 1. Changer le SECRET_KEY
Ne jamais utiliser la valeur par défaut en production. Générer une clé forte :
```python
import secrets
print(secrets.token_hex(32))
```

### 2. Adapter DB_PATH selon la plateforme
```python
# Pour Render avec Disk monté sur /data
DB_PATH = Path(os.environ.get("DB_PATH", str(BASE_DIR / "cyberquiz.db")))
```

### 3. Créer un .gitignore
```
cyberquiz.db
__pycache__/
*.pyc
.env
```

### 4. Optionnel — fichier .env pour le local
```
SECRET_KEY=dev-secret-local-only
DB_PATH=./cyberquiz.db
```

---

## 📊 Comparatif des options gratuites

| Plateforme | Gratuit | Persistance DB | Mise en veille | Région |
|-----------|---------|---------------|---------------|--------|
| Railway   | 5$/mois crédits | ✅ Volume | ❌ | Global |
| Render    | ✅ Free tier | ⚠️ Disk payant | ✅ 15 min | US/EU |
| Fly.io    | ✅ 3 VMs | ✅ Volume | ❌ | Global |
| Koyeb     | ✅ Permanent | ❌ Ephémère | ❌ | Global |

**Recommandation :** Fly.io pour la persistance gratuite, Railway pour la simplicité.

---

## 🔧 Structure du projet

```
cyberquiz/
├── app.py          ← Backend FastAPI (API + serve frontend)
├── index.html      ← Frontend SPA (servi par FastAPI)
├── requirements.txt
├── Procfile        ← Pour Railway/Heroku
├── render.yaml     ← Pour Render.com
├── fly.toml        ← Pour Fly.io
├── DEPLOY.md       ← Ce fichier
└── cyberquiz.db    ← Base SQLite (créée au démarrage)
```
