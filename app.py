from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBasic, HTTPBasicCredentials, HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import jwt
from datetime import datetime, timedelta
from typing import Optional, Dict
import sqlite3
from contextlib import contextmanager
import hashlib
import secrets


app = FastAPI()

# Простое хеширование без bcrypt
def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()

def verify_password(plain: str, hashed: str) -> bool:
    return secrets.compare_digest(hash_password(plain), hashed)

# Security
security_basic = HTTPBasic()
security_bearer = HTTPBearer(auto_error=False)

JWT_SECRET = "my-super-secret-key-2025"
JWT_ALGORITHM = "HS256"

# База пользователей
fake_users_db: Dict[str, dict] = {}

#  JWT функции 
def create_token(username: str) -> str:
    payload = {"sub": username, "exp": datetime.utcnow() + timedelta(minutes=30)}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def verify_token(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload.get("sub")
    except:
        return None

def get_current_user(creds: HTTPAuthorizationCredentials = Depends(security_bearer)) -> str:
    if not creds:
        raise HTTPException(401, "Not authenticated")
    user = verify_token(creds.credentials)
    if not user:
        raise HTTPException(401, "Invalid token")
    return user

#  Эндпоинты 
@app.post("/register")
def register(user: dict):
    username = user.get("username")
    password = user.get("password")
    
    if not username or not password:
        raise HTTPException(400, "Username and password required")
    
    if username in fake_users_db:
        raise HTTPException(409, "User already exists")
    
    fake_users_db[username] = {
        "username": username, 
        "hashed_password": hash_password(password)
    }
    return {"message": "New user created"}

@app.post("/login")
def login(user: dict):
    username = user.get("username")
    password = user.get("password")
    
    db_user = fake_users_db.get(username)
    if not db_user:
        raise HTTPException(401, "Invalid credentials")
    
    if not verify_password(password, db_user["hashed_password"]):
        raise HTTPException(401, "Invalid credentials")
    
    token = create_token(username)
    return {"access_token": token, "token_type": "bearer"}

@app.get("/protected_resource")
def protected(username: str = Depends(get_current_user)):
    return {"message": f"Access granted for {username}"}

@app.get("/public")
def public():
    return {"message": "This is public information"}

@app.get("/secret")
def secret(auth: HTTPBasicCredentials = Depends(security_basic)):
    user = fake_users_db.get(auth.username)
    if not user or not verify_password(auth.password, user["hashed_password"]):
        raise HTTPException(401, "Invalid credentials")
    return {"message": "You got my secret, welcome"}

#  SQLite 
def init_db():
    conn = sqlite3.connect("todos.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT,
            completed BOOLEAN DEFAULT 0
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

init_db()

@contextmanager
def db_conn():
    conn = sqlite3.connect("todos.db")
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

# Задание 8.1
@app.post("/register-sql")
def register_sql(user: dict):
    username = user.get("username")
    password = user.get("password")
    
    with db_conn() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, password) VALUES (?, ?)",
                (username, password)
            )
            return {"message": "User registered successfully!"}
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Username already exists")

# Задание 8.2 - CRUD Todos
@app.post("/todos")
def create_todo(todo: dict):
    title = todo.get("title")
    description = todo.get("description")
    
    with db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO todos (title, description) VALUES (?, ?)",
            (title, description)
        )
        todo_id = cursor.lastrowid
        cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
        return dict(cursor.fetchone())

@app.get("/todos")
def list_todos():
    with db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM todos")
        return [dict(row) for row in cursor.fetchall()]

@app.get("/todos/{todo_id}")
def get_todo(todo_id: int):
    with db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
        todo = cursor.fetchone()
        if not todo:
            raise HTTPException(404, "Todo not found")
        return dict(todo)

@app.put("/todos/{todo_id}")
def update_todo(todo_id: int, todo: dict):
    with db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
        if not cursor.fetchone():
            raise HTTPException(404, "Todo not found")
        
        updates = []
        values = []
        if "title" in todo:
            updates.append("title = ?")
            values.append(todo["title"])
        if "description" in todo:
            updates.append("description = ?")
            values.append(todo["description"])
        if "completed" in todo:
            updates.append("completed = ?")
            values.append(1 if todo["completed"] else 0)
        
        if updates:
            values.append(todo_id)
            query = f"UPDATE todos SET {', '.join(updates)} WHERE id = ?"
            cursor.execute(query, values)
        
        cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
        return dict(cursor.fetchone())

@app.delete("/todos/{todo_id}")
def delete_todo(todo_id: int):
    with db_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM todos WHERE id = ?", (todo_id,))
        if not cursor.fetchone():
            raise HTTPException(404, "Todo not found")
        
        cursor.execute("DELETE FROM todos WHERE id = ?", (todo_id,))
        return {"message": "Todo deleted"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
