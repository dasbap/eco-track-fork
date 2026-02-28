
# 🌱 Carbon Footprint Assessment Platform EcoTrack

Plateforme web d'évaluation d'empreinte carbone avec scoring et gestion utilisateurs.

## ✨ Fonctionnalités principales

### 👤 Utilisateurs
- Formulaire dynamique d'évaluation carbone
- Calcul automatique du score personnel
- Visualisation des résultats (graphiques)
- Classement comparatif entre utilisateurs

### 👨‍💼 Administrateurs
- Interface d'inscription des utilisateurs
- Association automatique entreprise → domaine email
- Liste des fichiers HTML disponibles
- Système de journalisation des activités

---

## 🛠 Architecture

```
projet_solution_app/
├── ADMIN/
│   ├── index.php
│   ├── register.php
│   └── style.css
├── APP/
│   ├── Client/
│   └── Serveur/
├── Images/
└── BDD.sql
```

---

## 🔐 Sécurité

- Hachage des mots de passe (`bcrypt`)
- Validation des emails et mots de passe
- Protection contre les inscriptions doublons
- Logs d'activités

---

## 🚀 Installation

### 1. Démarrer MySQL

- Lancer votre serveur MySQL localement.
- Importer la base de données :

```bash
mysql -u votre_utilisateur -p
```
Puis dans MySQL :

```sql
CREATE DATABASE score_carbone_db;
USE score_carbone_db;
SOURCE chemin/vers/BDD.sql;
```

---

### 2. Configurer PHP

- Modifier `APP/Serveur/config.php` :

```php
define('DB_SERVER', 'localhost');
define('DB_USERNAME', 'votre_utilisateur');
define('DB_PASSWORD', 'votre_mot_de_passe');
define('DB_NAME', 'score_carbone_db');
```

---

### 3. Lancer le serveur PHP

À la racine du projet :

```bash
php -S localhost:8000
```

Accéder ensuite à :  
👉 http://localhost:8000/

---

### 4. Interface Admin

- Accéder à l'administration :  
http://localhost:8000/ADMIN/

- Remplir le formulaire d'inscription avec :
  - Email professionnel (`prenom@entreprise.com`)
  - Mot de passe sécurisé

---

## 🛠 Technologies

- PHP 8+
- MySQL / MariaDB
- HTML5, CSS3, JavaScript
- Chart.js (visualisation graphique)

---

## 📋 Notes

- Utiliser un environnement local type XAMPP/MAMP pour faciliter le développement.
- Sécuriser la configuration en production (`.env`, HTTPS, etc.).

---

## 🧪 Tests de Charge (Locust)

### Installation

```powershell
# Depuis la racine du projet
.\test\load\setup.ps1
```

### Activation de l'environnement

```powershell
.\test\load\venv\Scripts\Activate.ps1
```

### Lancement - Mode UI (Interface Web)

```powershell
cd test\load
locust -f locustfile.py
# Ouvrir http://localhost:8089
```

### Lancement - Mode Headless (100 utilisateurs)

```powershell
cd test\load
locust -f locustfile.py --headless -u 100 -r 10 -t 5m --html reports/report.html
```

### Configuration

Créer un fichier `test/load/.env` :

```env
LOCUST_HOST=http://localhost:8000
TEST_USER_EMAIL=test@entreprise.com
TEST_USER_PASSWORD=TestPassword123!
LOCUST_MIN_WAIT=1
LOCUST_MAX_WAIT=3
```

### Scripts Utilitaires

```powershell
# Setup complet
.\test\load\setup.ps1

# Lancer tests (mode UI)
.\test\load\run_tests.ps1 -Mode ui

# Lancer tests (headless, 200 users, 10 minutes)
.\test\load\run_tests.ps1 -Mode headless -Users 200 -Duration 10m
```

---

## Known Issues

### Endpoints Lents Identifiés

| Endpoint | Temps Moyen | Criticité |
|----------|-------------|-----------|
| `/APP/Serveur/formulaire.php` | >500ms | 🔴 Haute |
| `/APP/Serveur/reqBdd/getclassement.php` | >300ms | 🟡 Moyenne |
| `/APP/Serveur/reqBdd/getstatentreprise.php` | >250ms | 🟡 Moyenne |
| `/APP/Serveur/login.php` | >200ms | 🟡 Moyenne |

### Routes Critiques

1. **`/APP/Serveur/formulaire.php`**
   - Problème: Multiples requêtes SQL par soumission
   - Impact: Dégradation sous charge (>50 users concurrents)
   - Solution recommandée: Batch insert, transaction optimisée

2. **`/APP/Serveur/reqBdd/getclassement.php`**
   - Problème: Requête avec sous-requêtes et window functions
   - Impact: Temps de réponse variable selon volume données
   - Solution recommandée: Index sur `date_assigned`, cache Redis

3. **`/APP/Serveur/login.php`**
   - Problème: Vérification bcrypt coûteuse en CPU
   - Impact: Limitation naturelle à ~100 login/s
   - Solution recommandée: Rate limiting, session cache

### Optimisations Recommandées

#### Base de Données
- [ ] Ajouter index sur `table_score_carbone.date_assigned`
- [ ] Ajouter index sur `table_score_carbone.id_user`
- [ ] Implémenter cache Redis pour classements (TTL: 60s)
- [ ] Optimiser requêtes avec `EXPLAIN ANALYZE`

#### Application
- [ ] Implémenter pagination sur `/getclassement.php`
- [ ] Ajouter cache HTTP headers (Cache-Control, ETag)
- [ ] Compresser réponses JSON (gzip)
- [ ] Pooling connexions PDO

#### Infrastructure
- [ ] Configurer OPcache PHP
- [ ] Activer HTTP/2
- [ ] CDN pour assets statiques
- [ ] Load balancer pour scaling horizontal

#### Sécurité sous Charge
- [ ] Rate limiting par IP (nginx/Apache)
- [ ] Protection DDoS (fail2ban)
- [ ] Queue pour soumissions formulaires

---
