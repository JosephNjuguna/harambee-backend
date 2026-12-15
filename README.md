# Backend
Run `python run_server.py` from this directory. `config/` holds Django setup, `routes/` is the shared route registry, and `features/` contains the feature implementation files.

## Firebase
Firebase lives in `config/firebase.py` and is imported by every `features/*/services.py`. Setup steps, helpers and examples are in [docs/FIREBASE.md](docs/FIREBASE.md). Verify your setup with `python check_firebase.py`.
