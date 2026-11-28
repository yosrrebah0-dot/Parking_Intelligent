import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import cv2
from PIL import Image, ImageTk

import database as db
from vision import ParkingVision


class ParkingApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Parking Intelligent - Reconnaissance des plaques tunisiennes")
        self.root.geometry("1220x760")
        self.root.configure(bg="#f1f5f9")

        db.init_db()
        self.vision = ParkingVision()

        self.cap_entree = None
        self.cap_sortie = None
        self.frame_entree_courante = None
        self.frame_sortie_courante = None
        self.photo_entree = None
        self.photo_sortie = None
        self.camera_active = False

        self._construire_ui()
        self.rafraichir_donnees()
        self.root.protocol("WM_DELETE_WINDOW", self.fermer_app)

    def _construire_ui(self):
        # Barre supérieure
        header = tk.Frame(self.root, bg="#1e3a8a", height=54)
        header.pack(fill="x")
        tk.Label(
            header,
            text="P  Monitoring / Gestion du Parking Intelligent",
            bg="#1e3a8a",
            fg="white",
            font=("Segoe UI", 14, "bold"),
            padx=16,
        ).pack(side="left", pady=10)

        # Corps principal : menu latéral + contenu
        corps = tk.Frame(self.root, bg="#f1f5f9")
        corps.pack(fill="both", expand=True)

        sidebar = tk.Frame(corps, bg="#0f172a", width=190)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        tk.Label(
            sidebar,
            text="Parking Intelligent",
            bg="#0f172a",
            fg="white",
            font=("Segoe UI", 11, "bold"),
            pady=14,
        ).pack()

        for item in ["Tableau de bord", "Caméras", "Historique", "Pointages"]:
            tk.Label(
                sidebar,
                text=f"  {item}",
                bg="#1e293b" if item == "Pointages" else "#0f172a",
                fg="#e2e8f0",
                font=("Segoe UI", 10),
                anchor="w",
                pady=8,
            ).pack(fill="x", padx=6, pady=2)

        # Zone principale
        main_area = tk.Frame(corps, bg="#f1f5f9", padx=12, pady=10)
        main_area.pack(side="left", fill="both", expand=True)

        # Ligne du haut : Caméra Entrée | Caméra Sortie | Résumé du Parking
        top_row = tk.Frame(main_area, bg="#f1f5f9")
        top_row.pack(fill="x")

        # --- Carte Caméra Entrée ---
        card_entree = tk.LabelFrame(
            top_row,
            text="Caméra Entrée",
            bg="white",
            fg="#1e3a8a",
            font=("Segoe UI", 10, "bold"),
            padx=8,
            pady=6,
        )
        card_entree.pack(side="left", fill="both", expand=True, padx=(0, 6))

        self.canvas_entree = tk.Label(
            card_entree,
            text="Caméra Entrée arrêtée",
            bg="#1e293b",
            fg="#cbd5e1",
            width=42,
            height=11,
        )
        self.canvas_entree.pack(fill="both", expand=True)

        self.lbl_plaque_entree = tk.Label(
            card_entree,
            text="Plaque détectée : --",
            bg="#dcfce7",
            fg="#166534",
            font=("Segoe UI", 9, "bold"),
            pady=4,
        )
        self.lbl_plaque_entree.pack(fill="x", pady=(6, 4))

        # --- Carte Caméra Sortie ---
        card_sortie = tk.LabelFrame(
            top_row,
            text="Caméra Sortie",
            bg="white",
            fg="#1e3a8a",
            font=("Segoe UI", 10, "bold"),
            padx=8,
            pady=6,
        )
        card_sortie.pack(side="left", fill="both", expand=True, padx=6)

        self.canvas_sortie = tk.Label(
            card_sortie,
            text="Caméra Sortie arrêtée",
            bg="#334155",
            fg="#cbd5e1",
            width=42,
            height=11,
        )
        self.canvas_sortie.pack(fill="both", expand=True)

        self.lbl_plaque_sortie = tk.Label(
            card_sortie,
            text="Plaque détectée : --",
            bg="#e0f2fe",
            fg="#075985",
            font=("Segoe UI", 9, "bold"),
            pady=4,
        )
        self.lbl_plaque_sortie.pack(fill="x", pady=(6, 4))

        # --- Carte Résumé du Parking ---
        card_stats = tk.LabelFrame(
            top_row,
            text="Résumé du Parking",
            bg="white",
            fg="#1e3a8a",
            font=("Segoe UI", 10, "bold"),
            width=210,
            padx=10,
            pady=8,
        )
        card_stats.pack(side="left", fill="y", padx=(6, 0))
        card_stats.pack_propagate(False)

        self.lbl_stat_entree = self._creer_bloc_stat(card_stats, "Véhicules en Entrée", "0", "#16a34a")
        self.lbl_stat_sortie = self._creer_bloc_stat(card_stats, "Véhicules en Sortie", "0", "#2563eb")
        self.lbl_stat_places = self._creer_bloc_stat(card_stats, "Places Disponibles", "18 / 30", "#7c3aed")

        # Barre de contrôle & saisie/lecture plaque
        ctrl_bar = tk.Frame(main_area, bg="white", padx=10, pady=8)
        ctrl_bar.pack(fill="x", pady=8)

        tk.Button(
            ctrl_bar,
            text="▶ Démarrer Caméra",
            bg="#2563eb",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=10,
            pady=5,
            command=self.demarrer_camera,
        ).pack(side="left", padx=3)

        tk.Button(
            ctrl_bar,
            text="⏹ Arrêter",
            bg="#64748b",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=10,
            pady=5,
            command=self.arreter_camera,
        ).pack(side="left", padx=3)

        tk.Button(
            ctrl_bar,
            text="📷 Capturer / Image",
            bg="#0f172a",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=10,
            pady=5,
            command=self.capturer_ou_charger,
        ).pack(side="left", padx=3)

        tk.Label(
            ctrl_bar,
            text="Plaque :",
            bg="white",
            fg="#0f172a",
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left", padx=(14, 4))

        self.entry_plaque = tk.Entry(
            ctrl_bar,
            font=("Segoe UI", 10),
            width=22,
            bg="#f8fafc",
        )
        self.entry_plaque.pack(side="left", padx=3)

        tk.Button(
            ctrl_bar,
            text="→ Pointer Entrée",
            bg="#16a34a",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=12,
            pady=5,
            command=self.action_pointer_entree,
        ).pack(side="left", padx=6)

        tk.Button(
            ctrl_bar,
            text="← Pointer Sortie",
            bg="#dc2626",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            relief="flat",
            padx=12,
            pady=5,
            command=self.action_pointer_sortie,
        ).pack(side="left", padx=3)

        # Historique des Pointages
        card_hist = tk.LabelFrame(
            main_area,
            text="Historique des Pointages",
            bg="white",
            fg="#0f172a",
            font=("Segoe UI", 10, "bold"),
            padx=8,
            pady=6,
        )
        card_hist.pack(fill="both", expand=True)

        search_bar = tk.Frame(card_hist, bg="white")
        search_bar.pack(fill="x", pady=(0, 6))

        tk.Label(search_bar, text="Rechercher une plaque :", bg="white", font=("Segoe UI", 9)).pack(side="left")
        self.entry_recherche = tk.Entry(search_bar, font=("Segoe UI", 9), width=24)
        self.entry_recherche.pack(side="left", padx=6)
        self.entry_recherche.bind("<KeyRelease>", lambda _e: self.rafraichir_historique())

        colonnes = ("id", "date", "plaque", "entree", "sortie", "duree", "statut")
        self.tree = ttk.Treeview(card_hist, columns=colonnes, show="headings", height=8)

        entetes = {
            "id": "#",
            "date": "Date",
            "plaque": "Immatriculations",
            "entree": "Entrée",
            "sortie": "Sortie",
            "duree": "Durée",
            "statut": "Statut",
        }
        largeurs = {"id": 45, "date": 100, "plaque": 190, "entree": 95, "sortie": 95, "duree": 95, "statut": 100}

        for col in colonnes:
            self.tree.heading(col, text=entetes[col])
            self.tree.column(col, width=largeurs[col], anchor="center")

        self.tree.pack(fill="both", expand=True)

    def _creer_bloc_stat(self, parent, titre, valeur_initiale, couleur):
        box = tk.Frame(parent, bg="#f8fafc", padx=8, pady=6, highlightbackground="#e2e8f0", highlightthickness=1)
        box.pack(fill="x", pady=5)
        tk.Label(box, text=titre, bg="#f8fafc", fg="#475569", font=("Segoe UI", 8, "bold")).pack(anchor="w")
        lbl_val = tk.Label(box, text=valeur_initiale, bg="#f8fafc", fg=couleur, font=("Segoe UI", 14, "bold"))
        lbl_val.pack(anchor="w")
        return lbl_val

    def _afficher_sur_label(self, frame_bgr, label_widget, is_entree=True):
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        img_pil = Image.fromarray(rgb).resize((360, 200))
        photo = ImageTk.PhotoImage(img_pil)
        if is_entree:
            self.photo_entree = photo
        else:
            self.photo_sortie = photo
        label_widget.configure(image=photo, text="")

    def demarrer_camera(self):
        if self.camera_active:
            return
        self.cap_entree = self.vision.ouvrir_camera(0)
        if self.cap_entree is None or not self.cap_entree.isOpened():
            messagebox.showinfo(
                "Caméra",
                "Aucune caméra détectée. Vous pouvez utiliser le bouton 'Capturer / Image' pour charger une photo depuis le dossier 'image/'.",
            )
            self.cap_entree = None
            return
        self.camera_active = True
        self._boucle_camera()

    def _boucle_camera(self):
        if not self.camera_active or self.cap_entree is None:
            return
        frame = self.vision.capturer_image(self.cap_entree)
        if frame is not None:
            self.frame_entree_courante = frame
            annotee, _ = self.vision.detecter_voiture(frame)
            self._afficher_sur_label(annotee, self.canvas_entree, is_entree=True)
        self.root.after(40, self._boucle_camera)

    def arreter_camera(self):
        self.camera_active = False
        if self.cap_entree is not None:
            self.cap_entree.release()
            self.cap_entree = None
        if self.cap_sortie is not None:
            self.cap_sortie.release()
            self.cap_sortie = None
        self.canvas_entree.configure(image="", text="Caméra Entrée arrêtée")
        self.canvas_sortie.configure(image="", text="Caméra Sortie arrêtée")

    def capturer_ou_charger(self):
        frame = None
        if self.camera_active and self.frame_entree_courante is not None:
            frame = self.frame_entree_courante.copy()
        else:
            dossier_img = Path(__file__).resolve().parent / "image"
            fichier = filedialog.askopenfilename(
                initialdir=dossier_img if dossier_img.exists() else Path.cwd(),
                title="Choisir une image de voiture / plaque",
                filetypes=[("Images", "*.jpg *.jpeg *.png *.bmp")],
            )
            if not fichier:
                return
            frame = self.vision.charger_image(fichier)

        if frame is None:
            messagebox.showwarning("Erreur", "Impossible de charger ou capturer l'image.")
            return

        self.frame_entree_courante = frame
        image_detectee, texte_plaque = self.vision.lire_plaque(frame)
        self._afficher_sur_label(image_detectee, self.canvas_entree, is_entree=True)

        if texte_plaque:
            self.lbl_plaque_entree.configure(text=f"Plaque détectée : {texte_plaque}")
            self.entry_plaque.delete(0, tk.END)
            self.entry_plaque.insert(0, texte_plaque)
        else:
            self.lbl_plaque_entree.configure(text="Plaque détectée : saisie manuelle")

    def action_pointer_entree(self):
        plaque = self.entry_plaque.get()
        ok, msg = db.pointer_entree(plaque)
        if ok:
            if self.frame_entree_courante is not None:
                self._afficher_sur_label(self.frame_entree_courante, self.canvas_sortie, is_entree=False)
            self.lbl_plaque_entree.configure(text=f"Plaque détectée : {plaque.strip()}")
            messagebox.showinfo("Pointage Entrée", msg)
            self.rafraichir_donnees()
        else:
            messagebox.showwarning("Pointage Entrée", msg)

    def action_pointer_sortie(self):
        plaque = self.entry_plaque.get()
        ok, msg = db.pointer_sortie(plaque)
        if ok:
            self.lbl_plaque_sortie.configure(text=f"Plaque sortie : {plaque.strip()}")
            messagebox.showinfo("Pointage Sortie", msg)
            self.rafraichir_donnees()
        else:
            messagebox.showwarning("Pointage Sortie", msg)

    def rafraichir_donnees(self):
        stats = db.get_stats()
        self.lbl_stat_entree.configure(text=str(stats["entrees"]))
        self.lbl_stat_sortie.configure(text=str(stats["sorties"]))
        self.lbl_stat_places.configure(text=f"{stats['places_disponibles']} / {stats['total_places']}")
        self.rafraichir_historique()

    def rafraichir_historique(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        recherche = self.entry_recherche.get() if hasattr(self, "entry_recherche") else ""
        for item in db.get_historique(recherche):
            self.tree.insert(
                "",
                "end",
                values=(
                    item["id"],
                    item["date_jour"],
                    item["plaque"],
                    item["heure_entree"],
                    item["heure_sortie"] or "—",
                    item["duree"] or "",
                    item["statut"],
                ),
            )

    def fermer_app(self):
        self.arreter_camera()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = ParkingApp(root)
    root.mainloop()