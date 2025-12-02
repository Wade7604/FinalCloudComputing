from flask import Flask, jsonify, request
import time, requests, os
from jose import jwt
import pymysql
import json

# Issuer in the token (from client perspective)
TOKEN_ISSUER = "http://localhost:8081/realms/realm_sv001"

# Issuer for JWKS fetching (from container perspective)
JWKS_ISSUER = os.getenv("OIDC_ISSUER", "http://authentication-identity-server:8080/realms/realm_sv001")
AUDIENCE = os.getenv("OIDC_AUDIENCE", "account")
JWKS_URL = f"{JWKS_ISSUER}/protocol/openid-connect/certs"  # ← THÊM DÒNG NÀY

_JWKS = None
_TS = 0

def get_jwks():
    global _JWKS, _TS
    now = time.time()
    if not _JWKS or now - _TS > 600:
        _JWKS = requests.get(JWKS_URL, timeout=5).json()
        _TS = now
    return _JWKS

DB_CONFIG = {
    'host': 'relational-database-server',
    'port': 3306,
    'user': 'root',
    'password': 'root',
    'database': 'studentdb'
}

def get_db_connection():
    """Tạo kết nối tới MariaDB"""
    try:
        connection = pymysql.connect(
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            database=DB_CONFIG['database']
        )
        return connection
    except pymysql.Error as e:
        print(f"Error connecting to MariaDB: {e}")
        return None

app = Flask(__name__)

@app.get("/hello")
def hello():
    return jsonify(message="Hello from App Server!")

@app.get("/secure")
def secure():
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return jsonify(error="Missing Bearer token"), 401
    
    token = auth.split(" ", 1)[1]
    try:
        payload = jwt.decode(
            token, get_jwks(),
            algorithms=["RS256"],
            audience=AUDIENCE,
            issuer=TOKEN_ISSUER
        )
        return jsonify(
            message="Secure resource OK",
            preferred_username=payload.get("preferred_username"),
            email=payload.get("email")
        )
    except Exception as e:
        return jsonify(error=str(e)), 401

@app.get("/student")
def student():
    try:
        with open("students.json") as f:
            data = json.load(f)
        return jsonify(data)
    except FileNotFoundError:
        return jsonify(error="students.json not found"), 404

@app.get("/students/db")
def students_from_db():
    """Đọc danh sách sinh viên từ MariaDB"""
    print("=== ENDPOINT /students/db CALLED ===")
    
    connection = get_db_connection()
    if not connection:
        print("ERROR: Cannot connect to database")
        return jsonify(error="Cannot connect to database"), 500
    
    print("Database connected successfully")
    
    try:
        cursor = connection.cursor()
        print("Executing query...")
        cursor.execute("SELECT * FROM students ORDER BY student_id")
        
        columns = [desc[0] for desc in cursor.description]
        print(f"Columns: {columns}")
        
        students = []
        for row in cursor:
            student = dict(zip(columns, row))
            if student.get('dob') and hasattr(student['dob'], 'strftime'):
                student['dob'] = student['dob'].strftime('%Y-%m-%d')
            students.append(student)
        
        print(f"Found {len(students)} students")
        
        cursor.close()
        connection.close()
        
        return jsonify({
            "total": len(students),
            "students": students
        })
    except pymysql.Error as e:
        print(f"DATABASE ERROR: {str(e)}")
        return jsonify(error=f"Database error: {str(e)}"), 500

if __name__ == "__main__":
    print(f"Starting Flask app...")
    print(f"JWKS URL: {JWKS_URL}")
    print(f"Token Issuer: {TOKEN_ISSUER}")
    print(f"Audience: {AUDIENCE}")
    
    print("\n=== All Registered Routes ===")
    for rule in app.url_map.iter_rules():
        methods = ','.join(rule.methods - {'HEAD', 'OPTIONS'})
        print(f"  {rule.rule:30s} [{methods}]")
    print("=============================\n")
    
    app.run(host="0.0.0.0", port=8081, debug=True)