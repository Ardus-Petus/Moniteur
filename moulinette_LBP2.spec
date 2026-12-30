# -*- mode: python -*-
import os
import sys

block_cipher = None

# --- ASSETS / DATA FILES ---
datas = [
    # LBP assets
    # ('LBP/exclusions.txt', 'LBP'),
    ('LBP/modbanque.xltx', 'LBP'),

    # Monitor GUI icons
    ('Monitor/gui/_gui_.ico', 'Monitor/gui'),

    # Banque GUI icons (si importés indirectement)
    ('Banque/gui/_gui_.ico', 'Banque/gui'),

    # CESU GUI icons (si importés indirectement)
    ('Cesu/_gui_.ico', 'Cesu'),

    # CESU results
    ('Cesu/Résultats/Charges.xlsm', 'Cesu/Résultats'),
]

# --- CHROMEDRIVER (si présent dans ton dossier racine) ---
if os.path.exists("chromedriver.exe"):
    datas.append(('chromedriver.exe', '.'))

# --- HIDDEN IMPORTS ---
hidden_imports = [
    # Win32 / COM Excel
    'win32com',
    'win32com.client',
    'pythoncom',

    # Selenium
    'selenium',
    'selenium.webdriver',
    'selenium.webdriver.common',
    'selenium.webdriver.chrome',

    # Monitor chrome modules
    'Monitor.core.chrome',
    'Monitor.core.chrome_Selenium',
    'Monitor.core.chrome_Playwright',
    'Monitor.core.chrome_Protocol',

    # Tkinter ttk
    'tkinter',
    'tkinter.ttk',
]

a = Analysis(
    ['moulinette_LBP.pyw'],   # point d’entrée
    pathex=[os.path.abspath('.')],

    binaries=[],
    datas=datas,
    hiddenimports=hidden_imports,

    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    cipher=block_cipher,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,

    name='Moulinette_LBP',
    debug=False,
    strip=False,
    upx=False,

    console=False,  # GUI → pas de console
    icon='Monitor/gui/_gui_.ico'
)
