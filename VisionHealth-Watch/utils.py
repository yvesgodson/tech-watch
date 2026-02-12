"""
VisionHealth-Watch - Module utilitaire
Ce module contient les fonctions de traitement: traduction, RSS, extraction web, et IA.
"""

import os
import re
import time
import logging
from typing import List, Dict, Optional, Tuple
from datetime import datetime
from dotenv import load_dotenv

import feedparser
import requests
from bs4 import BeautifulSoup

# Chargement des variables d'environnement
load_dotenv()

# Configuration du logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Constantes de configuration
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
MAX_ARTICLES_PER_DAY = int(os.getenv("MAX_ARTICLES_PER_DAY", 10))
SUMMARY_MIN_WORDS = int(os.getenv("SUMMARY_MIN_WORDS", 250))
SUMMARY_MAX_WORDS = int(os.getenv("SUMMARY_MAX_WORDS", 500))




# ============== MODULE DE TRADUCTION ET EXPANSION ==============

# Dictionnaire de termes techniques pour la vision par ordinateur en santé
DICTIONNAIRE_TECHNIQUE = {
    "vision par ordinateur": [
        "computer vision", "machine vision", "image analysis",
        "visual computing", "image processing"
    ],
    "santé": [
        "healthcare", "health", "medical", "clinical",
        "biomedical", "medicine"
    ],
    "imagerie médicale": [
        "medical imaging", "diagnostic imaging", "radiology",
        "CT scan", "MRI", "X-ray", "ultrasound"
    ],
    "intelligence artificielle": [
        "artificial intelligence", "AI", "machine learning", "ML",
        "deep learning", "neural networks"
    ],
    "diagnostic": [
        "diagnosis", "diagnostic", "detection", "screening",
        "prognosis", "classification"
    ],
    "segmentation": [
        "segmentation", "image segmentation", "semantic segmentation",
        "instance segmentation", "region detection"
    ],
    "détection": [
        "detection", "object detection", "anomaly detection",
        "lesion detection", "tumor detection"
    ],
    "apprentissage profond": [
        "deep learning", "CNN", "convolutional neural network",
        "transformer", "U-Net", "ResNet"
    ],
    "radiologie": [
        "radiology", "radiomics", "radiological", "radiologist"
    ],
    "pathologie": [
        "pathology", "histopathology", "digital pathology",
        "cytology", "biopsy"
    ],
    "ophtalmologie": [
        "ophthalmology", "retinal imaging", "fundus", "OCT",
        "eye disease", "diabetic retinopathy", "glaucoma"
    ],
    "dermatologie": [
        "dermatology", "skin lesion", "melanoma", "skin cancer",
        "dermoscopy"
    ],
    "oncologie": [
        "oncology", "cancer", "tumor", "carcinoma", "malignant"
    ]
}


def traduire_theme(theme: str) -> str:
    """
    Traduit un thème du français vers l'anglais en utilisant le dictionnaire technique.
    
    Args:
        theme: Thème en français
        
    Returns:
        str: Thème traduit en anglais
    """
    theme_lower = theme.lower()
    
    # Recherche directe dans le dictionnaire
    for fr_term, en_terms in DICTIONNAIRE_TECHNIQUE.items():
        if fr_term in theme_lower:
            return en_terms[0]
    
    # Tentative de traduction via API gratuite (fallback)
    try:
        from deep_translator import GoogleTranslator
        translator = GoogleTranslator(source='fr', target='en')
        return translator.translate(theme)
    except Exception as e:
        logger.warning(f"Erreur de traduction: {e}")
        return theme


def generer_synonymes(terme: str) -> List[str]:
    """
    Génère des synonymes et termes techniques associés à un terme.
    
    Args:
        terme: Terme de recherche
        
    Returns:
        List[str]: Liste de synonymes et termes associés
    """
    synonymes = [terme]
    terme_lower = terme.lower()
    
    # Recherche dans le dictionnaire technique
    for fr_term, en_terms in DICTIONNAIRE_TECHNIQUE.items():
        if terme_lower in fr_term or fr_term in terme_lower:
            synonymes.extend(en_terms)
        # Vérifier aussi les termes anglais
        for en_term in en_terms:
            if terme_lower in en_term.lower() or en_term.lower() in terme_lower:
                synonymes.extend(en_terms)
                break
    
    # Supprimer les doublons tout en préservant l'ordre
    seen = set()
    unique_synonymes = []
    for s in synonymes:
        if s.lower() not in seen:
            seen.add(s.lower())
            unique_synonymes.append(s)
    
    return unique_synonymes


def generer_requete_booleenne(theme: str, mots_cles: List[str] = None) -> str:
    """
    Génère une requête booléenne optimisée pour la recherche.
    
    Args:
        theme: Thème principal
        mots_cles: Liste de mots-clés additionnels
        
    Returns:
        str: Requête booléenne formatée
    """
    # Traduire et étendre le thème
    theme_en = traduire_theme(theme)
    termes_theme = generer_synonymes(theme_en)
    
    # Construire les groupes de termes
    groupes = []
    
    # Groupe du thème principal
    if len(termes_theme) > 1:
        groupe_theme = "(" + " OR ".join([f'"{t}"' for t in termes_theme[:5]]) + ")"
    else:
        groupe_theme = f'"{termes_theme[0]}"'
    groupes.append(groupe_theme)
    
    # Ajouter les mots-clés supplémentaires
    if mots_cles:
        for mot in mots_cles:
            synonymes_mot = generer_synonymes(mot)
            if len(synonymes_mot) > 1:
                groupe_mot = "(" + " OR ".join([f'"{s}"' for s in synonymes_mot[:3]]) + ")"
            else:
                groupe_mot = f'"{synonymes_mot[0]}"'
            groupes.append(groupe_mot)
    
    # Combiner avec AND
    requete = " AND ".join(groupes)
    
    return requete


def obtenir_termes_recherche(theme: str) -> Dict[str, any]:
    """
    Génère un ensemble complet de termes de recherche à partir d'un thème.
    
    Args:
        theme: Thème de recherche en français
        
    Returns:
        Dict: Dictionnaire contenant thème traduit, synonymes, et requête booléenne
    """
    theme_en = traduire_theme(theme)
    synonymes = generer_synonymes(theme_en)
    
    # Termes de santé par défaut
    termes_sante = ["healthcare", "medical", "clinical", "health"]
    
    # Construire la requête complète
    requete = generer_requete_booleenne(theme, ["santé", "diagnostic"])
    
    return {
        "theme_original": theme,
        "theme_traduit": theme_en,
        "synonymes": synonymes,
        "termes_sante": termes_sante,
        "requete_booleenne": requete
    }


# ============== COLLECTEUR RSS ==============

def parser_flux_rss(url_flux: str) -> List[Dict]:
    """
    Parse un flux RSS et extrait les métadonnées des articles.
    
    Args:
        url_flux: URL du flux RSS (Google Alerts ou autre)
        
    Returns:
        List[Dict]: Liste des articles avec titre, lien, date
    """
    articles = []
    
    try:
        feed = feedparser.parse(url_flux)
        
        if feed.bozo and feed.bozo_exception:
            logger.warning(f"Erreur de parsing RSS: {feed.bozo_exception}")
        
        for entry in feed.entries:
            # Extraire l'URL réelle si c'est une redirection Google
            lien_brut = entry.get("link", "")
            lien_reel = extraire_url_reelle(lien_brut)
            
            article = {
                "titre": entry.get("title", "Sans titre"),
                "lien": lien_reel,
                "date_publication": None,
                "source": feed.feed.get("title", "Source inconnue"),
                "description": entry.get("summary", "")
            }
            
            # Extraction de la date
            if hasattr(entry, "published_parsed") and entry.published_parsed:
                article["date_publication"] = datetime(*entry.published_parsed[:6]).isoformat()
            elif hasattr(entry, "updated_parsed") and entry.updated_parsed:
                article["date_publication"] = datetime(*entry.updated_parsed[:6]).isoformat()
            
            # Nettoyer le titre (enlever les balises HTML)
            article["titre"] = nettoyer_html(article["titre"])
            article["description"] = nettoyer_html(article["description"])
            
            articles.append(article)
        
        logger.info(f"Flux RSS parsé: {len(articles)} articles trouvés")
        
    except Exception as e:
        logger.error(f"Erreur lors du parsing RSS: {e}")
    
    return articles


def collecter_flux_multiples(urls_flux: List[str]) -> List[Dict]:
    """
    Collecte les articles de plusieurs flux RSS.
    
    Args:
        urls_flux: Liste d'URLs de flux RSS
        
    Returns:
        List[Dict]: Liste consolidée de tous les articles
    """
    tous_articles = []
    urls_vues = set()
    
    for url in urls_flux:
        articles = parser_flux_rss(url)
        for article in articles:
            # Éviter les doublons basés sur l'URL
            if article["lien"] and article["lien"] not in urls_vues:
                urls_vues.add(article["lien"])
                tous_articles.append(article)
    
    # Trier par date de publication (plus récent en premier)
    tous_articles.sort(
        key=lambda x: x.get("date_publication") or "",
        reverse=True
    )
    
    return tous_articles


# ============== EXTRACTION DE CONTENU WEB ==============

def nettoyer_html(texte: str) -> str:
    """
    Nettoie le texte des balises HTML.
    
    Args:
        texte: Texte potentiellement contenant du HTML
        
    Returns:
        str: Texte nettoyé
    """
    if not texte:
        return ""
    
    soup = BeautifulSoup(texte, "html.parser")
    return soup.get_text(separator=" ", strip=True)


def extraire_url_reelle(url: str) -> str:
    """
    Extrait l'URL réelle depuis une URL de redirection Google.
    Les liens Google Alerts sont au format: google.com/url?...&url=URL_REELLE&...
    
    Args:
        url: URL potentiellement de redirection Google
        
    Returns:
        str: URL réelle extraite ou URL originale si pas de redirection
    """
    from urllib.parse import urlparse, parse_qs, unquote
    
    try:
        # Vérifier si c'est une URL de redirection Google
        if 'google.com/url' in url:
            parsed = urlparse(url)
            params = parse_qs(parsed.query)
            
            # L'URL réelle est dans le paramètre 'url'
            if 'url' in params:
                url_reelle = unquote(params['url'][0])
                logger.info(f"URL réelle extraite: {url_reelle}")
                return url_reelle
        
        return url
        
    except Exception as e:
        logger.warning(f"Erreur extraction URL réelle: {e}")
        return url


def extraire_contenu_article(url: str) -> Optional[str]:
    """
    Extrait le contenu textuel propre d'un article web.
    Utilise trafilatura en priorité, avec fallback sur newspaper3k puis BeautifulSoup.
    
    Args:
        url: URL de l'article
        
    Returns:
        str: Contenu textuel de l'article ou None
    """
    contenu = None
    
    # Extraire l'URL réelle si c'est une redirection Google
    url = extraire_url_reelle(url)
    
    # Headers communs pour éviter le blocage
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
        "Accept-Language": "fr-FR,fr;q=0.9,en-US;q=0.8,en;q=0.7",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }
    
    # Méthode 1: trafilatura (généralement plus fiable)
    try:
        import trafilatura
        from trafilatura.settings import use_config
        
        # Configuration personnalisée pour trafilatura
        config = use_config()
        config.set("DEFAULT", "EXTRACTION_TIMEOUT", "30")
        
        downloaded = trafilatura.fetch_url(url)
        if downloaded:
            contenu = trafilatura.extract(
                downloaded,
                include_comments=False,
                include_tables=True,
                no_fallback=False,
                favor_precision=False,
                config=config
            )
            
            if contenu and len(contenu) > 200:
                logger.info(f"Contenu extrait via trafilatura: {len(contenu)} caractères")
                return contenu
                
    except ImportError:
        logger.warning("trafilatura non installé, passage au fallback")
    except Exception as e:
        logger.warning(f"Erreur trafilatura: {e}")
    
    # Méthode 2: newspaper3k (fallback)
    try:
        from newspaper import Article, Config
        
        # Configuration de newspaper3k
        config = Config()
        config.browser_user_agent = headers["User-Agent"]
        config.request_timeout = 15
        config.fetch_images = False
        config.memoize_articles = False
        
        article = Article(url, config=config)
        article.download()
        article.parse()
        
        contenu = article.text
        
        if contenu and len(contenu) > 200:
            logger.info(f"Contenu extrait via newspaper3k: {len(contenu)} caractères")
            return contenu
            
    except ImportError:
        logger.warning("newspaper3k non installé, passage au fallback")
    except Exception as e:
        logger.warning(f"Erreur newspaper3k: {e}")
    
    # Méthode 3: BeautifulSoup simple (dernier recours)
    try:
        response = requests.get(url, headers=headers, timeout=15, allow_redirects=True)
        response.raise_for_status()
        
        # Détecter l'encodage
        response.encoding = response.apparent_encoding or 'utf-8'
        
        soup = BeautifulSoup(response.text, "html.parser")
        
        # Supprimer les éléments non pertinents
        for element in soup(["script", "style", "nav", "header", "footer", "aside", 
                            "noscript", "iframe", "form", "button", "input", "meta", "link"]):
            element.decompose()
        
        # Supprimer les commentaires HTML
        for comment in soup.find_all(string=lambda text: isinstance(text, str) and text.strip().startswith('<!--')):
            comment.extract()
        
        # Chercher le contenu principal dans l'ordre de priorité
        main_content = None
        for selector in ["article", "main", "[role='main']", ".article-content", 
                        ".post-content", ".entry-content", "#content", ".content", "body"]:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        if main_content:
            # Extraire les paragraphes
            paragraphs = main_content.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li'])
            if paragraphs:
                contenu = "\n\n".join([p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)])
            else:
                contenu = main_content.get_text(separator="\n", strip=True)
            
            # Nettoyer les lignes vides multiples
            contenu = re.sub(r'\n\s*\n+', '\n\n', contenu)
            contenu = contenu.strip()
            
            if len(contenu) > 200:
                logger.info(f"Contenu extrait via BeautifulSoup: {len(contenu)} caractères")
                return contenu
                
    except requests.exceptions.Timeout:
        logger.warning(f"Timeout lors de l'accès à {url}")
    except requests.exceptions.RequestException as e:
        logger.warning(f"Erreur réseau: {e}")
    except Exception as e:
        logger.warning(f"Erreur BeautifulSoup: {e}")
    
    # Si tout échoue, retourner None avec un message explicite
    logger.error(f"Échec de l'extraction pour: {url}")
    return contenu


# ============== INTÉGRATION GOOGLE GEMINI ==============

# Modèle Gemini global (initialisé une seule fois)
_gemini_model = None

def initialiser_gemini():
    """
    Initialise le modèle Google Gemini.
    
    Returns:
        GenerativeModel: Modèle Gemini configuré
    """
    global _gemini_model
    
    if not GEMINI_API_KEY:
        raise ValueError("Clé API Gemini non configurée. Vérifiez le fichier .env")
    
    if _gemini_model is not None:
        return _gemini_model
    
    try:
        import google.generativeai as genai
        
        # Configuration avec timeout étendu (1800s = 30 minutes)
        genai.configure(
            api_key=GEMINI_API_KEY,
            transport="rest"  # Utiliser REST au lieu de gRPC pour éviter les problèmes DNS
        )
        
        _gemini_model = genai.GenerativeModel(
            model_name="gemini-2.5-flash-lite",
            generation_config={
                "temperature": 0.7,
                "top_p": 0.95,
                "top_k": 40,
                "max_output_tokens": 2048,
            }
        )
        
        logger.info("Modèle Gemini 2.5 Flash Lite initialisé avec succès (transport REST)")
        return _gemini_model
            
    except Exception as e:
        logger.error(f"Erreur d'initialisation Gemini: {e}")
        raise


def _appeler_gemini(prompt: str, max_tokens: int = 2048, timeout: int = 1800) -> Optional[str]:
    """
    Appelle l'API Gemini avec timeout configurable.
    
    Args:
        prompt: Le prompt à envoyer
        max_tokens: Nombre maximum de tokens en sortie
        timeout: Timeout en secondes (défaut: 1800s = 30 min)
        
    Returns:
        str: Réponse générée ou None
    """
    try:
        import google.generativeai as genai
        
        model = initialiser_gemini()
        
        # Mettre à jour max_output_tokens si différent
        if max_tokens != 2048:
            model = genai.GenerativeModel(
                model_name="gemini-2.5-flash-lite",
                generation_config={
                    "temperature": 0.7,
                    "top_p": 0.95,
                    "top_k": 40,
                    "max_output_tokens": max_tokens,
                }
            )
        
        # Appel avec timeout configurable
        response = model.generate_content(
            prompt,
            request_options={"timeout": timeout}
        )
        
        if response and response.text:
            return response.text.strip()
        
        return None
        
    except Exception as e:
        logger.error(f"Erreur appel Gemini: {e}")
        raise


def generer_resume_article(contenu: str, titre: str = "", source: str = "") -> Optional[str]:
    """
    Génère un résumé structuré d'un article via l'API Gemini.
    
    Args:
        contenu: Contenu textuel de l'article
        titre: Titre de l'article
        source: Source de l'article
        
    Returns:
        str: Résumé structuré (250-500 mots)
    """
    if not contenu or len(contenu) < 100:
        return None
    
    try:
        # Tronquer le contenu si trop long (limite de tokens)
        contenu_tronque = contenu[:15000] if len(contenu) > 15000 else contenu
        
        prompt = f"""Tu es un expert en veille technologique spécialisé dans la vision par ordinateur appliquée à la santé.

Analyse l'article suivant et produis un résumé structuré en français de 250 à 500 mots.

TITRE: {titre}
SOURCE: {source}

CONTENU DE L'ARTICLE:
{contenu_tronque}

---

Produis un résumé structuré avec les sections suivantes:

## Problématique
Décris le problème ou défi médical/technologique abordé.

## Méthodologie
Explique les méthodes, techniques et technologies utilisées (algorithmes d'IA, types de données, etc.).

## Résultats Clés
Présente les principales conclusions, performances ou découvertes.

## Implications pour la Santé
Décris l'impact potentiel sur la pratique médicale ou les soins aux patients.

## Source
{source} - {titre}

---

Important: Le résumé doit être informatif, précis et accessible à un professionnel de santé ou de la technologie."""

        resume = _appeler_gemini(prompt, max_tokens=2048)
        
        if resume:
            logger.info(f"Résumé généré: {len(resume.split())} mots")
            return resume
        
        return None
        
    except Exception as e:
        logger.error(f"Erreur de génération de résumé: {e}")
        return None


def generer_rapport_synthese(resumes: List[Dict]) -> Optional[str]:
    """
    Génère un rapport de synthèse global à partir de plusieurs résumés.
    Format optimisé pour NotebookLM.
    
    Args:
        resumes: Liste de dictionnaires contenant les résumés et métadonnées
        
    Returns:
        str: Rapport de synthèse structuré
    """
    if not resumes:
        return None
    
    try:
        # Construire le contexte des résumés
        contexte_resumes = ""
        for i, r in enumerate(resumes, 1):
            contexte_resumes += f"""
### Article {i}: {r.get('titre', 'Sans titre')}
Source: {r.get('source', 'Non spécifiée')}
Date: {r.get('date_publication', 'Non spécifiée')}

{r.get('resume', 'Résumé non disponible')}

---
"""
        
        prompt = f"""Tu es un expert en veille technologique spécialisé dans la vision par ordinateur appliquée à la santé.

À partir des {len(resumes)} résumés d'articles ci-dessous, produis un rapport de synthèse global structuré et professionnel.

Ce rapport sera utilisé dans NotebookLM pour créer une base de connaissances sur les avancées en vision par ordinateur dans le domaine de la santé.

RÉSUMÉS DES ARTICLES:
{contexte_resumes}

---

Produis un RAPPORT DE SYNTHÈSE avec la structure suivante:

# Rapport de Veille Technologique - Vision par Ordinateur en Santé
**Date du rapport:** {datetime.now().strftime('%d/%m/%Y')}
**Nombre d'articles analysés:** {len(resumes)}

## Résumé Exécutif
Un paragraphe synthétisant les principales tendances et découvertes de cette période.

## Thématiques Principales
Liste les grands thèmes abordés dans les articles avec une brève description de chacun.

## Technologies et Méthodes Clés
Identifie les technologies d'IA, algorithmes et méthodologies mentionnés.

## Applications Médicales
Décris les domaines médicaux concernés et les applications pratiques.

## Tendances Émergentes
Identifie les patterns et directions futures qui se dégagent des articles.

## Points d'Attention
Signale les limites, défis ou préoccupations mentionnés.

## Recommandations
Suggestions pour le suivi et l'approfondissement de certains sujets.

## Bibliographie
Liste des sources analysées.

---

Le rapport doit être professionnel, informatif et facilement exploitable pour la veille stratégique."""

        rapport = _appeler_gemini(prompt, max_tokens=4096)
        
        if rapport:
            logger.info(f"Rapport de synthèse généré: {len(rapport.split())} mots")
            return rapport
        
        return None
        
    except Exception as e:
        logger.error(f"Erreur de génération du rapport: {e}")
        return None


# ============== FONCTIONS UTILITAIRES ==============

def valider_url(url: str) -> bool:
    """
    Valide qu'une URL est correctement formatée.
    
    Args:
        url: URL à valider
        
    Returns:
        bool: True si l'URL est valide
    """
    pattern = re.compile(
        r'^https?://'
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+[A-Z]{2,6}\.?|'
        r'localhost|'
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'
        r'(?::\d+)?'
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)
    return bool(pattern.match(url))


def formater_date(date_str: str) -> str:
    """
    Formate une date ISO en format lisible français.
    
    Args:
        date_str: Date au format ISO
        
    Returns:
        str: Date formatée
    """
    if not date_str:
        return "Date inconnue"
    
    try:
        dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
        return dt.strftime('%d/%m/%Y à %H:%M')
    except:
        return date_str


def compter_mots(texte: str) -> int:
    """
    Compte le nombre de mots dans un texte.
    
    Args:
        texte: Texte à analyser
        
    Returns:
        int: Nombre de mots
    """
    if not texte:
        return 0
    return len(texte.split())


def tronquer_texte(texte: str, longueur_max: int = 200) -> str:
    """
    Tronque un texte à une longueur maximale.
    
    Args:
        texte: Texte à tronquer
        longueur_max: Longueur maximale en caractères
        
    Returns:
        str: Texte tronqué avec ellipse si nécessaire
    """
    if not texte:
        return ""
    if len(texte) <= longueur_max:
        return texte
    return texte[:longueur_max-3] + "..."


def analyser_occurrences_mots_cles(texte: str, mots_cles: List[str]) -> Dict[str, int]:
    """
    Analyse le nombre d'occurrences de chaque mot-clé dans un texte.
    
    Args:
        texte: Texte à analyser (contenu de l'article)
        mots_cles: Liste des mots-clés à rechercher
        
    Returns:
        Dict[str, int]: Dictionnaire {mot_clé: nombre_occurrences}
    """
    if not texte or not mots_cles:
        return {}
    
    texte_lower = texte.lower()
    occurrences = {}
    
    for mot in mots_cles:
        if mot and mot.strip():
            mot_clean = mot.strip().lower()
            # Compter les occurrences (recherche insensible à la casse)
            count = texte_lower.count(mot_clean)
            if count > 0:
                occurrences[mot] = count
    
    # Trier par nombre d'occurrences décroissant
    occurrences_triees = dict(sorted(occurrences.items(), key=lambda x: x[1], reverse=True))
    
    return occurrences_triees


def analyser_article_complet(texte: str, mots_cles: List[str]) -> Dict[str, any]:
    """
    Analyse complète d'un article avec statistiques sur les mots-clés.
    
    Args:
        texte: Texte de l'article
        mots_cles: Liste des mots-clés configurés
        
    Returns:
        Dict: Statistiques détaillées de l'article
    """
    if not texte:
        return {
            "occurrences": {},
            "total_occurrences": 0,
            "mots_trouves": 0,
            "mots_total": len(mots_cles) if mots_cles else 0,
            "score_pertinence": 0,
            "densite_mots_cles": 0
        }
    
    occurrences = analyser_occurrences_mots_cles(texte, mots_cles)
    total_occurrences = sum(occurrences.values())
    mots_trouves = len(occurrences)
    mots_total = len(mots_cles) if mots_cles else 0
    
    # Calcul du score de pertinence (0-100)
    if mots_total > 0:
        score_pertinence = min(100, int((mots_trouves / mots_total) * 100 + (total_occurrences / 10)))
    else:
        score_pertinence = 0
    
    # Densité des mots-clés (occurrences pour 1000 mots)
    nb_mots_texte = compter_mots(texte)
    if nb_mots_texte > 0:
        densite = (total_occurrences / nb_mots_texte) * 1000
    else:
        densite = 0
    
    return {
        "occurrences": occurrences,
        "total_occurrences": total_occurrences,
        "mots_trouves": mots_trouves,
        "mots_total": mots_total,
        "score_pertinence": score_pertinence,
        "densite_mots_cles": round(densite, 2)
    }


# ============== FLUX RSS D'EXEMPLE POUR GOOGLE ALERTS ==============

FLUX_RSS_DEFAUT = [
    # Ces URLs sont des exemples - l'utilisateur doit configurer ses propres alertes Google
    # Format Google Alerts RSS: https://www.google.com/alerts/feeds/ID/ID
]

def generer_url_google_alerts(requete: str) -> str:
    """
    Génère une suggestion d'URL pour créer une alerte Google.
    
    Args:
        requete: Requête de recherche
        
    Returns:
        str: URL pour créer l'alerte Google
    """
    import urllib.parse
    requete_encodee = urllib.parse.quote(requete)
    return f"https://www.google.com/alerts?q={requete_encodee}"
