from flask import Flask, request, jsonify

app = Flask(__name__)

# NOTA IMPORTANTE: En este ejemplo, SOLO SIMULAMOS la recepción de datos.
# FALTA la conexión a la base de datos (PostgreSQL de Render) para guardar los datos.

# =======================================================
# 🔌 ENDPOINT para el ESP32: Registrar Asistencia (POST)
# Recibe la UID de la tarjeta SUBE y la hora.
# =======================================================
@app.route('/api/asistencia', methods=['POST'])
def registrar_asistencia():
    """
    Recibe la UID del ESP32. Espera un JSON con {"uid": "...", "hora_esp32": "..."}
    """
    try:
        data = request.json
        uid_sube = data.get('uid')        # <-- DATO CLAVE 1: UID de la tarjeta SUBE leída por el RFID
        hora_esp32 = data.get('hora_esp32') # <-- DATO CLAVE 2: Hora/Fecha enviada por el microcontrolador

        if not uid_sube:
            # Si el ESP32 no envió la UID, devuelve un error 400 (Bad Request)
            return jsonify({"status": "error", "mensaje": "Falta UID de la SUBE"}), 400

        # *****************************************************************
        # LÓGICA FALTANTE: Conexión a la DB para:
        # 1. Buscar al alumno asociado a esa 'uid_sube'.
        # 2. Guardar el registro de asistencia (ID del alumno, UID, hora_esp32).
        # *****************************************************************
        
        print(f"✅ ASISTENCIA RECIBIDA Y REGISTRADA - UID: {uid_sube}")
        
        # Respuesta JSON para el ESP32 (código 201: Creado/Aceptado)
        return jsonify({
            "status": "ok", 
            "mensaje": "Asistencia registrada. Bienvenido.",
            "uid_recibida": uid_sube
        }), 201

    except Exception as e:
        # Manejo de errores internos del servidor
        print(f"🚨 ERROR en /api/asistencia: {e}")
        return jsonify({"status": "error", "mensaje": f"Error interno: {str(e)}"}), 500

# =======================================================
# 📱 ENDPOINT para la App Android: Registro de Alumno (POST)
# Recibe los datos del alumno y la UID que debe asociarse.
# =======================================================
@app.route('/api/registro-alumno', methods=['POST'])
def registrar_alumno():
    """
    Recibe los datos del alumno (nombre, email, uid_sube) para asociarlos en la DB.
    """
    try:
        data = request.json
        nombre = data.get('nombre')
        email = data.get('email')
        uid_sube_a_asociar = data.get('uid_sube') # <-- DATO CLAVE: UID que el alumno introduce o escanea

        # *****************************************************************
        # LÓGICA FALTANTE: Conexión a la DB para:
        # 1. Crear un nuevo alumno o actualizar uno existente.
        # 2. Guardar la asociación: alumno_ID <-> uid_sube_a_asociar.
        # *****************************************************************

        print(f"👤 ALUMNO REGISTRADO - Nombre: {nombre}, UID: {uid_sube_a_asociar}")
        return jsonify({"status": "ok", "mensaje": "Alumno registrado y UID asociada."}), 201

    except Exception as e:
        return jsonify({"status": "error", "mensaje": "Fallo al registrar alumno."}), 500

# =======================================================
# 👩‍🏫 ENDPOINT para la App Android: Consulta del Preceptor (GET)
# Devuelve el historial de asistencia.
# =======================================================
@app.route('/api/consultar-asistencia', methods=['GET'])
def consultar_asistencia():
    """
    Devuelve la lista de asistencias registradas desde la base de datos.
    """
    # *****************************************************************
    # LÓGICA FALTANTE: Conexión a la DB para:
    # 1. Recuperar los registros de asistencia y los datos del alumno.
    # 2. Devolver la lista.
    # *****************************************************************
    
    # Simulación de datos que vería el preceptor:
    asistencias_simuladas = [
        {"nombre": "Juan Pérez", "hora_sube": "08:00:15", "fecha": "2025-11-06"},
    ]
    
    return jsonify({"asistencias": asistencias_simuladas}), 200

if __name__ == '__main__':
    # Esto solo se usa para probar localmente, Render usa 'gunicorn'
    app.run(debug=True)