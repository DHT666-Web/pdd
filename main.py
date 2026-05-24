import os
from contextlib import asynccontextmanager

import pymysql
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "demo_db"),
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor,
}

DB_CONFIG_NO_DB = {k: v for k, v in DB_CONFIG.items() if k != "database"}


def get_db():
    return pymysql.connect(**DB_CONFIG)


@asynccontextmanager
async def lifespan(app: FastAPI):
    db = pymysql.connect(**DB_CONFIG_NO_DB)
    try:
        with db.cursor() as cur:
            cur.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']} CHARACTER SET utf8mb4")
            cur.execute(f"USE {DB_CONFIG['database']}")
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    name VARCHAR(50) NOT NULL,
                    email VARCHAR(100) NOT NULL UNIQUE,
                    role VARCHAR(20) NOT NULL
                )
                """
            )
        db.commit()
    finally:
        db.close()
    yield


app = FastAPI(title="User Management API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class UserCreate(BaseModel):
    name: str
    email: str
    role: str


class UserUpdate(BaseModel):
    name: str
    email: str
    role: str


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str


@app.get("/api/users", response_model=dict)
def list_users(skip: int = 0, limit: int = 10):
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("SELECT COUNT(*) AS total FROM users")
            total = cur.fetchone()["total"]
            cur.execute(
                "SELECT id, name, email, role FROM users ORDER BY id DESC LIMIT %s OFFSET %s",
                (limit, skip),
            )
            items = cur.fetchall()
        return {"total": total, "items": items}
    finally:
        db.close()


@app.post("/api/users", response_model=UserOut, status_code=201)
def create_user(user: UserCreate):
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(
                "INSERT INTO users (name, email, role) VALUES (%s, %s, %s)",
                (user.name, user.email, user.role),
            )
            db.commit()
            user_id = cur.lastrowid
            return {"id": user_id, "name": user.name, "email": user.email, "role": user.role}
    except pymysql.err.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already exists")
    finally:
        db.close()


@app.put("/api/users/{user_id}", response_model=UserOut)
def update_user(user_id: int, user: UserUpdate):
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute(
                "UPDATE users SET name=%s, email=%s, role=%s WHERE id=%s",
                (user.name, user.email, user.role, user_id),
            )
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="User not found")
            db.commit()
            return {"id": user_id, "name": user.name, "email": user.email, "role": user.role}
    except pymysql.err.IntegrityError:
        raise HTTPException(status_code=400, detail="Email already exists")
    finally:
        db.close()


@app.delete("/api/users/{user_id}")
def delete_user(user_id: int):
    db = get_db()
    try:
        with db.cursor() as cur:
            cur.execute("DELETE FROM users WHERE id=%s", (user_id,))
            if cur.rowcount == 0:
                raise HTTPException(status_code=404, detail="User not found")
            db.commit()
        return {"message": "deleted"}
    finally:
        db.close()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
