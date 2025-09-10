#!/usr/bin/env python3

import os
import sys
import argparse
import ssl
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import xml.etree.cElementTree as etree
import yaml

YCAST_LOCATION = 'ycast'
stations = {}


def get_stations():
    global stations
    ycast_dir = os.path.dirname(os.path.realpath(__file__))
    try:
        with open(ycast_dir + '/stations.yml', 'r') as f:
            stations = yaml.load(f, Loader=yaml.FullLoader)
    except FileNotFoundError:
        print("ERROR: Station configuration not found. Please supply a proper stations.yml.")
        sys.exit(1)


def text_to_url(text):
    return text.replace(' ', '%20')


def url_to_text(url):
    return url.replace('%20', ' ')


class YCastServer(BaseHTTPRequestHandler):
    def do_GET(self):
        get_stations()

        # dynamisch http oder https setzen
        proto = "https" if isinstance(self.connection, ssl.SSLSocket) else "http"
        self.address = proto + '://' + self.headers['Host']

        if 'loginXML.asp?token=0' in self.path:
            self.send_xml('<EncryptedToken>0000000000000000</EncryptedToken>')
        elif self.path == '/' \
                or self.path == '/' + YCAST_LOCATION \
                or self.path == '/' + YCAST_LOCATION + '/' \
                or self.path.startswith('/setupapp'):
            xml = self.create_root()
            for category in sorted(stations, key=str.lower):
                self.add_dir(xml, category,
                             self.address + '/' + YCAST_LOCATION + '/' + text_to_url(category))
            self.send_xml(etree.tostring(xml).decode('utf-8'))
        elif self.path.startswith('/' + YCAST_LOCATION + '/'):
            category = url_to_text(self.path[len(YCAST_LOCATION) + 2:].partition('?')[0])
            if category not in stations:
                self.send_error(404)
                return
            xml = self.create_root()
            for station in sorted(stations[category], key=str.lower):
                self.add_station(xml, station, stations[category][station])
            self.send_xml(etree.tostring(xml).decode('utf-8'))
        else:
            self.send_error(404)

    def send_xml(self, content):
        xml_data = '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>'
        xml_data += content
        self.send_response(200)
        self.send_header('Content-type', 'text/html')
        self.send_header('Content-length', len(xml_data))
        self.end_headers()
        self.wfile.write(bytes(xml_data, 'utf-8'))

    def create_root(self):
        return etree.Element('ListOfItems')

    def add_dir(self, root, name, dest):
        item = etree.SubElement(root, 'Item')
        etree.SubElement(item, 'ItemType').text = 'Dir'
        etree.SubElement(item, 'Title').text = name
        etree.SubElement(item, 'UrlDir').text = dest
        return item

    def add_station(self, root, name, url):
        item = etree.SubElement(root, 'Item')
        etree.SubElement(item, 'ItemType').text = 'Station'
        etree.SubElement(item, 'StationName').text = name
        etree.SubElement(item, 'StationUrl').text = url
        return item


# ---- Argumente mit Defaults für HTTPS ----
parser = argparse.ArgumentParser(description='vTuner API emulation')
parser.add_argument('-l', '--listen', dest='address', help='Listen address', default='0.0.0.0')
parser.add_argument('--http-port', type=int, help='HTTP port', default=80)
parser.add_argument('--https-port', type=int, help='HTTPS port', default=443)
parser.add_argument('--cert', help='Path to SSL certificate (.crt/.pem)', default='cert.pem')
parser.add_argument('--key', help='Path to SSL private key (.key/.pem)', default='key.pem')
arguments = parser.parse_args()

get_stations()


def run_http():
    try:
        http_server = HTTPServer((arguments.address, arguments.http_port), YCastServer)
    except PermissionError:
        print(f"ERROR: No permission for HTTP port {arguments.http_port}")
        return
    print(f"YCast HTTP server listening on http://{arguments.address}:{arguments.http_port}")
    http_server.serve_forever()


def run_https():
    try:
        https_server = HTTPServer((arguments.address, arguments.https_port), YCastServer)
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(certfile=arguments.cert, keyfile=arguments.key)
        https_server.socket = context.wrap_socket(https_server.socket, server_side=True)
    except FileNotFoundError:
        print("ERROR: SSL certificate or key not found.")
        return
    except PermissionError:
        print(f"ERROR: No permission for HTTPS port {arguments.https_port}")
        return
    print(f"YCast HTTPS server listening on https://{arguments.address}:{arguments.https_port}")
    https_server.serve_forever()


# ---- beide parallel starten ----
try:
    threading.Thread(target=run_http, daemon=True).start()
    run_https()  # Hauptthread bleibt hier
except KeyboardInterrupt:
    print("YCast servers shutting down")
    sys.exit(0)
