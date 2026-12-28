import os, time, datetime
import jwt, requests, psycopg2
from flask import Flask, jsonify, request
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
SECRET = os.environ["JWT_SECRET"]
MEMBER_URL = os.getenv("MEMBER_SERVICE_URL", "http://member-service:5002")


def query(sql, params=()):
    for i in range(10):
        try:
            conn = psycopg2.connect(host=os.getenv("DB_HOST", "db-user"), dbname=os.environ["DB_NAME"],
                                    user=os.environ["DB_USER"], password=os.environ["DB_PASSWORD"])
            break
        except psycopg2.OperationalError:
            if i == 9:
                raise
            time.sleep(2)
    try:
        with conn, conn.cursor() as cur:
            cur.execute(sql, params)
            return cur.fetchone() if cur.description else None
    finally:
        conn.close()


def init():
    query("""CREATE TABLE IF NOT EXISTS users (
        id SERIAL PRIMARY KEY, username VARCHAR(50) UNIQUE NOT NULL, password_hash TEXT NOT NULL,
        role VARCHAR(10) NOT NULL DEFAULT 'user', member_id INTEGER, token_version INTEGER NOT NULL DEFAULT 0)""")
    query("INSERT INTO users (username, password_hash, role) VALUES (%s,%s,'admin') ON CONFLICT DO NOTHING",
          (os.environ["ADMIN_USERNAME"], generate_password_hash(os.environ["ADMIN_PASSWORD"])))


def err(msg, code):
    return jsonify({"error": msg}), code


def current_user():
    try:
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        d = jwt.decode(token, SECRET, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None
    u = query("SELECT id, role, member_id, token_version FROM users WHERE id=%s", (int(d["sub"]),))
    return u if u and u[3] == d["ver"] else None


@app.post("/auth/register")
def register():
    d = request.get_json(silent=True) or {}
    name, pw = str(d.get("username", "")).strip(), str(d.get("password", ""))
    if not 3 <= len(name) <= 50 or len(pw) < 8:
        return err("username 3-50 karakter, password minimal 8", 400)
    if query("SELECT 1 FROM users WHERE username=%s", (name,)):
        return err("username sudah dipakai", 409)
    try:
        m = requests.post(f"{MEMBER_URL}/members", json={"name": name},
                          headers={"X-User-Role": "admin"}, timeout=5)
        m.raise_for_status()
    except requests.RequestException:
        return err("member-service tidak dapat dihubungi", 503)
    query("INSERT INTO users (username, password_hash, member_id) VALUES (%s,%s,%s)",
          (name, generate_password_hash(pw), m.json()["id"]))
    return jsonify({"message": "Registrasi berhasil"}), 201


@app.post("/auth/login")
def login():
    d = request.get_json(silent=True) or {}
    u = query("SELECT id, password_hash, role, member_id, token_version FROM users WHERE username=%s",
              (str(d.get("username", "")).strip(),))
    if not u or not check_password_hash(u[1], str(d.get("password", ""))):
        return err("username atau password salah", 401)
    exp = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=2)
    token = jwt.encode({"sub": str(u[0]), "ver": u[4], "exp": exp}, SECRET, algorithm="HS256")
    return jsonify({"token": token, "role": u[2], "member_id": u[3]})


@app.post("/auth/logout")
def logout():
    u = current_user()
    if not u:
        return err("Belum login", 401)
    query("UPDATE users SET token_version=token_version+1 WHERE id=%s", (u[0],))
    return jsonify({"message": "Logout berhasil"})


@app.get("/auth/verify")
def verify():
    u = current_user()
    if not u:
        return err("Belum login", 401)
    return "", 204, {"X-User-Role": u[1], "X-Member-Id": str(u[2] or "")}


init()
