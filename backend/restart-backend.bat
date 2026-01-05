taskkill /F /IM python.exe
taskkill /F /IM python3.13.exe
python -m uvicorn main_single_user:app --reload --host 0.0.0.0 --port 8000