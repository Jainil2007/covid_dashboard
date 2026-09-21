@echo off
echo Setting up COVID-19 Dashboard...
python -m venv .venv
call .venv\Scripts\activate
pip install -r requirements.txt
streamlit run src\app.py
pause
