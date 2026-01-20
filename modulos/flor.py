# --- Archivo: D:\Calavera dulce generador\modulos\flor.py ---
# (Convertido a Módulo Modular para Main.py)

import tkinter as tk
from PIL import Image, ImageTk
import os
import json
import math
import random
import time
import traceback


# ===================================================================
# ---------- CLASE FLORCEMPAMSUCHIL (Componente Modular) ----------
# ===================================================================
class FlorCempasuchil:
    # Constantes de Movimiento Lento (Viento Sutil)
    MAX_TILT_DEG = 2.0
    WAVE_AMPLITUDE = 3
    WAVE_SPEED = 0.099

    def __init__(self, master_canvas, draw_callback, scale_factor, base_offset_x, base_offset_y, asset_path,
                 initial_params=None):
        print(f"DEBUG FlorCempasuchil: __init__ (Asset: {asset_path})")
        self.canvas = master_canvas
        self.draw_callback = draw_callback
        self.scale_factor_general = scale_factor  # Escala global
        self.base_offset_x = base_offset_x  # Pos X base (centro cabeza)
        self.base_offset_y = base_offset_y  # Pos Y base (centro cabeza)
        self.asset_path = asset_path  # Ruta a la imagen
        self.params = initial_params if initial_params else {}

        # Carga parámetros de posición y escala
        self.FLOR_SCALE = self.params.get('FLOR_SCALE', 1.0)
        self.OFFSET_X = self.params.get('FLOR_OFFSET_X', 0)
        self.OFFSET_Y = self.params.get('FLOR_OFFSET_Y', -150)  # Default arriba
        self.ALPHA = self.params.get('FLOR_ALPHA', 255)  # Añadido para consistencia

        # --- Estados de Animación ---
        self._animation_job = None
        self.current_time = random.uniform(0, 100)  # Fase aleatoria
        self.current_angle = 0.0
        self.current_y_offset = 0.0

        self.assets = {}
        try:
            print("DEBUG FlorCempasuchil: Cargando recursos...")
            self.assets = self._load_assets()  # Carga la imagen
        except Exception:
            print("\n--- ERROR INIT FLORCEMPASUCHIL ---");
            traceback.print_exc()
            self.assets = {}

        # NOTA: La animación la inicia main.py llamando a start_animation()
        print("DEBUG FlorCempasuchil: Fin __init__")

    # --- CARGA DE ASSETS ---
    def _load_scaled_asset(self, scale_mod):
        """Carga y escala el asset de la flor."""
        img = None
        final_scale = self.scale_factor_general * scale_mod

        # 🟢 CORRECCIÓN: Usa self.asset_path (pasado desde main.py)
        if not os.path.isfile(self.asset_path):
            print(f"ERROR RUTA: Archivo no encontrado en: {self.asset_path}")
            w = max(10, int(300 * final_scale));
            h = max(10, int(300 * final_scale))
            img = Image.new('RGBA', (w, h), (255, 165, 0, 255))  # Naranja de fallback
            return img

        try:
            img_original = Image.open(self.asset_path).convert("RGBA")
            scaled_width = max(1, int(img_original.width * final_scale))
            scaled_height = max(1, int(img_original.height * final_scale))
            img = img_original.resize((scaled_width, scaled_height), resample=Image.LANCZOS)

            if 0 <= self.ALPHA < 255:
                if img.mode != 'RGBA': img = img.convert('RGBA')
                alpha = img.split()[3]
                alpha = Image.eval(alpha, lambda x: int(x * (self.ALPHA / 255.0)))
                img.putalpha(alpha)
        except Exception as e:
            print(f"ERROR LECTURA/ESCALA: Fallo al procesar {self.asset_path}. {e}")
            traceback.print_exc()
            w = max(10, int(300 * final_scale));
            h = max(10, int(300 * final_scale))
            img = Image.new('RGBA', (w, h), (255, 165, 0, 255))  # Naranja de fallback
        return img

    def _load_assets(self):
        """Carga la imagen de la flor."""
        # 🟢 CORRECCIÓN: Nombra el asset 'flor'
        return {'flor': self._load_scaled_asset(self.FLOR_SCALE)}

    def _recalculate_assets(self):
        """Recarga el asset si la escala cambia."""
        print("DEBUG Flor: _recalculate_assets")
        self.assets['flor'] = self._load_scaled_asset(self.FLOR_SCALE)

    # --- DIBUJO ---
    def draw(self, base_comp):
        """Dibuja la flor con su rotación y desplazamiento de viento."""
        if 'flor' not in self.assets or self.assets['flor'] is None:
            return

        flor_img = self.assets['flor']

        # 1. Aplicar Rotación
        try:
            # 🟢 CORRECCIÓN: Usa expand=True para que no se corte al rotar
            rotated_img = flor_img.rotate(self.current_angle, resample=Image.BICUBIC, expand=True)
        except Exception:
            rotated_img = flor_img

        img_w, img_h = rotated_img.size

        # 2. Calcular Posición Final (con desplazamiento vertical)
        # 🟢 CORRECCIÓN: Resta la mitad del ancho/alto de la *imagen rotada*
        paste_x = self.base_offset_x + self.OFFSET_X - (img_w // 2)
        paste_y = self.base_offset_y + self.OFFSET_Y - (img_h // 2) + self.current_y_offset

        # 3. Dibujar
        try:
            base_comp.paste(rotated_img, (int(paste_x), int(paste_y)), rotated_img)
        except Exception:
            print("Error paste flor_cempasuchil");
            traceback.print_exc()

    # --- ANIMACIÓN Y LÓGICA DE VIENTO ---
    def _update_wind_movement(self):
        """Actualiza el ángulo y el desplazamiento para simular el viento sutil."""
        self.current_time += self.WAVE_SPEED
        sin_value = math.sin(self.current_time)
        self.current_angle = sin_value * self.MAX_TILT_DEG
        self.current_y_offset = sin_value * self.WAVE_AMPLITUDE

    def _animate_step(self):
        """Bucle principal de la animación."""
        self._update_wind_movement()
        # No llama a draw_callback(), main.py.redraw_loop() se encarga

        try:
            # 🟢 CORRECCIÓN: Usa self.canvas (pasado en __init__)
            self._animation_job = self.canvas.after(30, self._animate_step)  # Sincroniza con redraw_loop
        except tk.TclError:
            pass  # La ventana se cerró

    def start_animation(self):
        """Inicia el bucle de animación."""
        print("DEBUG Flor: start_animation()")
        self._cancel_animation()
        self._animate_step()

    def stop_animation(self):
        """Detiene el bucle de animación."""
        print("DEBUG Flor: stop_animation()")
        self._cancel_animation()

    def _cancel_animation(self):
        if self._animation_job:
            try:
                self.canvas.after_cancel(self._animation_job)
            except:
                pass
            self._animation_job = None

    # --- Setters para Sliders (AÑADIDOS) ---
    def update_position(self, x, y):
        """Permite a main.py actualizar la posición."""
        self.OFFSET_X = int(x)
        self.OFFSET_Y = int(y)

    def update_scale(self, scale):
        """Permite a main.py ajustar la escala."""
        new_scale = float(scale)
        if new_scale != self.FLOR_SCALE:
            self.FLOR_SCALE = max(0.1, min(3.0, new_scale))
            self._recalculate_assets()

    def update_on_general_scale_change(self, general_scale):
        """Reacciona a la escala global."""
        self.scale_factor_general = general_scale
        self._recalculate_assets()

    def get_params(self):
        """Retorna parámetros para ser guardados."""
        return {
            'FLOR_SCALE': self.FLOR_SCALE,
            'FLOR_OFFSET_X': self.OFFSET_X,
            'FLOR_OFFSET_Y': self.OFFSET_Y,
            'FLOR_ALPHA': self.ALPHA,
        }