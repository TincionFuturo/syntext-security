import customtkinter as ctk
from mac_vendor_lookup import MacLookup
import scapy.all as scapy
import socket
import requests
import threading
import csv
from datetime import datetime
import time
import os
from dotenv import load_dotenv
import google.generativeai as genai

# Gráficos
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# PDF
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from reportlab.platypus import Table, TableStyle


# --- CONFIGURACIÓN VISUAL ---
ctk.set_appearance_mode("System")
ctk.set_default_color_theme("dark-blue") # Tema base


class NetworkScannerApp(ctk.CTk):
    def on_close(self):
        # Detener hilos y cancelar after antes de cerrar
        try:
            self.is_scanning = False
            if hasattr(self, "_after_id"):
                self.after_cancel(self._after_id)
        except Exception:
            pass
        self.destroy()

    def __init__(self):
        super().__init__()

        load_dotenv()
        genai.configure(api_key=os.getenv('GEMINI_API_KEY'))

        self.title("Syntext Neon Pulse - v11.0")
        self.geometry("1380x850")

        self.memory_db = {}
        self.sentry_mode = ctk.BooleanVar(value=False)
        self.is_scanning = False
        self.pulse_state = False

        # Instancia de MacLookup para fabricantes
        self.mac_lookup = MacLookup()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR (Panel Izquierdo) ---
        self.sidebar_frame = ctk.CTkFrame(self, width=240, corner_radius=0)
        self.sidebar_frame.grid(row=0, column=0, sticky="nsew")

        # Logo
        self.logo_label = ctk.CTkLabel(self.sidebar_frame, text="SYNTEXT\nNEON PULSE", font=ctk.CTkFont(family="Roboto", size=26, weight="bold"))
        self.logo_label.grid(row=0, column=0, padx=20, pady=(40, 20))

        # Interruptor Centinela
        self.sentry_switch = ctk.CTkSwitch(
            self.sidebar_frame, text="MODO CENTINELA", variable=self.sentry_mode,
            onvalue=True, offvalue=False, command=self.toggle_sentry,
            font=ctk.CTkFont(size=12, weight="bold"),
            progress_color="#00ff00"
        )
        self.sentry_switch.grid(row=1, column=0, padx=20, pady=20)

        # Indicador de Latido
        self.lbl_heartbeat = ctk.CTkLabel(self.sidebar_frame, text="⚫ Sistema en Reposo", font=ctk.CTkFont(size=12))
        self.lbl_heartbeat.grid(row=2, column=0, padx=20, pady=5)

        # Botones
        self.btn_pdf = ctk.CTkButton(self.sidebar_frame, text="📄 REPORTE PDF", command=self.generate_pdf_report, fg_color="#e67e22", hover_color="#d35400")
        self.btn_pdf.grid(row=3, column=0, padx=20, pady=(20, 10))

        self.btn_csv = ctk.CTkButton(self.sidebar_frame, text="💾 EXPORTAR CSV", command=self.export_csv, fg_color="#27ae60", hover_color="#2ecc71")
        self.btn_csv.grid(row=4, column=0, padx=20, pady=10)

        self.btn_clear = ctk.CTkButton(self.sidebar_frame, text="🗑️ PURGAR DATOS", command=self.clear_db, fg_color="#c0392b", hover_color="#e74c3c")
        self.btn_clear.grid(row=5, column=0, padx=20, pady=10)

        self.stats_label = ctk.CTkLabel(self.sidebar_frame, text="DISPOSITIVOS: 0", font=ctk.CTkFont(size=16, weight="bold"))
        self.stats_label.grid(row=6, column=0, padx=20, pady=30)

        self.credits = ctk.CTkLabel(self.sidebar_frame, text="v11.0 Live UI\nBy Syntext", text_color="gray")
        self.credits.grid(row=7, column=0, padx=20, pady=20, sticky="s")

        # --- ÁREA PRINCIPAL (Pestañas) ---
        self.tab_view = ctk.CTkTabview(self)
        self.tab_view.grid(row=0, column=1, padx=20, pady=10, sticky="nsew")
        
        self.tab_monitor = self.tab_view.add("📡 MONITOR ACTIVO")
        self.tab_dashboard = self.tab_view.add("📊 INTELIGENCIA")

        self.setup_monitor_tab()
        self.setup_dashboard_tab()

        # Iniciamos el bucle de animación
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.animate_pulse()

    def setup_monitor_tab(self):

        self.tab_monitor.grid_columnconfigure(0, weight=1)
        self.tab_monitor.grid_rowconfigure(2, weight=1)

        # 1. Barra Superior
        self.top_frame = ctk.CTkFrame(self.tab_monitor, fg_color="transparent")
        self.top_frame.grid(row=0, column=0, sticky="ew", pady=10)

        self.target_entry = ctk.CTkEntry(self.top_frame, placeholder_text="Objetivo (ej: 192.168.0.1/24)", width=350, font=ctk.CTkFont(family="Consolas", size=12))
        self.target_entry.pack(side="left", padx=10)

        self.scan_button = ctk.CTkButton(self.top_frame, text="INICIAR RASTREO", command=self.start_scan_thread, font=ctk.CTkFont(family="Arial", size=12, weight="bold"), fg_color="#2980b9")
        self.scan_button.pack(side="left", padx=10)

        # 2. Barra de Progreso (Efecto Visual)
        self.progressbar = ctk.CTkProgressBar(self.tab_monitor, mode="indeterminate", width=800, height=10)
        self.progressbar.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
        self.progressbar.set(0)

        # 3. Tabla de Resultados
        self.result_area = ctk.CTkTextbox(self.tab_monitor, font=ctk.CTkFont(family="Consolas", size=12), fg_color="#1e1e1e", text_color="#ecf0f1")
        self.result_area.grid(row=2, column=0, sticky="nsew", padx=10, pady=5)
        self.result_area.insert("0.0", ">>> SISTEMA SYNTEXT EN LÍNEA.\n>>> ESPERANDO COMANDO...\n")

        # 4. Consola de Logs (Efecto Matrix)
        self.console_log = ctk.CTkTextbox(self.tab_monitor, height=100, font=ctk.CTkFont(family="Consolas", size=10), fg_color="black", text_color="#00ff00")
        self.console_log.grid(row=3, column=0, sticky="ew", padx=10, pady=10)
        self.console_log.insert("0.0", "[SYS] Kernel module loaded.\n[SYS] Ready for ARP Injection.\n")

    def setup_dashboard_tab(self):
        # (Mismo código de Dashboard v10, pero con fondo unificado)
        self.tab_dashboard.grid_columnconfigure(0, weight=1)
        self.tab_dashboard.grid_columnconfigure(1, weight=1)
        self.tab_dashboard.grid_rowconfigure(0, weight=1)

        self.chart_frame_1 = ctk.CTkFrame(self.tab_dashboard, fg_color="transparent")
        self.chart_frame_1.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        ctk.CTkLabel(self.chart_frame_1, text="NIVEL DE AMENAZA", font=("Arial", 14, "bold")).pack(pady=5)
        
        self.chart_frame_2 = ctk.CTkFrame(self.tab_dashboard, fg_color="transparent")
        self.chart_frame_2.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        ctk.CTkLabel(self.chart_frame_2, text="ECOSISTEMA DE HARDWARE", font=("Arial", 14, "bold")).pack(pady=5)


        # Botón de Auditoría IA
        self.btn_auditoria_ia = ctk.CTkButton(
            self.tab_dashboard,
            text="✨ AUDITORÍA DE SEGURIDAD IA",
            command=self.run_gemini_audit,
            fg_color="#8e44ad",
            hover_color="#6c3483"
        )
        self.btn_auditoria_ia.grid(row=1, column=0, columnspan=2, pady=10)

        self.btn_refresh = ctk.CTkButton(self.tab_dashboard, text="🔄 RECALCULAR DATOS", command=self.update_charts)
        self.btn_refresh.grid(row=2, column=0, columnspan=2, pady=10)

    def run_gemini_audit(self):
        # Feedback visual inmediato
        self.btn_auditoria_ia.configure(text="⏳ Analizando...", state="disabled")
        threading.Thread(target=self._gemini_audit_thread, daemon=True).start()

    def _gemini_audit_thread(self):
        # Recopilar dispositivos detectados
        dispositivos = []
        for mac, d in self.memory_db.items():
            dispositivos.append(f"IP: {d.get('ip','')}, MAC: {mac}, FABRICANTE: {d.get('vendor','')}, HOST: {d.get('hostname','')}")
        prompt = (
            "Eres un experto en ciberseguridad. Analiza la siguiente lista de dispositivos conectados a una red local y genera un breve reporte de posibles vulnerabilidades y recomendaciones de seguridad. "
            "Lista de dispositivos:\n" + "\n".join(dispositivos)
        )

        # Llamada a Gemini (IA)
        try:
            model = genai.GenerativeModel('gemini-2.5-flash')
            response = model.generate_content(prompt)
            texto = response.text
        except Exception as e:
            texto = f"Error al consultar Gemini: {e}"

        # Mostrar resultado y restaurar botón en el hilo principal
        self.after(0, lambda: self._show_gemini_report(texto))

    def _show_gemini_report(self, texto):
        # Restaurar botón
        self.btn_auditoria_ia.configure(text="✨ AUDITORÍA DE SEGURIDAD IA", state="normal")
        # Mostrar resultado en ventana emergente
        win = ctk.CTkToplevel(self)
        win.title("Auditoría de Seguridad IA")
        win.geometry("600x400")
        textbox = ctk.CTkTextbox(win, wrap="word")
        textbox.pack(fill="both", expand=True, padx=10, pady=10)
        textbox.insert("1.0", texto)
        textbox.configure(state="disabled")

    # --- ANIMACIONES Y EFECTOS VISUALES ---
    def log_console(self, text):
        # Escribe en la consola inferior con timestamp
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.console_log.insert("end", f"[{timestamp}] {text}\n")
        self.console_log.see("end") # Auto-scroll al final

    def animate_pulse(self):
        # Esta función se llama a sí misma cada 800ms para crear el parpadeo
        if self.sentry_mode.get():
            self.pulse_state = not self.pulse_state
            if self.pulse_state:
                self.lbl_heartbeat.configure(text="🟢 VIGILANCIA ACTIVA", text_color="#00ff00")
            else:
                self.lbl_heartbeat.configure(text="⚪ VIGILANCIA ACTIVA", text_color="gray")
        else:
            self.lbl_heartbeat.configure(text="⚫ SISTEMA EN REPOSO", text_color="gray")
        self._after_id = self.after(800, self.animate_pulse)

    # --- LÓGICA DE ESCANEO ---
    def toggle_sentry(self):
        if self.sentry_mode.get(): 
            self.log_console("ACTIVANDO PROTOCOLO CENTINELA...")
            self.auto_scan_loop()
        else:
            self.log_console("PROTOCOLO CENTINELA DESACTIVADO.")

    def auto_scan_loop(self):
        if not self.sentry_mode.get(): return
        if not self.is_scanning and self.target_entry.get(): 
            self.log_console("Iniciando barrido automático...")
            self.start_scan_thread()
        self.after(15000, self.auto_scan_loop)

    def start_scan_thread(self):
        target = self.target_entry.get()
        if not target: 
            self.log_console("ERROR: IP Objetivo no definida.")
            return
        
        self.is_scanning = True
        self.scan_button.configure(state="disabled", text="RASTREANDO...")
        
        # Iniciar animación de barra de progreso
        self.progressbar.start()
        
        if not self.sentry_mode.get(): 
             self.log_console(f"Iniciando escaneo manual en {target}...")
        
        threading.Thread(target=self.run_scan, args=(target,)).start()

    def run_scan(self, target_ip):
        try:
            if not self.sentry_mode.get():
                for mac in self.memory_db: self.memory_db[mac]['status'] = 'Offline'

            # Efecto Matrix: Simulamos pasos
            self.log_console("Generando paquetes ARP...")
            arp = scapy.ARP(pdst=target_ip)
            ether = scapy.Ether(dst="ff:ff:ff:ff:ff:ff")
            
            self.log_console("Enviando broadcast a la red...")
            answered = scapy.srp(ether/arp, timeout=2, retry=1, verbose=False)[0]
            self.log_console(f"Paquetes recibidos: {len(answered)}")

            for element in answered:
                ip = element[1].psrc
                mac = element[1].hwsrc
                now = datetime.now().strftime("%H:%M:%S")
                
                if mac not in self.memory_db:
                    self.log_console(f"Nuevo dispositivo detectado: {ip}")
                    vendor = self.get_vendor(mac)
                    icon = self.get_icon(vendor)
                    host = self.get_hostname(ip)
                    
                    self.log_console(f"Analizando puertos en {ip}...")
                    services = self.scan_services(ip)
                    risk, r_icon = self.assess_risk(services)
                    
                    self.memory_db[mac] = {'ip': ip, 'hostname': host, 'vendor': vendor, 'icon': icon, 'services': services, 'risk_level': risk, 'risk_icon': r_icon, 'status': 'Online', 'last_seen': now}
                else:
                    # Actualización silenciosa
                    self.memory_db[mac]['status'] = 'Online'
                    self.memory_db[mac]['ip'] = ip
                    self.memory_db[mac]['last_seen'] = now
                    if not self.memory_db[mac]['services']:
                        services = self.scan_services(ip)
                        self.memory_db[mac]['services'] = services
                        rk, ri = self.assess_risk(services)
                        self.memory_db[mac]['risk_level'] = rk; self.memory_db[mac]['risk_icon'] = ri

            self.update_ui()
            self.after(0, self.update_charts)
            self.log_console("Ciclo de escaneo completado.")

        except Exception as e: 
            self.log_console(f"ERROR CRÍTICO: {e}")
        finally:
            self.is_scanning = False
            self.scan_button.configure(state="normal", text="INICIAR RASTREO")
            self.progressbar.stop() # Detener barra
            self.progressbar.set(0)

    # --- HERRAMIENTAS Y HELPERS (Igual que antes pero optimizados) ---
    def update_ui(self):
        self.result_area.delete("0.0", "end")
        fmt = "{:<10} {:<15} {:<15} {:<18} {:<3} {:<18} {:<25} {}\n"
        self.result_area.insert("end", fmt.format("ESTADO", "RIESGO", "IP", "HOSTNAME", "", "FABRICANTE", "SERVICIOS", "") + "-"*140+"\n")
        
        count = 0
        for mac, d in self.memory_db.items():
            if d['status'] == 'Online': count += 1
            stat = "🟢 ONLINE" if d['status'] == 'Online' else "🔴 OFF"
            host = (d['hostname'][:15]+'..') if len(d['hostname'])>15 else d['hostname']
            vend = (d['vendor'][:15]+'..') if len(d['vendor'])>15 else d['vendor']
            row = fmt.format(stat, f"{d['risk_icon']} {d['risk_level']}", d['ip'], host, d['icon'], vend, str(d['services']), "")
            self.result_area.insert("end", row)
        
        self.stats_label.configure(text=f"DISPOSITIVOS: {len(self.memory_db)}")

    # (Funciones Charts, PDF, GetVendor, ScanServices, etc. se mantienen igual para ahorrar espacio
    # pero asegúrate de incluirlas si borraste todo el archivo anterior. 
    # Aquí pongo las versiones cortas para que funcione el copy-paste completo)
    
    def update_charts(self):
        # Chart Logic Dark Mode
        risks = {"SEGURO": 0, "ALERTA": 0, "PELIGRO": 0}
        vendors = {}
        for mac, data in self.memory_db.items():
            if "SEGURO" in data['risk_level']: risks["SEGURO"] += 1
            elif "CRÍTICO" in data['risk_level'] or "PELIGRO" in data['risk_level']: risks["PELIGRO"] += 1
            else: risks["ALERTA"] += 1
            v = data['vendor'].split(" ")[0][:12]; vendors[v] = vendors.get(v, 0) + 1
        
        bg, txt = '#2b2b2b', 'white'
        
        # Donut Chart
        for w in self.chart_frame_1.winfo_children()[1:]: w.destroy()
        fig1, ax1 = plt.subplots(figsize=(5, 4), facecolor=bg)
        sizes = [v for k, v in risks.items() if v > 0]
        labels = [k for k, v in risks.items() if v > 0]
        cols = ['#2ecc71', '#f1c40f', '#e74c3c']
        if sizes:
            w, t, at = ax1.pie(sizes, labels=labels, colors=cols, autopct='%1.1f%%', textprops={'color':txt})
            fig1.gca().add_artist(plt.Circle((0,0), 0.70, fc=bg))
        canvas1 = FigureCanvasTkAgg(fig1, master=self.chart_frame_1); canvas1.draw(); canvas1.get_tk_widget().pack(fill="both", expand=True)

        # Bar Chart
        for w in self.chart_frame_2.winfo_children()[1:]: w.destroy()
        fig2, ax2 = plt.subplots(figsize=(5, 4), facecolor=bg); ax2.set_facecolor(bg)
        if vendors:
            ax2.bar(list(vendors.keys()), list(vendors.values()), color='#3498db')
            ax2.tick_params(colors=txt, labelrotation=45)
            ax2.spines['bottom'].set_color(txt); ax2.spines['left'].set_color(txt); ax2.spines['top'].set_visible(False); ax2.spines['right'].set_visible(False)
            plt.tight_layout()
        canvas2 = FigureCanvasTkAgg(fig2, master=self.chart_frame_2); canvas2.draw(); canvas2.get_tk_widget().pack(fill="both", expand=True)

    def assess_risk(self, services):
        ports = []
        for s in services:
            try: ports.append(int(s.split(':')[0]))
            except: pass
        if 23 in ports: return "CRÍTICO", "☢️"
        if 21 in ports or 445 in ports: return "PELIGRO", "🔴"
        if 22 in ports or 3389 in ports: return "ALERTA", "🟡"
        if 80 in ports or 443 in ports: return "SEGURO", "🟢"
        return "SEGURO", "🛡️"

    def get_icon(self, v):
        v = v.lower()
        if "apple" in v: return "🍎"
        if "samsung" in v or "motorola" in v or "huawei" in v: return "📱"
        if "intel" in v or "dell" in v or "lenovo" in v: return "💻"
        return "❓"

    def scan_services(self, ip):
        f = []
        for p, n in {21:"FTP", 22:"SSH", 23:"TELNET", 80:"HTTP", 443:"HTTPS", 445:"SMB", 8080:"WEB"}.items():
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM); s.settimeout(0.1)
            try:
                if s.connect_ex((ip, p)) == 0: f.append(f"{p}:{n}")
            except: pass
            finally: s.close()
        return f

    def get_hostname(self, ip):
        try: return socket.gethostbyaddr(ip)[0]
        except: return "?"

    def get_vendor(self, mac):
        try:
            return self.mac_lookup.lookup(mac)
        except Exception:
            return "Desconocido"

    def generate_pdf_report(self):
        # (Lógica simplificada para PDF - usa la misma de la v10)
        if not self.memory_db: return
        filename = f"Syntext_Report_{datetime.now().strftime('%H%M')}.pdf"
        try:
            c = canvas.Canvas(filename, pagesize=letter); w, h = letter
            c.setFont("Helvetica-Bold", 24); c.drawString(50, h-50, "SYNTEXT NEON REPORT")
            # Tabla simple
            data = [["IP", "Hostname", "Vendor", "Risk"]]
            for m, d in list(self.memory_db.items())[:25]:
                data.append([d['ip'], d['hostname'][:15], d['vendor'][:15], d['risk_level']])
            table = Table(data, colWidths=[100, 150, 150, 100])
            table.setStyle(TableStyle([('GRID', (0,0), (-1,-1), 1, colors.black)]))
            table.wrapOn(c, w, h); table.drawOn(c, 50, h-500)
            c.save()
            self.log_console(f"PDF Generado: {filename}")
        except Exception as e: self.log_console(f"Error PDF: {e}")

    def export_csv(self):
        if not self.memory_db: return
        try:
            with open(f"Log_{datetime.now().strftime('%H%M')}.csv", 'w', newline='') as f:
                w = csv.writer(f)
                w.writerow(["IP","MAC","Fabricante","Riesgo","Estado"])
                for m, d in self.memory_db.items(): w.writerow([d['ip'], m, d['vendor'], d['risk_level'], d['status']])
            self.log_console("CSV Exportado correctamente.")
        except: pass
    
    def clear_db(self):
        self.memory_db = {}; self.update_ui(); self.update_charts()
        self.log_console("Base de datos purgada.")


if __name__ == "__main__":
    app = NetworkScannerApp()
    app.mainloop()