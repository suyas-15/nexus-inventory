
## Nginx (reverse proxy, port 8080)
Config: `deployment/nginx/nexus.conf`. `/api/`, `/docs` FastAPI ko jaate hain, baaki pages Flask ko.
```bash
sudo cp deployment/nginx/nexus.conf /etc/nginx/conf.d/nexus.conf
sudo nginx -t && sudo systemctl reload nginx
cd flask_service && API_BASE=/api/v1 python app.py
```
Phir `http://localhost:8080/login`.
