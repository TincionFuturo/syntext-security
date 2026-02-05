import PyInstaller.__main__
import customtkinter
import os

# 1. Encontrar dónde vive CustomTkinter para llevar sus archivos
ctk_path = os.path.dirname(customtkinter.__file__)

print(f"📦 Empaquetando Syntext Enterprise desde: {ctk_path}")

# 2. Ejecutar PyInstaller con todas las opciones necesarias
PyInstaller.__main__.run([
    'gui_scanner.py',                 # Tu archivo principal
    '--name=Syntext_Security',        # Nombre del ejecutable final
    '--onefile',                      # Crear un SOLO archivo (portátil)
    '--windowed',                     # No mostrar la terminal negra al abrir
    '--clean',                        # Limpiar caché antes de empezar
    f'--add-data={ctk_path}:customtkinter/', # ¡IMPORTANTE! Copiar temas de CTK
    '--collect-all=reportlab',        # Asegurar que el motor PDF se incluya
    '--collect-all=google.generativeai',
    '--hidden-import=google.generativeai',
    '--hidden-import=dotenv',
    '--hidden-import=PIL._tkinter_finder',  # Parche para gráficos
    '--add-data=.env:.',  # Copia el archivo .env a la carpeta final
])