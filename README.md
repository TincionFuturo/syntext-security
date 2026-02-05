# 🛡️ Syntext Security - Neon Pulse Edition v11.0

> **Escáner de Red Inteligente con Auditoría IA (Gemini 2.5) para Linux.**

![Python](https://img.shields.io/badge/Python-3.12-blue?style=for-the-badge&logo=python)
![AI](https://img.shields.io/badge/AI-Gemini_Pro-orange?style=for-the-badge&logo=google)
![Platform](https://img.shields.io/badge/Platform-Linux_Mint-green?style=for-the-badge&logo=linux)

## 🚀 Descripción
**Syntext Security** es una herramienta de ciberseguridad ofensiva/defensiva diseñada para auditar redes locales en tiempo real. Combina el escaneo de bajo nivel (ARP/Scapy) con la inteligencia artificial de **Google Gemini 2.5** para analizar vulnerabilidades y generar reportes ejecutivos al instante.

## ✨ Características Principales
* 🕵️ **Escaneo en Tiempo Real:** Detección activa de dispositivos (IP, MAC, Fabricante).
* 🧠 **Auditoría con IA:** Análisis de seguridad impulsado por Gemini Pro, identificando vectores de ataque potenciales.
* 📊 **Dashboard "Neon Pulse":** Interfaz gráfica moderna (CustomTkinter) con modo oscuro.
* 📑 **Reportes Profesionales:** Exportación automática a PDF y CSV para cumplimiento normativo.
* 🐧 **Linux Native:** Optimizado para distribuciones basadas en Debian/Ubuntu/Mint.

## 🛠️ Instalación y Uso

### Requisitos Previos
* Python 3.10+
* Permisos de Superusuario (Root/Sudo) para el escaneo de red.
* API Key de Google Gemini.

### 1. Clonar el Repositorio
```bash
git clone [https://github.com/TincionFuturo/syntext-security.git](https://github.com/TincionFuturo/syntext-security.git)
cd syntext-security

### 2. Configurar Entorno
Bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt  # (Asegúrate de crear este archivo)

### 3. Configurar API Key
Crea un archivo .env en la raíz del proyecto:

Fragmento de código
GEMINI_API_KEY=tu_clave_aqui

### 4. Ejecutar
Bash
sudo python3 gui_scanner.py

Desarrollado por Syntext Team para el Hackathon 2026. 🏆
