# VisionHealth-Watch 🔬

## Veille Technologique Automatisée - Vision par Ordinateur en Santé

Application Python complète pour automatiser la veille technologique sur la vision par ordinateur appliquée à la santé, de la collecte RSS à la synthèse par IA.

![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)
![Gemini](https://img.shields.io/badge/Gemini-1.5-green.svg)

---

## 📋 Fonctionnalités

### 🔍 Pipeline de Recherche
- **Moteur de Traduction/Expansion** : Traduit les thèmes FR→EN, génère des synonymes et termes techniques, produit des requêtes booléennes optimisées
- **Collecteur RSS** : Lecture des flux Google Alerts avec extraction des métadonnées
- **Module Bohrium AI** : Intégration pour récupérer des insights supplémentaires

### 🤖 Traitement par l'IA (Gemini)
- Génération de résumés structurés (250-500 mots)
- Format : Problématique, Méthodologie, Résultats, Source
- Quota journalier : 10 articles maximum
- Rapport de synthèse global pour NotebookLM

### 🖥️ Interface Utilisateur (Streamlit)
- **Dashboard** : Vue d'ensemble avec métriques et cartes d'articles
- **Configuration** : Édition du thème, mots-clés, flux RSS
- **Collecte** : Traitement automatique ou manuel des articles
- **Rapport** : Génération de synthèses journalières
- **Export** : Téléchargement en .txt, .md, .csv

---

## 🚀 Installation

### Prérequis
- Python 3.9 ou supérieur
- pip (gestionnaire de paquets Python)

### Étapes d'installation

1. **Cloner ou télécharger le projet**
```bash
cd C:\VisionHealth-Watch
```

2. **Créer un environnement virtuel** (recommandé)
```bash
python -m venv venv
.\venv\Scripts\activate  # Windows
# ou
source venv/bin/activate  # Linux/Mac
```

3. **Installer les dépendances**
```bash
pip install -r requirements.txt
```

4. **Configurer les variables d'environnement**
   - Le fichier `.env` est déjà créé avec la clé API
   - Modifiez-le si nécessaire

5. **Lancer l'application**
```bash
streamlit run app.py
```

L'application s'ouvrira automatiquement dans votre navigateur à l'adresse `http://localhost:8501`

---

## 📁 Structure du Projet

```
VisionHealth-Watch/
├── app.py              # Application Streamlit principale
├── database.py         # Module de gestion SQLite
├── utils.py            # Fonctions utilitaires (RSS, IA, extraction)
├── .env                # Variables d'environnement (clé API)
├── requirements.txt    # Dépendances Python
├── README.md           # Documentation
├── .gitignore          # Fichiers à ignorer par Git
└── visionhealth.db     # Base de données SQLite (créée automatiquement)
```

---

## 📖 Guide d'Utilisation

### 1. Configuration Initiale

1. Accédez à la page **⚙️ Configuration**
2. Définissez votre **thème de recherche** (ex: "Vision par ordinateur")
3. Ajoutez des **mots-clés supplémentaires**
4. Cliquez sur **"Générer la requête booléenne"**
5. Utilisez le lien pour créer une **Alerte Google**
6. Ajoutez l'URL du **flux RSS** de l'alerte

### 2. Collecte d'Articles

1. Accédez à la page **📥 Collecte**
2. Cliquez sur **"Lancer la collecte"** pour récupérer les articles
3. Utilisez le **traitement en lot** pour :
   - Extraire les contenus web
   - Générer les résumés IA

### 3. Génération de Rapport

1. Accédez à la page **📊 Rapport**
2. Sélectionnez le nombre d'articles à inclure
3. Cliquez sur **"Générer le rapport de synthèse"**
4. Téléchargez le rapport au format souhaité

### 4. Export des Données

1. Accédez à la page **📤 Export**
2. Téléchargez :
   - Tous les résumés (.txt ou .md)
   - La base de données complète (.csv)
   - Des articles individuels

---

## ⚙️ Configuration Avancée

### Variables d'Environnement (.env)

```env
# Clé API Google Gemini
GEMINI_API_KEY=votre_clé_api

# Limites
MAX_ARTICLES_PER_DAY=10
SUMMARY_MIN_WORDS=250
SUMMARY_MAX_WORDS=500
```

### Personnalisation des Termes Techniques

Modifiez le dictionnaire `DICTIONNAIRE_TECHNIQUE` dans `utils.py` pour ajouter vos propres termes et synonymes.

---

## 🔒 Sécurité

- ✅ La clé API n'est jamais codée en dur dans le code
- ✅ Utilisation de `os.getenv()` pour les secrets
- ✅ Gestion des erreurs réseau et rate limiting
- ✅ Fichier `.gitignore` configuré pour protéger `.env`

---

## 🐛 Dépannage

### Erreur "Module not found"
```bash
pip install -r requirements.txt
```

### Erreur API Gemini
- Vérifiez que la clé API est correcte dans `.env`
- Vérifiez votre quota API sur Google AI Studio

### Erreur d'extraction web
- Certains sites bloquent l'extraction automatique
- L'application utilise 3 méthodes de fallback

### Base de données corrompue
- Supprimez `visionhealth.db`
- Relancez l'application (la base sera recréée)

---

## 📊 Limitations

- **Quota API** : 10 résumés par jour (configurable)
- **Extraction web** : Certains sites peuvent bloquer l'accès
- **Flux RSS** : Nécessite des alertes Google configurées manuellement

---

## 🔄 Mises à jour futures

- [ ] Support multi-utilisateurs
- [ ] Planification automatique des collectes
- [ ] Export vers Notion/Google Docs
- [ ] Dashboard analytics avancé
- [ ] Mode hors-ligne

---

## 📜 Licence

Ce projet est fourni à des fins éducatives et de recherche.

---

## 👨‍💻 Auteur

Développé avec ❤️ pour la veille technologique en santé.

---

## 🆘 Support

Pour toute question ou suggestion, consultez la documentation ou créez une issue.
