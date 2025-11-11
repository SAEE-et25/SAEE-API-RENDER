import os
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
# Importamos herramientas para manejar las contraseñas de forma segura
from werkzeug.security import generate_password_hash, check_password_hash 

app = Flask(__name__)

# ------------------------------------------------------------------
# 1. CONFIGURACIÓN Y CONEXIÓN A LA DB
# ------------------------------------------------------------------
# Lee la variable de entorno DATABASE_URL que pegaste en Render
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ------------------------------------------------------------------
# 2. DEFINICIÓN DE TABLAS (MODELOS)
# ------------------------------------------------------------------

# TABLA 1: Usuarios (Incluye Alumnos y Preceptores)
class Usuario(db.Model):
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=True) # Para iniciar sesión
    contrasena_hash = db.Column(db.String(255), nullable=False) # Contraseña encriptada
    rol = db.Column(db.String(20), nullable=False)  # 'ALUMNO' o 'PRECEPTOR'
    uid_sube = db.Column(db.String(50), unique=True, nullable=True) # Solo para alumnos

# TABLA 2: Asistencia (Registro de la SUBE)
class Asistencia(db.Model):
    __tablename__ = 'asistencias'
    id = db.Column(db.Integer, primary_key=True)
    uid_sube = db.Column(db.String(50), nullable=False) # UID de la tarjeta
    fecha_hora = db.Column(db.DateTime, default=datetime.utcnow, nullable=False) # Momento exacto del registro

# ------------------------------------------------------------------
# FUNCIÓN CLAVE: Crear las tablas en la DB (Render la ejecuta al inicio)
# ------------------------------------------------------------------
with app.app_context():
    db.create_all()

# ------------------------------------------------------------------
# 3. RUTAS (ENDPOINTS)
# ------------------------------------------------------------------

# RUTA BASE (Para verificar que el API está vivo)
@app.route('/')
def home():
    return "SAEE-API-RENDER está funcionando y conectado a PostgreSQL."

# =======================================================
# 📱 ENDPOINT 1: Registro de Alumno (POST)
# =======================================================
@app.route('/api/registro-alumno', methods=['POST'])
def registro_alumno():
    data = request.json
    nombre = data.get('nombre')
    uid_sube = data.get('uid_sube')
    
    # Asignación de credenciales por defecto para que el alumno pueda iniciar sesión
    # Su email será su UID y su contraseña también (Luego puede cambiarla en la App)
    email_default = f"{uid_sube}@saee.edu" 
    contrasena_default = uid_sube 
    
    # Cifrar la contraseña ANTES de guardarla
    hashed_password = generate_password_hash(contrasena_default)

    if Usuario.query.filter_by(uid_sube=uid_sube).first():
        return jsonify({"status": "error", "mensaje": "Alumno ya registrado con esa UID."}), 409

    nuevo_alumno = Usuario(
        nombre=nombre, 
        email=email_default,
        contrasena_hash=hashed_password,
        rol='ALUMNO', 
        uid_sube=uid_sube
    )

    try:
        db.session.add(nuevo_alumno)
        db.session.commit()
        return jsonify({"status": "exito", "mensaje": "Alumno registrado correctamente."}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "mensaje": f"Error de base de datos: {str(e)}"}), 500

# =======================================================
# 🔑 ENDPOINT 2: Iniciar Sesión (LOGIN) (POST)
# =======================================================
@app.route('/api/login', methods=['POST'])
def login_usuario():
    data = request.json
    email = data.get('email')
    contrasena = data.get('contrasena')

    if not email or not contrasena:
        return jsonify({"status": "error", "mensaje": "Faltan credenciales."}), 400

    # Buscar usuario por email
    usuario = Usuario.query.filter_by(email=email).first()

    # Verificar si el usuario existe Y si la contraseña coincide con el hash guardado
    if usuario and check_password_hash(usuario.contrasena_hash, contrasena):
        return jsonify({
            "status": "exito",
            "mensaje": "Inicio de sesión correcto.",
            "rol": usuario.rol,
            "usuario": {
                "id": usuario.id,
                "nombre": usuario.nombre,
                "email": usuario.email,
                # Devolver la UID para que la App la use en consultas
                "uid_sube": usuario.uid_sube 
            }
        }), 200
    else:
        return jsonify({"status": "error", "mensaje": "Credenciales inválidas."}), 401
    
# =======================================================
# 🔌 ENDPOINT 3: Registrar Asistencia (POST) - Viene del ESP32
# =======================================================
# Tu ESP32 envía {"uid": "..."}
@app.route('/api/asistencia', methods=['POST'])
def registrar_asistencia():
    data = request.get_json()
    uid_sube = data.get('uid') # El ESP32 debe enviar el campo 'uid'

    if not uid_sube:
        return jsonify({"status": "error", "mensaje": "Falta la UID de la SUBE."}), 400

    # Opcional: Verificar que la UID esté registrada como alumno
    if not Usuario.query.filter_by(uid_sube=uid_sube).first():
         # Si la tarjeta no es de un alumno registrado, se guarda igual (por si hay que analizarla después)
         print(f"⚠️ UID {uid_sube} no registrada como alumno. Se guarda el registro.")
         
    # Guardar la asistencia con la hora actual del servidor
    nueva_asistencia = Asistencia(uid_sube=uid_sube, fecha_hora=datetime.utcnow())

    try:
        db.session.add(nueva_asistencia)
        db.session.commit()
        return jsonify({"status": "ok", "mensaje": "Asistencia registrada."}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"status": "error", "mensaje": f"Error de DB: {str(e)}"}), 500


# =======================================================
# 👩‍🏫 ENDPOINT 4: Consulta de Asistencia (GET) - Para App Android
# =======================================================
@app.route('/api/consultar-asistencia', methods=['GET'])
def consultar_asistencia():
    # La App Android envía la UID del alumno como parámetro de URL: ?uid_sube=12345678
    uid_sube = request.args.get('uid_sube') 

    if not uid_sube:
        return jsonify({"status": "error", "mensaje": "Falta la UID_SUBE para consultar."}), 400

    # Buscar asistencias por UID, ordenadas por fecha más reciente
    registros = Asistencia.query.filter_by(uid_sube=uid_sube).order_by(Asistencia.fecha_hora.desc()).all()

    if not registros:
        # Si no hay registros, devuelve una lista vacía
        return jsonify([]), 200

    asistencias_lista = []
    for reg in registros:
        # Buscar el nombre del alumno para mostrarlo en la lista de asistencias
        alumno = Usuario.query.filter_by(uid_sube=reg.uid_sube).first()
        nombre = alumno.nombre if alumno else "Alumno Desconocido"

        asistencias_lista.append({
            "nombre": nombre,
            # Formatear la hora en formato de 24 horas
            "hora_sube": reg.fecha_hora.strftime("%H:%M:%S"),
            # Formatear la fecha
            "fecha": reg.fecha_hora.strftime("%Y-%m-%d")
        })

    return jsonify(asistencias_lista), 200


if __name__ == '__main__':
    # Esto solo se usa para pruebas locales. Render usa 'gunicorn'.
    app.run(debug=True)