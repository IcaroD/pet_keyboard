@echo off
rem Abre o Godot Pet no Windows (precisa do Python de python.org)
cd /d "%~dp0"
where pyw >nul 2>nul && (start "" pyw -3 godot_pet.py) || (start "" pythonw godot_pet.py)
