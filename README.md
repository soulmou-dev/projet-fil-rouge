# Pipeline ETL – [Nom de votre projet]

Pipeline automatisé en Python permettant d'extraire des données depuis une API REST, de les nettoyer/transformer avec Pandas et de les charger dans une base de données MariaDB.

## Architecture du projet

```text
projet-fil-rouge/
├── data/               # Données brutes ou fichiers intermédiaires
├── sql/                # Scripts de création de base et de tables (schema.sql)
├── src/                # Code source du pipeline (extract, transform, load)
├── main.py             # Point d'entrée principal
├── .env.example        # Modèle des variables d'environnement
├── requirements.txt    # Dépendances Python
└── README.md
```

## Prérequis

* **Python 3.10+**
* **MariaDB** (ou MySQL) installé et démarré en local

## Installation

1. **Cloner le dépôt et accéder au dossier :**
   ```bash
   git clone https://github.com<votre-utilisateur>/<nom-du-depot>.git
   cd <nom-du-depot>
   ```

2. **Créer et activer l'environnement virtuel :**
   * *Windows (PowerShell) :*
     ```powershell
     py -m venv .venv
     .\.venv\Scripts\Activate.ps1
     ```
   * *macOS / Linux :*
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Installer les dépendances :**
   ```bash
   pip install -r requirements.txt
   ```

## Configuration

1. **Base de données :** Exécuter le script SQL pour créer la base et les tables nécessaires :
   ```bash
   mysql -u root -p < sql/schema.sql
   ```

2. **Variables d'environnement :** Dupliquer le fichier `.env.example` en `.env` à la racine du projet et renseigner vos accès :
   ```env
   DB_HOST=localhost
   DB_PORT=3306
   DB_USER=votre_utilisateur
   DB_PASSWORD=votre_mot_de_passe
   DB_NAME=nom_de_la_base
   API_KEY=votre_cle_api
   ```

## Utilisation

Lancer l'exécution complète du pipeline ETL :

```bash
python main.py
```

## Technologies utilisées

* **Python** (Pandas, NumPy, Requests)
* **SQLAlchemy & PyMySQL** (ORM et connexion MariaDB)
* **MariaDB** (stockage relationnel)
