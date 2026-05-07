# NUI ENTERPRISE — Natural User Interface
### Hand Tracking & 3D Holographic Interaction System
> Version 2.0.0 | Stark Industries Protocol

---

## 🚀 Quick Start

### 1. Prerequisites
- Python 3.9+
- MySQL 8.0+
- Modern browser (Chrome/Edge recommended for MediaPipe)
- Webcam

### 2. Setup MySQL

```sql
CREATE DATABASE nui_enterprise CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'nui_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON nui_enterprise.* TO 'nui_user'@'localhost';
FLUSH PRIVILEGES;
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env with your DB credentials
```

Or set environment variables directly in `db.py`:
```python
DB_CONFIG = {
    'host':     'localhost',
    'user':     'root',
    'password': 'your_password',
    'database': 'nui_enterprise',
    ...
}
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Run

```bash
python app.py
```

Open http://localhost:5000

---

## 📁 Project Structure

```
nui_app/
├── app.py              ← Flask application, routes & API endpoints
├── db.py               ← MySQL database module (connection, schema, queries)
├── requirements.txt    ← Python dependencies
├── .env.example        ← Environment variable template
├── templates/
│   ├── index.html      ← Main NUI Interface (Hand Tracking + 3D)
│   ├── dashboard.html  ← Enterprise Analytics Dashboard
│   └── analytics.html  ← Detailed Analytics & Charts
└── static/
    ├── css/            ← Additional stylesheets (if needed)
    ├── js/             ← Additional scripts (if needed)
    └── models/         ← Place .glb / .gltf 3D models here
```

---

## 🎮 Hand Gestures

| Gesture | Action |
|---------|--------|
| ✋ Open Palm | Rotate mode — move to orbit object |
| ✊ Fist | Collapse explode view |
| ☝️ Point (Index) | Inspect mode |
| ✌️ Peace | Toggle panels |
| 👍 Thumbs Up | Confirm / reset |
| 🤌 Pinch | Interact with virtual buttons |
| 🖐️ Spread (5 fingers) | Explode view — separate components |

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Main NUI interface |
| GET | `/dashboard` | Analytics dashboard |
| GET | `/analytics` | Detailed analytics |
| POST | `/api/session/start` | Start tracking session |
| POST | `/api/session/end` | End session & save data |
| POST | `/api/gesture/log` | Log detected gesture |
| POST | `/api/interaction/save` | Save 3D interaction |
| GET | `/api/stats` | System statistics |
| GET | `/api/gesture/stats` | Gesture distribution |
| GET | `/api/sessions` | Recent sessions |
| GET | `/api/gestures` | Recent gestures |
| GET | `/api/activity/recent` | Live activity feed |
| GET | `/api/analytics?period=7d` | Analytics data (1d/7d/30d) |
| GET | `/api/health` | System health check |

---

## 🛠️ Tech Stack

| Category | Technology |
|----------|-----------|
| Backend | Python Flask |
| Database | MySQL 8.0 |
| AI/Vision | MediaPipe Hands |
| 3D Engine | Three.js r128 |
| Fonts | Orbitron + Share Tech Mono |
| Styling | Pure CSS (HUD aesthetic) |

---

## ⚙️ Production Deployment

```bash
# Using Gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app

# Set production env vars
export FLASK_ENV=production
export SECRET_KEY=<strong-random-key>
export DB_PASSWORD=<production-password>
```

---

## 🎨 Customization

### Adding Your Own 3D Model
Place your `.glb` or `.gltf` file in `static/models/` then modify the `buildHologram()` function in `templates/index.html`:

```javascript
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
const loader = new GLTFLoader();
loader.load('/static/models/your-model.glb', (gltf) => {
  scene.add(gltf.scene);
});
```

### Changing the Color Scheme
Edit CSS variables in any template:
```css
:root {
  --cyan:  #00f5ff;  /* Primary glow color */
  --blue:  #0066ff;  /* Secondary color */
  --gold:  #ffd700;  /* Accent / highlight */
  --green: #00ff88;  /* Success state */
  --red:   #ff3366;  /* Alert / danger */
}
```

---

*Built with ❤️ — Stark Industries Protocol v2.0*
