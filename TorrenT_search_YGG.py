# Create search_terms.txt to put what you want to download
# Create an history file
# configure settings for you QBITTORRENT CLIENT
# Add RSS_FEED_URLS you want to monotir

import feedparser
import requests
import time
import os
import re
from xml.etree import ElementTree as ET

# Configuration
RSS_FEED_URLS = [
    "https://rss.dathomir.fr:443/rss?id=2184&passkey=JuBFXXXXXXXXXxx1O7JmMXXXXX",
    "https://rss.dathomir.fr:443/rss?id=2183&passkey=JuBFXXXXXXXXXxx1O7JmMXXXXX",
    "https://rss.dathomir.fr:443/rss?id=2182&passkey=JuBFXXXXXXXXXxx1O7JmMXXXXX",
    "https://rss.dathomir.fr:443/rss?id=2186&passkey=JuBFXXXXXXXXXxx1O7JmMXXXXX",
]
SEARCH_TERMS_FILE = "search_terms.txt"
QBITTORRENT_URL = "http://localhost:8080/"
QBITTORRENT_USERNAME = "admin"
QBITTORRENT_PASSWORD = "adminadmin"
HISTORY_FILE = "history.txt"
ETIQUETTE = "AUTO"

def clean_title(title):
    """Nettoie le titre en supprimant tout ce qui est entre parenthèses."""
    return re.sub(r'\([^)]*\)', '', title).strip()

def load_search_terms():
    """Charge les termes de recherche depuis un fichier."""
    if os.path.exists(SEARCH_TERMS_FILE):
        with open(SEARCH_TERMS_FILE, "r", encoding="utf-8") as f:
            return [line.strip().lower() for line in f if line.strip()]
    return []

def load_history():
    """Charge l'historique des titres de torrents déjà traités (nettoyés)."""
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return set(clean_title(line.strip().lower()) for line in f if line.strip())
    return set()

def save_history(history):
    """Sauvegarde l'historique des titres de torrents (nettoyés)."""
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        for title in history:
            f.write(f"{title}\n")

def get_torrent_links_from_rss(rss_urls, search_terms, history):
    """Récupère les liens torrent depuis les flux RSS, en vérifiant les titres nettoyés."""
    new_torrent_links = []
    for rss_url in rss_urls:
        try:
            response = requests.get(rss_url)
            response.raise_for_status()
            root = ET.fromstring(response.content)
            for item in root.findall('.//item'):
                title_elem = item.find('title')
                if title_elem is None:
                    continue
                title = clean_title(title_elem.text.strip().lower())
                if not any(term in title for term in search_terms):
                    continue
                if title in history:
                    continue
                enclosure = item.find('enclosure')
                if enclosure is not None and enclosure.get('type') == 'application/x-bittorrent':
                    torrent_link = enclosure.get('url')
                    if torrent_link:
                        new_torrent_links.append((title_elem.text, torrent_link))
        except Exception as e:
            print(f"Erreur lors de la lecture du flux {rss_url}: {e}")
    return new_torrent_links

def add_torrent_to_qbittorrent(url, torrent_url, username, password):
    """Ajoute un torrent à qBittorrent."""
    login_url = f"{url}api/v2/auth/login"
    add_torrent_url = f"{url}api/v2/torrents/add"

    session = requests.Session()
    try:
        login_data = {"username": username, "password": password}
        login_response = session.post(login_url, data=login_data)
        if login_response.status_code != 200:
            print(f"Erreur de connexion à qBittorrent: {login_response.text}")
            return False

        add_data = {
            "urls": torrent_url,
            "category": ETIQUETTE,
        }
        response = session.post(add_torrent_url, data=add_data)
        if response.status_code == 200:
            print(f"Torrent ajouté avec succès.")
            return True
        else:
            print(f"Erreur lors de l'ajout du torrent: {response.text}")
            return False
    except Exception as e:
        print(f"Erreur de connexion à qBittorrent: {e}")
        return False
    finally:
        session.close()

def main():
    history = load_history()
    print("=== SCRIPT DE SURVEILLANCE DES FLUX RSS ===")
    print(f"Script démarré le {time.strftime('%Y-%m-%d %H:%M:%S')}")
    print("Vérification des flux toutes les 5 minutes...\n")

    while True:
        print(f"--- Vérification en cours le {time.strftime('%Y-%m-%d %H:%M:%S')} ---")
        search_terms = load_search_terms()
        if not search_terms:
            print("Aucun terme de recherche trouvé dans search_terms.txt")
            time.sleep(300)
            continue

        new_torrent_links = get_torrent_links_from_rss(RSS_FEED_URLS, search_terms, history)
        if new_torrent_links:
            for title, link in new_torrent_links:
                clean_titre = clean_title(title.lower())
                print(f"[TENTATIVE] Ajout du torrent : {title}")
                if add_torrent_to_qbittorrent(QBITTORRENT_URL, link, QBITTORRENT_USERNAME, QBITTORRENT_PASSWORD):
                    history.add(clean_titre)
                    save_history(history)
                    print(f"[SUCCÈS] Torrent ajouté et enregistré dans l'historique : {title}")
        else:
            print("Aucun nouveau torrent correspondant aux critères.")

        print(f"Prochaine vérification dans 5 minutes...\n")
        time.sleep(300)

if __name__ == "__main__":
    main()
