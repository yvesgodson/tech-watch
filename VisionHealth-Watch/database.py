"""
VisionHealth-Watch - Module de gestion de la base de données SQLite
Ce module gère le stockage persistant des articles et résumés.
"""

import sqlite3
from datetime import datetime, date
from typing import List, Dict, Optional, Tuple
import os

# Chemin de la base de données
DB_PATH = os.path.join(os.path.dirname(__file__), "visionhealth.db")


def get_connection() -> sqlite3.Connection:
    """
    Établit une connexion à la base de données SQLite.
    
    Returns:
        sqlite3.Connection: Objet de connexion à la base de données
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Permet l'accès par nom de colonne
    return conn


def init_database() -> None:
    """
    Initialise la base de données avec les tables nécessaires.
    Crée les tables si elles n'existent pas.
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Table des articles
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS articles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titre TEXT NOT NULL,
            url TEXT UNIQUE NOT NULL,
            source TEXT,
            contenu TEXT,
            resume TEXT,
            date_publication TEXT,
            date_collecte TEXT DEFAULT CURRENT_TIMESTAMP,
            date_resume TEXT,
            statut TEXT DEFAULT 'nouveau'
        )
    """)
    
    # Table des configurations de recherche
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS configurations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            theme TEXT NOT NULL,
            mots_cles TEXT,
            mots_cles_en TEXT,
            requete_booleenne TEXT,
            date_creation TEXT DEFAULT CURRENT_TIMESTAMP,
            active INTEGER DEFAULT 1
        )
    """)
    
    # Table des rapports journaliers
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS rapports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_rapport TEXT NOT NULL,
            contenu TEXT NOT NULL,
            nombre_articles INTEGER,
            date_creation TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Table de suivi des quotas API
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quotas_api (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            appels_utilises INTEGER DEFAULT 0,
            limite_jour INTEGER DEFAULT 10
        )
    """)
    
    # Index pour optimiser les recherches
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_articles_url ON articles(url)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_articles_date ON articles(date_collecte)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_quotas_date ON quotas_api(date)")
    
    conn.commit()
    conn.close()


# ============== GESTION DES ARTICLES ==============

def article_existe(url: str) -> bool:
    """
    Vérifie si un article existe déjà dans la base de données.
    
    Args:
        url: L'URL de l'article à vérifier
        
    Returns:
        bool: True si l'article existe, False sinon
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM articles WHERE url = ?", (url,))
    count = cursor.fetchone()[0]
    conn.close()
    return count > 0


def ajouter_article(titre: str, url: str, source: str = None, 
                    contenu: str = None, date_publication: str = None) -> Optional[int]:
    """
    Ajoute un nouvel article à la base de données.
    
    Args:
        titre: Titre de l'article
        url: URL de l'article (unique)
        source: Source/site de l'article
        contenu: Contenu textuel de l'article
        date_publication: Date de publication originale
        
    Returns:
        int: ID de l'article ajouté, ou None si doublon
    """
    if article_existe(url):
        return None
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO articles (titre, url, source, contenu, date_publication, statut)
            VALUES (?, ?, ?, ?, ?, 'nouveau')
        """, (titre, url, source, contenu, date_publication))
        
        article_id = cursor.lastrowid
        conn.commit()
        return article_id
    except sqlite3.IntegrityError:
        # URL en doublon
        return None
    finally:
        conn.close()


def mettre_a_jour_resume(article_id: int, resume: str) -> bool:
    """
    Met à jour le résumé d'un article.
    
    Args:
        article_id: ID de l'article
        resume: Texte du résumé généré par l'IA
        
    Returns:
        bool: True si la mise à jour a réussi
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE articles 
        SET resume = ?, date_resume = ?, statut = 'resume'
        WHERE id = ?
    """, (resume, datetime.now().isoformat(), article_id))
    
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success


def mettre_a_jour_contenu(article_id: int, contenu: str) -> bool:
    """
    Met à jour le contenu extrait d'un article.
    
    Args:
        article_id: ID de l'article
        contenu: Contenu textuel extrait
        
    Returns:
        bool: True si la mise à jour a réussi
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        UPDATE articles 
        SET contenu = ?, statut = 'extrait'
        WHERE id = ?
    """, (contenu, article_id))
    
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success


def obtenir_article(article_id: int) -> Optional[Dict]:
    """
    Récupère un article par son ID.
    
    Args:
        article_id: ID de l'article
        
    Returns:
        Dict: Données de l'article ou None
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM articles WHERE id = ?", (article_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None


def obtenir_tous_articles(limite: int = 100, statut: str = None) -> List[Dict]:
    """
    Récupère tous les articles, avec filtrage optionnel par statut.
    
    Args:
        limite: Nombre maximum d'articles à retourner
        statut: Filtre par statut ('nouveau', 'extrait', 'resume')
        
    Returns:
        List[Dict]: Liste des articles
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    if statut:
        cursor.execute("""
            SELECT * FROM articles 
            WHERE statut = ?
            ORDER BY date_collecte DESC 
            LIMIT ?
        """, (statut, limite))
    else:
        cursor.execute("""
            SELECT * FROM articles 
            ORDER BY date_collecte DESC 
            LIMIT ?
        """, (limite,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def obtenir_articles_du_jour() -> List[Dict]:
    """
    Récupère les articles collectés aujourd'hui.
    
    Returns:
        List[Dict]: Liste des articles du jour
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    aujourd_hui = date.today().isoformat()
    
    cursor.execute("""
        SELECT * FROM articles 
        WHERE date(date_collecte) = ?
        ORDER BY date_collecte DESC
    """, (aujourd_hui,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def obtenir_articles_avec_resume() -> List[Dict]:
    """
    Récupère tous les articles ayant un résumé.
    
    Returns:
        List[Dict]: Liste des articles résumés
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM articles 
        WHERE resume IS NOT NULL AND resume != ''
        ORDER BY date_resume DESC
    """)
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


def supprimer_article(article_id: int) -> bool:
    """
    Supprime un article de la base de données.
    
    Args:
        article_id: ID de l'article à supprimer
        
    Returns:
        bool: True si la suppression a réussi
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("DELETE FROM articles WHERE id = ?", (article_id,))
    success = cursor.rowcount > 0
    conn.commit()
    conn.close()
    return success


# ============== GESTION DES CONFIGURATIONS ==============

def sauvegarder_configuration(theme: str, mots_cles: str, 
                              mots_cles_en: str = None, 
                              requete_booleenne: str = None) -> int:
    """
    Sauvegarde une configuration de recherche.
    
    Args:
        theme: Thème principal de recherche
        mots_cles: Mots-clés en français
        mots_cles_en: Mots-clés traduits en anglais
        requete_booleenne: Requête booléenne générée
        
    Returns:
        int: ID de la configuration créée
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    # Désactiver les anciennes configurations
    cursor.execute("UPDATE configurations SET active = 0")
    
    # Ajouter la nouvelle configuration
    cursor.execute("""
        INSERT INTO configurations (theme, mots_cles, mots_cles_en, requete_booleenne, active)
        VALUES (?, ?, ?, ?, 1)
    """, (theme, mots_cles, mots_cles_en, requete_booleenne))
    
    config_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return config_id


def obtenir_configuration_active() -> Optional[Dict]:
    """
    Récupère la configuration de recherche active.
    
    Returns:
        Dict: Configuration active ou None
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM configurations WHERE active = 1 LIMIT 1")
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None


# ============== GESTION DES QUOTAS API ==============

def obtenir_quota_jour() -> Tuple[int, int]:
    """
    Récupère le nombre d'appels API utilisés aujourd'hui.
    
    Returns:
        Tuple[int, int]: (appels utilisés, limite journalière)
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    aujourd_hui = date.today().isoformat()
    
    cursor.execute("""
        SELECT appels_utilises, limite_jour FROM quotas_api 
        WHERE date = ?
    """, (aujourd_hui,))
    
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return (row['appels_utilises'], row['limite_jour'])
    return (0, 10)  # Valeur par défaut


def incrementer_quota() -> bool:
    """
    Incrémente le compteur d'appels API pour aujourd'hui.
    
    Returns:
        bool: True si le quota n'est pas dépassé, False sinon
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    aujourd_hui = date.today().isoformat()
    utilises, limite = obtenir_quota_jour()
    
    if utilises >= limite:
        conn.close()
        return False
    
    # Vérifier si une entrée existe pour aujourd'hui
    cursor.execute("SELECT id FROM quotas_api WHERE date = ?", (aujourd_hui,))
    row = cursor.fetchone()
    
    if row:
        cursor.execute("""
            UPDATE quotas_api 
            SET appels_utilises = appels_utilises + 1
            WHERE date = ?
        """, (aujourd_hui,))
    else:
        cursor.execute("""
            INSERT INTO quotas_api (date, appels_utilises, limite_jour)
            VALUES (?, 1, 10)
        """, (aujourd_hui,))
    
    conn.commit()
    conn.close()
    return True


def verifier_quota_disponible() -> bool:
    """
    Vérifie si le quota API journalier permet encore des appels.
    
    Returns:
        bool: True si des appels sont encore possibles
    """
    utilises, limite = obtenir_quota_jour()
    return utilises < limite


# ============== GESTION DES RAPPORTS ==============

def sauvegarder_rapport(contenu: str, nombre_articles: int) -> int:
    """
    Sauvegarde un rapport journalier.
    
    Args:
        contenu: Contenu du rapport
        nombre_articles: Nombre d'articles inclus
        
    Returns:
        int: ID du rapport créé
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    aujourd_hui = date.today().isoformat()
    
    cursor.execute("""
        INSERT INTO rapports (date_rapport, contenu, nombre_articles)
        VALUES (?, ?, ?)
    """, (aujourd_hui, contenu, nombre_articles))
    
    rapport_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return rapport_id


def obtenir_rapport_du_jour() -> Optional[Dict]:
    """
    Récupère le rapport du jour s'il existe.
    
    Returns:
        Dict: Rapport du jour ou None
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    aujourd_hui = date.today().isoformat()
    
    cursor.execute("""
        SELECT * FROM rapports 
        WHERE date_rapport = ?
        ORDER BY date_creation DESC 
        LIMIT 1
    """, (aujourd_hui,))
    
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return dict(row)
    return None


def obtenir_historique_rapports(limite: int = 30) -> List[Dict]:
    """
    Récupère l'historique des rapports.
    
    Args:
        limite: Nombre maximum de rapports à retourner
        
    Returns:
        List[Dict]: Liste des rapports
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM rapports 
        ORDER BY date_rapport DESC 
        LIMIT ?
    """, (limite,))
    
    rows = cursor.fetchall()
    conn.close()
    return [dict(row) for row in rows]


# Initialiser la base de données au premier import
init_database()
