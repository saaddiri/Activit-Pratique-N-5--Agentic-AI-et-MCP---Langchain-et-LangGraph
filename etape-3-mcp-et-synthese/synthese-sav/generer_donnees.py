"""
Génère les données de démonstration du SAV (déjà fournies dans data/, à relancer seulement si besoin) :

    data/manuels/manuel_PX-200.pdf     manuel d'imprimante avec texte + figures (pictogrammes, schémas)
    data/manuels/manuel_TV-55.pdf      second manuel (téléviseur) pour vérifier que le RAG cible le bon appareil
    data/photos/img_px200_01.png       photo de l'écran envoyée par le client (exemple 1 de l'énoncé)
    data/registre_garanties.db         registre SQLite des garanties (ouvert en lecture seule par l'agent)

    python generer_donnees.py
"""
import sqlite3
from pathlib import Path

import pymupdf as fitz
from PIL import Image, ImageDraw, ImageFont

DATA = Path(__file__).resolve().parent / "data"
TMP = DATA / "_tmp_figures"


def font(size):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default(size=size)


# ------------------------------------------------------------------ pictogrammes
def draw_icon(d: ImageDraw.ImageDraw, kind: str, cx: int, cy: int, r: int, color: str):
    if kind == "goutte":
        d.ellipse([cx - r * 0.6, cy - r * 0.1, cx + r * 0.6, cy + r * 0.9], fill=color)
        d.polygon([(cx, cy - r), (cx - r * 0.55, cy + r * 0.25), (cx + r * 0.55, cy + r * 0.25)], fill=color)
    elif kind == "bourrage":
        d.polygon([(cx, cy - r), (cx - r, cy + r * 0.8), (cx + r, cy + r * 0.8)], fill=color)
        d.rectangle([cx - r * 0.08, cy - r * 0.45, cx + r * 0.08, cy + r * 0.3], fill="white")
        d.ellipse([cx - r * 0.1, cy + r * 0.45, cx + r * 0.1, cy + r * 0.65], fill="white")
    elif kind == "papier":
        d.rectangle([cx - r * 0.6, cy - r, cx + r * 0.6, cy + r], outline=color, width=6)
        d.line([cx - r, cy + r, cx + r, cy - r], fill=color, width=8)
    elif kind == "wifi":
        for k in (1.0, 0.68, 0.36):
            d.arc([cx - r * k, cy - r * k + r * 0.4, cx + r * k, cy + r * k + r * 0.4], 220, 320, fill=color, width=7)
        d.ellipse([cx - 7, cy + r * 0.3, cx + 7, cy + r * 0.3 + 14], fill=color)
    elif kind == "tete":
        d.rectangle([cx - r, cy - r * 0.5, cx + r, cy + r * 0.5], outline=color, width=6)
        for i in range(-2, 3):
            d.line([cx + i * r * 0.35, cy + r * 0.5, cx + i * r * 0.35, cy + r * 0.9], fill=color, width=5)


PICTOS = [
    ("goutte", "#f39c12", "Goutte orange"),
    ("bourrage", "#e74c3c", "Triangle rouge"),
    ("papier", "#e67e22", "Feuille barrée"),
    ("wifi", "#2980b9", "Ondes bleues"),
    ("tete", "#8e44ad", "Tête d'impression"),
]


def figure_pictogrammes(path: Path):
    img = Image.new("RGB", (1000, 300), "white")
    d = ImageDraw.Draw(img)
    for i, (kind, color, label) in enumerate(PICTOS):
        cx = 100 + i * 200
        d.rounded_rectangle([cx - 80, 30, cx + 80, 210], 18, outline="#999", width=3)
        draw_icon(d, kind, cx, 115, 55, color)
        d.text((cx, 245), f"P{i + 1}", fill="black", font=font(28), anchor="mm")
        d.text((cx, 280), label, fill="#333", font=font(18), anchor="mm")
    img.save(path)


def figure_bourrage(path: Path):
    img = Image.new("RGB", (900, 380), "white")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([150, 120, 750, 320], 20, outline="black", width=5)      # corps
    d.rectangle([250, 60, 650, 125], outline="black", width=4)                   # bac d'entrée
    d.rectangle([700, 150, 760, 290], outline="#e74c3c", width=6)                # capot arrière
    d.text((780, 200), "A : capot\narrière", fill="#e74c3c", font=font(22))
    d.rectangle([300, 300, 600, 350], outline="#2980b9", width=6)                # bac de sortie
    d.text((310, 355), "B : bac de sortie", fill="#2980b9", font=font(22), anchor="lt")
    d.line([450, 60, 450, 20], fill="black", width=4)
    d.text((20, 20), "Vue arrière PX-200 - zones de bourrage", fill="black", font=font(24))
    img.save(path)


def figure_cartouches(path: Path):
    img = Image.new("RGB", (900, 300), "white")
    d = ImageDraw.Draw(img)
    for i, (c, name) in enumerate([("black", "Noir XL-20"), ("#00a8e8", "Couleur XL-21")]):
        x = 220 + i * 320
        d.rounded_rectangle([x, 60, x + 200, 220], 14, outline="black", width=4, fill="#f4f4f4")
        d.rectangle([x + 60, 90, x + 140, 190], fill=c)
        d.text((x + 100, 250), name, fill="black", font=font(24), anchor="mm")
    d.text((20, 15), "Emplacement des cartouches (capot avant ouvert)", fill="black", font=font(24))
    img.save(path)


def figure_tv_voyant(path: Path):
    img = Image.new("RGB", (900, 260), "white")
    d = ImageDraw.Draw(img)
    for i, (c, lab) in enumerate([("#e74c3c", "Rouge fixe : veille"),
                                  ("#e74c3c", "Rouge clignotant x3 : surchauffe"),
                                  ("#27ae60", "Vert : allumé")]):
        x = 150 + i * 300
        d.ellipse([x - 40, 60, x + 40, 140], fill=c)
        if "clignotant" in lab:
            for k in range(8):
                d.line([x - 60, 50 + k * 13, x - 48, 50 + k * 13], fill=c, width=3)
        d.text((x, 190), lab, fill="black", font=font(20), anchor="mm")
    img.save(path)


def photo_client(path: Path):
    """Photo de l'écran LCD de l'imprimante du client : pictogramme triangle rouge (P2) clignotant."""
    img = Image.new("RGB", (800, 600), "#2d2d2d")
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([60, 60, 740, 540], 30, fill="#3c3c3c", outline="#111", width=8)
    d.rounded_rectangle([140, 120, 660, 420], 16, fill="#bcd4b5", outline="#111", width=6)  # LCD
    draw_icon(d, "bourrage", 400, 250, 95, "#e74c3c")
    for a in range(6):                                                                      # effet clignotement
        d.arc([270 - a * 4, 130 - a * 4, 530 + a * 4, 380 + a * 4], 200, 340, fill="#e74c3c", width=2)
    d.text((400, 395), "PX-200", fill="#111", font=font(30), anchor="mm")
    d.ellipse([370, 455, 430, 515], fill="#f5a623")                                         # voyant
    img = img.rotate(4, fillcolor="#1e1e1e", expand=False)
    img.save(path)


# ------------------------------------------------------------------ PDF
def add_page(doc, blocks):
    """blocks : liste de ('h', texte) | ('p', texte) | ('img', chemin, hauteur) ; texte en Latin-1."""
    page = doc.new_page(width=595, height=842)
    y = 50
    for b in blocks:
        if b[0] == "h":
            page.insert_textbox(fitz.Rect(50, y, 545, y + 30), b[1], fontsize=15, fontname="hebo")
            y += 32
        elif b[0] == "p":
            h = 14 * (len(b[1]) // 85 + b[1].count("\n") + 2)
            page.insert_textbox(fitz.Rect(50, y, 545, y + h), b[1], fontsize=10.5, fontname="helv")
            y += h
        elif b[0] == "img":
            page.insert_image(fitz.Rect(70, y, 525, y + b[2]), filename=str(b[1]))
            y += b[2] + 8


def manuel_px200(path: Path):
    doc = fitz.open()
    add_page(doc, [
        ("h", "Manuel utilisateur - Imprimante jet d'encre PX-200"),
        ("p", "Ce manuel décrit l'installation, l'utilisation et le dépannage de l'imprimante PX-200. "
              "Le panneau de commande comporte un écran LCD et un voyant d'état orange situé sous l'écran."),
        ("h", "1. Voyants et pictogrammes du panneau de commande"),
        ("p", "Lorsqu'une anomalie est détectée, l'écran LCD affiche un pictogramme et le voyant d'état orange "
              "clignote. La figure 1 présente les cinq pictogrammes P1 à P5."),
        ("img", TMP / "fig1_pictogrammes.png", 140),
        ("p", "Figure 1 - Pictogrammes du panneau de commande de la PX-200 (P1 à P5)."),
        ("p", "P1 - Goutte orange : niveau d'encre bas ou cartouche non reconnue. Remplacez la cartouche "
              "indiquée (voir section 3).\n"
              "P2 - Triangle rouge avec point d'exclamation, voyant orange clignotant : bourrage papier. "
              "Une feuille est coincée dans le chemin du papier. Suivez la procédure de la section 2.\n"
              "P3 - Feuille barrée : bac d'entrée vide ou papier mal chargé. Rechargez du papier A4.\n"
              "P4 - Ondes bleues clignotantes : connexion Wi-Fi en cours ; fixes : connectée.\n"
              "P5 - Tête d'impression : tête d'impression obstruée. Lancez un nettoyage depuis le menu Entretien."),
    ])
    add_page(doc, [
        ("h", "2. Résoudre un bourrage papier (pictogramme P2)"),
        ("p", "1. Appuyez sur le bouton Stop puis éteignez l'imprimante.\n"
              "2. Retirez délicatement la feuille coincée du bac de sortie (zone B, figure 2) en tirant vers vous "
              "avec les deux mains.\n"
              "3. Si la feuille n'est pas visible, ouvrez le capot arrière (zone A, figure 2) et retirez le papier.\n"
              "4. Vérifiez qu'aucun morceau de papier ne reste à l'intérieur, refermez le capot arrière.\n"
              "5. Rallumez l'imprimante : le pictogramme P2 disparaît et le voyant orange s'éteint.\n"
              "Si le pictogramme P2 reste affiché après trois tentatives, contactez le service après-vente "
              "(code erreur E-02)."),
        ("img", TMP / "fig2_bourrage.png", 190),
        ("p", "Figure 2 - Vue arrière de la PX-200 : capot arrière (A) et bac de sortie (B)."),
        ("h", "3. Remplacer une cartouche (pictogramme P1)"),
        ("p", "Ouvrez le capot avant ; le chariot se place au centre. Poussez la cartouche vers le bas pour la "
              "libérer, insérez la nouvelle cartouche (XL-20 noir, XL-21 couleur) jusqu'au déclic. "
              "N'utilisez que des cartouches d'origine : une cartouche non reconnue maintient le pictogramme P1."),
        ("img", TMP / "fig3_cartouches.png", 150),
        ("p", "Figure 3 - Emplacement des cartouches XL-20 (noir) et XL-21 (couleur)."),
    ])
    add_page(doc, [
        ("h", "4. Garantie"),
        ("p", "La PX-200 est garantie 24 mois à compter de la date d'achat figurant sur la facture. "
              "La garantie couvre les défauts de fabrication. Elle ne couvre pas les cartouches, "
              "les dommages causés par des consommables non d'origine ni les chutes. "
              "Le numéro de série (format PX200-XXXX) se trouve sur l'étiquette au dos de l'appareil."),
        ("h", "5. Caractéristiques"),
        ("p", "Vitesse : 20 pages/min en noir, 15 pages/min en couleur. Résolution : 4800 x 1200 ppp. "
              "Connectivité : USB 2.0, Wi-Fi 802.11 b/g/n. Bac d'entrée : 100 feuilles A4."),
    ])
    doc.save(path, garbage=4, deflate=True, deflate_images=True)


def manuel_tv55(path: Path):
    doc = fitz.open()
    add_page(doc, [
        ("h", "Manuel utilisateur - Téléviseur TV-55 Smart"),
        ("h", "1. Voyant de façade"),
        ("p", "Le voyant situé sous le logo indique l'état du téléviseur (figure 1). Un voyant rouge qui "
              "clignote trois fois de suite signale une surchauffe : débranchez le téléviseur pendant "
              "30 minutes et dégagez les aérations."),
        ("img", TMP / "fig_tv_voyant.png", 130),
        ("p", "Figure 1 - Signification du voyant de façade du TV-55."),
        ("h", "2. Pas d'image"),
        ("p", "Vérifiez la source d'entrée (bouton Source), le câble HDMI et que le mode économie d'énergie "
              "n'a pas éteint l'écran. Garantie : 36 mois. Numéro de série au format TV55-XXXX."),
    ])
    doc.save(path, garbage=4, deflate=True, deflate_images=True)


# ------------------------------------------------------------------ registre des garanties
def registre(path: Path):
    path.unlink(missing_ok=True)
    con = sqlite3.connect(path)
    con.execute("""CREATE TABLE garanties (
        numero_serie TEXT PRIMARY KEY, modele TEXT, date_achat TEXT,
        duree_mois INTEGER, client TEXT, revendeur TEXT)""")
    con.executemany("INSERT INTO garanties VALUES (?,?,?,?,?,?)", [
        ("PX200-0042", "Imprimante PX-200", "2025-03-14", 24, "Client 0042", "Magasin Casablanca"),
        ("PX200-0007", "Imprimante PX-200", "2023-06-02", 24, "Client 0007", "Magasin Rabat"),
        ("PX200-0115", "Imprimante PX-200", "2026-01-20", 24, "Client 0115", "Boutique en ligne"),
        ("TV55-1001", "Téléviseur TV-55 Smart", "2024-09-30", 36, "Client 1001", "Magasin Marrakech"),
    ])
    con.commit()
    con.close()


if __name__ == "__main__":
    for sub in ("manuels", "photos", "_tmp_figures"):
        (DATA / sub).mkdir(parents=True, exist_ok=True)
    figure_pictogrammes(TMP / "fig1_pictogrammes.png")
    figure_bourrage(TMP / "fig2_bourrage.png")
    figure_cartouches(TMP / "fig3_cartouches.png")
    figure_tv_voyant(TMP / "fig_tv_voyant.png")
    manuel_px200(DATA / "manuels" / "manuel_PX-200.pdf")
    manuel_tv55(DATA / "manuels" / "manuel_TV-55.pdf")
    photo_client(DATA / "photos" / "img_px200_01.png")
    registre(DATA / "registre_garanties.db")
    for f in TMP.iterdir():
        f.unlink()
    TMP.rmdir()
    print("Données générées dans", DATA)
