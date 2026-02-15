# FieldCommand - Contractor Automation Platform

A complete business management platform for HVAC, Plumbing, and Electrical contractors. Built to replace expensive enterprise solutions like ServiceTitan with an affordable, automation-first approach.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![React](https://img.shields.io/badge/React-18+-61DAFB.svg)

## 🎯 Problem Solved

Small HVAC/Plumbing/Electrical contractors (2-10 employees) are stuck between:
- **Enterprise tools** (ServiceTitan @ $400+/month) - Overkill and overpriced
- **Basic tools** (QuickBooks + spreadsheets) - Manual, time-consuming

**FieldCommand bridges the gap** with intelligent automation that saves 20+ hours/week.

## ✨ Key Features

### 🏃‍♂️ Smart Dispatch AI
- Auto-assign jobs based on technician location, skills, and parts availability
- Route optimization to minimize drive time
- Real-time schedule adjustments
- Drag-and-drop dispatch board

### 📋 Job Management
- Complete job lifecycle tracking (quote → scheduled → dispatched → completed → invoiced)
- Customer equipment history
- Job photos and notes
- Priority and emergency flagging

### 💰 Estimates & Billing
- Quick estimate creation with templates
- Digital signature capture
- Automatic estimate follow-up sequences
- Invoice generation and payment tracking
- QuickBooks integration

### 📱 Customer Communication Automation
- Appointment reminders via SMS/email
- "Technician on the way" notifications
- Automated follow-ups for pending estimates
- Satisfaction surveys after completion

### 🧑‍🔧 Technician Mobile App (PWA)
- Daily schedule view
- Clock in/out with GPS
- Add job notes and photos
- Access customer history
- Collect payments on-site

### 📦 Parts & Inventory
- Track parts on each truck
- Low stock alerts
- Automatic reorder suggestions
- Job parts usage tracking

### 📊 Analytics Dashboard
- Revenue by technician
- Job completion rates
- Average ticket size
- Response times
- Revenue forecasting

## 🏗️ Architecture

```
contractor_automation_platform/
├── backend/                 # FastAPI backend
│   ├── app/
│   │   ├── api/            # API endpoints
│   │   ├── core/           # Config, database, security
│   │   ├── models/         # Database models
│   │   ├── schemas/        # Pydantic schemas
│   │   └── services/       # Business logic
│   └── main.py             # Application entry
├── frontend/               # React frontend
│   ├── src/
│   │   ├── components/     # Reusable components
│   │   ├── pages/          # Page components
│   │   ├── store/          # State management
│   │   └── lib/            # API client
│   └── package.json
├── database/               # Database migrations & seeds
└── docs/                   # Documentation
```

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL (or SQLite for development)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup environment variables
cp .env.example .env
# Edit .env with your database URL and API keys

# Run database migrations
alembic upgrade head

# Start server
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

The frontend will be available at `http://localhost:5173`

## 📚 API Documentation

Once the backend is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## 🔧 Configuration

### Environment Variables

Create a `.env` file in the `backend` directory:

```env
# Database
DATABASE_URL=postgresql://user:password@localhost/fieldcommand
# Or for development: sqlite:///./fieldcommand.db

# Security
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# External Services
OPENAI_API_KEY=sk-...
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_PHONE_NUMBER=...
SENDGRID_API_KEY=...
GOOGLE_MAPS_API_KEY=...

# Application
APP_NAME=FieldCommand
DEBUG=true
FRONTEND_URL=http://localhost:5173
```

## 💡 Use Cases

### HVAC Contractor
- Schedule maintenance appointments
- Track equipment warranties
- Manage seasonal demand spikes
- Automate filter change reminders

### Plumbing Company
- Emergency dispatch prioritization
- Parts inventory for common fixes
- Quote approval workflows
- Customer photo documentation

### Electrical Contractor
- Permit tracking
- Inspection scheduling
- Multi-phase project management
- Safety compliance logging

## 🎯 ROI Examples

**Scenario: 4-person HVAC company**

Before FieldCommand:
- Dispatcher: 30 hrs/week scheduling ($750/week labor)
- Estimate follow-up: 10 hrs/week ($250/week lost opportunities)
- Manual invoicing: 8 hrs/week ($200/week)
- **Total: $1,200/week in labor costs**

After FieldCommand:
- Automated dispatch: 5 hrs/week ($125/week)
- Auto follow-up: 1 hr/week ($25/week)
- Auto invoicing: 1 hr/week ($25/week)
- **Total: $175/week**
- **Savings: $1,025/week = $53,300/year**

**Cost of FieldCommand: $300/month = $3,600/year**
**ROI: 1,380%**

## 🛣️ Roadmap

- [ ] Mobile apps (iOS/Android)
- [ ] QuickBooks Online integration
- [ ] SMS two-way communication
- [ ] AI-powered demand forecasting
- [ ] Customer portal
- [ ] Subscription billing
- [ ] Multi-location support
- [ ] Fleet tracking integration

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guide](CONTRIBUTING.md) for details.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

Built for contractors who deserve better tools without enterprise prices.

---

**Built with ❤️ for the trades**