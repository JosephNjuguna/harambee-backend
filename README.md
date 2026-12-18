# Harambee Backend

Backend service for the Harambee community fundraising and pledge platform, built with Django and integrated with Firebase and the Safaricom Daraja API (M-Pesa).

## Live Links & Documentation

- **Live Frontend:** https://harambee-frontend-sage.vercel.app
- **Live Backend API:** https://harambee-backend.vercel.app
- **API Endpoint Documentation:** [docs/API_DOCS.md](docs/API_DOCS.md)
- **OpenAPI / Swagger Spec:** [docs/openapi.json](docs/openapi.json)

## Database Design (ERD)

![Harambee ERD](docs/erd.png)

## Payment Integration (Daraja API)

Pledge initiation, Kenyan phone number normalization, Daraja M-Pesa STK Push / callback handling, and pledge status endpoints are managed on the backend using the **Safaricom Daraja API** instead of Paystack.

### Environment Variables (`.env`)

```env
DJANGO_SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
CORS_ALLOWED_ORIGINS=http://localhost:5173

FIREBASE_CREDENTIALS_PATH=firebase-service-account.json
FIREBASE_STORAGE_BUCKET=your-project-id.firebasestorage.app

DARAJA_ENV=sandbox
DARAJA_CONSUMER_KEY=your_daraja_consumer_key
DARAJA_CONSUMER_SECRET=your_daraja_consumer_secret
DARAJA_SHORTCODE=174379
DARAJA_PASSKEY=your_daraja_lipa_na_mpesa_passkey
DARAJA_CALLBACK_URL=https://your-callback-url/api/payments/callback/
```

### Running Locally

```bash
source .venv/bin/activate
python manage.py runserver
```

## Mpesa test number:

254708374149

## Contributors

- **Eugene Ogero** (`@eugeneogero-glitch`) — Daraja M-Pesa payment flow, pledge status tracking, and backend documentation
