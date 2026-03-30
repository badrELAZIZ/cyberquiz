"""
CyberQuiz — FastAPI + SQLite + JWT
Plateforme d'évaluation en cybersécurité
"""

import sqlite3
import json
import os
import datetime
from pathlib import Path
from typing import Optional, List

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from jose import jwt, JWTError
import bcrypt as _bcrypt

# ─────────────────────────────────────────
#  CONFIG
# ─────────────────────────────────────────
BASE_DIR   = Path(__file__).parent.absolute()
DB_PATH    = BASE_DIR / "cyberquiz.db"
SECRET_KEY = os.environ.get("SECRET_KEY", "cyberquiz-secret-change-in-prod-2024")
ALGORITHM  = "HS256"

app = FastAPI(title="CyberQuiz API", version="1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ─────────────────────────────────────────
#  CYBER DOMAINS
# ─────────────────────────────────────────
DOMAINS = [
    {"id": "web",       "name": "Pentest Web",        "icon": "🌐", "color": "#00ff88", "desc": "XSS, SQLi, CSRF, SSRF, LFI/RFI..."},
    {"id": "network",   "name": "Sécurité Réseau",    "icon": "📡", "color": "#00d4ff", "desc": "TCP/IP, Firewalls, VPN, IDS/IPS..."},
    {"id": "osint",     "name": "OSINT",               "icon": "🔍", "color": "#ff9500", "desc": "Reconnaissance passive, Footprinting..."},
    {"id": "crypto",    "name": "Cryptographie",       "icon": "🔐", "color": "#a855f7", "desc": "Chiffrement, Hash, PKI, TLS..."},
    {"id": "forensics", "name": "Forensics",           "icon": "🧪", "color": "#ff6b6b", "desc": "Analyse mémoire, Disque, Logs..."},
    {"id": "malware",   "name": "Malware Analysis",    "icon": "🦠", "color": "#ff3e3e", "desc": "Reverse engineering, Sandbox..."},
    {"id": "social",    "name": "Ingénierie Sociale",  "icon": "🎭", "color": "#ffd700", "desc": "Phishing, Vishing, Pretexting..."},
    {"id": "cloud",     "name": "Sécurité Cloud",      "icon": "☁️",  "color": "#38bdf8", "desc": "AWS/Azure/GCP, IAM, S3 misconfig..."},
]

# ─────────────────────────────────────────
#  DATABASE
# ─────────────────────────────────────────
def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    try:
        yield conn
    finally:
        conn.close()


def init_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS users (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            username   TEXT    NOT NULL UNIQUE COLLATE NOCASE,
            email      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
            password   TEXT    NOT NULL,
            role       TEXT    NOT NULL DEFAULT 'user',
            created_at TEXT    DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS quizzes (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            title       TEXT    NOT NULL,
            domain      TEXT    NOT NULL,
            difficulty  TEXT    NOT NULL DEFAULT 'medium',
            description TEXT    NOT NULL DEFAULT '',
            pass_score  INTEGER NOT NULL DEFAULT 60,
            created_by  INTEGER REFERENCES users(id),
            created_at  TEXT    DEFAULT (datetime('now'))
        );
        CREATE TABLE IF NOT EXISTS questions (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id    INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
            question   TEXT    NOT NULL,
            options    TEXT    NOT NULL,
            answer     TEXT    NOT NULL,
            difficulty TEXT    NOT NULL DEFAULT 'medium',
            explanation TEXT   DEFAULT '',
            position   INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS attempts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id     INTEGER NOT NULL REFERENCES users(id),
            quiz_id     INTEGER NOT NULL REFERENCES quizzes(id),
            score       INTEGER NOT NULL DEFAULT 0,
            correct     INTEGER NOT NULL DEFAULT 0,
            wrong       INTEGER NOT NULL DEFAULT 0,
            total       INTEGER NOT NULL DEFAULT 0,
            passed      INTEGER NOT NULL DEFAULT 0,
            time_secs   INTEGER NOT NULL DEFAULT 0,
            answers     TEXT    DEFAULT '[]',
            finished_at TEXT    DEFAULT (datetime('now'))
        );
    """)
    conn.commit()

    # Seed admin
    if not conn.execute("SELECT id FROM users WHERE email='admin@cyberquiz.io'").fetchone():
        conn.execute("INSERT INTO users(username,email,password,role) VALUES(?,?,?,?)",
            ("admin", "admin@cyberquiz.io",
             _bcrypt.hashpw(b"Admin@123", _bcrypt.gensalt()).decode(), "admin"))
        conn.execute("INSERT INTO users(username,email,password,role) VALUES(?,?,?,?)",
            ("h4cker", "hacker@cyberquiz.io",
             _bcrypt.hashpw(b"Hack3r!", _bcrypt.gensalt()).decode(), "user"))
        conn.commit()

    # Seed quizzes per domain
    if not conn.execute("SELECT id FROM quizzes LIMIT 1").fetchone():
        _seed_quizzes(conn)

    conn.close()


def _seed_quizzes(conn):
    admin_id = conn.execute("SELECT id FROM users WHERE role='admin'").fetchone()["id"]

    quizzes_data = [
        # ── WEB ──
        {
            "title": "Pentest Web — Fondamentaux",
            "domain": "web", "difficulty": "easy", "pass_score": 60,
            "description": "Les bases du pentest web : injections, XSS, CSRF et outils essentiels.",
            "questions": [
                {"q": "Que signifie XSS ?", "opts": ["Cross-Site Scripting","Cross-Server Security","XML Style Sheet","Extended Script System"], "a": "Cross-Site Scripting", "diff": "easy", "exp": "XSS (Cross-Site Scripting) permet d'injecter du code JavaScript malveillant dans une page web."},
                {"q": "Quel outil est le plus utilisé pour intercepter les requêtes HTTP lors d'un pentest web ?", "opts": ["Burp Suite","Wireshark","Nmap","Metasploit"], "a": "Burp Suite", "diff": "easy", "exp": "Burp Suite est le proxy d'interception HTTP le plus populaire en pentest web."},
                {"q": "Qu'est-ce qu'une injection SQL basique ?", "opts": ["Injecter ' OR '1'='1 dans un champ pour bypasser l'auth","Envoyer du JavaScript dans un formulaire","Modifier les headers HTTP","Exploiter un buffer overflow"], "a": "Injecter ' OR '1'='1 dans un champ pour bypasser l'auth", "diff": "easy", "exp": "L'injection ' OR '1'='1' -- modifie la logique SQL pour toujours retourner vrai."},
                {"q": "Que fait robots.txt du point de vue d'un attaquant ?", "opts": ["Révèle des chemins cachés ou sensibles","Protège le site des bots","Chiffre les communications","Configure le serveur web"], "a": "Révèle des chemins cachés ou sensibles", "diff": "easy", "exp": "robots.txt liste les répertoires à ne pas indexer, ce qui révèle souvent des chemins intéressants."},
                {"q": "Qu'est-ce qu'une attaque CSRF ?", "opts": ["Forcer un utilisateur authentifié à exécuter des actions non voulues","Injecter du SQL dans une requête","Voler les cookies via XSS","Scanner les ports ouverts"], "a": "Forcer un utilisateur authentifié à exécuter des actions non voulues", "diff": "easy", "exp": "CSRF exploite la confiance qu'un site a envers le navigateur d'un utilisateur authentifié."},
                {"q": "Quel code HTTP indique une redirection permanente ?", "opts": ["301","200","404","500"], "a": "301", "diff": "easy", "exp": "Le code 301 Moved Permanently indique une redirection définitive."},
                {"q": "Qu'est-ce que le Directory Traversal ?", "opts": ["Accéder à des fichiers hors du répertoire web via ../","Lister les sous-domaines","Scanner les ports","Modifier les cookies"], "a": "Accéder à des fichiers hors du répertoire web via ../", "diff": "easy", "exp": "Le path traversal utilise ../ pour naviguer en dehors du répertoire racine web."},
            ]
        },
        {
            "title": "Pentest Web — Avancé",
            "domain": "web", "difficulty": "hard", "pass_score": 70,
            "description": "SSRF, XXE, SSTI, deserialization et techniques avancées.",
            "questions": [
                {"q": "Qu'est-ce qu'une vulnérabilité SSRF ?", "opts": ["Server-Side Request Forgery — forcer le serveur à faire des requêtes internes","SQL injection côté serveur","Script côté serveur falsifié","Redirection de session"], "a": "Server-Side Request Forgery — forcer le serveur à faire des requêtes internes", "diff": "hard", "exp": "SSRF permet à un attaquant de faire émettre des requêtes par le serveur vers des ressources internes."},
                {"q": "Quel payload SSTI fonctionne sur Jinja2 ?", "opts": ["{{7*7}}","<%= 7*7 %>","${7*7}","#{7*7}"], "a": "{{7*7}}", "diff": "hard", "exp": "Jinja2 utilise la syntaxe {{ }} pour les expressions. {{7*7}} retourne 49 si vulnérable."},
                {"q": "Qu'est-ce que l'insecure deserialization ?", "opts": ["Exécuter du code via des objets sérialisés non validés","Décoder du base64 malveillant","Contourner le chiffrement","Modifier les headers de réponse"], "a": "Exécuter du code via des objets sérialisés non validés", "diff": "hard", "exp": "La désérialisation non sécurisée peut mener à RCE si les données sérialisées ne sont pas validées."},
                {"q": "Comment détecter une XXE (XML External Entity) ?", "opts": ["Injecter <!DOCTYPE test [<!ENTITY xxe SYSTEM 'file:///etc/passwd'>]>","Envoyer du JSON malformé","Utiliser un payload XSS","Modifier le content-type en text/plain"], "a": "Injecter <!DOCTYPE test [<!ENTITY xxe SYSTEM 'file:///etc/passwd'>]>", "diff": "hard", "exp": "XXE exploite le parseur XML pour lire des fichiers système ou faire des requêtes internes."},
                {"q": "Qu'est-ce que le HTTP Request Smuggling ?", "opts": ["Exploiter l'ambiguïté entre front-end et back-end sur la fin d'une requête HTTP","Injecter des headers malveillants","Rejouer des requêtes capturées","Modifier le body d'une requête POST"], "a": "Exploiter l'ambiguïté entre front-end et back-end sur la fin d'une requête HTTP", "diff": "hard", "exp": "Le smuggling exploite les différences d'interprétation de Content-Length/Transfer-Encoding entre proxies."},
            ]
        },
        # ── NETWORK ──
        {
            "title": "Sécurité Réseau — Bases",
            "domain": "network", "difficulty": "easy", "pass_score": 60,
            "description": "Protocoles, firewalls, VPN et concepts fondamentaux du réseau.",
            "questions": [
                {"q": "Sur quel port tourne SSH par défaut ?", "opts": ["22","23","443","80"], "a": "22", "diff": "easy", "exp": "SSH (Secure Shell) utilise le port 22/TCP par défaut."},
                {"q": "Qu'est-ce qu'une attaque Man-in-the-Middle ?", "opts": ["Intercepter les communications entre deux parties","Surcharger un serveur de requêtes","Deviner un mot de passe par brute force","Exploiter une faille de code"], "a": "Intercepter les communications entre deux parties", "diff": "easy", "exp": "MITM positionne l'attaquant entre deux communicants pour intercepter ou modifier les données."},
                {"q": "Quel outil utilise-t-on pour scanner les ports ouverts ?", "opts": ["Nmap","Burp Suite","SQLmap","Hydra"], "a": "Nmap", "diff": "easy", "exp": "Nmap (Network Mapper) est l'outil de référence pour la découverte de réseau et le scan de ports."},
                {"q": "Que signifie DNS ?", "opts": ["Domain Name System","Data Network Security","Dynamic Node Service","Distributed Name Server"], "a": "Domain Name System", "diff": "easy", "exp": "DNS traduit les noms de domaine en adresses IP."},
                {"q": "Qu'est-ce qu'une attaque DDoS ?", "opts": ["Saturer une ressource avec du trafic massif depuis plusieurs sources","Intercepter le trafic réseau","Exploiter une vulnérabilité web","Voler des credentials"], "a": "Saturer une ressource avec du trafic massif depuis plusieurs sources", "diff": "easy", "exp": "DDoS (Distributed Denial of Service) utilise un botnet pour saturer une cible."},
                {"q": "Quel protocole est utilisé pour la résolution d'adresses MAC ?", "opts": ["ARP","DNS","DHCP","ICMP"], "a": "ARP", "diff": "easy", "exp": "ARP (Address Resolution Protocol) mappe les adresses IP aux adresses MAC."},
            ]
        },
        # ── OSINT ──
        {
            "title": "OSINT — Reconnaissance Passive",
            "domain": "osint", "difficulty": "easy", "pass_score": 60,
            "description": "Techniques de collecte d'informations sans interaction directe avec la cible.",
            "questions": [
                {"q": "Que signifie OSINT ?", "opts": ["Open Source Intelligence","Offensive Security Intelligence","Online System Intrusion Test","Open System Information Network"], "a": "Open Source Intelligence", "diff": "easy", "exp": "OSINT désigne la collecte d'informations à partir de sources publiquement accessibles."},
                {"q": "Quel moteur de recherche est spécialisé dans la recherche d'appareils connectés ?", "opts": ["Shodan","Google","DuckDuckGo","Bing"], "a": "Shodan", "diff": "easy", "exp": "Shodan indexe les bannières des services réseau exposés sur Internet."},
                {"q": "Qu'est-ce que le Google Dorking ?", "opts": ["Utiliser des opérateurs Google avancés pour trouver des infos sensibles","Scanner des vulnérabilités avec Google","Créer de faux profils Google","Attaquer Gmail"], "a": "Utiliser des opérateurs Google avancés pour trouver des infos sensibles", "diff": "easy", "exp": "Ex: site:target.com filetype:pdf ou inurl:admin pour trouver des ressources exposées."},
                {"q": "Quel outil permet d'obtenir des informations WHOIS sur un domaine ?", "opts": ["whois","nmap","dig","curl"], "a": "whois", "diff": "easy", "exp": "La commande whois retourne les informations d'enregistrement d'un domaine."},
                {"q": "Qu'est-ce que theHarvester ?", "opts": ["Outil de collecte d'emails et sous-domaines","Scanner de vulnérabilités web","Framework d'exploitation","Analyseur de trafic réseau"], "a": "Outil de collecte d'emails et sous-domaines", "diff": "easy", "exp": "theHarvester agrège des données depuis Google, Bing, LinkedIn et autres sources publiques."},
            ]
        },
        # ── CRYPTO ──
        {
            "title": "Cryptographie — Fondamentaux",
            "domain": "crypto", "difficulty": "medium", "pass_score": 65,
            "description": "Algorithmes de chiffrement, hachage, PKI et protocoles cryptographiques.",
            "questions": [
                {"q": "Quelle est la différence entre chiffrement symétrique et asymétrique ?", "opts": ["Symétrique: même clé; Asymétrique: paire public/privé","Symétrique: plus sécurisé; Asymétrique: plus rapide","Symétrique: pour le web; Asymétrique: pour les emails","Il n'y a pas de différence"], "a": "Symétrique: même clé; Asymétrique: paire public/privé", "diff": "medium", "exp": "AES est symétrique, RSA est asymétrique. TLS utilise les deux: asymétrique pour l'échange de clé, symétrique pour les données."},
                {"q": "Qu'est-ce qu'un hash MD5 ?", "opts": ["Fonction de hachage produisant 128 bits, considérée non sûre","Algorithme de chiffrement symétrique","Protocole d'échange de clés","Type de certificat SSL"], "a": "Fonction de hachage produisant 128 bits, considérée non sûre", "diff": "medium", "exp": "MD5 est vulnérable aux collisions depuis 2004. On préfère SHA-256 ou SHA-3."},
                {"q": "Qu'est-ce qu'une attaque rainbow table ?", "opts": ["Tables précalculées de hashs pour cracker des mots de passe","Attaque par force brute sur AES","Technique de fuzzing web","Type de phishing"], "a": "Tables précalculées de hashs pour cracker des mots de passe", "diff": "medium", "exp": "Les rainbow tables sont contrecarrées par le salage (salt) des mots de passe."},
                {"q": "Quel algorithme est recommandé pour le chiffrement symétrique en 2024 ?", "opts": ["AES-256-GCM","DES","RC4","MD5"], "a": "AES-256-GCM", "diff": "medium", "exp": "AES-256-GCM offre confidentialité et intégrité (AEAD). DES et RC4 sont obsolètes."},
                {"q": "Que fait le protocole TLS ?", "opts": ["Chiffre les communications réseau et authentifie le serveur","Compresse les données web","Gère les DNS","Filtre les paquets réseau"], "a": "Chiffre les communications réseau et authentifie le serveur", "diff": "medium", "exp": "TLS (Transport Layer Security) remplace SSL et sécurise HTTPS, SMTPS, etc."},
            ]
        },
        # ── FORENSICS ──
        {
            "title": "Digital Forensics — Introduction",
            "domain": "forensics", "difficulty": "medium", "pass_score": 60,
            "description": "Analyse de preuves numériques, mémoire, disques et logs.",
            "questions": [
                {"q": "Qu'est-ce que la volatilité en forensics ?", "opts": ["Données perdues à l'extinction (RAM, cache)","Niveau de chiffrement d'un disque","Type de malware","Protocole réseau"], "a": "Données perdues à l'extinction (RAM, cache)", "diff": "medium", "exp": "L'ordre de volatilité guide la collecte: RAM en premier, puis swap, disques, logs distants."},
                {"q": "Quel outil est utilisé pour l'analyse de dump mémoire ?", "opts": ["Volatility","Wireshark","Burp Suite","Nmap"], "a": "Volatility", "diff": "medium", "exp": "Volatility Framework est le standard pour analyser les dumps de mémoire RAM."},
                {"q": "Qu'est-ce qu'un MFT en NTFS ?", "opts": ["Master File Table — répertoire principal du système de fichiers","Memory Forensics Tool","Malware File Tracker","Multi-Format Transfer"], "a": "Master File Table — répertoire principal du système de fichiers", "diff": "medium", "exp": "Le MFT de NTFS contient les métadonnées de tous les fichiers, y compris supprimés."},
                {"q": "Quelle commande Linux affiche les connexions réseau actives ?", "opts": ["netstat -an","ls -la","ps aux","df -h"], "a": "netstat -an", "diff": "medium", "exp": "netstat -an liste toutes les connexions TCP/UDP actives et les ports en écoute."},
                {"q": "Qu'est-ce que le carving de fichiers ?", "opts": ["Récupérer des fichiers depuis un disque sans système de fichiers","Chiffrer une image disque","Analyser des logs système","Scanner un réseau"], "a": "Récupérer des fichiers depuis un disque sans système de fichiers", "diff": "medium", "exp": "Le file carving cherche des signatures de fichiers (magic bytes) dans des données brutes."},
            ]
        },
        # ── MALWARE ──
        {
            "title": "Analyse de Malware — Bases",
            "domain": "malware", "difficulty": "hard", "pass_score": 65,
            "description": "Reverse engineering, analyse statique/dynamique et techniques d'évasion.",
            "questions": [
                {"q": "Qu'est-ce que l'analyse statique de malware ?", "opts": ["Analyser le code sans l'exécuter","Exécuter le malware dans un sandbox","Scanner le réseau pour des IOCs","Analyser les logs système"], "a": "Analyser le code sans l'exécuter", "diff": "hard", "exp": "L'analyse statique examine le binaire (strings, imports, PE headers) sans l'exécuter."},
                {"q": "Quel outil permet de désassembler un binaire Windows ?", "opts": ["IDA Pro","Wireshark","Nmap","Burp Suite"], "a": "IDA Pro", "diff": "hard", "exp": "IDA Pro est le désassembleur/décompilateur de référence. Ghidra (NSA, gratuit) est une alternative."},
                {"q": "Qu'est-ce qu'un packed malware ?", "opts": ["Malware compressé/chiffré pour éviter la détection statique","Malware distribué en archive ZIP","Virus qui se propage par email","Ransomware qui chiffre les fichiers"], "a": "Malware compressé/chiffré pour éviter la détection statique", "diff": "hard", "exp": "Le packing (UPX, custom packers) rend la signature AV inefficace sur le binaire statique."},
                {"q": "Qu'est-ce qu'un sandbox en analyse malware ?", "opts": ["Environnement isolé pour exécuter et analyser un malware en sécurité","Technique de chiffrement","Type de rootkit","Méthode de phishing"], "a": "Environnement isolé pour exécuter et analyser un malware en sécurité", "diff": "hard", "exp": "Cuckoo Sandbox, Any.run et Joe Sandbox permettent l'analyse dynamique automatisée."},
                {"q": "Qu'est-ce qu'un IOC ?", "opts": ["Indicator of Compromise — artefact indiquant une compromission","Input/Output Controller","Internet Operations Center","Index of Commands"], "a": "Indicator of Compromise — artefact indiquant une compromission", "diff": "hard", "exp": "IOCs : hash de fichier, IP malveillante, domaine C2, clé de registre, mutex créé par le malware."},
            ]
        },
        # ── SOCIAL ──
        {
            "title": "Ingénierie Sociale",
            "domain": "social", "difficulty": "easy", "pass_score": 60,
            "description": "Techniques de manipulation humaine, phishing et pretexting.",
            "questions": [
                {"q": "Qu'est-ce que le spear phishing ?", "opts": ["Phishing ciblé sur une personne spécifique","Phishing par SMS","Phishing de masse","Phishing vocal"], "a": "Phishing ciblé sur une personne spécifique", "diff": "easy", "exp": "Le spear phishing utilise des infos personnelles (OSINT) pour rendre l'attaque crédible."},
                {"q": "Qu'est-ce que le vishing ?", "opts": ["Phishing par appel vocal","Phishing par email","Phishing par SMS","Phishing par QR code"], "a": "Phishing par appel vocal", "diff": "easy", "exp": "Le vishing (voice phishing) exploite les appels téléphoniques pour extorquer des informations."},
                {"q": "Qu'est-ce que le pretexting ?", "opts": ["Créer un scénario fictif pour manipuler une victime","Type de malware","Technique de scan réseau","Méthode de chiffrement"], "a": "Créer un scénario fictif pour manipuler une victime", "diff": "easy", "exp": "Le pretexting consiste à se faire passer pour quelqu'un d'autre (technicien, banquier...)."},
                {"q": "Quel est le principal vecteur d'attaque du phishing ?", "opts": ["Email avec lien ou pièce jointe malveillant","Réseau WiFi public","Clé USB abandonnée","Faux site web sans email"], "a": "Email avec lien ou pièce jointe malveillant", "diff": "easy", "exp": "L'email reste le vecteur #1. Les liens pointent vers des faux sites, les PJ contiennent des malwares."},
            ]
        },
        # ── CLOUD ──
        {
            "title": "Sécurité Cloud — AWS/Azure",
            "domain": "cloud", "difficulty": "medium", "pass_score": 65,
            "description": "Misconfiguration, IAM, S3 public, metadata service et attaques cloud.",
            "questions": [
                {"q": "Qu'est-ce qu'un bucket S3 public mal configuré ?", "opts": ["Bucket AWS accessible publiquement exposant des données","Serveur de stockage chiffré","Type de base de données cloud","Service de monitoring AWS"], "a": "Bucket AWS accessible publiquement exposant des données", "diff": "medium", "exp": "Des millions de données ont été exposées via des buckets S3 publics. Toujours vérifier les ACLs."},
                {"q": "Qu'est-ce que le service de métadonnées EC2 (IMDS) ?", "opts": ["API interne 169.254.169.254 exposant les credentials IAM de l'instance","Service de monitoring","Base de données de configuration","API de facturation AWS"], "a": "API interne 169.254.169.254 exposant les credentials IAM de l'instance", "diff": "medium", "exp": "Une SSRF vers 169.254.169.254 peut récupérer les credentials IAM. IMDSv2 atténue ce risque."},
                {"q": "Qu'est-ce que l'IAM en AWS ?", "opts": ["Identity and Access Management — gestion des droits et accès","Internet Access Module","Internal Application Manager","Integrated Authentication Method"], "a": "Identity and Access Management — gestion des droits et accès", "diff": "medium", "exp": "IAM gère qui peut faire quoi sur quelles ressources AWS. La misconfiguration IAM est la 1ère cause de brèches cloud."},
                {"q": "Quel est le principe de least privilege ?", "opts": ["Donner uniquement les permissions minimales nécessaires","Chiffrer toutes les données","Activer MFA sur tous les comptes","Utiliser des VPNs pour tous les accès"], "a": "Donner uniquement les permissions minimales nécessaires", "diff": "medium", "exp": "Least privilege limite l'impact en cas de compromission d'un compte ou service."},
            ]
        },
    ]

    for qz in quizzes_data:
        cur = conn.execute(
            "INSERT INTO quizzes(title,domain,difficulty,description,pass_score,created_by) VALUES(?,?,?,?,?,?)",
            (qz["title"], qz["domain"], qz["difficulty"], qz["description"], qz["pass_score"], admin_id)
        )
        qid = cur.lastrowid
        for i, q in enumerate(qz["questions"]):
            conn.execute(
                "INSERT INTO questions(quiz_id,question,options,answer,difficulty,explanation,position) VALUES(?,?,?,?,?,?,?)",
                (qid, q["q"], json.dumps(q["opts"], ensure_ascii=False), q["a"], q["diff"], q.get("exp",""), i)
            )
    conn.commit()


# ─────────────────────────────────────────
#  JWT
# ─────────────────────────────────────────
def create_token(uid: int, role: str) -> str:
    exp = datetime.datetime.utcnow() + datetime.timedelta(days=7)
    return jwt.encode({"sub": str(uid), "role": role, "exp": exp}, SECRET_KEY, algorithm=ALGORITHM)


def get_current_user(request: Request, db: sqlite3.Connection = Depends(get_db)) -> dict:
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        raise HTTPException(401, "Token manquant")
    token = header[7:].strip()
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError as e:
        raise HTTPException(401, f"Token invalide: {e}")
    user = db.execute("SELECT * FROM users WHERE id=?", (int(payload["sub"]),)).fetchone()
    if not user:
        raise HTTPException(401, "Utilisateur introuvable")
    return dict(user)


def get_admin(request: Request, db: sqlite3.Connection = Depends(get_db)) -> dict:
    user = get_current_user(request, db)
    if user["role"] != "admin":
        raise HTTPException(403, "Accès admin requis")
    return user


# ─────────────────────────────────────────
#  MODELS
# ─────────────────────────────────────────
class RegisterBody(BaseModel):
    username: str
    email:    str
    password: str

class LoginBody(BaseModel):
    email:    str
    password: str

class QuestionIn(BaseModel):
    question:    str
    options:     List[str]
    answer:      str
    difficulty:  str = "medium"
    explanation: str = ""

class QuizIn(BaseModel):
    title:       str
    domain:      str
    difficulty:  str = "medium"
    description: str = ""
    pass_score:  int = 60
    questions:   List[QuestionIn]

class AnswerIn(BaseModel):
    question_id: int
    selected:    str

class AttemptIn(BaseModel):
    quiz_id:   int
    answers:   List[AnswerIn]
    time_secs: int = 0


# ─────────────────────────────────────────
#  HELPERS
# ─────────────────────────────────────────
def load_quiz(db, quiz_id: int, hide_answers: bool = True) -> Optional[dict]:
    row = db.execute("SELECT * FROM quizzes WHERE id=?", (quiz_id,)).fetchone()
    if not row:
        return None
    q = dict(row)
    qs = db.execute("SELECT * FROM questions WHERE quiz_id=? ORDER BY position", (quiz_id,)).fetchall()
    result_qs = []
    for r in qs:
        qd = dict(r)
        qd["options"] = json.loads(qd["options"])
        if hide_answers:
            qd.pop("answer", None)
            qd.pop("explanation", None)
        result_qs.append(qd)
    q["questions"] = result_qs
    stats = db.execute("SELECT COUNT(*) as cnt, AVG(score) as avg FROM attempts WHERE quiz_id=?", (quiz_id,)).fetchone()
    q["attempt_count"] = stats["cnt"] or 0
    q["avg_score"]     = round(stats["avg"]) if stats["avg"] else None
    domain_info = next((d for d in DOMAINS if d["id"] == q["domain"]), None)
    q["domain_info"] = domain_info
    return q


# ─────────────────────────────────────────
#  ROUTES — AUTH
# ─────────────────────────────────────────
@app.post("/api/auth/register", status_code=201)
def register(body: RegisterBody, db: sqlite3.Connection = Depends(get_db)):
    username = body.username.strip()
    email    = body.email.strip().lower()
    if not all([username, email, body.password]):
        raise HTTPException(400, "Tous les champs sont obligatoires")
    if len(body.password) < 6:
        raise HTTPException(400, "Mot de passe trop court (min 6 caractères)")
    if db.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone():
        raise HTTPException(409, "Email déjà utilisé")
    if db.execute("SELECT id FROM users WHERE username=?", (username,)).fetchone():
        raise HTTPException(409, "Nom d'utilisateur déjà pris")
    hashed = _bcrypt.hashpw(body.password.encode(), _bcrypt.gensalt()).decode()
    cur = db.execute("INSERT INTO users(username,email,password,role) VALUES(?,?,?,?)",
                     (username, email, hashed, "user"))
    db.commit()
    uid = cur.lastrowid
    return {"token": create_token(uid, "user"),
            "user": {"id": uid, "username": username, "email": email, "role": "user"}}


@app.post("/api/auth/login")
def login(body: LoginBody, db: sqlite3.Connection = Depends(get_db)):
    email = body.email.strip().lower()
    user  = db.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if not user or not _bcrypt.checkpw(body.password.encode(), user["password"].encode()):
        raise HTTPException(401, "Email ou mot de passe incorrect")
    u = dict(user)
    return {"token": create_token(u["id"], u["role"]),
            "user": {"id": u["id"], "username": u["username"], "email": u["email"], "role": u["role"]}}


@app.get("/api/auth/me")
def me(current_user: dict = Depends(get_current_user)):
    return {k: current_user[k] for k in ["id","username","email","role","created_at"]}


# ─────────────────────────────────────────
#  ROUTES — DOMAINS
# ─────────────────────────────────────────
@app.get("/api/domains")
def list_domains(current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    result = []
    for d in DOMAINS:
        stats = db.execute(
            "SELECT COUNT(*) as qcount FROM quizzes WHERE domain=?", (d["id"],)
        ).fetchone()
        user_stats = db.execute("""
            SELECT COUNT(DISTINCT a.quiz_id) as attempted,
                   AVG(a.score) as avg_score
            FROM   attempts a
            JOIN   quizzes  q ON q.id = a.quiz_id
            WHERE  a.user_id=? AND q.domain=?
        """, (current_user["id"], d["id"])).fetchone()
        result.append({
            **d,
            "quiz_count":    stats["qcount"],
            "user_attempted": user_stats["attempted"] or 0,
            "user_avg":      round(user_stats["avg_score"]) if user_stats["avg_score"] else None,
        })
    return result


# ─────────────────────────────────────────
#  ROUTES — QUIZZES
# ─────────────────────────────────────────
@app.get("/api/quizzes")
def list_quizzes(
    domain: Optional[str] = None,
    difficulty: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db)
):
    sql = "SELECT id FROM quizzes WHERE 1=1"
    params = []
    if domain:
        sql += " AND domain=?"; params.append(domain)
    if difficulty:
        sql += " AND difficulty=?"; params.append(difficulty)
    sql += " ORDER BY domain, difficulty, created_at"
    rows  = db.execute(sql, params).fetchall()
    hide  = current_user["role"] != "admin"
    return [load_quiz(db, r["id"], hide_answers=hide) for r in rows]


@app.get("/api/quizzes/{quiz_id}")
def get_quiz(quiz_id: int, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    q = load_quiz(db, quiz_id, hide_answers=(current_user["role"] != "admin"))
    if not q:
        raise HTTPException(404, "Quiz introuvable")
    return q


@app.post("/api/quizzes", status_code=201)
def create_quiz(body: QuizIn, current_user: dict = Depends(get_admin), db: sqlite3.Connection = Depends(get_db)):
    if not body.title.strip():
        raise HTTPException(400, "Titre obligatoire")
    if not body.questions:
        raise HTTPException(400, "Au moins une question requise")
    if body.domain not in [d["id"] for d in DOMAINS]:
        raise HTTPException(400, f"Domaine invalide. Valeurs: {[d['id'] for d in DOMAINS]}")
    cur = db.execute(
        "INSERT INTO quizzes(title,domain,difficulty,description,pass_score,created_by) VALUES(?,?,?,?,?,?)",
        (body.title.strip(), body.domain, body.difficulty, body.description, body.pass_score, current_user["id"])
    )
    qid = cur.lastrowid
    for i, q in enumerate(body.questions):
        db.execute(
            "INSERT INTO questions(quiz_id,question,options,answer,difficulty,explanation,position) VALUES(?,?,?,?,?,?,?)",
            (qid, q.question, json.dumps(q.options, ensure_ascii=False), q.answer, q.difficulty, q.explanation, i)
        )
    db.commit()
    return load_quiz(db, qid, hide_answers=False)


@app.delete("/api/quizzes/{quiz_id}")
def delete_quiz(quiz_id: int, current_user: dict = Depends(get_admin), db: sqlite3.Connection = Depends(get_db)):
    if not db.execute("SELECT id FROM quizzes WHERE id=?", (quiz_id,)).fetchone():
        raise HTTPException(404, "Quiz introuvable")
    db.execute("DELETE FROM attempts  WHERE quiz_id=?", (quiz_id,))
    db.execute("DELETE FROM questions WHERE quiz_id=?", (quiz_id,))
    db.execute("DELETE FROM quizzes   WHERE id=?",      (quiz_id,))
    db.commit()
    return {"message": "Quiz supprimé"}


# ─────────────────────────────────────────
#  ROUTES — ATTEMPTS
# ─────────────────────────────────────────
@app.post("/api/attempts", status_code=201)
def submit_attempt(body: AttemptIn, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    quiz = db.execute("SELECT * FROM quizzes WHERE id=?", (body.quiz_id,)).fetchone()
    if not quiz:
        raise HTTPException(404, "Quiz introuvable")
    questions = db.execute("SELECT * FROM questions WHERE quiz_id=? ORDER BY position", (body.quiz_id,)).fetchall()
    ans_map   = {a.question_id: a.selected for a in body.answers}
    correct   = 0
    log       = []
    for q in questions:
        selected   = ans_map.get(q["id"])
        is_correct = selected == q["answer"]
        if is_correct: correct += 1
        log.append({"question_id": q["id"], "question": q["question"],
                    "selected": selected, "correct_answer": q["answer"],
                    "explanation": q["explanation"], "is_correct": is_correct})
    total  = len(questions)
    score  = round(correct / total * 100) if total else 0
    passed = 1 if score >= dict(quiz)["pass_score"] else 0
    cur = db.execute(
        "INSERT INTO attempts(user_id,quiz_id,score,correct,wrong,total,passed,time_secs,answers) VALUES(?,?,?,?,?,?,?,?,?)",
        (current_user["id"], body.quiz_id, score, correct, total-correct, total, passed, body.time_secs,
         json.dumps(log, ensure_ascii=False))
    )
    db.commit()
    return {"id": cur.lastrowid, "score": score, "correct": correct, "wrong": total-correct,
            "total": total, "passed": bool(passed), "pass_score": dict(quiz)["pass_score"],
            "time_secs": body.time_secs, "answers": log}


@app.get("/api/attempts/me")
def my_attempts(current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    rows = db.execute("""
        SELECT a.id, a.score, a.correct, a.wrong, a.total, a.passed, a.time_secs, a.finished_at,
               q.title AS quiz_title, q.domain, q.difficulty
        FROM   attempts a JOIN quizzes q ON q.id = a.quiz_id
        WHERE  a.user_id=? ORDER BY a.finished_at DESC
    """, (current_user["id"],)).fetchall()
    return [dict(r) for r in rows]


@app.get("/api/leaderboard")
def leaderboard(db: sqlite3.Connection = Depends(get_db), current_user: dict = Depends(get_current_user)):
    rows = db.execute("""
        SELECT u.username, u.id,
               COUNT(a.id) as attempts,
               ROUND(AVG(a.score)) as avg_score,
               SUM(a.passed) as wins
        FROM   attempts a JOIN users u ON u.id = a.user_id
        WHERE  u.role != 'admin'
        GROUP  BY u.id
        ORDER  BY avg_score DESC, wins DESC
        LIMIT  20
    """).fetchall()
    return [dict(r) for r in rows]


# ─────────────────────────────────────────
#  ROUTES — ADMIN
# ─────────────────────────────────────────
@app.get("/api/admin/stats")
def admin_stats(current_user: dict = Depends(get_admin), db: sqlite3.Connection = Depends(get_db)):
    return {
        "users":    db.execute("SELECT COUNT(*) as c FROM users WHERE role='user'").fetchone()["c"],
        "quizzes":  db.execute("SELECT COUNT(*) as c FROM quizzes").fetchone()["c"],
        "attempts": db.execute("SELECT COUNT(*) as c FROM attempts").fetchone()["c"],
        "avg_score": (lambda r: round(r["avg"]) if r["avg"] else None)(
            db.execute("SELECT AVG(score) as avg FROM attempts").fetchone()),
        "by_domain": [dict(r) for r in db.execute("""
            SELECT q.domain, COUNT(a.id) as attempts, ROUND(AVG(a.score)) as avg_score
            FROM   attempts a JOIN quizzes q ON q.id = a.quiz_id
            GROUP  BY q.domain ORDER BY attempts DESC
        """).fetchall()],
        "recent": [dict(r) for r in db.execute("""
            SELECT a.score, a.passed, a.finished_at, u.username, q.title, q.domain
            FROM   attempts a JOIN users u ON u.id=a.user_id JOIN quizzes q ON q.id=a.quiz_id
            ORDER  BY a.finished_at DESC LIMIT 15
        """).fetchall()]
    }


@app.get("/api/admin/attempts")
def admin_attempts(quiz_id: Optional[int] = None, current_user: dict = Depends(get_admin), db: sqlite3.Connection = Depends(get_db)):
    if quiz_id:
        rows = db.execute("""SELECT a.*,u.username,q.title as quiz_title,q.domain
            FROM attempts a JOIN users u ON u.id=a.user_id JOIN quizzes q ON q.id=a.quiz_id
            WHERE a.quiz_id=? ORDER BY a.finished_at DESC""", (quiz_id,)).fetchall()
    else:
        rows = db.execute("""SELECT a.*,u.username,q.title as quiz_title,q.domain
            FROM attempts a JOIN users u ON u.id=a.user_id JOIN quizzes q ON q.id=a.quiz_id
            ORDER BY a.finished_at DESC""").fetchall()
    return [dict(r) for r in rows]


@app.get("/api/admin/users")
def admin_users(current_user: dict = Depends(get_admin), db: sqlite3.Connection = Depends(get_db)):
    users = [dict(r) for r in db.execute(
        "SELECT id,username,email,role,created_at FROM users ORDER BY created_at DESC").fetchall()]
    for u in users:
        s = db.execute("SELECT COUNT(*) as c, AVG(score) as avg FROM attempts WHERE user_id=?", (u["id"],)).fetchone()
        u["attempt_count"] = s["c"] or 0
        u["avg_score"] = round(s["avg"]) if s["avg"] else None
    return users


# ─────────────────────────────────────────
#  HEALTH + FRONTEND
# ─────────────────────────────────────────
@app.get("/api/health")
def health():
    return {"status": "ok", "app": "CyberQuiz", "version": "1.0"}


@app.get("/")
def serve_index():
    f = BASE_DIR / "index.html"
    return FileResponse(str(f)) if f.exists() else JSONResponse({"error": "index.html not found"}, 404)


@app.on_event("startup")
def startup():
    init_db()
    print("\n  🔐 CyberQuiz running → http://localhost:5000\n")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=5000, reload=False)
