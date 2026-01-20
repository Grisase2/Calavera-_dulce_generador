# --- Archivo: D:\Calavera dulce generador\modulos\papel_picado.py ---
# (Módulo para el Papel Picado con animación de balanceo)

import tkinter as tk
from PIL import Image, ImageTk
import os
import json
import traceback
import math
import time  # Para la animación
import random  # Para inicio aleatorio


# ===================================================================
# ---------- CLASE PAPELPICADO (Componente Modular) ----------
# ===================================================================
class PapelPicado:
    """Maneja un solo asset de papel picado con animación de balanceo."""

    # Constantes de Movimiento Sutil
    MAX_TILT_DEG = 1.0  # Rotación máxima (grados)
    WAVE_AMPLITUDE = 2  # Desplazamiento vertical máximo (píxeles)
    WAVE_SPEED = 0.05  # Velocidad de la onda (radianes por frame)

    def __init__(self, master_canvas, draw_callback, scale_factor, base_offset_x, base_offset_y, asset_path,
                 initial_params=None):
        print(f"DEBUG PapelPicado: __init__ (Asset: {asset_path})")
        self.canvas = master_canvas
        self.draw_callback = draw_callback
        self.scale_factor_general = scale_factor  # Escala global
        self.base_offset_x = base_offset_x  # Pos X base (centro cabeza)
        self.base_offset_y = base_offset_y  # Pos Y base (centro cabeza)
        self.asset_path = asset_path  # Ruta a la imagen
        self.params = initial_params if initial_params else {}

        # Carga parámetros de posición y escala
        # Usa claves ÚNICAS para este módulo
        self.PAPEL_SCALE = self.params.get('PAPEL_SCALE', 1.0)
        self.OFFSET_X = self.params.get('PAPEL_OFFSET_X', 0)
        self.OFFSET_Y = self.params.get('PAPEL_OFFSET_Y', -300)  # Default arriba
        self.ALPHA = self.params.get('PAPEL_ALPHA', 255)

        # Estado de animación
        self._animation_job = None
        self.current_time = random.uniform(0, 100)  # Fase aleatoria
        self.current_angle_deg = 0.0  # Ángulo actual en grados
        self.current_y_offset = 0.0  # Offset Y actual

        self.assets = {}
        try:
            print("DEBUG PapelPicado: Cargando recursos...")
            self.assets = self._load_assets()  # Carga la imagen
        except Exception:
            print("\n--- ERROR INIT PAPEL PICADO ---");
            traceback.print_exc()
            self.assets = {}

        # NOTA: La animación la inicia main.py llamando a start_animation()
        print("DEBUG PapelPicado: Fin __init__")

    # --- CARGA DE ASSETS ---
    def _load_scaled_asset(self, scale_mod):
        """Carga y escala el asset del papel picado."""
        print(f"DEBUG PapelPicado: _load_scaled_asset (EscalaMod: {scale_mod})")
        img = None
        final_scale = self.scale_factor_general * scale_mod

        if not os.path.isfile(self.asset_path):
            print(f"ERROR RUTA: Archivo no encontrado en: {self.asset_path}")
            w = max(10, int(600 * final_scale));
            h = max(10, int(200 * final_scale))
            img = Image.new('RGBA', (w, h), (0, 255, 0, 180))  # Verde de fallback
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
            w = max(10, int(600 * final_scale));
            h = max(10, int(200 * final_scale))
            img = Image.new('RGBA', (w, h), (0, 255, 0, 180))  # Verde de fallback
        return img

    def _load_assets(self):
        """Carga la imagen del papel picado."""
        return {'papel': self._load_scaled_asset(self.PAPEL_SCALE)}

    def _recalculate_assets(self):
        """Recarga el asset si la escala cambia."""
        print("DEBUG PapelPicado: _recalculate_assets")
        self.assets['papel'] = self._load_scaled_asset(self.PAPEL_SCALE)

    # --- DIBUJO ---
    def draw(self, base_comp):
        """Dibuja el papel picado con su rotación y desplazamiento."""
        if 'papel' not in self.assets or self.assets['papel'] is None:
            return

        papel_img_original = self.assets['papel']

        # Calcula el ángulo de balanceo actual
        # Usamos math.degrees porque .rotate() espera grados
        self.current_angle_deg = math.sin(self.current_time) * self.MAX_TILT_DEG

        # Rota la imagen
        try:
            # Centro de rotación: (ancho/2, 0) -> Borde superior central
            rotated_img = papel_img_original.rotate(self.current_angle_deg, resample=Image.BICUBIC, expand=True,
                                                    center=(papel_img_original.width / 2, 0))
        except Exception:
            rotated_img = papel_img_original  # Usa original si falla

        img_w, img_h = rotated_img.size

        # Calcula desplazamiento Y
        self.current_y_offset = math.sin(self.current_time * 0.7) * self.WAVE_AMPLITUDE  # Onda Y

        # Calcula posición: Base (cabeza) + Offset propio - Mitad tamaño para centrar
        paste_x = self.base_offset_x + self.OFFSET_X - (img_w // 2)
        paste_y = self.base_offset_y + self.OFFSET_Y + self.current_y_offset  # Añade onda Y

        try:
            base_comp.paste(rotated_img, (int(paste_x), int(paste_y)), rotated_img)
        except Exception:
            print("Error paste papel_picado");
            traceback.print_exc()

    # --- ANIMACIÓN ---
    def _animate_step(self):
        """Actualiza el estado de la animación."""
        self.current_time += self.WAVE_SPEED  # Avanza el tiempo

        # No llama a draw_callback(), main.py.redraw_loop() se encarga de dibujar

        # Programa el siguiente paso
        self._animation_job = self.canvas.after(30, self._animate_step)  # Sincroniza con redraw_loop

    def start_animation(self):
        """Inicia el bucle de animación (llamado por MainApp)."""
        print("DEBUG PapelPicado: start_animation()")
        self._cancel_animation()
        self._animate_step()  # Inicia el bucle

    def stop_animation(self):
        """Detiene el bucle de animación (si se necesitara)."""
        print("DEBUG PapelPicado: stop_animation()")
        self._cancel_animation()

    def _cancel_animation(self):
        if self._animation_job:
            try:
                self.canvas.after_cancel(self._animation_job)
            except:
                pass
            self._animation_job = None

    # --- Setters para Sliders (Llamados por MainApp) ---
    def update_position(self, x, y):
        self.OFFSET_X = int(x)
        self.OFFSET_Y = int(y)
        # No necesita draw_callback, redraw_loop lo hará

    def update_scale(self, scale):
        new_scale = float(scale)
        if new_scale != self.PAPEL_SCALE:
            self.PAPEL_SCALE = max(0.1, min(3.0, new_scale))
            self._recalculate_assets()

    def update_on_general_scale_change(self, general_scale):
        self.scale_factor_general = general_scale
        self._recalculate_assets()

    def get_params(self):
        """Retorna parámetros para ser guardados."""
        return {
            'PAPEL_SCALE': self.PAPEL_SCALE,
            'PAPEL_OFFSET_X': self.OFFSET_X,
            'PAPEL_OFFSET_Y': self.OFFSET_Y,
            'PAPEL_ALPHA': self.ALPHA,
        }