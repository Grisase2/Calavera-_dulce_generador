# --- Archivo: D:\Calavera dulce generador\modulos\poste.py ---
# (SOLUCIÓN FINAL v3: Sin partículas, Escala aumentada a 10.0)

import tkinter as tk
from PIL import Image, ImageTk, ImageDraw
import os
import json
import random
import math
import time

# ===================================================================
# ---------- CLASE POSTETIERRA (Versión sin partículas) ----------
# ===================================================================
class PosteTierra:

    def __init__(self, master_canvas, draw_callback, scale_factor, base_offset_x, base_offset_y, asset_path, initial_params=None):
        print(f"DEBUG PosteTierra (No Particles): __init__ (Asset: {asset_path})")
        self.canvas = master_canvas
        self.draw_callback = draw_callback
        self.scale_factor = scale_factor # Escala global general
        self.base_offset_x = base_offset_x # Offset global X
        self.base_offset_y = base_offset_y # Offset global Y
        self.asset_path = asset_path
        self.main_app = None # Referencia a MainApp (opcional, para comunicación)

        # --- Parámetros de ajuste ---
        print("DEBUG PosteTierra: Cargando parámetros...")
        default_params = {
            'POSTE_SCALE': 1.0,  # Escala individual del poste
            'POSTE_OFFSET_X': 0, # Offset individual X del poste
            'POSTE_OFFSET_Y': 0  # Offset individual Y del poste
        }

        # Cargar desde initial_params si existe, sino usar defaults
        params_to_load = initial_params if initial_params else {}
        self.POSTE_SCALE = params_to_load.get('POSTE_SCALE', default_params['POSTE_SCALE'])
        self.OFFSET_X = params_to_load.get('POSTE_OFFSET_X', default_params['POSTE_OFFSET_X'])
        self.OFFSET_Y = params_to_load.get('POSTE_OFFSET_Y', default_params['POSTE_OFFSET_Y'])

        # Carga de assets
        print("DEBUG PosteTierra: Cargando recursos...")
        self.assets = self._load_assets() # Carga la imagen con la escala inicial

        self._animation_job = None # Necesario para la estructura start/stop
        print("DEBUG PosteTierra: Fin __init__")

    # --- CARGA DE ASSETS ---
    def _load_scaled_asset(self, scale_mod):
        """Carga y escala el asset del poste desde self.asset_path."""

        if not os.path.isfile(self.asset_path):
            print(f"ERROR RUTA: Archivo 'poste.png' no encontrado en: {self.asset_path}")
            # Crear placeholder si no se encuentra la imagen
            w = max(10, int(150 * self.scale_factor * scale_mod))
            h = max(10, int(600 * self.scale_factor * scale_mod))
            return Image.new('RGBA', (w, h), (139, 69, 19, 255)) # Color marrón

        try:
            img = Image.open(self.asset_path).convert("RGBA")
        except Exception as e:
            print(f"ERROR LECTURA: Fallo al leer {self.asset_path}. {e}")
            w = max(10, int(150 * self.scale_factor * scale_mod))
            h = max(10, int(600 * self.scale_factor * scale_mod))
            return Image.new('RGBA', (w, h), (139, 69, 19, 255))

        # Calcular tamaño final combinando escala global e individual
        final_scale = self.scale_factor * scale_mod
        scaled_width = max(1, int(img.width * final_scale))
        scaled_height = max(1, int(img.height * final_scale))
        print(f"DEBUG PosteTierra: Asset escalado a {scaled_width}x{scaled_height}")
        # Usar Resampling.LANCZOS para mejor calidad al redimensionar
        return img.resize((scaled_width, scaled_height), resample=Image.Resampling.LANCZOS)

    def _load_assets(self):
        """Carga la imagen del poste con la escala correcta."""
        assets = {}
        assets['poste'] = self._load_scaled_asset(self.POSTE_SCALE)
        return assets

    def _recalculate_assets(self):
        """Recarga el asset del poste si la escala (global o individual) es modificada."""
        print("DEBUG PosteTierra: Recalculando assets...")
        self.assets['poste'] = self._load_scaled_asset(self.POSTE_SCALE)

    # --- DIBUJO ---
    def draw(self, base_comp):
        """Dibuja solo el poste en la composición base."""
        poste_img = self.assets.get('poste')
        if poste_img is None: return # No dibujar si el asset no se cargó

        # 1. Calcular posición final combinando offset global e individual
        final_x = self.base_offset_x + self.OFFSET_X
        final_y = self.base_offset_y + self.OFFSET_Y

        # 2. Calcular coordenadas para pegar (centrado)
        paste_x = final_x - poste_img.width // 2
        paste_y = final_y - poste_img.height // 2

        # Convertir a enteros
        paste_x_int = int(paste_x)
        paste_y_int = int(paste_y)

        # 3. Dibujar solo si está (parcialmente) visible en el canvas
        canvas_w = base_comp.width
        canvas_h = base_comp.height
        if paste_x_int < canvas_w and paste_y_int < canvas_h and \
           paste_x_int + poste_img.width > 0 and paste_y_int + poste_img.height > 0:
            try:
                # Usar la máscara de la propia imagen para transparencia
                base_comp.paste(poste_img, (paste_x_int, paste_y_int), poste_img)
            except ValueError as e:
                # Error común si las coordenadas son extremadamente negativas
                print(f"WARN PosteTierra: Error al pegar imagen - {e}. Coords: ({paste_x_int}, {paste_y_int}), Tamaño: {poste_img.size}")
            except Exception as e:
                print(f"ERROR PosteTierra: Error inesperado al pegar imagen - {e}")

    # --- ANIMACIÓN (Estructura mantenida para consistencia) ---
    def _animate(self):
        """Bucle de animación (vacío ahora, pero mantiene la estructura)."""
        # No hay nada que actualizar continuamente aquí
        if self.canvas.winfo_exists():
             # Ya no necesitamos llamar a 'after' repetidamente
             self._animation_job = None
        else:
             self._animation_job = None

    def start_animation(self):
        """Placeholder para iniciar animación (si hubiera)."""
        print("DEBUG PosteTierra: start_animation() (No particles)")
        # No es necesario hacer nada aquí ahora mismo
        pass

    def stop_animation(self):
        """Placeholder para detener animación (si hubiera)."""
        # Aunque no haya bucle, cancelamos cualquier 'after' pendiente
        if self._animation_job:
            try:
                if self.canvas.winfo_exists():
                    self.canvas.after_cancel(self._animation_job)
            except: # Ignorar errores si ya se canceló o la ventana cerró
                 pass
            finally:
                 self._animation_job = None

    # --- MANIPULADORES DE AJUSTE ---
    def update_position(self, x, y):
        """Actualiza el offset individual del poste."""
        try:
            self.OFFSET_X = int(x)
            self.OFFSET_Y = int(y)
            # No es necesario recalcular nada más al mover
        except ValueError:
             print(f"WARN PosteTierra: Valor de posición inválido: ({x}, {y})")

    def update_scale(self, scale):
        """Ajusta la escala individual del poste."""
        try:
            scale_float = float(scale)
            # Aumentar límite superior de escala a 10.0
            new_scale = max(0.1, min(10.0, scale_float)) # <-- LÍMITE AUMENTADO
            # Recalcular assets solo si la escala realmente cambió
            if abs(new_scale - self.POSTE_SCALE) > 0.001: # Comparación con tolerancia
                self.POSTE_SCALE = new_scale
                self._recalculate_assets()
        except ValueError:
            print(f"WARN PosteTierra: Valor de escala inválido recibido: {scale}")

    def update_on_general_scale_change(self, new_general_scale):
        """Llamado por main.py cuando la escala global cambia."""
        print(f"DEBUG PosteTierra: update_on_general_scale_change({new_general_scale})")
        # Actualizar la escala global interna y recalcular el tamaño del asset
        self.scale_factor = new_general_scale
        self._recalculate_assets()

    # --- Opacidad Removida ---
    # def set_opacity(self, opacity): ... # <-- Removido

    def get_params(self):
        """Retorna los parámetros actuales para ser guardados."""
        return {
            'POSTE_SCALE': self.POSTE_SCALE,
            'POSTE_OFFSET_X': self.OFFSET_X,
            'POSTE_OFFSET_Y': self.OFFSET_Y,
            # 'PARTICLE_OPACITY': self.PARTICLE_OPACITY # <-- Removido
        }