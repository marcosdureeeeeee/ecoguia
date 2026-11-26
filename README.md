# EcoGuía IA

Agente de IA local (Ollama) para orientar a la comunidad sobre gestión de residuos. Workshop UNIDA 2026.2.

## Cómo funciona
1. La persona escribe o toca un botón de tema.
2. `app.py` elige 1-2 fichas de `fichas/` por palabras clave y las pasa al modelo como CONTEXTO.
3. El modelo `ecoguia` (creado con el `Modelfile`) responde corto, en español simple, citando la ficha.
4. Se guarda un registro anónimo en `logs/consultas.jsonl`. Las consultas con `"sin_ficha": true` indican temas que faltan en la base.

## Instalación
```bash
# 1. Instalar Ollama: https://ollama.com/download
ollama pull llama3.2:3b          # PC con 8 GB de RAM. Con 16 GB probá qwen2.5:7b
ollama create ecoguia -f Modelfile

# 2. Dependencias
pip install flask requests

# 3. Correr
python app.py
```
Abrir `http://localhost:5000`. Desde un celular en la misma WiFi: `http://IP-DE-LA-PC:5000`.

## Agregar o editar fichas
Copiar una ficha existente en `fichas/`, cambiar `titulo`, `tema`, `palabras` (palabras clave separadas por coma) y el texto. Reiniciar `app.py`. Los datos locales (puntos de acopio, horarios, teléfonos) se agregan solo después de verificarlos.

## Pruebas
Con `app.py` corriendo: `python tests/correr_pruebas.py`. Genera `tests/informe.md`. Meta: >= 85% de 30 preguntas (ampliar `tests/preguntas.json`).

## Estructura
```
Modelfile            rol, reglas y ejemplo del agente
fichas/              base de conocimiento (1 tema por archivo)
app.py               servidor Flask + conexión a Ollama
static/index.html    chat web para celular
tests/               banco de preguntas e informe
logs/                registros anónimos de consultas
```
