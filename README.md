# ⚡ Makjuz CRM — Flask + SQLite

A production-ready CRM built with **Python Flask** backend and **SQLite** database.

---

## 📁 Project Structure

```
makjuz_crm/
├── app.py                    ← Flask application + all API routes
├── crm.db                    ← SQLite database (auto-created on first run)
├── requirements.txt          ← Python dependencies
├── README.md                 ← This file
├── templates/
│   ├── login.html            ← Login page
│   └── index.html            ← Main CRM UI
└── static/
    ├── css/
    │   ├── main.css          ← Main stylesheet
    │   └── login.css         ← Login page styles
    └── js/
        └── app.js            ← All frontend JavaScript
```

---

## ⚡ Quick Start

### Step 1 — Install Python dependency
```bash
pip install flask
```

### Step 2 — Run the application
```bash
cd makjuz_crm
python app.py
```

### Step 3 — Open in your browser
```
http://localhost:5000
```

---

## 🔑 Default Login Accounts

| Username     | Password  | Role            |
|-------------|-----------|-----------------|
| `jv_admin`  | `admin123` | Admin           |
| `evelyn_mgr`| `pass123`  | Manager         |
| `bruce_se`  | `pass123`  | Sales Executive |
| `rekha_an`  | `pass123`  | Analyst         |

---

## 🗄️ Database Tables (SQLite)

| Table       | Description                            |
|------------|----------------------------------------|
| `users`    | Login accounts with roles & passwords  |
| `contacts` | Customer contact information           |
| `leads`    | Sales leads with stages & priority     |
| `deals`    | Active deals in pipeline               |
| `tasks`    | Task management with assignments       |
| `calls`    | Call logs with phone, duration, agent  |
| `invoices` | Client invoices with status            |
| `companies`| Company records                        |
| `events`   | Calendar events                        |

---

## 📡 REST API Endpoints

### Auth
| Method | URL | Description |
|--------|-----|-------------|
| GET/POST | `/login` | Login page |
| GET | `/logout` | Logout |

### Contacts
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/contacts` | List contacts (supports `?q=&status=`) |
| POST | `/api/contacts` | Add contact |
| DELETE | `/api/contacts/<id>` | Delete contact |

### Leads
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/leads` | List leads (supports `?q=&stage=&priority=`) |
| POST | `/api/leads` | Add lead |
| DELETE | `/api/leads/<id>` | Delete lead |
| POST | `/api/leads/<id>/convert` | Convert lead to deal |

### Deals
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/deals` | List deals |
| POST | `/api/deals` | Add deal |
| DELETE | `/api/deals/<id>` | Delete deal |
| POST | `/api/deals/<id>/next-stage` | Advance deal to next stage |

### Tasks
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/tasks` | List tasks (supports `?filter=all/pending/done/overdue`) |
| POST | `/api/tasks` | Add task |
| DELETE | `/api/tasks/<id>` | Delete task |
| POST | `/api/tasks/<id>/toggle` | Toggle task done/undone |

### Calls
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/calls` | List calls + stats + agent breakdown |
| POST | `/api/calls` | Log new call |
| DELETE | `/api/calls/<id>` | Delete call |

### Invoices
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/invoices` | List invoices |
| POST | `/api/invoices` | Create invoice |
| POST | `/api/invoices/<id>/pay` | Mark invoice as Paid |
| DELETE | `/api/invoices/<id>` | Delete invoice |

### Users
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/users` | List users (Admin only for management) |
| POST | `/api/users` | Add user (Admin only) |
| POST | `/api/users/<id>/toggle` | Activate/Deactivate user |
| DELETE | `/api/users/<id>` | Remove user |

### Other
| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/dashboard` | Dashboard stats |
| GET | `/api/reports` | Reports data |
| GET/POST | `/api/profile` | View/Update profile |
| GET | `/api/events` | List calendar events |
| POST | `/api/events` | Add event |
| DELETE | `/api/events/<id>` | Delete event |
| GET | `/api/companies` | List companies |
| POST | `/api/companies` | Add company |
| DELETE | `/api/companies/<id>` | Delete company |

---

## 🔒 Security

- Passwords stored as **SHA-256 hashes** (never plain text)
- **Session-based** authentication
- **Role-based access** — only Admins can add/remove users
- All routes protected with `@login_required` decorator

---

## 🚀 Deploy to Production

```bash
# Install production server
pip install gunicorn

# Run with multiple workers
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

For HTTPS, use **nginx** as a reverse proxy in front of gunicorn.
