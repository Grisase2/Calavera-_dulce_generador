# CalaveraDulce_App.spec (ONEFILE)
# -*- mode: python ; coding: utf-8 -*-

import os
import site
import sys
import tkinter
from PyInstaller.utils.hooks import collect_data_files, collect_submodules
from PyInstaller.building.build_main import Analysis, PYZ, EXE

block_cipher = None

# ---------------------------
# 1) Recolección completa de PIL/Pillow
# ---------------------------
datas_pil = collect_data_files('PIL')             # incluye plugins, etc.
hidden_pil = collect_submodules('PIL')            # incluye submódulos dinámicos

extra_hidden = [
    'PIL._imaging',
    'PIL._imagingtk',
    'PIL.Image',
    'PIL.ImageTk',
    'PIL.ImageDraw',
    'PIL.ImageFont',
]
hidden_imports = list(set(hidden_pil + extra_hidden))

# ---------------------------
# 2) Buscar DLLs y PYD críticos de Pillow en site-packages
# ---------------------------
CRITICAL_BINARIES = []
try:
    site_packages_paths = site.getsitepackages()
except Exception:
    site_packages_paths = [p for p in sys.path if 'site-packages' in p]

for sp in site_packages_paths:
    pillow_dir = os.path.join(sp, 'Pillow')
    if os.path.isdir(pillow_dir):
        for root, dirs, files in os.walk(pillow_dir):
            for f in files:
                if f.lower().endswith(('.pyd', '.dll')):
                    CRITICAL_BINARIES.append((os.path.join(root, f), '.'))

# Backup: buscar cualquier _imaging*.pyd en site-packages si no se encontró nada
if not CRITICAL_BINARIES:
    for sp in site_packages_paths:
        for root, dirs, files in os.walk(sp):
            for f in files:
                if '_imaging' in f.lower() and f.lower().endswith(('.pyd', '.dll')):
                    CRITICAL_BINARIES.append((os.path.join(root, f), '.'))

# ---------------------------
# 3) Archivos y carpetas del proyecto
# ---------------------------
project_datas = [
    ('assets', 'assets'),
    ('modulos', 'modulos'),
    ('Audio-calavera.mp3', '.'),
    ('Audio-calavera.ogg', '.'),
    ('Flavors-Regular.ttf', '.'),
    ('calavera_params.json', '.'),
    ('body_config.json', '.'),
    ('calavera_offsets.json', '.'),
    ('flama_params.json', '.'),
    ('papel_params.json', '.'),
    ('pergamino_params.json', '.'),
    ('poste_params.json', '.'),
    ('pupil_generated.png', '.'),
    ('OFL.txt', '.'),
    ('toque.mp3', '.'),
]

# ---------------------------
# 3B) Añadir Tcl/Tk de Tkinter para que ttk funcione
# ---------------------------
tcl_dir = os.path.join(os.path.dirname(tkinter.__file__), "tcl")
tk_dir = os.path.join(os.path.dirname(tkinter.__file__), "tk")
if os.path.isdir(tcl_dir):
    project_datas.append((tcl_dir, "tcl"))
if os.path.isdir(tk_dir):
    project_datas.append((tk_dir, "tk"))

all_datas = datas_pil + project_datas

# ---------------------------
# 4) Analysis
# ---------------------------
a = Analysis(
    ['main.py'],
    pathex=['D:\\Calavera dulce generador'],  # ajusta si tu ruta es otra
    binaries=CRITICAL_BINARIES,
    datas=all_datas,
    hiddenimports=hidden_imports + [
        'pygame',
        'tkinter',
        'tkinter.ttk',
        'tkinter.constants',
        'tkinter.filedialog',
        'tkinter.messagebox'
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
)

# ---------------------------
# 5) PYZ
# ---------------------------
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

# ---------------------------
# 6) EXE (ONEFILE) -> un solo ejecutable
# ---------------------------
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name='CalaveraDulce_App',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,     # False -> GUI sin consola
    disable_windowed_traceback=False,
    target_arch=None,
    # icon='icono.ico',  # descomenta y añade el icono a project_datas si lo usas
    exclude_binaries=False,
)

# No COLLECT: al usar EXE con exclude_binaries=False PyInstaller generará un ONEFILE
