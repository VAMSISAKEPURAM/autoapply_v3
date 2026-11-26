# AutoApply AI - Frontend Application Layer

This directory contains the client-side user interface and dashboard for the AutoApply AI agent.

## Directory Structure

```text
frontend/
├── public/                # Static assets served directly to the browser
│   ├── css/
│   │   ├── style.css      # Modern Glassmorphic dashboard styles
│   │   └── landing.css    # Landing and pricing page styles
│   ├── js/
│   │   ├── app.js         # Reactive dashboard interaction engine
│   │   └── landing.js     # Landing page & Razorpay integration
│   ├── index.html         # Main application dashboard
│   ├── landing.html       # Public landing page with tier comparison
│   └── checkout.html      # Pro checkout & UPI payment page
├── src/                   # Modular client-side source code
│   ├── components/        # Isolated UI components (dashboard, landing)
│   ├── services/          # API communication layer (api.js)
│   └── styles/            # CSS theme source files
└── package.json           # Frontend scripts and optional local dev tooling
```

## Communication

The frontend interacts with the system exclusively through REST API calls made to the Backend at `http://localhost:8000/api/*`.
Direct access to database files or agent internal execution modules is strictly forbidden.

