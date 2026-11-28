import cv2

try:
    import easyocr
except ImportError:
    easyocr = None


class ParkingVision:
    def __init__(self):
        self.reader = easyocr.Reader(["ar", "en"], gpu=False) if easyocr else None

    def ouvrir_camera(self, index=0):
        return cv2.VideoCapture(index)

    def capturer_image(self, cap):
        if cap is None or not cap.isOpened():
            return None
        ret, frame = cap.read()
        return frame if ret else None

    def charger_image(self, chemin_image):
        return cv2.imread(chemin_image)

    def detecter_voiture(self, frame):
        image = frame.copy()
        h, w, _ = image.shape
        x1, y1 = int(w * 0.2), int(h * 0.2)
        x2, y2 = int(w * 0.8), int(h * 0.85)
        cv2.rectangle(image, (x1, y1), (x2, y2), (0, 255, 0), 3)
        return image, (x1, y1, x2, y2)

    def lire_plaque(self, frame):
        image_detectee, _ = self.detecter_voiture(frame)
        h, w, _ = frame.shape

        px1, py1 = int(w * 0.25), int(h * 0.35)
        px2, py2 = int(w * 0.75), int(h * 0.75)
        zone_plaque = frame[py1:py2, px1:px2]

        texte = ""
        if self.reader is not None:
            if zone_plaque.size > 0:
                gris_zone = cv2.cvtColor(zone_plaque, cv2.COLOR_BGR2GRAY)
                agrandie = cv2.resize(gris_zone, None, fx=1.5, fy=1.5, interpolation=cv2.INTER_CUBIC)
                resultats = self.reader.readtext(agrandie, detail=0)
                texte = " ".join(resultats).strip()

            if not texte:
                gris_full = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                resultats = self.reader.readtext(gris_full, detail=0)
                texte = " ".join(resultats).strip()

        return image_detectee, texte