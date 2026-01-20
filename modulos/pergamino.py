# --- Archivo: D:\Calavera dulce generador\modulos\pergamino.py ---
# (VERSIÓN SIMPLIFICADA: Sin animación, con show_text/hide_text)

import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk, ImageDraw, ImageFont
import os
import json
import textwrap
import traceback
import time

# --- Configuración ---
PATHS = {
    "FONT_FLAVORS": os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets', 'pergamino',
                                 'Flavors-Regular.ttf')
}
PERGAMINO_PARAMS_FILE = 'calavera_params.json'


# ===================================================================
# ---------- CLASE PERGAMINO (SIMPLIFICADA) ----------
# ===================================================================
class Pergamino:
    TEXTO_CALAVERITA = """La compradora que venció a la huesuda
    
En Kamia Belen trabajaba,
Entre compras, cafés y estrés,
Cotización que encontraba,
La revisaba una y otra vez.

Ella madruga temprano,
pide cemento, varilla y relleno,
Si el proveedor no le da la mano,
Le saca el precio… ¡Y hasta el terreno!

La flaca paso a la oficina,
Con su libreta y su guadaña,
¡Belen, ya deja esa rutina,
Te espero allá en la montaña!.

Belen sin levantar la vista,
Contesto en tono sutil:
"Ahorita voy, flaquita linda,
Que estoy comprando vinil"

La muerte, viendo el regateo,
Dijo: "!que gran compradora!"
"Prefiero huir del papeleo,
Antes de esperar otra hora".

La flaca se fue riendo contenta,
sin Belen, que logró escapar,
pues entre tantos descuentos y tratos,
¡ni la muerte la pudo alcanzar!

Cuentan que Belen, sin darse cuenta,
a la flaca logró burlar,
seguirá comprando y regateando,
¡pues ni la huesuda la pudo parar!"""

    def __init__(self, master_canvas, draw_callback, scale_factor, base_offset_x, base_offset_y, initial_params):
        print("DEBUG Pergamino: __init__ (Versión Simplificada)")
        self.canvas = master_canvas
        self.draw_callback = draw_callback
        self.scale_factor_general = scale_factor
        self.base_offset_x = base_offset_x
        self.base_offset_y = base_offset_y
        self.params = initial_params if initial_params else {}

        self.PERGAMINO_SCALE = self.params.get('PERGAMINO_SCALE', 1.0)
        self.OFFSET_X = self.params.get('PERGAMINO_OFFSET_X', 0)
        self.OFFSET_Y = self.params.get('PERGAMINO_OFFSET_Y', 200)
        self.PERGAMINO_ALPHA = self.params.get('PERGAMINO_ALPHA', 255)
        self.TEXT_WIDTH_CHARS = self.params.get('TEXT_WIDTH_CHARS', 30)
        self.FONT_SIZE = self.params.get('FONT_SIZE', 16)
        self.FONT_NAME = self.params.get('FONT_NAME', 'Flavors-Regular.ttf')
        self.OFFSET_X_RATIO = self.params.get('OFFSET_X_RATIO', 0.15)
        self.OFFSET_Y_RATIO = self.params.get('OFFSET_Y_RATIO', 0.1)
        self.TEXT_SHADOW_OFFSET_X = self.params.get('TEXT_SHADOW_OFFSET_X', 1)
        self.TEXT_SHADOW_OFFSET_Y = self.params.get('TEXT_SHADOW_OFFSET_Y', 1)
        shadow_color_list = self.params.get('TEXT_SHADOW_COLOR', [0, 0, 0, 100])
        self.TEXT_SHADOW_COLOR = tuple(shadow_color_list)

        self.assets = {}
        self.font = None
        self.full_wrapped_text = ""
        self.is_text_visible = False

        try:
            print("DEBUG Pergamino: Cargando recursos...")
            self.assets = self._load_assets()
            self._load_font()
            self._prepare_text()
        except Exception:
            print("\n--- ERROR INIT PERGAMINO ---")
            traceback.print_exc()
            self.assets = {}
        print("DEBUG Pergamino: Fin __init__")

    # --- Métodos de Control (Llamados por MainApp) ---
    def show_text(self):
        """Hace visible el texto completo."""
        print("DEBUG Pergamino: show_text() llamado.")
        if not self.is_text_visible:
            self.is_text_visible = True
            self.draw_callback()  # Pide redibujo

    def hide_text(self):
        """Oculta el texto."""
        print("DEBUG Pergamino: hide_text() llamado.")
        if self.is_text_visible:
            self.is_text_visible = False
            self.draw_callback()

    # --- Setters para Sliders de main.py ---
    def set_font_size(self, size):
        size = int(size)
        if size != self.FONT_SIZE:
            print(f"DEBUG P: Nuevo tamaño fuente: {size}")
            self.FONT_SIZE = max(8, min(40, size))
            self._load_font()  # Recarga la fuente con nuevo tamaño
            if self.is_text_visible: self.draw_callback()  # Actualiza si está visible

    def set_text_width(self, width_chars):
        width_chars = int(width_chars)
        if width_chars != self.TEXT_WIDTH_CHARS:
            print(f"DEBUG P: Nuevo ancho texto: {width_chars}")
            self.TEXT_WIDTH_CHARS = max(10, min(60, width_chars))
            self._prepare_text()  # Rehace el word-wrap
            if self.is_text_visible: self.draw_callback()

    def set_text_position_ratio(self, x_ratio, y_ratio):
        self.OFFSET_X_RATIO = max(0.0, min(1.0, float(x_ratio)))
        self.OFFSET_Y_RATIO = max(0.0, min(1.0, float(y_ratio)))
        if self.is_text_visible: self.draw_callback()

    # --- Métodos de Actualización (Llamados por MainApp) ---
    def update_position(self, x, y):
        self.OFFSET_X = x
        self.OFFSET_Y = y
        self.draw_callback()

    def update_scale(self, scale_mod):
        self.PERGAMINO_SCALE = scale_mod
        self._recalculate_assets()
        self._load_font()
        self.draw_callback()

    def update_on_general_scale_change(self, general_scale):
        self.scale_factor_general = general_scale
        self._recalculate_assets()
        self._load_font()
        self.draw_callback()

    # --- Métodos Internos de Carga y Preparación ---
    def _load_assets(self):
        print("DEBUG P: _load_assets")
        t1 = time.time()
        img = self._load_scaled_asset(self.PERGAMINO_SCALE)
        print(f"DEBUG P: Asset cargado ({time.time() - t1:.3f}s)")
        return {'pergamino': img}

    def _prepare_text(self):
        print("DEBUG P: _prepare_text")
        raw_paragraphs = [p.strip() for p in self.TEXTO_CALAVERITA.split('\n\n') if p.strip()]
        wrapped_paragraphs_list = []
        for p in raw_paragraphs:
            existing_lines = p.split('\n')
            wrapped_lines_for_this_paragraph = []
            for line in existing_lines:
                wrapped_lines = textwrap.fill(line.strip(), width=self.TEXT_WIDTH_CHARS).split('\n')
                wrapped_lines_for_this_paragraph.extend(wrapped_lines)
            wrapped_paragraphs_list.append('\n'.join(wrapped_lines_for_this_paragraph))
        self.full_wrapped_text = "\n\n".join(wrapped_paragraphs_list)
        print("DEBUG P: Texto completo preparado.")

    def _load_font(self):
        print(f"DEBUG P: _load_font ({self.FONT_NAME}, base:{self.FONT_SIZE})")
        font_path = None
        scaled_font_size = max(8, int(self.FONT_SIZE * self.scale_factor_general))
        print(f"DEBUG P: Tamaño escalado: {scaled_font_size}")
        if self.FONT_NAME == 'Flavors-Regular.ttf':
            potential_path = PATHS.get("FONT_FLAVORS")
            if potential_path and os.path.isfile(potential_path):
                font_path = potential_path
                print(f"DEBUG P: Usando fuente Flavors: {font_path}")
            else:
                print(f"WARN: Fuente Flavors no encontrada, usando 'arial.ttf'.")
                font_path = 'arial.ttf'
        else:
            font_path = self.FONT_NAME
        try:
            self.font = ImageFont.truetype(font_path, size=scaled_font_size)
            print(f"DEBUG P: Fuente '{font_path}' cargada OK.")
        except IOError:
            print(f"ERROR: Fuente '{font_path}' no encontrada.");
            traceback.print_exc()
            try:
                self.font = ImageFont.truetype("arial.ttf", size=scaled_font_size)
                print("DEBUG P: Usando 'arial.ttf'.")
            except IOError:
                print("ERROR: 'arial.ttf' no encontrada.");
                self.font = ImageFont.load_default()
        except Exception as e:
            print(f"ERROR cargando fuente: {e}");
            traceback.print_exc();
            self.font = ImageFont.load_default()

    def _get_pergamino_filepath(self):
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "pergamino", "pergamino.png")

    def _load_scaled_asset(self, scale_mod):
        pergamino_filepath = self._get_pergamino_filepath()
        img = None
        final_scale = self.scale_factor_general * scale_mod
        try:
            if not os.path.isfile(pergamino_filepath): raise FileNotFoundError(f"No encontrado: {pergamino_filepath}")
            img_original = Image.open(pergamino_filepath).convert("RGBA")
            scaled_width = max(1, int(img_original.width * final_scale))
            scaled_height = max(1, int(img_original.height * final_scale))
            img = img_original.resize((scaled_width, scaled_height), resample=Image.LANCZOS)
            if 0 <= self.PERGAMINO_ALPHA < 255:
                if img.mode != 'RGBA': img = img.convert('RGBA')
                alpha = img.split()[3]
                alpha = Image.eval(alpha, lambda x: int(x * (self.PERGAMINO_ALPHA / 255.0)))
                img.putalpha(alpha)
        except Exception as e:
            print(f"ERROR _load_scaled_asset: {e}");
            traceback.print_exc();
            w_fallback = max(10, int(300 * final_scale));
            h_fallback = max(10, int(600 * final_scale));
            img = Image.new('RGBA', (w_fallback, h_fallback), (255, 100, 100, 180))
        return img

    def _recalculate_assets(self):
        print("DEBUG P: _recalculate_assets")
        self.assets['pergamino'] = self._load_scaled_asset(self.PERGAMINO_SCALE)

    def draw(self, base_comp):
        if 'pergamino' not in self.assets or self.assets['pergamino'] is None: return
        pergamino_img = self.assets['pergamino']
        img_w, img_h = pergamino_img.size
        paste_x = self.base_offset_x + self.OFFSET_X - (img_w // 2)
        paste_y = self.base_offset_y + self.OFFSET_Y - (img_h // 2)
        try:
            base_comp.paste(pergamino_img, (paste_x, paste_y), pergamino_img)
        except Exception:
            print("Error paste pergamino");
            traceback.print_exc();
            return

        if self.is_text_visible and self.full_wrapped_text and self.font:
            try:
                draw = ImageDraw.Draw(base_comp)
                text_x = paste_x + int(img_w * self.OFFSET_X_RATIO)
                text_y = paste_y + int(img_h * self.OFFSET_Y_RATIO)
                shadow_x = text_x + self.TEXT_SHADOW_OFFSET_X
                shadow_y = text_y + self.TEXT_SHADOW_OFFSET_Y
                draw.text((shadow_x, shadow_y), self.full_wrapped_text, fill=self.TEXT_SHADOW_COLOR, font=self.font,
                          spacing=4)
                draw.text((text_x, text_y), self.full_wrapped_text, fill=(0, 0, 0, 255), font=self.font, spacing=4)
            except Exception:
                print("Error draw text pergamino");
                traceback.print_exc()

    def get_params(self):
        return {
            'PERGAMINO_SCALE': self.PERGAMINO_SCALE, 'PERGAMINO_OFFSET_X': self.OFFSET_X,
            'PERGAMINO_OFFSET_Y': self.OFFSET_Y,
            'PERGAMINO_ALPHA': self.PERGAMINO_ALPHA, 'TEXT_WIDTH_CHARS': self.TEXT_WIDTH_CHARS,
            'FONT_SIZE': self.FONT_SIZE,
            'FONT_NAME': self.FONT_NAME, 'OFFSET_X_RATIO': self.OFFSET_X_RATIO, 'OFFSET_Y_RATIO': self.OFFSET_Y_RATIO,
            'TEXT_SHADOW_OFFSET_X': self.TEXT_SHADOW_OFFSET_X, 'TEXT_SHADOW_OFFSET_Y': self.TEXT_SHADOW_OFFSET_Y,
            'TEXT_SHADOW_COLOR': list(self.TEXT_SHADOW_COLOR),
        }