# ✈️ TripCraft AI

### Your Intelligent Travel Planning Companion

TripCraft AI is an AI-powered travel planning platform designed to make trip planning easier, smarter and more personalized. It helps users discover destinations, explore nearby places, plan activities, manage budgets and organize travel itineraries in one place.

## 🌟 Features

- **AI Trip Planning:** Generate personalized travel itineraries based on destination, budget and interests.
- **Movie Outings:** Discover movies and plan cinema outings with optional food and café activities.
- **Places Discovery:** Search destinations and explore nearby attractions with location information.
- **Events Discovery:** Explore available event listings and their details.
- **Food & Cafés:** Discover nearby restaurants, cafés and food places.
- **Budget Planner:** Estimate trip expenses and optimize plans according to budget.
- **Activity Management:** Add, edit, delete and reorder itinerary activities.
- **Trip Companion:** Interact with an AI-powered assistant for trip-related help.
- **Saved Trips:** Save, reopen, update and manage travel plans.
- **Authentication:** Secure user accounts and personal saved trips.

## 🛠️ Technology Stack

### Frontend
- React 19
- TypeScript
- Vite
- HTML5
- CSS3

### Backend
- Python
- Django 6.1.1
- Django REST Framework
- Django REST Framework Simple JWT
- SQLite (development database)

### APIs and Integrations
- Google Gemini — AI-powered planning
- TMDB — Movie discovery and metadata
- OMDb — Movie search
- PredictHQ — Event discovery
- OpenStreetMap — Place discovery and location information
- Wikimedia, Wikidata and Wikipedia — Place enrichment

## 📁 Project Structure

```text
TRIPCRAFT-AI/
│
├── backend/
│   ├── config/
│   ├── planner/
│   ├── backups/
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
│
├── public/
├── src/
│   ├── services/
│   ├── App.tsx
│   └── App.css
│
├── .env.example
├── .gitignore
├── package.json
├── package-lock.json
├── README.md
└── vite.config.ts
```

## ⚙️ Installation and Setup

### Prerequisites

- Node.js and npm
- Python
- Git

### 1. Clone the repository

```bash
git clone https://github.com/YOUR-USERNAME/TripCraft-AI.git
cd TripCraft-AI
```

Replace `YOUR-USERNAME` with the GitHub account that owns the repository.

### 2. Frontend Setup

Install dependencies:

```bash
npm install
```

Create a local environment file by copying `.env.example` to `.env` and configure the backend URL:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

Start the frontend:

```bash
npm run dev
```

The development application will be available at the Vite URL displayed in your terminal.

### 3. Backend Setup

Open a separate terminal:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install backend dependencies:

```bash
pip install -r requirements.txt
```

Create a local `.env` file using `.env.example` as the template.

Configure the required Django secret key and the API credentials for the integrations you intend to use. Never commit the actual `.env` file.

Run database migrations:

```bash
python manage.py migrate
```

Start the Django development server:

```bash
python manage.py runserver
```

The backend will run at:

```text
http://127.0.0.1:8000/
```

## 🔐 Environment Variables

### Backend

Configure these variables in `backend/.env`:

| Variable | Purpose |
|---|---|
| `DJANGO_SECRET_KEY` | Django secret key |
| `DJANGO_DEBUG` | Development or production mode |
| `DJANGO_ALLOWED_HOSTS` | Permitted hostnames |
| `DJANGO_CORS_ALLOWED_ORIGINS` | Allowed frontend origins |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Trusted CSRF origins |
| `GEMINI_API_KEY` | Google Gemini API access |
| `TMDB_API_READ_ACCESS_TOKEN` | TMDB movie discovery |
| `OMDB_API_KEY` | OMDb movie search |
| `PREDICTHQ_API_TOKEN` | Event discovery |

Additional HTTPS and cookie security variables are documented in `backend/.env.example`.

### Frontend

Configure `VITE_API_BASE_URL` in the root `.env` file.

**Security:** Never place private API keys, Django secrets or backend credentials in frontend environment variables.

## 🧪 Testing and Production Build

Frontend production build:

```bash
npm run build
```

Frontend linting:

```bash
npm run lint
```

Backend system check:

```bash
python manage.py check
```

Backend tests:

```bash
python manage.py test
```

## 🚀 Deployment

The frontend and backend require separate hosting arrangements.

- **Frontend:** Can be deployed using GitHub Pages.
- **Backend:** Requires a Python-compatible hosting platform.
- **Database:** Requires a suitable production database and backup strategy.
- **API connectivity:** The frontend must use the deployed backend URL through `VITE_API_BASE_URL`.
- **Security:** Production deployment must use HTTPS, secure cookies, appropriate CORS and CSRF settings, and `DEBUG=False`.

GitHub Pages alone cannot execute the Django backend.

## ⚠️ Data Accuracy and Transparency

TripCraft AI distinguishes between known, estimated and unavailable information.

- Unknown prices are not treated as zero.
- Event listings do not guarantee live availability.
- TMDB movie information does not confirm cinema showtimes or ticket availability.
- Estimated itinerary costs should not be treated as confirmed bookings.
- External place and event data may depend on the availability of their source services.

## 🎯 Project Objective

To develop an intelligent, user-friendly travel planning platform that combines AI assistance, real-world place discovery, entertainment recommendations and budget management into a unified experience.

---

**TripCraft AI — Plan Smarter. Explore Better. Travel Happier.**