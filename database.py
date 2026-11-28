import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "data" / "parking.db"
TOTAL_PLACES = 30


def get_connection():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS pointages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date_jour TEXT NOT NULL,
                plaque TEXT NOT NULL,
                heure_entree TEXT NOT NULL,
                heure_sortie TEXT,
                duree TEXT,
                statut TEXT NOT NULL DEFAULT 'En cours'
            )
            """
        )
        conn.commit()


def pointer_entree(plaque: str):
    plaque = " ".join(plaque.strip().split())
    if not plaque:
        return False, "Veuillez saisir ou détecter une plaque."

    with get_connection() as conn:
        deja_la = conn.execute(
            "SELECT id FROM pointages WHERE plaque = ? AND statut = 'En cours'",
            (plaque,),
        ).fetchone()
        if deja_la:
            return False, f"Véhicule {plaque} déjà présent dans le parking."

        now = datetime.now()
        conn.execute(
            """
            INSERT INTO pointages (date_jour, plaque, heure_entree, statut)
            VALUES (?, ?, ?, 'En cours')
            """,
            (now.strftime("%d/%m/%Y"), plaque, now.strftime("%H:%M:%S")),
        )
        conn.commit()
    return True, f"Entrée enregistrée : {plaque}"


def pointer_sortie(plaque: str):
    plaque = " ".join(plaque.strip().split())
    if not plaque:
        return False, "Veuillez saisir ou détecter une plaque."

    with get_connection() as conn:
        ligne = conn.execute(
            """
            SELECT id, date_jour, heure_entree
            FROM pointages
            WHERE plaque = ? AND statut = 'En cours'
            ORDER BY id DESC LIMIT 1
            """,
            (plaque,),
        ).fetchone()
        if not ligne:
            return False, f"Aucune entrée active trouvée pour {plaque}."

        now = datetime.now()
        heure_sortie = now.strftime("%H:%M:%S")
        dt_e = datetime.strptime(
            f"{ligne['date_jour']} {ligne['heure_entree']}", "%d/%m/%Y %H:%M:%S"
        )
        dt_s = datetime.strptime(
            f"{ligne['date_jour']} {heure_sortie}", "%d/%m/%Y %H:%M:%S"
        )
        if dt_s < dt_e:
            dt_s = dt_s.replace(day=dt_s.day + 1)

        minutes = int((dt_s - dt_e).total_seconds() // 60)
        duree = f"{minutes // 60}h {minutes % 60:02d}min" if minutes >= 60 else f"{minutes} min"

        conn.execute(
            """
            UPDATE pointages
            SET heure_sortie = ?, duree = ?, statut = 'Terminé'
            WHERE id = ?
            """,
            (heure_sortie, duree, ligne["id"]),
        )
        conn.commit()
    return True, f"Sortie enregistrée : {plaque} ({duree})"


def get_stats():
    with get_connection() as conn:
        entrees = conn.execute("SELECT COUNT(*) FROM pointages").fetchone()[0]
        sorties = conn.execute(
            "SELECT COUNT(*) FROM pointages WHERE statut = 'Terminé'"
        ).fetchone()[0]
        en_cours = conn.execute(
            "SELECT COUNT(*) FROM pointages WHERE statut = 'En cours'"
        ).fetchone()[0]
    return {
        "entrees": entrees,
        "sorties": sorties,
        "places_disponibles": max(0, TOTAL_PLACES - en_cours),
        "total_places": TOTAL_PLACES,
    }


def get_historique(recherche: str = ""):
    with get_connection() as conn:
        if recherche.strip():
            rows = conn.execute(
                """
                SELECT id, date_jour, plaque, heure_entree, heure_sortie, duree, statut
                FROM pointages
                WHERE plaque LIKE ?
                ORDER BY id DESC
                """,
                (f"%{recherche.strip()}%",),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT id, date_jour, plaque, heure_entree, heure_sortie, duree, statut
                FROM pointages
                ORDER BY id DESC
                """
            ).fetchall()
    return [dict(r) for r in rows]