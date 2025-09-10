# Yast / Ycast Server Setup (Debian)

Dieses Projekt stellt einen einfachen HTTP/HTTPS-Server für Internetradio bereit.  
Die Anleitung beschreibt, wie man das Script nach einem `git checkout` einrichtet, testet und als Systemd-Service beim Systemstart automatisch laufen lässt.

---

## 1. Nach `git checkout` vorbereiten

Wechsle in das Projektverzeichnis (z. B. `/opt/yast`):

```bash
cd /opt/yast
```

Datei ausführbar machen:

```bash
chmod +x ycast.py
```

---

## 2. Testlauf

Zum Testen kann das Script direkt gestartet werden:

```bash
python3 ycast.py
```

Nun sollte der Server im Terminal starten und auf den Standard-Ports lauschen.  
Beenden mit `CTRL+C`.

---

## 3. Einrichtung als Systemd-Service

Damit der Server automatisch beim Boot gestartet wird, legen wir eine Service-Datei an.

### 3.1 Service-Datei erstellen

```bash
sudo vi /etc/systemd/system/ycast.service
```

Inhalt:

```ini
[Unit]
Description=Yast / Ycast Internet Radio Server
After=network.target

[Service]
ExecStart=/usr/bin/python3 /opt/yast/ycast.py
WorkingDirectory=/opt/yast
Restart=always
User=www-data
Group=www-data

StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

### 3.2 Service aktivieren und starten

```bash
sudo systemctl daemon-reload
sudo systemctl enable ycast.service
sudo systemctl start ycast.service
```

---

## 4. Verwaltung & Logs

- Status prüfen:
  ```bash
  systemctl status ycast.service
  ```

- Logs live verfolgen:
  ```bash
  journalctl -u ycast.service -f
  ```

- Neustart:
  ```bash
  sudo systemctl restart ycast.service
  ```

- Stoppen:
  ```bash
  sudo systemctl stop ycast.service
  ```

---

## 5. SSL-Zertifikat erstellen (selbstsigniert, nur für Testzwecke)

Falls noch keine Zertifikate existieren, können diese mit OpenSSL erstellt werden:

```bash
openssl req -x509 -newkey rsa:2048 -nodes -keyout key.pem -out cert.pem -days 365
```

Danach liegen im Projektverzeichnis:
- `cert.pem` (Zertifikat)
- `key.pem` (Privater Schlüssel)

Das Script nutzt diese automatisch für HTTPS (Port 443).

---

## 6. Hinweise

- Standardmäßig lauscht der Server auf Port **80 (HTTP)** und **443 (HTTPS)**.  
- Für produktive Umgebungen wird die Nutzung eines offiziellen Zertifikats (z. B. Let’s Encrypt) empfohlen.  
- Falls Port 80/443 bereits von einem anderen Dienst (z. B. Apache oder Nginx) belegt ist, entweder den Dienst stoppen oder in `ycast.py` andere Ports konfigurieren.
