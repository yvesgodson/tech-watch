"""
VisionHealth-Watch - Application Streamlit principale
Dashboard interactif pour la veille technologique sur la vision par ordinateur en santé.
"""

import streamlit as st
import os
import re
from datetime import datetime, date
from typing import List, Dict
import time

# Import des modules locaux
from database import (
    init_database,
    ajouter_article,
    obtenir_article,
    obtenir_tous_articles,
    obtenir_articles_du_jour,
    obtenir_articles_avec_resume,
    mettre_a_jour_contenu,
    mettre_a_jour_resume,
    supprimer_article,
    sauvegarder_configuration,
    obtenir_configuration_active,
    obtenir_quota_jour,
    incrementer_quota,
    verifier_quota_disponible,
    sauvegarder_rapport,
    obtenir_rapport_du_jour,
    obtenir_historique_rapports,
    article_existe
)

from utils import (
    obtenir_termes_recherche,
    generer_requete_booleenne,
    parser_flux_rss,
    collecter_flux_multiples,
    extraire_contenu_article,
    generer_resume_article,
    generer_rapport_synthese,
    generer_url_google_alerts,
    formater_date,
    compter_mots,
    tronquer_texte,
    valider_url,
    analyser_occurrences_mots_cles,
    analyser_article_complet
)

# ============== CONFIGURATION DE LA PAGE ==============

st.set_page_config(
    page_title="VisionHealth-Watch",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personnalisé pour améliorer l'apparence
st.markdown("""
<style>
    /* Style général */
    .main {
        padding: 1rem;
    }
    
    /* Cartes d'articles */
    .article-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        color: white;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
    }
    
    .article-card-light {
        background: #f8f9fa;
        border-radius: 10px;
        padding: 1.5rem;
        margin: 1rem 0;
        border-left: 4px solid #667eea;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
    }
    
    /* Badges de statut */
    .status-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: bold;
    }
    
    .status-nouveau { background-color: #17a2b8; color: white; }
    .status-extrait { background-color: #ffc107; color: black; }
    .status-resume { background-color: #28a745; color: white; }
    
    /* Métriques */
    .metric-container {
        background: white;
        border-radius: 10px;
        padding: 1rem;
        text-align: center;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
    }
    
    /* Titre principal */
    .main-title {
        background: linear-gradient(90deg, #667eea, #764ba2);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.5rem;
        font-weight: bold;
    }
    
    /* Footer */
    .footer {
        text-align: center;
        padding: 1rem;
        color: #6c757d;
        font-size: 0.8rem;
    }
</style>
""", unsafe_allow_html=True)


# ============== INITIALISATION ==============

def init_session_state():
    """Initialise les variables de session Streamlit."""
    if 'flux_rss' not in st.session_state:
        st.session_state.flux_rss = []
    if 'theme' not in st.session_state:
        st.session_state.theme = "Vision par ordinateur"
    if 'mots_cles' not in st.session_state:
        st.session_state.mots_cles = ["santé", "diagnostic", "imagerie médicale"]
    if 'articles_selectionnes' not in st.session_state:
        st.session_state.articles_selectionnes = []
    if 'page_actuelle' not in st.session_state:
        st.session_state.page_actuelle = "dashboard"


init_session_state()
init_database()


# ============== FONCTIONS D'INTERFACE ==============

def afficher_carte_article(article: Dict, index: int):
    """
    Affiche une carte d'article avec ses informations et actions.
    
    Args:
        article: Dictionnaire contenant les données de l'article
        index: Index pour les clés uniques des widgets
    """
    with st.container():
        # En-tête de la carte
        col1, col2 = st.columns([4, 1])
        
        with col1:
            st.markdown(f"### 📄 {article.get('titre', 'Sans titre')}")
        
        with col2:
            statut = article.get('statut', 'nouveau')
            couleur_statut = {
                'nouveau': '🔵',
                'extrait': '🟡',
                'resume': '🟢'
            }
            st.markdown(f"**Statut:** {couleur_statut.get(statut, '⚪')} {statut.capitalize()}")
        
        # Métadonnées
        col_meta1, col_meta2, col_meta3 = st.columns(3)
        
        with col_meta1:
            st.markdown(f"**Source:** {article.get('source', 'Non spécifiée')}")
        
        with col_meta2:
            date_pub = article.get('date_publication')
            st.markdown(f"**Date:** {formater_date(date_pub) if date_pub else 'Non spécifiée'}")
        
        with col_meta3:
            url = article.get('url', '')
            if url:
                st.markdown(f"[🔗 Voir l'article]({url})")
        
        # Analyse des mots-clés si contenu disponible
        if article.get('contenu'):
            # Récupérer les mots-clés de la configuration active
            config = obtenir_configuration_active()
            mots_cles = []
            if config and config.get('mots_cles'):
                mots_cles = [m.strip() for m in config['mots_cles'].split('\n') if m.strip()]
            if config and config.get('theme'):
                mots_cles.insert(0, config['theme'])
            
            # Analyser les occurrences
            if mots_cles:
                analyse = analyser_article_complet(article['contenu'], mots_cles)
                
                with st.expander("🔍 Analyse des mots-clés", expanded=False):
                    # Statistiques globales
                    col_stat1, col_stat2, col_stat3 = st.columns(3)
                    
                    with col_stat1:
                        st.metric("🎯 Mots-clés trouvés", f"{analyse['mots_trouves']}/{analyse['mots_total']}")
                    
                    with col_stat2:
                        st.metric("📊 Total occurrences", analyse['total_occurrences'])
                    
                    with col_stat3:
                        # Indicateur de pertinence avec couleur
                        score = analyse['score_pertinence']
                        if score >= 70:
                            st.metric("⭐ Score pertinence", f"{score}%", delta="Élevé")
                        elif score >= 40:
                            st.metric("⭐ Score pertinence", f"{score}%", delta="Moyen")
                        else:
                            st.metric("⭐ Score pertinence", f"{score}%", delta="Faible", delta_color="inverse")
                    
                    # Détail des occurrences par mot-clé
                    if analyse['occurrences']:
                        st.markdown("**Détail des occurrences :**")
                        
                        # Afficher sous forme de tableau
                        for mot, count in analyse['occurrences'].items():
                            # Barre de progression visuelle
                            max_count = max(analyse['occurrences'].values())
                            progress = count / max_count if max_count > 0 else 0
                            
                            col_mot, col_bar, col_count = st.columns([2, 3, 1])
                            with col_mot:
                                st.markdown(f"**{mot}**")
                            with col_bar:
                                st.progress(progress)
                            with col_count:
                                st.markdown(f"`{count}`")
                    else:
                        st.info("Aucun mot-clé trouvé dans cet article.")
                    
                    st.caption(f"Densité : {analyse['densite_mots_cles']} occurrences pour 1000 mots")
        
        # Description/Aperçu
        if article.get('contenu'):
            with st.expander("📝 Aperçu du contenu"):
                st.write(tronquer_texte(article['contenu'], 500))
        
        # Résumé si disponible
        if article.get('resume'):
            with st.expander("📋 Résumé IA", expanded=True):
                st.markdown(article['resume'])
                st.markdown(f"*{compter_mots(article['resume'])} mots*")
                
                # Bouton télécharger le résumé en Markdown
                date_pub = article.get('date_publication', '')
                date_formatee = formater_date(date_pub) if date_pub else 'Non spécifiée'
                
                markdown_resume = f"""# {article.get('titre', 'Article sans titre')}

## Métadonnées

| Champ | Valeur |
|-------|--------|
| **Source** | {article.get('source', 'Non spécifiée')} |
| **Date de publication** | {date_formatee} |
| **URL** | {article.get('url', 'Non disponible')} |
| **Date de collecte** | {formater_date(article.get('date_collecte', ''))} |

---

## Résumé IA

{article['resume']}

---

*Résumé généré automatiquement par VisionHealth-Watch via Google Gemini*
"""
                
                # Générer un nom de fichier sécurisé
                titre_safe = re.sub(r'[^\w\s-]', '', article.get('titre', 'article')[:50]).strip().replace(' ', '_')
                
                st.download_button(
                    label="📥 Télécharger (Markdown)",
                    data=markdown_resume,
                    file_name=f"resume_{titre_safe}_{article['id']}.md",
                    mime="text/markdown",
                    key=f"download_md_{article['id']}_{index}"
                )
        
        # Actions
        st.markdown("---")
        col_act1, col_act2, col_act3, col_act4 = st.columns(4)
        
        with col_act1:
            # Bouton d'extraction de contenu
            if not article.get('contenu') or len(article.get('contenu', '')) < 200:
                if st.button("📥 Extraire contenu", key=f"extract_{article['id']}_{index}"):
                    with st.spinner("Extraction en cours..."):
                        contenu = extraire_contenu_article(article['url'])
                        if contenu:
                            mettre_a_jour_contenu(article['id'], contenu)
                            st.success("Contenu extrait!")
                            st.rerun()
                        else:
                            st.error("Échec de l'extraction")
        
        with col_act2:
            # Bouton de génération de résumé
            if article.get('contenu') and not article.get('resume'):
                if st.button("🤖 Générer résumé", key=f"resume_{article['id']}_{index}"):
                    if not verifier_quota_disponible():
                        st.error("Quota API journalier atteint (10 articles)")
                    else:
                        with st.spinner("Génération du résumé via Gemini..."):
                            resume = generer_resume_article(
                                article['contenu'],
                                article.get('titre', ''),
                                article.get('source', '')
                            )
                            if resume:
                                mettre_a_jour_resume(article['id'], resume)
                                incrementer_quota()
                                st.success("Résumé généré!")
                                st.rerun()
                            else:
                                st.error("Échec de la génération")
        
        with col_act3:
            # Bouton copier
            if article.get('resume'):
                texte_copie = f"# {article.get('titre', 'Article')}\n\n{article.get('resume', '')}"
                st.download_button(
                    label="📋 Copier",
                    data=texte_copie,
                    file_name=f"resume_{article['id']}.txt",
                    mime="text/plain",
                    key=f"copy_{article['id']}_{index}"
                )
        
        with col_act4:
            # Bouton supprimer
            if st.button("🗑️ Supprimer", key=f"delete_{article['id']}_{index}"):
                supprimer_article(article['id'])
                st.success("Article supprimé")
                st.rerun()
        
        st.markdown("---")


def afficher_metriques():
    """Affiche les métriques du tableau de bord."""
    articles_total = len(obtenir_tous_articles())
    articles_jour = len(obtenir_articles_du_jour())
    articles_resumes = len(obtenir_articles_avec_resume())
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            label="📊 Total Articles",
            value=articles_total,
            delta=f"+{articles_jour} aujourd'hui"
        )
    
    with col2:
        st.metric(
            label="📝 Articles Résumés",
            value=articles_resumes,
            delta=None
        )
    
    with col3:
        config = obtenir_configuration_active()
        theme = config.get('theme', 'Non configuré') if config else 'Non configuré'
        st.metric(
            label="🎯 Thème actif",
            value=tronquer_texte(theme, 20),
            delta=None
        )


# ============== PAGES DE L'APPLICATION ==============

def page_dashboard():
    """Page principale du tableau de bord."""
    st.markdown("# 🔬 VisionHealth-Watch")
    st.markdown("### Veille Technologique Automatisée - Vision par Ordinateur en Santé")
    
    st.markdown("---")
    
    # Métriques
    afficher_metriques()
    
    st.markdown("---")
    
    # Filtres
    col_filtre1, col_filtre2 = st.columns(2)
    
    with col_filtre1:
        filtre_statut = st.selectbox(
            "Filtrer par statut",
            ["Tous", "nouveau", "extrait", "resume"],
            key="filtre_statut"
        )
    
    with col_filtre2:
        tri = st.selectbox(
            "Trier par",
            ["Date (récent)", "Date (ancien)", "Titre (A-Z)"],
            key="tri_articles"
        )
    
    # Récupérer les articles
    if filtre_statut == "Tous":
        articles = obtenir_tous_articles(limite=50)
    else:
        articles = obtenir_tous_articles(limite=50, statut=filtre_statut)
    
    # Trier
    if tri == "Date (ancien)":
        articles = sorted(articles, key=lambda x: x.get('date_collecte', ''))
    elif tri == "Titre (A-Z)":
        articles = sorted(articles, key=lambda x: x.get('titre', '').lower())
    
    # Afficher les articles
    if articles:
        st.markdown(f"### 📚 Articles ({len(articles)})")
        
        for i, article in enumerate(articles):
            afficher_carte_article(article, i)
    else:
        st.info("Aucun article trouvé. Configurez vos flux RSS et collectez des articles!")
        
        with st.expander("💡 Comment commencer?"):
            st.markdown("""
            1. **Configurez votre thème** dans la page "Configuration"
            2. **Ajoutez des flux RSS** de Google Alerts
            3. **Collectez les articles** automatiquement
            4. **Générez des résumés** avec l'IA Gemini
            5. **Créez un rapport** de synthèse journalier
            """)


def page_configuration():
    """Page de configuration du thème et des mots-clés."""
    st.markdown("# ⚙️ Configuration")
    st.markdown("### Paramétrez votre veille technologique")
    
    st.markdown("---")
    
    # Configuration du thème
    st.markdown("## 🎯 Thème de Recherche")
    
    config_actuelle = obtenir_configuration_active()
    
    theme = st.text_input(
        "Thème principal",
        value=config_actuelle.get('theme', 'Vision par ordinateur') if config_actuelle else 'Vision par ordinateur',
        help="Ex: Vision par ordinateur, Imagerie médicale, Diagnostic IA"
    )
    
    mots_cles_str = st.text_area(
        "Mots-clés supplémentaires (un par ligne)",
        value=config_actuelle.get('mots_cles', 'santé\ndiagnostic\nimagerie médicale') if config_actuelle else 'santé\ndiagnostic\nimagerie médicale',
        height=100
    )
    
    mots_cles = [m.strip() for m in mots_cles_str.split('\n') if m.strip()]
    
    if st.button("🔄 Générer la requête booléenne", key="gen_requete"):
        with st.spinner("Génération en cours..."):
            termes = obtenir_termes_recherche(theme)
            requete = generer_requete_booleenne(theme, mots_cles)
            
            st.session_state.requete_generee = requete
            st.session_state.requete_editee = requete  # Copie pour l'édition
            st.session_state.termes_generes = termes
    
    # Afficher et permettre l'édition de la requête générée
    if 'requete_generee' in st.session_state:
        st.markdown("### 📝 Requête Booléenne")
        
        # Zone d'édition de la requête
        st.markdown("*Vous pouvez modifier la requête ci-dessous avant de la sauvegarder :*")
        requete_editee = st.text_area(
            "Requête booléenne (éditable)",
            value=st.session_state.get('requete_editee', st.session_state.requete_generee),
            height=120,
            key="textarea_requete",
            help="Modifiez la requête booléenne selon vos besoins. Utilisez AND, OR, et les guillemets pour les expressions exactes."
        )
        
        # Mettre à jour la requête éditée dans la session
        st.session_state.requete_editee = requete_editee
        
        # Boutons d'action pour la requête
        col_req1, col_req2, col_req3 = st.columns(3)
        
        with col_req1:
            if st.button("🔄 Réinitialiser", key="reset_requete", help="Revenir à la requête générée automatiquement"):
                st.session_state.requete_editee = st.session_state.requete_generee
                st.rerun()
        
        with col_req2:
            # Afficher si la requête a été modifiée
            if requete_editee != st.session_state.requete_generee:
                st.info("✏️ Requête modifiée")
            else:
                st.success("✅ Requête originale")
        
        with col_req3:
            # Copier la requête
            st.download_button(
                label="📋 Copier",
                data=requete_editee,
                file_name="requete_booleenne.txt",
                mime="text/plain",
                key="copy_requete"
            )
        
        if 'termes_generes' in st.session_state:
            with st.expander("🔍 Détails des termes générés"):
                termes = st.session_state.termes_generes
                st.markdown(f"**Thème traduit:** {termes.get('theme_traduit', '')}")
                st.markdown(f"**Synonymes:** {', '.join(termes.get('synonymes', []))}")
                st.markdown("---")
                st.markdown("**💡 Conseils d'édition:**")
                st.markdown("""
                - `AND` : les deux termes doivent être présents
                - `OR` : l'un ou l'autre terme
                - `"expression"` : recherche exacte
                - `(groupe)` : groupement de termes
                """)
        
        # Lien pour créer une alerte Google avec la requête éditée
        url_alerte = generer_url_google_alerts(requete_editee)
        st.markdown(f"[📧 Créer une alerte Google avec cette requête]({url_alerte})")
    
    st.markdown("---")
    
    # Sauvegarder la configuration
    if st.button("💾 Sauvegarder la configuration", type="primary"):
        # Utiliser la requête éditée si disponible, sinon la requête générée
        requete = st.session_state.get('requete_editee', st.session_state.get('requete_generee', ''))
        termes = st.session_state.get('termes_generes', {})
        
        sauvegarder_configuration(
            theme=theme,
            mots_cles='\n'.join(mots_cles),
            mots_cles_en=termes.get('theme_traduit', ''),
            requete_booleenne=requete
        )
        
        st.success("Configuration sauvegardée!")
    
    st.markdown("---")
    
    # Configuration des flux RSS
    st.markdown("## 📡 Flux RSS (Google Alerts)")
    
    st.info("""
    **Comment obtenir un flux RSS Google Alerts:**
    1. Allez sur [Google Alerts](https://www.google.com/alerts)
    2. Créez une alerte avec votre requête
    3. Dans les options, sélectionnez "Flux RSS" comme mode de livraison
    4. Copiez l'URL du flux RSS généré
    """)
    
    # Gestion des flux RSS
    flux_existants = st.session_state.get('flux_rss', [])
    
    nouveau_flux = st.text_input(
        "Ajouter un flux RSS",
        placeholder="https://www.google.com/alerts/feeds/...",
        key="nouveau_flux"
    )
    
    if st.button("➕ Ajouter le flux", key="add_flux"):
        if nouveau_flux and valider_url(nouveau_flux):
            if nouveau_flux not in flux_existants:
                flux_existants.append(nouveau_flux)
                st.session_state.flux_rss = flux_existants
                st.success("Flux RSS ajouté!")
            else:
                st.warning("Ce flux existe déjà")
        else:
            st.error("URL invalide")
    
    if flux_existants:
        st.markdown("### Flux configurés:")
        for i, flux in enumerate(flux_existants):
            col1, col2 = st.columns([4, 1])
            with col1:
                st.text(tronquer_texte(flux, 60))
            with col2:
                if st.button("🗑️", key=f"del_flux_{i}"):
                    flux_existants.pop(i)
                    st.session_state.flux_rss = flux_existants
                    st.rerun()


def page_collecte():
    """Page de collecte et traitement des articles."""
    st.markdown("# 📥 Collecte d'Articles")
    st.markdown("### Récupérez et traitez les articles automatiquement")
    
    st.markdown("---")
    
    # Section de collecte RSS
    st.markdown("## 📡 Collecte depuis les flux RSS")
    
    flux_rss = st.session_state.get('flux_rss', [])
    
    if flux_rss:
        st.markdown(f"**{len(flux_rss)} flux RSS configurés**")
        
        if st.button("🚀 Lancer la collecte", type="primary", key="collect_rss"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            tous_articles = []
            for i, flux in enumerate(flux_rss):
                status_text.text(f"Collecte du flux {i+1}/{len(flux_rss)}...")
                articles = parser_flux_rss(flux)
                tous_articles.extend(articles)
                progress_bar.progress((i + 1) / len(flux_rss))
            
            # Ajouter les articles à la base de données
            nouveaux = 0
            doublons = 0
            for article in tous_articles:
                result = ajouter_article(
                    titre=article['titre'],
                    url=article['lien'],
                    source=article['source'],
                    date_publication=article.get('date_publication')
                )
                if result:
                    nouveaux += 1
                else:
                    doublons += 1
            
            status_text.empty()
            progress_bar.empty()
            
            st.success(f"✅ Collecte terminée: {nouveaux} nouveaux articles, {doublons} doublons ignorés")
    else:
        st.warning("Aucun flux RSS configuré. Allez dans Configuration pour en ajouter.")
    
    st.markdown("---")
    
    # Ajout manuel d'article
    st.markdown("## ➕ Ajouter un article manuellement")
    
    with st.form("ajout_manuel"):
        titre_manuel = st.text_input("Titre de l'article")
        url_manuel = st.text_input("URL de l'article")
        source_manuel = st.text_input("Source (optionnel)")
        
        if st.form_submit_button("Ajouter l'article"):
            if titre_manuel and url_manuel:
                if valider_url(url_manuel):
                    result = ajouter_article(
                        titre=titre_manuel,
                        url=url_manuel,
                        source=source_manuel
                    )
                    if result:
                        st.success("Article ajouté!")
                    else:
                        st.warning("Cet article existe déjà")
                else:
                    st.error("URL invalide")
            else:
                st.error("Titre et URL requis")
    
    st.markdown("---")
    
    # Traitement en lot
    st.markdown("## 🔄 Traitement en lot")
    
    articles_sans_contenu = [a for a in obtenir_tous_articles() if not a.get('contenu') or len(a.get('contenu', '')) < 200]
    articles_sans_resume = [a for a in obtenir_tous_articles() if a.get('contenu') and not a.get('resume')]
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"**{len(articles_sans_contenu)} articles** sans contenu extrait")
        
        if articles_sans_contenu:
            # Éviter l'erreur slider quand il n'y a qu'un article
            if len(articles_sans_contenu) == 1:
                nb_extract = 1
                st.info("1 article à extraire")
            else:
                nb_extract = st.slider("Nombre à extraire", 1, min(len(articles_sans_contenu), 20), min(5, len(articles_sans_contenu)), key="nb_extract")
            
            if st.button("📥 Extraire les contenus", key="batch_extract"):
                progress = st.progress(0)
                
                for i, article in enumerate(articles_sans_contenu[:nb_extract]):
                    contenu = extraire_contenu_article(article['url'])
                    if contenu:
                        mettre_a_jour_contenu(article['id'], contenu)
                    progress.progress((i + 1) / nb_extract)
                    time.sleep(0.5)  # Éviter le rate limiting
                
                progress.empty()
                st.success(f"Extraction terminée pour {nb_extract} articles")
                st.rerun()
    
    with col2:
        st.markdown(f"**{len(articles_sans_resume)} articles** sans résumé")
        
        if articles_sans_resume:
            # Éviter l'erreur slider quand il n'y a qu'un article
            if len(articles_sans_resume) == 1:
                nb_resume = 1
                st.info("1 article à résumer")
            else:
                nb_resume = st.slider(
                    "Nombre à résumer",
                    1,
                    min(len(articles_sans_resume), 20),
                    min(5, len(articles_sans_resume)),
                    key="nb_resume"
                )
            
            if st.button("🤖 Générer les résumés", key="batch_resume"):
                progress = st.progress(0)
                
                for i, article in enumerate(articles_sans_resume[:nb_resume]):
                    if not verifier_quota_disponible():
                        st.warning("Quota API atteint!")
                        break
                    
                    resume = generer_resume_article(
                        article['contenu'],
                        article.get('titre', ''),
                        article.get('source', '')
                    )
                    
                    if resume:
                        mettre_a_jour_resume(article['id'], resume)
                        incrementer_quota()
                    
                    progress.progress((i + 1) / nb_resume)
                    time.sleep(1)  # Rate limiting
                
                progress.empty()
                st.success(f"Génération terminée")
                st.rerun()


def page_rapport():
    """Page de génération du rapport de synthèse."""
    st.markdown("# 📊 Rapport de Synthèse")
    st.markdown("### Générez un rapport consolidé pour NotebookLM")
    
    st.markdown("---")
    
    # Vérifier s'il y a un rapport du jour
    rapport_existant = obtenir_rapport_du_jour()
    
    if rapport_existant:
        st.success("Un rapport a déjà été généré aujourd'hui")
        
        with st.expander("📄 Voir le rapport du jour", expanded=True):
            st.markdown(rapport_existant['contenu'])
        
        col1, col2 = st.columns(2)
        with col1:
            st.download_button(
                label="📥 Télécharger le rapport (.txt)",
                data=rapport_existant['contenu'],
                file_name=f"rapport_visionhealth_{date.today().isoformat()}.txt",
                mime="text/plain"
            )
        with col2:
            st.download_button(
                label="📥 Télécharger le rapport (.md)",
                data=rapport_existant['contenu'],
                file_name=f"rapport_visionhealth_{date.today().isoformat()}.md",
                mime="text/markdown"
            )
    
    st.markdown("---")
    
    # Génération d'un nouveau rapport
    st.markdown("## 🆕 Générer un nouveau rapport")
    
    articles_resumes = obtenir_articles_avec_resume()
    
    if articles_resumes:
        st.markdown(f"**{len(articles_resumes)} articles avec résumé disponibles**")
        
        # Sélection des articles pour le rapport
        # Éviter l'erreur slider quand il n'y a qu'un article
        if len(articles_resumes) == 1:
            nb_articles = 1
            st.info("1 article disponible pour le rapport")
        else:
            nb_articles = st.slider(
                "Nombre d'articles à inclure",
                1,
                min(len(articles_resumes), 10),
                min(len(articles_resumes), 10),
                key="nb_articles_rapport"
            )
        
        # Aperçu des articles sélectionnés
        with st.expander("👁️ Articles qui seront inclus"):
            for article in articles_resumes[:nb_articles]:
                st.markdown(f"- **{article['titre']}** ({article.get('source', 'Source inconnue')})")
        
        if st.button("📝 Générer le rapport de synthèse", type="primary", key="gen_rapport"):
            if not verifier_quota_disponible():
                st.error("Quota API journalier atteint")
            else:
                with st.spinner("Génération du rapport via Gemini... Cela peut prendre quelques instants."):
                    # Préparer les données pour le rapport
                    articles_pour_rapport = []
                    for article in articles_resumes[:nb_articles]:
                        articles_pour_rapport.append({
                            'titre': article['titre'],
                            'source': article.get('source', ''),
                            'date_publication': article.get('date_publication', ''),
                            'resume': article['resume']
                        })
                    
                    rapport = generer_rapport_synthese(articles_pour_rapport)
                    
                    if rapport:
                        # Sauvegarder le rapport
                        sauvegarder_rapport(rapport, nb_articles)
                        incrementer_quota()
                        
                        st.success("Rapport généré avec succès!")
                        
                        with st.expander("📄 Voir le rapport", expanded=True):
                            st.markdown(rapport)
                        
                        col1, col2 = st.columns(2)
                        with col1:
                            st.download_button(
                                label="📥 Télécharger (.txt)",
                                data=rapport,
                                file_name=f"rapport_visionhealth_{date.today().isoformat()}.txt",
                                mime="text/plain"
                            )
                        with col2:
                            st.download_button(
                                label="📥 Télécharger (.md)",
                                data=rapport,
                                file_name=f"rapport_visionhealth_{date.today().isoformat()}.md",
                                mime="text/markdown"
                            )
                    else:
                        st.error("Erreur lors de la génération du rapport")
    else:
        st.warning("Aucun article résumé disponible. Générez d'abord des résumés dans la page Collecte.")
    
    st.markdown("---")
    
    # Historique des rapports
    st.markdown("## 📚 Historique des rapports")
    
    historique = obtenir_historique_rapports(limite=10)
    
    if historique:
        for rapport in historique:
            with st.expander(f"📄 Rapport du {rapport['date_rapport']} ({rapport['nombre_articles']} articles)"):
                st.markdown(rapport['contenu'])
                st.download_button(
                    label="📥 Télécharger",
                    data=rapport['contenu'],
                    file_name=f"rapport_visionhealth_{rapport['date_rapport']}.txt",
                    mime="text/plain",
                    key=f"dl_rapport_{rapport['id']}"
                )
    else:
        st.info("Aucun rapport dans l'historique")


def page_export():
    """Page d'export des données."""
    st.markdown("# 📤 Export des Données")
    st.markdown("### Exportez vos articles et résumés")
    
    st.markdown("---")
    
    # Export de tous les résumés
    st.markdown("## 📋 Export des résumés")
    
    articles_resumes = obtenir_articles_avec_resume()
    
    if articles_resumes:
        # Générer le contenu d'export
        export_txt = f"# VisionHealth-Watch - Export des Résumés\n"
        export_txt += f"# Date d'export: {datetime.now().strftime('%d/%m/%Y %H:%M')}\n"
        export_txt += f"# Nombre d'articles: {len(articles_resumes)}\n\n"
        export_txt += "=" * 80 + "\n\n"
        
        for article in articles_resumes:
            export_txt += f"## {article['titre']}\n"
            export_txt += f"Source: {article.get('source', 'Non spécifiée')}\n"
            export_txt += f"URL: {article['url']}\n"
            export_txt += f"Date: {formater_date(article.get('date_publication'))}\n\n"
            export_txt += f"{article['resume']}\n\n"
            export_txt += "-" * 80 + "\n\n"
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.download_button(
                label="📥 Télécharger tous les résumés (.txt)",
                data=export_txt,
                file_name=f"visionhealth_resumes_{date.today().isoformat()}.txt",
                mime="text/plain",
                type="primary"
            )
        
        with col2:
            st.download_button(
                label="📥 Télécharger tous les résumés (.md)",
                data=export_txt,
                file_name=f"visionhealth_resumes_{date.today().isoformat()}.md",
                mime="text/markdown"
            )
        
        st.info(f"📊 {len(articles_resumes)} résumés prêts à l'export")
    else:
        st.warning("Aucun résumé disponible pour l'export")
    
    st.markdown("---")
    
    # Export de la base de données complète
    st.markdown("## 💾 Export de la base de données")
    
    tous_articles = obtenir_tous_articles(limite=1000)
    
    if tous_articles:
        # Format CSV
        import csv
        import io
        
        output = io.StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'id', 'titre', 'url', 'source', 'date_publication',
            'date_collecte', 'statut', 'contenu', 'resume'
        ])
        writer.writeheader()
        
        for article in tous_articles:
            writer.writerow({
                'id': article['id'],
                'titre': article['titre'],
                'url': article['url'],
                'source': article.get('source', ''),
                'date_publication': article.get('date_publication', ''),
                'date_collecte': article.get('date_collecte', ''),
                'statut': article.get('statut', ''),
                'contenu': article.get('contenu', '')[:500] if article.get('contenu') else '',
                'resume': article.get('resume', '')
            })
        
        csv_content = output.getvalue()
        
        st.download_button(
            label="📥 Télécharger la base de données (.csv)",
            data=csv_content,
            file_name=f"visionhealth_database_{date.today().isoformat()}.csv",
            mime="text/csv"
        )
        
        st.info(f"📊 {len(tous_articles)} articles dans la base de données")
    
    st.markdown("---")
    
    # Export individuel
    st.markdown("## 📄 Export individuel")
    
    if articles_resumes:
        article_choisi = st.selectbox(
            "Sélectionnez un article",
            options=articles_resumes,
            format_func=lambda x: tronquer_texte(x['titre'], 50),
            key="select_article_export"
        )
        
        if article_choisi:
            texte_article = f"""# {article_choisi['titre']}

**Source:** {article_choisi.get('source', 'Non spécifiée')}
**URL:** {article_choisi['url']}
**Date:** {formater_date(article_choisi.get('date_publication'))}

---

## Résumé

{article_choisi.get('resume', 'Pas de résumé disponible')}

---

## Contenu original

{article_choisi.get('contenu', 'Contenu non extrait')[:2000]}...
"""
            
            st.download_button(
                label=f"📥 Télécharger cet article",
                data=texte_article,
                file_name=f"article_{article_choisi['id']}.txt",
                mime="text/plain"
            )


# ============== BARRE LATÉRALE ET NAVIGATION ==============

def sidebar():
    """Affiche la barre latérale de navigation."""
    with st.sidebar:
        st.image("https://img.icons8.com/fluency/96/000000/medical-doctor.png", width=80)
        st.markdown("## 🔬 VisionHealth-Watch")
        st.markdown("*Veille IA en Santé*")
        
        st.markdown("---")
        
        # Navigation
        st.markdown("### 📌 Navigation")
        
        pages = {
            "🏠 Dashboard": "dashboard",
            "⚙️ Configuration": "configuration",
            "📥 Collecte": "collecte",
            "📊 Rapport": "rapport",
            "📤 Export": "export"
        }
        
        for label, page_id in pages.items():
            if st.button(label, key=f"nav_{page_id}", use_container_width=True):
                st.session_state.page_actuelle = page_id
                st.rerun()
        
        st.markdown("---")
        
        # Informations rapides
        st.markdown("### 📈 Statistiques")
        
        articles_total = len(obtenir_tous_articles())
        st.caption(f"📚 {articles_total} articles en base")
        
        st.markdown("---")
        
        # Liens utiles
        st.markdown("### 🔗 Liens utiles")
        st.markdown("[📧 Google Alerts](https://www.google.com/alerts)")
        st.markdown("[📖 Documentation Gemini](https://ai.google.dev/)")
        
        st.markdown("---")
        
        # Footer
        st.markdown(
            """
            <div class="footer">
                <p>VisionHealth-Watch v1.0</p>
                <p>© 2026 - Veille IA Santé</p>
            </div>
            """,
            unsafe_allow_html=True
        )


# ============== APPLICATION PRINCIPALE ==============

def main():
    """Point d'entrée principal de l'application."""
    # Afficher la sidebar
    sidebar()
    
    # Router vers la page appropriée
    page = st.session_state.get('page_actuelle', 'dashboard')
    
    if page == "dashboard":
        page_dashboard()
    elif page == "configuration":
        page_configuration()
    elif page == "collecte":
        page_collecte()
    elif page == "rapport":
        page_rapport()
    elif page == "export":
        page_export()
    else:
        page_dashboard()


if __name__ == "__main__":
    main()
