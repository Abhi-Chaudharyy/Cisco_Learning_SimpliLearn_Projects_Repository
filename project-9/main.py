import os
from pathlib import Path

import pymysql
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from fastapi.security import HTTPBasic
from pydantic import BaseModel, Field

load_dotenv(Path(__file__).with_name('.env'))
app = FastAPI(title='Employee CRUD')


def unauthorized():
    return HTTPException(401, 'Invalid credentials', headers={'WWW-Authenticate': 'Basic'})


class BasicLogin(HTTPBasic):
    async def __call__(self, request: Request):
        try:
            return await super().__call__(request)
        except HTTPException:
            raise unauthorized() from None


def authenticated_db(credentials=Depends(BasicLogin())):
    with pymysql.connect(host=os.environ['DB_HOST'], port=int(os.environ['DB_PORT']),
                         user=os.environ['DB_USER'], password=os.environ['DB_PASSWORD'],
                         database=os.environ['DB_NAME'], autocommit=True,
                         cursorclass=pymysql.cursors.DictCursor) as connection:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1 FROM users WHERE BINARY username = %s AND BINARY password = %s',
                           (credentials.username, credentials.password))
            if not cursor.fetchone():
                raise unauthorized()
            yield cursor


class Employee(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    department: str = Field(min_length=1, max_length=100)


def find_employee(cursor, employee_id):
    cursor.execute('SELECT id, name, department FROM employees WHERE id = %s', (employee_id,))
    employee = cursor.fetchone()
    if employee is None:
        raise HTTPException(404, 'Employee not found')
    return employee


@app.post('/employees', status_code=201)
def create_employee(employee: Employee, db=Depends(authenticated_db)):
    db.execute('INSERT INTO employees (name, department) VALUES (%s, %s)',
               (employee.name, employee.department))
    return {'id': db.lastrowid, **employee.model_dump()}


@app.get('/employees')
def list_employees(db=Depends(authenticated_db)):
    db.execute('SELECT id, name, department FROM employees ORDER BY id')
    return db.fetchall()


@app.get('/employees/{employee_id}')
def get_employee(employee_id: int, db=Depends(authenticated_db)):
    return find_employee(db, employee_id)


@app.put('/employees/{employee_id}')
def update_employee(employee_id: int, employee: Employee, db=Depends(authenticated_db)):
    db.execute('UPDATE employees SET name = %s, department = %s WHERE id = %s',
               (employee.name, employee.department, employee_id))
    return find_employee(db, employee_id)


@app.delete('/employees/{employee_id}', status_code=204)
def delete_employee(employee_id: int, db=Depends(authenticated_db)):
    db.execute('DELETE FROM employees WHERE id = %s', (employee_id,))
    if not db.rowcount:
        raise HTTPException(404, 'Employee not found')
    return Response(status_code=204)


@app.get('/', response_class=HTMLResponse, include_in_schema=False)
def directory():
        return '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Roster | Employee directory</title><style>
:root{--ink:#172e31;--teal:#086956;--line:#cfdad5;--paper:#fff;font:16px/1.5 'Segoe UI',Verdana,sans-serif;color:var(--ink)}
*{box-sizing:border-box}body{margin:0;min-height:100vh;background:linear-gradient(125deg,#eff5ef,#f7f8fa 60%)}
header{background:var(--paper);border-bottom:1px solid var(--line)}nav,main{max-width:980px;margin:auto;padding:18px 5%}nav,.heading,.actions{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
.brand{display:inline-flex;align-items:center;gap:10px;font-size:21px;font-weight:700}.brand svg{background:var(--teal);color:white;padding:6px;border-radius:6px}.navlinks{display:flex;align-items:center;gap:16px}a{color:var(--teal)}main{padding-top:48px}h1,h2{font-family:Georgia,serif;font-weight:500;line-height:1.15;margin:0 0 16px}h1{font-size:36px}h2{font-size:25px}label{display:grid;gap:5px;font-weight:600}input,button{font:inherit;border-radius:4px}input{width:100%;padding:10px;border:1px solid #879d96}button{background:white;color:var(--ink);border:1px solid var(--line);padding:8px 13px;cursor:pointer}button:disabled{opacity:.6;cursor:wait}.primary{color:white;background:var(--teal);border-color:var(--teal)}.danger{color:#982f29}.stack{display:grid;gap:16px}.login{max-width:360px}.login h1{margin-bottom:28px}.heading{margin-bottom:16px}.heading h1{margin:0}.scroll{overflow:auto}table{border-collapse:collapse;width:100%;background:white;text-align:left}th,td{padding:12px;border-bottom:1px solid var(--line)}th{background:#e5efeb;font-size:13px}td{overflow-wrap:anywhere}td:first-child{font-family:monospace}td:last-child{white-space:nowrap}td button{margin:2px}.notice{color:#94372d}dialog{border:1px solid var(--line);border-radius:8px;width:min(420px,92%);color:var(--ink);padding:24px}dialog::backdrop{background:#182e3660}[hidden]{display:none!important}:focus-visible{outline:3px solid #397db3;outline-offset:3px}@media(max-width:550px){main{padding-top:26px}th,td{padding:8px}td:last-child{white-space:normal}h1{font-size:29px}}
</style></head><body><header><nav><strong class="brand"><svg aria-hidden="true" width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M7 9h3m3 0h4M7 14h3m3 0h4"/></svg>Roster</strong><div class="navlinks"><a href="/docs">API docs</a><button id="logout" hidden>Sign out</button></div></nav></header>
<main><section id="login" class="login"><h1>Employee sign-in</h1><form id="signin" class="stack"><label>Username<input name="username" autocomplete="username" required></label><label>Password<input type="password" name="password" autocomplete="current-password" required></label><button class="primary">Sign in</button></form></section>
<section id="directory" hidden><div class="heading"><h1>Employee directory</h1><button id="add" class="primary">+ Add employee</button></div><div class="scroll"><table><thead><tr><th>ID</th><th>Name</th><th>Department</th><th>Actions</th></tr></thead><tbody id="rows"></tbody></table></div><p id="empty" hidden>No employees yet.</p></section><p id="notice" class="notice" role="status"></p></main>
<dialog id="modal" aria-labelledby="title"><form id="editor" class="stack"><h2 id="title"></h2><p id="confirmText" hidden></p><div id="fields" class="stack"><label>Name<input name="name" maxlength="100" required></label><label>Department<input name="department" maxlength="100" required></label></div><div class="actions"><button type="button" id="cancel">Cancel</button><button id="save" class="primary">Save</button></div><p id="error" class="notice" role="alert"></p></form></dialog>
<script>
const el = id => document.getElementById(id);
let auth = '', action, current;
function signOut() {
    auth = ''; el('signin').reset(); el('rows').replaceChildren(); current = null;
    el('login').hidden = false; el('directory').hidden = el('logout').hidden = true;
    if (el('modal').open) el('modal').close(); el('notice').textContent = '';
}
async function request(path, method='GET', data) {
    const response = await fetch(path, {method, credentials:'omit', cache:'no-store', headers:{Authorization:auth,'Content-Type':'application/json'},body:JSON.stringify(data)});
    if (response.status === 401) { signOut(); throw Error('Invalid credentials. Please sign in.'); }
    if (!response.ok) throw Error(response.status === 404 ? 'Employee no longer exists.' : 'Request failed. Check the API and database connection.');
    return response.status === 204 ? null : response.json();
}
function edit(mode, employee=null) {
    action = mode; current = employee; const deleting = mode === 'Delete';
    el('title').textContent = mode + ' employee'; el('save').textContent = deleting ? 'Delete' : 'Save';
    el('fields').hidden = deleting; el('confirmText').hidden = !deleting;
    el('confirmText').textContent = deleting ? 'Delete ' + employee.name + '?' : '';
    for (const key of ['name','department']) { const input = el('editor').elements.namedItem(key); input.value = employee?.[key] || ''; input.disabled = deleting; }
    el('error').textContent = ''; el('modal').showModal();
}
function render(employees) {
    el('rows').replaceChildren(); el('empty').hidden = employees.length !== 0;
    for (const employee of employees) {
        const row = el('rows').insertRow(); for (const key of ['id','name','department']) row.insertCell().textContent = employee[key];
        const controls = row.insertCell(); for (const mode of ['Edit','Delete']) { const button = document.createElement('button'); button.textContent = mode; if (mode === 'Delete') button.className = 'danger'; button.onclick = () => edit(mode, employee); controls.append(button); }
    }
}
el('signin').onsubmit = async event => {
    event.preventDefault(); const form = event.target; const submit = form.querySelector('button'); submit.disabled = true;
    try { const values = new FormData(form); auth = 'Basic ' + btoa(values.get('username') + ':' + values.get('password')); render(await request('/employees')); form.reset(); el('login').hidden = true; el('directory').hidden = el('logout').hidden = false; el('notice').textContent = ''; }
    catch (err) { auth = ''; el('notice').textContent = err.message; } finally { submit.disabled = false; }
};
el('add').onclick = () => edit('Add'); el('logout').onclick = signOut; el('cancel').onclick = () => el('modal').close();
el('editor').onsubmit = async event => {
    event.preventDefault(); el('save').disabled = el('cancel').disabled = true;
    try { const deleting = action === 'Delete'; const data = Object.fromEntries(new FormData(event.target));
        if (!deleting && (!data.name.trim() || !data.department.trim())) throw Error('Enter a name and department.');
        await request(current ? '/employees/' + current.id : '/employees', deleting ? 'DELETE' : current ? 'PUT' : 'POST', deleting ? undefined : data);
        el('modal').close(); render(await request('/employees')); el('notice').textContent = '';
    } catch (err) { el(el('modal').open ? 'error' : 'notice').textContent = err.message; }
    finally { el('save').disabled = el('cancel').disabled = false; }
};
el('modal').oncancel = event => { if (el('save').disabled) event.preventDefault(); };
</script></body></html>'''