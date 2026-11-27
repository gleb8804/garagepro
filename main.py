from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import sqlite3, os
DB=os.getenv("GARAGE_DB","garage.db")
app=FastAPI(title="GaragePro API")
def conn():
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row; return c
def init():
    c=conn()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS clients(id INTEGER PRIMARY KEY, name TEXT NOT NULL, phone TEXT, email TEXT);
    CREATE TABLE IF NOT EXISTS cars(id INTEGER PRIMARY KEY, client_id INTEGER, make_model TEXT NOT NULL, plate TEXT UNIQUE NOT NULL, vin TEXT, mileage INTEGER DEFAULT 0, FOREIGN KEY(client_id) REFERENCES clients(id));
    CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, car_id INTEGER NOT NULL, description TEXT, status TEXT DEFAULT 'Ожидание', scheduled TEXT, mechanic TEXT, parts_cost REAL DEFAULT 0, labor_cost REAL DEFAULT 0, notes TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(car_id) REFERENCES cars(id));
    CREATE TABLE IF NOT EXISTS inventory(id INTEGER PRIMARY KEY, name TEXT NOT NULL, sku TEXT, qty INTEGER DEFAULT 0, price REAL DEFAULT 0);
    """); c.commit(); c.close()
init()
class Client(BaseModel):
    name:str; phone:str=''; email:str=''
class Car(BaseModel):
    client_id:int; make_model:str; plate:str; vin:str=''; mileage:int=0
class Order(BaseModel):
    car_id:int; description:str=''; status:str='Ожидание'; scheduled:str=''; mechanic:str=''; parts_cost:float=0; labor_cost:float=0; notes:str=''
class Part(BaseModel):
    name:str; sku:str=''; qty:int=0; price:float=0
@app.get('/api/summary')
def summary():
    c=conn()
    return {'cars':c.execute('select count(*) from cars').fetchone()[0],
    'active':c.execute("select count(*) from orders where status='В работе'").fetchone()[0],
    'ready':c.execute("select count(*) from orders where status='Готов'").fetchone()[0],
    'revenue':c.execute("select coalesce(sum(parts_cost+labor_cost),0) from orders").fetchone()[0]}
@app.get('/api/clients')
def clients():
    c=conn(); return [dict(x) for x in c.execute('select * from clients order by name')]
@app.post('/api/clients')
def add_client(x:Client):
    c=conn(); cur=c.execute('insert into clients(name,phone,email) values(?,?,?)',(x.name,x.phone,x.email)); c.commit(); return {'id':cur.lastrowid}
@app.get('/api/cars')
def cars():
    c=conn(); return [dict(x) for x in c.execute('select cars.*,clients.name client,clients.phone from cars left join clients on clients.id=cars.client_id order by cars.id desc')]
@app.post('/api/cars')
def add_car(x:Car):
    c=conn(); cur=c.execute('insert into cars(client_id,make_model,plate,vin,mileage) values(?,?,?,?,?)',(x.client_id,x.make_model,x.plate,x.vin,x.mileage)); c.commit(); return {'id':cur.lastrowid}
@app.get('/api/orders')
def orders():
    c=conn(); return [dict(x) for x in c.execute('select orders.*,cars.make_model,cars.plate,clients.name client from orders join cars on cars.id=orders.car_id left join clients on clients.id=cars.client_id order by orders.id desc')]
@app.post('/api/orders')
def add_order(x:Order):
    c=conn(); cur=c.execute('insert into orders(car_id,description,status,scheduled,mechanic,parts_cost,labor_cost,notes) values(?,?,?,?,?,?,?,?)',(x.car_id,x.description,x.status,x.scheduled,x.mechanic,x.parts_cost,x.labor_cost,x.notes)); c.commit(); return {'id':cur.lastrowid}
@app.patch('/api/orders/{id}')
def update_order(id:int, status:str):
    c=conn(); c.execute('update orders set status=? where id=?',(status,id)); c.commit(); return {'ok':True}
@app.delete('/api/orders/{id}')
def delete_order(id:int):
    c=conn(); c.execute('delete from orders where id=?',(id,)); c.commit(); return {'ok':True}
@app.get('/api/inventory')
def inventory():
    c=conn(); return [dict(x) for x in c.execute('select * from inventory order by name')]
@app.post('/api/inventory')
def add_part(x:Part):
    c=conn(); cur=c.execute('insert into inventory(name,sku,qty,price) values(?,?,?,?)',(x.name,x.sku,x.qty,x.price)); c.commit(); return {'id':cur.lastrowid}
app.mount('/static',StaticFiles(directory='static'),name='static')
@app.get('/')
def home(): return FileResponse('static/index.html')
