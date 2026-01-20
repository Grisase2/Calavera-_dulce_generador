# modulos/CabezaAnimada.py
import tkinter as tk
from PIL import Image, ImageDraw, ImageTk
import os
import time
import threading
import math
import random
import json
import sys

# La función obtener_ruta_recurso debe estar definida en main.py y ser accesible
# Si este módulo se ejecuta solo, necesita una copia de la función
def obtener_ruta_recurso(ruta_relativa):
    """
    Resuelve la ruta a los archivos empaquetados, asegurando que apunte a la raíz.
    """
    if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
        base_path = sys._MEIPASS
    else:
        # Apuntamos a la carpeta raíz del proyecto (D:\Calavera dulce generador)
        # Aquí asumimos que la función ya está disponible desde main.py.
        # Si no lo está, necesitaríamos una importación o una definición completa.
        # Para evitar ImportError al ejecutar solo este módulo, definimos la ruta del proyecto.
        base_path = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    return os.path.join(base_path, ruta_relativa)


# ===================================================================
# --- CONFIGURACIÓN DE RUTAS INTEGRADA (PATHS) ---
# Se utiliza la función de ruta para resolver todas las dependencias
# ===================================================================

# Definimos variables para la construcción de rutas
ASSETS_DIR_NAME = 'assets'
ROOT_DIR_ABS = obtener_ruta_recurso('')
ASSETS_DIR_ABS = obtener_ruta_recurso(ASSETS_DIR_NAME)

CALAVERA_HEAD_DIR = os.path.join(ASSETS_DIR_ABS, "Calavera")
NARIZ_DIR_PATH = os.path.join(ASSETS_DIR_ABS, "Elementos")
OJOS_DIR_PATH = os.path.join(ASSETS_DIR_ABS, "Ojos")

# DICCIONARIO DE RUTAS (PATHS) FINAL
PATHS = {
    # --- PIEZAS DE LA CABEZA ---
    "CABEZA": os.path.join(CALAVERA_HEAD_DIR, "cabeza_base.png"),
    "SOMBRERO_FRENTE": os.path.join(CALAVERA_HEAD_DIR, "sombrero_frente.png"),
    "SOMBRERO_ATRAS": os.path.join(CALAVERA_HEAD_DIR, "sombrero_atras.png"),

    # --- RUTAS DE RASGOS Y OTROS ---
    "NARIZ": os.path.join(NARIZ_DIR_PATH, "Nariz.png"),
    "OJOS_DIR": OJOS_DIR_PATH,

    # --- ARCHIVOS DE LA RAÍZ (Audio y Pupila generada) ---
    "PUPIL_FILE": obtener_ruta_recurso("pupil_generated.png"),
    # NOTA: EL AUDIO PRINCIPAL DEBE CARGARSE DESDE MAIN.PY USANDO SU PROPIA RUTA CORREGIDA.
}
# ===================================================================


# ===================================================================
# ---------- Clase CabezaAnimada (Componente) ----------
# ===================================================================
class CabezaAnimada:
    def __init__(self, master_canvas, draw_callback, scale_factor, base_offset_x, base_offset_y,
                 initial_params=None):
        self.canvas = master_canvas
        self.draw_callback = draw_callback
        self.scale_factor = scale_factor
        self.base_offset_x = base_offset_x
        self.base_offset_y = base_offset_y

        # 🟢 Simplificado
        self.is_speaking = False
        self.current_mouth_asset = None
        self.current_mouth_key = 'N'
        self.control_button = None

        # --- Parámetros de Animación ---
        self.HEAD_TILT_MAX = 5.0

        if initial_params:
            self.SMOOTHING = initial_params.get('SMOOTHING', 0.08)
        else:
            self.SMOOTHING = 0.500

        # --- MODIFICADORES DE ESCALA  ---
        self.CABEZA_SCALE_MOD = 1.2
        self.SOMBRERO_FRENTE_SCALE_MOD = 2.9
        self.SOMBRERO_ATRAS_SCALE_MOD = 2.8
        self.NOSE_SCALE_MOD = 0.200
        self.EYE_SCALE_MOD = 0.300

        # Parámetros de la Pupila y Movimiento
        self.PUPIL_SCALE_MOD = 0.09
        self.EYE_INNER_RADIUS_SCALE = 0.4
        self.BASE_PUPIL_SIZE = 450

        # --- Offsets relativos ---
        self.OJO_D_OFFSET = (25, -10)
        self.OJO_I_OFFSET = (-45, -10)

        # --- Estados de Animación ---
        self.head_angle = 0.0
        self._target_head_angle = 0.0
        self.pupil_R_offset = (0.0, 0.0)
        self.pupil_L_offset = (0.0, 0.0)
        self.pupil_radius_R = 1
        self.pupil_radius_L = 1
        self.eye_R_center_abs = (0, 0)
        self.eye_L_center_abs = (0, 0)
        self.head_bbox = (0, 0, 0, 0)

        # 🟢 Variables de toque eliminadas
        self._is_hovering_head = False
        self._touch_audio_channel = None
        self._touch_sound = None
        self._touch_cooldown_active = False
        self._touch_cooldown_job = None

        # Generar assets antes de cargar
        self.pupil_asset_generated = self._generate_pupil_asset()
        try:
            self._ensure_pupil_asset_saved()
        except Exception as e:
            print(f"ADVERTENCIA: No se pudo guardar la pupila en disco: {e}")

        self.eye_fallback_asset = self._create_eye_fallback_asset()

        # Carga de assets
        self.assets = self._load_assets()

        self.current_eye_R = self.assets.get('ojos', {}).get('ojo derecho abierto.png')
        self.current_eye_L = self.assets.get('ojos', {}).get('ojo izquierdo abierto.png')

        self._recalculate_eye_geometry()

        try:
            self.canvas.after(500, self._schedule_next_blink)
        except Exception:
            pass

    # --- CONTROL DE PARÁMETROS ---
    def set_control_button(self, button_widget):
        self.control_button = button_widget

    def set_mouth_offset(self, x, y):
        pass

    def set_mouth_scale(self, scale_mod):
        pass

    def set_smoothing(self, smoothing_value):
        """Ajusta el valor de suavizado para la velocidad de la mirada."""
        self.SMOOTHING = max(0.01, min(1.0, smoothing_value))
        self.draw_callback()

    def get_mouth_params(self):
        """Devuelve SOLO el suavizado."""
        return {"SMOOTHING": self.SMOOTHING}

    # ----------------- FUNCIONES DE ASSETS -----------------
    def _create_dummy_asset(self, size, color, scale_mod):
        final_scale = self.scale_factor * scale_mod
        w = max(10, int(size[0] * final_scale))
        h = max(10, int(size[1] * final_scale))
        return Image.new('RGBA', (w, h), color)

    def _create_eye_fallback_asset(self):
        final_scale = self.scale_factor * self.EYE_SCALE_MOD
        w = max(10, int(150 * final_scale))
        h = max(10, int(150 * final_scale))
        img = Image.new('RGBA', (w, h), (255, 255, 255, 255))
        return img

    def _generate_pupil_asset(self):
        final_scale = self.scale_factor * self.PUPIL_SCALE_MOD
        pupil_w = max(4, int(self.BASE_PUPIL_SIZE * final_scale))
        pupil_h = max(4, int(self.BASE_PUPIL_SIZE * final_scale))

        try:
            pupil_img = Image.new('RGBA', (pupil_w, pupil_h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(pupil_img)
            draw.ellipse((0, 0, pupil_w - 1, pupil_h - 1), fill=(0, 0, 0, 255))
            try:
                br_w = max(1, pupil_w // 4)
                br_h = max(1, pupil_h // 4)
                draw.ellipse((int(pupil_w * 0.15), int(pupil_h * 0.15),
                              int(pupil_w * 0.15) + br_w, int(pupil_h * 0.15) + br_h),
                             fill=(255, 255, 255, 220))
            except Exception:
                pass
            return pupil_img
        except Exception as e:
            fallback = Image.new('RGBA', (4, 4), (0, 255, 0, 255))
            return fallback

    def _ensure_pupil_asset_saved(self):
        pup_img = self.pupil_asset_generated
        if pup_img is None:
            pup_img = self._generate_pupil_asset()
            self.pupil_asset_generated = pup_img

        filename = PATHS.get('PUPIL_FILE', os.path.join(os.getcwd(), "pupil_generated.png"))
        try:
            dirn = os.path.dirname(filename)
            if dirn and not os.path.isdir(dirn):
                os.makedirs(dirn, exist_ok=True)
            pup_img.save(filename, format='PNG')
        except Exception as e:
            raise RuntimeError(f"No se pudo guardar la pupila en disco: {e}")

    def _load_scaled_asset(self, path, scale_mod):
        size = (300, 300)
        if not path or not os.path.isfile(path):
            if 'CABEZA' in str(path):
                color = (100, 100, 100, 255);
                mod = self.CABEZA_SCALE_MOD
            elif 'SOMBRERO' in str(path):
                color = (200, 100, 0, 255);
                mod = self.SOMBRERO_FRENTE_SCALE_MOD
            elif 'NARIZ' in str(path):
                color = (255, 0, 0, 255);
                mod = self.NOSE_SCALE_MOD
            else:
                color = (0, 0, 0, 0);
                mod = 1.0

            final_scale = self.scale_factor * mod
            scaled_width = max(1, int(size[0] * final_scale))
            scaled_height = max(1, int(size[1] * final_scale))
            return Image.new('RGBA', (scaled_width, scaled_height), color)

        try:
            img = Image.open(path).convert("RGBA")
        except Exception:
            return self._create_dummy_asset(size, (255, 0, 255, 255), scale_mod)

        final_scale = self.scale_factor * scale_mod
        scaled_width = max(1, int(img.width * final_scale))
        scaled_height = max(1, int(img.height * final_scale))
        return img.resize((scaled_width, scaled_height), resample=Image.LANCZOS)

    def _load_assets(self):
        assets = {'bocas': {}, 'ojos': {}}

        # 1. CABEZA
        assets['cabeza'] = self._load_scaled_asset(PATHS.get('CABEZA'), self.CABEZA_SCALE_MOD)

        # 2. SOMBRERO
        assets['sombrero_frente'] = self._load_scaled_asset(PATHS.get('SOMBRERO_FRENTE'),
                                                            self.SOMBRERO_FRENTE_SCALE_MOD)
        assets['sombrero_atras'] = self._load_scaled_asset(PATHS.get('SOMBRERO_ATRAS'), self.SOMBRERO_ATRAS_SCALE_MOD)

        # 3. NARIZ
        assets['nariz'] = self._load_scaled_asset(PATHS.get('NARIZ'), self.NOSE_SCALE_MOD)

        # 4. BOCAS (Se deja vacío)
        assets['bocas'] = {}

        # 5. OJOS
        assets['ojos'] = self._load_asset_directory(PATHS.get('OJOS_DIR'), self.EYE_SCALE_MOD, normalize=True)

        return assets

    def _load_asset_directory(self, dir_path, scale_mod, normalize=False):
        asset_dict = {}
        if not dir_path or not os.path.isdir(dir_path): return {}

        final_scale = self.scale_factor * scale_mod
        base_w, base_h = -1, -1
        if normalize:
            ref_filename = 'ojo derecho abierto.png'
            ref_path = os.path.join(dir_path, ref_filename)
            if os.path.isfile(ref_path):
                try:
                    ref_img = Image.open(ref_path).convert("RGBA")
                    base_w = max(1, int(ref_img.width * final_scale))
                    base_h = max(1, int(ref_img.height * final_scale))
                except Exception:
                    normalize = False
            else:
                normalize = False

        for f in os.listdir(dir_path):
            if f.lower().endswith('.png'):
                path = os.path.join(dir_path, f)
                try:
                    img = Image.open(path).convert("RGBA")
                except Exception:
                    continue

                w_target = max(1, int(img.width * final_scale))
                h_target = max(1, int(img.height * final_scale))
                resized_img = img.resize((w_target, h_target), resample=Image.LANCZOS)

                if normalize and base_w != -1 and base_h != -1:
                    canvas = Image.new('RGBA', (base_w, base_h), (0, 0, 0, 0))
                    paste_x = (base_w - resized_img.width) // 2
                    paste_y = (base_h - resized_img.height) // 2
                    canvas.paste(resized_img, (paste_x, paste_y), resized_img)
                    asset_dict[f] = canvas
                else:
                    asset_dict[f] = resized_img
        return asset_dict

    def _recalculate_eye_geometry(self):
        ojo_R_img = self.assets.get('ojos', {}).get('ojo derecho abierto.png') or self.eye_fallback_asset
        pup_size = self.pupil_asset_generated.width if self.pupil_asset_generated else 0

        if ojo_R_img and pup_size:
            self.pupil_radius_R = max(1, int((max(0, ojo_R_img.width - pup_size) / 2) * self.EYE_INNER_RADIUS_SCALE))
            self.pupil_radius_L = self.pupil_radius_R
        else:
            self.pupil_radius_R = max(1, int(50 * self.EYE_INNER_RADIUS_SCALE))
            self.pupil_radius_L = self.pupil_radius_R

    # --- Geometría y Rotación ---
    def _rotate_vector(self, v, angle_rad):
        x, y = v
        s, c = math.sin(angle_rad), math.cos(angle_rad)
        return (x * c - y * s, x * s + y * c)

    def _get_rotated_paste_coords(self, pivot, point, angle_rad):
        s, c = math.sin(angle_rad), math.cos(angle_rad)
        px, py = point
        piv_x, piv_y = pivot
        px -= piv_x
        py -= piv_y
        return int(px * c - py * s + piv_x), int(px * s + py * c + piv_y)

    # ----------------- DIBUJO -----------------
    def draw_head(self, base_comp, head_pivot_abs):

        head_angle_rad = math.radians(self.head_angle)
        sombrero_total_angle = self.head_angle + 0.0

        def paste_rotated(image, angle, pivot, offset, base_comp):
            if image is None: return (0, 0)

            rotated_offset_x, rotated_offset_y = self._rotate_vector(offset, head_angle_rad)

            target_point_abs = (pivot[0] + rotated_offset_x, pivot[1] + rotated_offset_y)

            rotated_img = image.rotate(angle, resample=Image.BICUBIC, expand=False)

            paste_x = int(target_point_abs[0] - rotated_img.width / 2)
            paste_y = int(target_point_abs[1] - rotated_img.height / 2)
            base_comp.paste(rotated_img, (paste_x, paste_y), rotated_img)
            return target_point_abs[0], target_point_abs[1]

        # Sombrero de atrás (Pivote: head_pivot_abs - centro de la escena)
        paste_rotated(self.assets.get('sombrero_atras'), sombrero_total_angle, head_pivot_abs, (0, -120), base_comp)

        cabeza_asset = self.assets.get('cabeza')
        if not cabeza_asset: return

        # Cabeza (Pivote: head_pivot_abs - centro de la escena)
        cabeza_abs_x, cabeza_abs_y = paste_rotated(cabeza_asset, self.head_angle, head_pivot_abs, (0, 0), base_comp)

        ojo_R_img_base = self.assets['ojos'].get('ojo derecho abierto.png')
        ojo_L_img_base = self.assets['ojos'].get('ojo izquierdo abierto.png')

        # Ojo con pupila (usando el offset de seguimiento)
        ojo_R_con_pupila = self._get_eye_with_pupil(ojo_R_img_base, self.pupil_R_offset, self.pupil_asset_generated,
                                                    head_angle_rad)
        ojo_L_con_pupila = self._get_eye_with_pupil(ojo_L_img_base, self.pupil_L_offset, self.pupil_asset_generated,
                                                    head_angle_rad)

        rasgos_rel_pos = {
            'nariz': (self.assets.get('nariz'), (0, -19)),
            # 🟢 BOCA ELIMINADA DE ESTE DICCIONARIO
            'ojo_R': (ojo_R_con_pupila, self.OJO_D_OFFSET),
            'ojo_L': (ojo_L_con_pupila, self.OJO_I_OFFSET)
        }

        # CRÍTICO: Todos los rasgos se pegan con PIVOTE en el centro rotado de la cabeza
        for key, (asset, offset) in rasgos_rel_pos.items():
            if not asset: continue
            abs_x, abs_y = paste_rotated(asset, self.head_angle, (cabeza_abs_x, cabeza_abs_y), offset, base_comp)

            if key == 'ojo_R': self.eye_R_center_abs = (abs_x, abs_y)
            if key == 'ojo_L': self.eye_L_center_abs = (abs_x, abs_y)

        # Sombrero de frente (Pivote: cabeza_abs_x, cabeza_abs_y)
        paste_rotated(self.assets.get('sombrero_frente'), sombrero_total_angle, (cabeza_abs_x, cabeza_abs_y),
                      (0, -100), base_comp)

        # Cálculo robusto del BBOX para el toque
        if cabeza_asset:
            head_center_abs_x = self.base_offset_x
            head_center_abs_y = self.base_offset_y

            max_width = cabeza_asset.width
            max_height = cabeza_asset.height

            if self.assets.get('sombrero_atras'):
                max_width = max(max_width, self.assets['sombrero_atras'].width)
                max_height = max(max_height, self.assets['sombrero_atras'].height)

            safety_factor = 0.5

            self.head_bbox = (
                head_center_abs_x - int(max_width / 2 * (1 + safety_factor)),
                head_center_abs_y - int(max_height / 2 * (1 + safety_factor)),
                head_center_abs_x + int(max_width / 2 * (1 + safety_factor)),
                head_center_abs_y + int(max_height / 2 * (1 + safety_factor))
            )

        # 🟢 CRÍTICO: Retornamos los datos necesarios para dibujar la boca en main.py
        return cabeza_abs_x, cabeza_abs_y, head_angle_rad, paste_rotated

    def _get_eye_with_pupil(self, eye_img, pupil_offset_canvas, pupil_asset, head_angle_rad):
        if eye_img is None:
            eye_img = self.eye_fallback_asset.copy()

        img_copy = eye_img.copy()
        eye_center_rel = (img_copy.width // 2, img_copy.height // 2)

        # Aplicar el offset del seguimiento directamente al centro
        offset_x, offset_y = pupil_offset_canvas

        pup_pos_rel_x = int(eye_center_rel[0] + offset_x - pupil_asset.width / 2)
        pup_pos_rel_y = int(eye_center_rel[1] + offset_y - pupil_asset.height / 2)

        pup_pos_rel_x = max(0, min(pup_pos_rel_x, img_copy.width - pupil_asset.width))
        pup_pos_rel_y = max(0, min(pup_pos_rel_y, img_copy.height - pupil_asset.height))

        img_copy.paste(pupil_asset, (pup_pos_rel_x, pup_pos_rel_y), pupil_asset)
        return img_copy

    # ----------------- MOVIMIENTO y AUDIO TOQUE -----------------

    def update_movements(self, cursor_x, cursor_y, head_pivot_abs):
        # Lógica para la inclinación de la cabeza
        center_x = self.base_offset_x
        canvas_width = self.canvas.winfo_width() if self.canvas.winfo_width() > 0 else 1
        normalized_pos = (cursor_x - center_x) / (canvas_width / 2)
        self._target_head_angle = -max(-1, min(1, normalized_pos)) * self.HEAD_TILT_MAX
        self.head_angle += (self._target_head_angle - self.head_angle) * self.SMOOTHING

        # Volver a activar el seguimiento de pupilas.
        self.update_pupils(cursor_x, cursor_y)

    def update_pupils(self, cursor_x, cursor_y):
        """Calcula el offset de la pupila para seguir el cursor."""
        if not self.pupil_asset_generated: return

        def calc_target(center_abs, max_radius):
            dx, dy = cursor_x - center_abs[0], cursor_y - center_abs[1]
            dist = math.hypot(dx, dy)
            if dist == 0 or max_radius <= 0: return (0.0, 0.0)
            angle = math.atan2(dy, dx)
            radius = min(dist, max_radius)
            return (radius * math.cos(angle), radius * math.sin(angle))

        txR, tyR = calc_target(self.eye_R_center_abs, self.pupil_radius_R)
        txL, tyL = calc_target(self.eye_L_center_abs, self.pupil_radius_L)
        smooth = self.SMOOTHING

        self.pupil_R_offset = (self.pupil_R_offset[0] + (txR - self.pupil_R_offset[0]) * smooth,
                               self.pupil_R_offset[1] + (tyR - self.pupil_R_offset[1]) * smooth)
        self.pupil_L_offset = (self.pupil_L_offset[0] + (txL - self.pupil_L_offset[0]) * smooth,
                               self.pupil_L_offset[1] + (tyL - self.pupil_L_offset[1]) * smooth)

    # --- Funciones de control de la Boca ---
    def _schedule_next_blink(self):
        if hasattr(self, '_blink_job'):
            try:
                self.canvas.after_cancel(self._blink_job)
            except Exception:
                pass
        self._blink_job = self.canvas.after(random.randint(2500, 7000), self._do_blink)

    def _do_blink(self):
        self._is_blinking = True
        self.draw_callback()
        self.canvas.after(120, self._finish_blink)

    def _finish_blink(self):
        self._is_blinking = False
        self.draw_callback()
        self._schedule_next_blink()

    def start_speaking(self):
        # 🟢 Simplificada para que la funcionalidad de audio esté fuera
        self.is_speaking = True
        self.draw_callback()

# ===================================================================
# ---------- FUNCIONES DE CARGA Y GUARDADO JSON (Simplificada) ----------
# ===================================================================

def load_saved_params():
    """Carga los parámetros guardados desde JSON, si existe."""
    return {} # Devuelve un diccionario vacío para evitar fallos de inicialización

# ===================================================================
# ---------- FIN DEL ARCHIVO ----------
# ===================================================================