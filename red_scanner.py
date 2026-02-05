import scapy.all as scapy
import argparse
import socket
import requests

def get_arguments():
    parser = argparse.ArgumentParser()
    parser.add_argument("-t", "--target", dest="target", help="Rango de IPs (ej: 192.168.0.1/24)")
    options = parser.parse_args()
    if not options.target:
        parser.error("[-] Falta el rango. Ej: sudo python3 red_scanner.py -t 192.168.0.1/24")
    return options

def get_vendor(mac_address):
    url = "https://api.macvendors.com/" + mac_address
    try:
        response = requests.get(url, timeout=3)
        if response.status_code == 200:
            return response.text
        else:
            return "Desconocido"
    except:
        return "Error Red"

def detect_os(ip):
    try:
        # Enviamos un paquete ICMP (Ping) y esperamos respuesta
        # timeout=1 para no tardar mucho si no responde
        ans = scapy.sr1(scapy.IP(dst=ip)/scapy.ICMP(), timeout=1, verbose=0)
        
        if ans:
            ttl = ans.ttl
            # Lógica simple de Fingerprinting basada en TTL
            if ttl <= 64:
                return f"Linux/Unix/iOS (TTL={ttl})"
            elif ttl <= 128:
                return f"Windows (TTL={ttl})"
            elif ttl <= 255:
                return f"Router/Cisco (TTL={ttl})"
            else:
                return f"Raro (TTL={ttl})"
        else:
            return "Firewall (No Ping)"
    except:
        return "Error"

def scan(ip):
    print(f"[*] Escaneando red: {ip} ...")
    arp_request = scapy.ARP(pdst=ip)
    broadcast = scapy.Ether(dst="ff:ff:ff:ff:ff:ff")
    arp_request_broadcast = broadcast/arp_request
    answered_list = scapy.srp(arp_request_broadcast, timeout=2, verbose=False)[0]

    clients_list = []
    for element in answered_list:
        client_dict = {"ip": element[1].psrc, "mac": element[1].hwsrc}
        clients_list.append(client_dict)
    return clients_list

def check_ports(ip):
    target_ports = [22, 80, 443, 5353, 62078]
    open_ports = []
    for port in target_ports:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(0.1) 
        result = sock.connect_ex((ip, port))
        if result == 0:
            open_ports.append(port)
        sock.close()
    return open_ports

def print_result(results_list):
    # Ajustamos el ancho de las columnas para que quepa todo
    print("\n{:<15} {:<17} {:<25} {:<20} {:<15}".format("IP", "MAC", "Fabricante", "Posible OS", "Puertos"))
    print("-" * 100)
    
    for client in results_list:
        vendor = get_vendor(client["mac"])
        os_guess = detect_os(client["ip"]) # Adivinamos el OS
        ports = check_ports(client["ip"])
        ports_str = str(ports) if ports else "-"
        
        # Cortamos el nombre del fabricante si es muy largo para que no rompa la tabla
        vendor_short = (vendor[:22] + '..') if len(vendor) > 22 else vendor
        
        print("{:<15} {:<17} {:<25} {:<20} {:<15}".format(client["ip"], client["mac"], vendor_short, os_guess, ports_str))

# Ejecución
options = get_arguments()
scan_result = scan(options.target)
print_result(scan_result)