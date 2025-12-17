from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, Dict, List
import json
from pathlib import Path
import uvicorn
import os

app = FastAPI(title="Items API", version="1.0.0")

# Database file path - this is where the JSON database is stored
# In development: ./data/db.json (local directory)
# In production (Docker): /app/data/db.json (mounted volume)

DB_PATH = "db/shopping_list.json"
BACKUP_DB_PATH = "data/backup_shopping_list.json"



class ItemIn(BaseModel):
    name: str
    quantity: int = Field(default=0, ge=0)

class ItemOut(BaseModel):
    id: int
    name: str
    quantity: int = Field(default=0, ge=0)



def init_db(path) -> None:
    try:
        if not os.path.exists(path):
            with open(path, "w", encoding="utf-8") as f:
                json.dump([], f)
    except FileNotFoundError:

        print(f"ERROR: Database file not found at {path}")
        print("In development: Create the data/db.json file manually")
        print("In Docker: Mount a volume to /app/data with the db.json file")
        raise FileNotFoundError(f"Database file not found: {path}")



def load_database(path):
    try:
        with open(path, "r") as f:
            return json.load(f)
    except json.JSONDecodeError:
        raise ValueError("Database file is not valid JSON.")


def save_database(path, data: Dict) -> None:
    """Save dictionary data to JSON file"""
    with open(path, "w") as f:
        json.dump(data, f)


@app.on_event("startup")
async def on_startup():
    init_db(DB_PATH)
    init_db(BACKUP_DB_PATH)


@app.get("/items", response_model=List[ItemOut], status_code=200)
async def list_items():
    return load_database(DB_PATH)




@app.post("/items", response_model=ItemOut, status_code=201)
async def create_item(item_in: ItemIn):
    all_items = load_database(DB_PATH)

    id = 0
    while id in map(lambda item : item['id'], all_items):
        id += 1

    new_item = ItemOut(id=id, name=item_in.name, quantity=item_in.quantity)

    all_items.append(new_item.dict())
    save_database(DB_PATH, all_items)

    return new_item


@app.get("/backup", response_model=List[ItemOut], status_code=200)
async def list_items_backup():
    try:
        return load_database(BACKUP_DB_PATH)
    except Exception as e:
        raise HTTPException(status_code=418, detail=f"Backup failed: {e}")



@app.post("/backup/save", status_code=201)
async def backup_database():
    try:
        all_data = load_database(DB_PATH)
        save_database(BACKUP_DB_PATH, all_data)

        return {"status": "success", "backup_file": BACKUP_DB_PATH}
    except Exception as e:
        raise HTTPException(status_code=418, detail=f"Backup failed: {e}")



if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
