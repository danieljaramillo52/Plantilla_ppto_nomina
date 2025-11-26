
@echo off
echo ===============================
echo Configurando el proyecto Python...

attrib -h -s "Utils" /s /d
attrib -h -s ".gitignore"
attrib -h -s "requirements.txt"
attrib -h -s "iniciar.bat"
attrib -h -s "config_path_routes.py"

cd "python-3.12.5-emb"

echo Instalando paquetes necesarios ... 

.\python -m pip install -r ..\requirements.txt

echo Instalación finalizada cierre la ventana actual. 
