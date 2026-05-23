import os
import sqlite3
from flask import Flask, render_template, request, redirect, url_for, send_from_directory
from werkzeug.utils import secure_filename

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def init_db():
    """Inicializa la base de datos con tablas para Secciones y Recetas Propias"""
    conn = sqlite3.connect('recetas.db')
    cursor = conn.cursor()
    
    # Tabla para las secciones o libros (Ej: "Postres", "Almuerzos", "Libro PDF de Pastelería")
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS libros (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo TEXT NOT NULL,
            pdf_path TEXT
        )
    ''')
    
    # Tabla para las recetas editables que ella va a ir escribiendo y guardando
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS recetas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            libro_id INTEGER,
            nombre TEXT NOT NULL,
            ingredientes TEXT,
            pasos TEXT,
            FOREIGN KEY (libro_id) REFERENCES libros (id)
        )
    ''')
    
    # Creamos las secciones iniciales inspiradas en la peli de Rapunzel si está vacía
    cursor.execute("SELECT COUNT(*) FROM libros")
    if cursor.fetchone()[0] == 0:
        cursor.executemany('''
            INSERT INTO libros (titulo, pdf_path) VALUES (?, ?)
        ''', [
            ('🍳 Especialidades en Sartén (Almuerzos)', None),
            ('☀️ Dulces Destellos (Postres y Tartas)', None),
            ('🌸 Secretos de la Flor Dorada (Salsas y Entradas)', None),
            ('📖 Mis Libros Completos en PDF', None)
        ])
    
    conn.commit()
    conn.close()

@app.route('/')
def index():
    """Muestra el recetario privado con sus secciones de Rapunzel"""
    conn = sqlite3.connect('recetas.db')
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM libros")
    libros = cursor.fetchall()
    conn.close()
    return render_template('index.html', libros=libros)

@app.route('/seccion/<int:libro_id>', methods=['GET', 'POST'])
def seccion(libro_id):
    """Muestra las recetas de una sección, permite escribir nuevas y subir PDFs"""
    conn = sqlite3.connect('recetas.db')
    cursor = conn.cursor()
    
    # 1. Guardar una nueva receta escrita por ella
    if request.method == 'POST' and 'nombre_receta' in request.form:
        nombre = request.form['nombre_receta']
        ingredientes = request.form['ingredientes']
        pasos = request.form['pasos']
        
        cursor.execute('''
            INSERT INTO recetas (libro_id, nombre, ingredientes, pasos)
            VALUES (?, ?, ?, ?)
        ''', (libro_id, nombre, ingredientes, pasos))
        conn.commit()
        return redirect(url_for('seccion', libro_id=libro_id))
        
    # 2. Guardar un archivo PDF si decide subir uno
    if request.method == 'POST' and 'pdf_file' in request.files:
        file = request.files['pdf_file']
        if file and file.filename.endswith('.pdf'):
            filename = secure_filename(f"seccion_{libro_id}.pdf")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            cursor.execute("UPDATE libros SET pdf_path = ? WHERE id = ?", (filename, libro_id))
            conn.commit()
            return redirect(url_for('seccion', libro_id=libro_id))

    # Obtener la sección actual y sus recetas guardadas
    cursor.execute("SELECT * FROM libros WHERE id = ?", (libro_id,))
    seccion_actual = cursor.fetchone()
    
    cursor.execute("SELECT * FROM recetas WHERE libro_id = ?", (libro_id,))
    recetas_guardadas = cursor.fetchall()
    
    conn.close()
    return render_template('libro.html', libro=seccion_actual, recetas=recetas_guardadas)

@app.route('/uploads/<filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

if __name__ == '__main__':
    init_db()
    app.run(debug=True)