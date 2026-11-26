"""Outil local `consulter_garantie` : interroge le registre des garanties en LECTURE SEULE."""
import sqlite3
from datetime import date
from pathlib import Path

from langchain.tools import tool

REGISTRE = Path(__file__).resolve().parent / "data" / "registre_garanties.db"


def _ajouter_mois(d: date, mois: int) -> date:
    annee, m = divmod(d.month - 1 + mois, 12)
    jour = min(d.day, [31, 29 if (d.year + annee) % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m])
    return date(d.year + annee, m + 1, jour)


def lire_garantie(numero_serie: str, aujourd_hui: date | None = None) -> dict:
    # mode=ro : toute tentative d'écriture lève sqlite3.OperationalError
    with sqlite3.connect(f"file:{REGISTRE.as_posix()}?mode=ro", uri=True) as con:
        con.row_factory = sqlite3.Row
        row = con.execute("SELECT * FROM garanties WHERE numero_serie = ?",
                          (numero_serie.strip().upper(),)).fetchone()
    if row is None:
        return {"numero_serie": numero_serie, "trouve": False,
                "message": "Numéro de série inconnu dans le registre des garanties."}
    aujourd_hui = aujourd_hui or date.today()
    achat = date.fromisoformat(row["date_achat"])
    fin = _ajouter_mois(achat, row["duree_mois"])
    return {
        "numero_serie": row["numero_serie"],
        "trouve": True,
        "modele": row["modele"],
        "date_achat": achat.isoformat(),
        "duree_mois": row["duree_mois"],
        "date_fin_garantie": fin.isoformat(),
        "sous_garantie": aujourd_hui <= fin,
        "jours_restants": max(0, (fin - aujourd_hui).days),
        "date_verification": aujourd_hui.isoformat(),
        "revendeur": row["revendeur"],
    }


@tool
def consulter_garantie(numero_serie: str) -> dict:
    """Consulte le registre des garanties (lecture seule) à partir d'un numéro de série
    (ex: PX200-0042). Retourne le modèle, la date d'achat, la date de fin de garantie
    et si l'appareil est encore sous garantie."""
    print(f"[tool] consulter_garantie({numero_serie})")
    return lire_garantie(numero_serie)
