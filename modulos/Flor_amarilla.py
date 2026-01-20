import tkinter as tk
from PIL import Image, ImageTk
import os
import json
import math
import random
import time

# --- Configuración y Dependencias ---
try:
    from config import PATHS
except ImportError:
    print(
        "ERROR FATAL: No se pudo encontrar 'config.py'. Asegúrate de que el archivo de configuración esté en el mismo directorio.")
    raise

# --- Archivo de Parámetros de la Flor ---
FLOR_PARAMS_FILE = 'flor_params.json'


# ===================================================================
# ---------- CLASE FLORCEMPAMSUCHIL (Componente Modular) ----------
# ===================================================================
class FlorCempasuchil:
    MAX_TILT_DEG = 2.0
    WAVE_AMPLITUDE = 3
    WAVE_SPEED = 0.099

    def __init__(self, master_canvas, draw_callback, scale_factor, base_offset_x, base_offset_y, initial_params=None):
        self.canvas = master_canvas
        self.draw_callback = draw_callback
        self.scale_factor = scale_factor
        self.base_offset_x = base_offset_x
        self.base_offset_y = base_offset_y

        # --- Parámetros de ajuste ---
        default_params = {'FLOR_SCALE': 1.0}
        self.params = initial_params if initial_params else default_params
        self.FLOR_SCALE = self.params['FLOR_SCALE']

        # --- Estados de Animación ---
        self._animation_job = None
        self.current_time = random.uniform(0, 100)

        # Carga de assets
        self.assets = self._load_assets()

        # Estado de la Flor
        self.current_angle = 0.0
        self.current_y_offset = 0.0

    # 🟢 CORRECCIÓN: Ruta del archivo de la flor
    def _get_flor_filepath(self):
        """Construye y retorna la ruta ABSOLUTA del archivo Flor_amarilla.png."""
        return os.path.join(PATHS.get('FLOR_DIR'), "Flor_amarilla.png")

    def _load_scaled_asset(self, path, scale_mod):
        """Carga y escala el asset de la flor."""

        flor_filepath = self._get_flor_filepath()

        if not os.path.isfile(flor_filepath):
            print(f"ERROR RUTA: Archivo 'Flor_amarilla.png' no encontrado en: {flor_filepath}")
            w = max(10, int(300 * self.scale_factor * scale_mod))
            h = max(10, int(300 * self.scale_factor * scale_mod))
            return Image.new('RGBA', (w, h), (255, 165, 0, 255))

        try:
            img = Image.open(flor_filepath).convert("RGBA")
        except Exception as e:
            print(f"ERROR LECTURA: Fallo al leer {flor_filepath}. {e}")
            w = max(10, int(300 * self.scale_factor * scale_mod))
            h = max(10, int(300 * self.scale_factor * scale_mod))
            return Image.new('RGBA', (w, h), (255, 165, 0, 255))

        final_scale = self.scale_factor * scale_mod
        scaled_width = max(1, int(img.width * final_scale))
        scaled_height = max(1, int(img.height * final_scale))
        return img.resize((scaled_width, scaled_height), resample=Image.LANCZOS)

    def _load_assets(self):
        """Carga las imágenes de la flor con la escala correcta."""
        assets = {}
        assets['flor'] = self._load_scaled_asset(PATHS.get('FLOR_DIR'), self.FLOR_SCALE)
        return assets

    def _recalculate_assets(self):
        """Recarga el asset de la flor si la escala es modificada."""
        self.assets['flor'] = self._load_scaled_asset(PATHS.get('FLOR_DIR'), self.FLOR_SCALE)

    # --- DIBUJO ---
    def draw(self, base_comp):
        """Dibuja la flor con su rotación y desplazamiento de viento."""
        flor_img = self.assets['flor']
        if flor_img is None: return

        # 1. Aplicar Rotación
        rotated_img = flor_img.rotate(self.current_angle, resample=Image.BICUBIC, expand=False)

        # 2. Calcular Posición Final (con desplazamiento vertical)
        paste_x = self.base_offset_x - rotated_img.width // 2
        paste_y = self.base_offset_y - rotated_img.height // 2 + self.current_y_offset

        # 3. Dibujar
        base_comp.paste(rotated_img, (int(paste_x), int(paste_y)), rotated_img)

    # --- ANIMACIÓN Y LÓGICA DE VIENTO ---

    def _update_wind_movement(self):
        """Actualiza el ángulo y el desplazamiento para simular el viento sutil."""
        self.current_time += self.WAVE_SPEED

        sin_value = math.sin(self.current_time)

        self.current_angle = sin_value * self.MAX_TILT_DEG
        self.current_y_offset = sin_value * self.WAVE_AMPLITUDE

    def _animate(self):
        """Bucle principal de la animación."""
        self._update_wind_movement()
        self.draw_callback()

        self._animation_job = self.canvas.after(20, self._animate)

    def start_animation(self):
        """Inicia el bucle de animación."""
        if self._animation_job:
            self.canvas.after_cancel(self._animation_job)
        self._animate()

    # --- MANIPULADORES DE AJUSTE (Mantenida) ---
    def set_scale(self, scale):
        """Permite a la GUI externa (main.py) ajustar la escala de la flor."""
        if scale != self.FLOR_SCALE:
            self.FLOR_SCALE = max(0.1, min(2.0, scale))
            self._recalculate_assets()
            self.draw_callback()

    def get_params(self):
        """Retorna el parámetro de escala actual para ser guardado."""
        return {'FLOR_SCALE': self.FLOR_SCALE}


# ===================================================================
# ---------- FUNCIONES DE CARGA JSON (Para modularidad) ----------
# ===================================================================

def load_flor_params():
    """Carga los parámetros de flor guardados desde JSON, si existen."""
    try:
        if os.path.isfile(FLOR_PARAMS_FILE):
            with open(FLOR_PARAMS_FILE, 'r') as f:
                params = json.load(f)
                return params
    except Exception:
        pass
    return None


# ===================================================================
# ---------- BLOQUE DE PRUEBA (SOLO VISTA PREVIA MODULAR) ----------
# ===================================================================
if __name__ == "__main__":
    print(f"--- Ejecutando {__file__} en modo de Vista Previa Modular ---")

    TEST_SCALE_FACTOR = 0.6
    INITIAL_PARAMS = load_flor_params()


    class PreviewFlor(tk.Tk):
        def __init__(self):
            super().__init__()
            # Muestra la escala aplicada en el título para confirmación
            scale_applied = INITIAL_PARAMS.get('FLOR_SCALE', 1.0) if INITIAL_PARAMS else 1.0
            self.title(f"Vista Previa: Flor de Cempasúchil (Escala: {scale_applied:.2f})")
            self.geometry("600x600")
            self.configure(bg='white')

            self.canvas = tk.Canvas(self, width=600, height=500, bg='white', highlightthickness=0)
            self.canvas.pack(fill="both", expand=True)

            placeholder_img = Image.new('RGBA', (600, 500), (0, 0, 0, 0))
            self.canvas_img_tk = ImageTk.PhotoImage(placeholder_img)
            self.image_on_canvas = self.canvas.create_image(0, 0, anchor="nw", image=self.canvas_img_tk)

            self.offset_x = 300
            self.offset_y = 250

            self.flor = FlorCempasuchil(
                self.canvas,
                self.draw_scene,
                TEST_SCALE_FACTOR,
                self.offset_x,
                self.offset_y,
                initial_params=INITIAL_PARAMS
            )
            print(f"INFO: Flor cargada con escala {self.flor.FLOR_SCALE:.2f} y animación sutil.")

            # 🔴 ELIMINAMOS EL PANEL DE CONTROLES COMPLETAMENTE

            self.flor.start_animation()
            self.draw_scene()

        def draw_scene(self):
            if not self.winfo_exists(): return

            base_canvas = Image.new('RGBA', (self.canvas.winfo_width(), self.canvas.winfo_height()),
                                    (240, 240, 240, 255))

            self.flor.draw(base_canvas)

            self.canvas_img_tk = ImageTk.PhotoImage(base_canvas)
            self.canvas.itemconfig(self.image_on_canvas, image=self.canvas_img_tk)


    app = PreviewFlor()
    app.mainloop()