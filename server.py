#!/usr/bin/env python3
"""Ewidencja sali robotycznej — serwer HTTP + SQLite, tylko biblioteka standardowa."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from pathlib import Path
import json, sqlite3, threading

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "ewidencja.db"  # osobny plik bazy danych w tym samym folderze co server.py
LOCK = threading.RLock()

HTML = r"""<!doctype html>
<html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>RoboStock — Ewidencja sali robotycznej</title>
<style>
:root{font-family:system-ui,Arial,sans-serif;color:#172033;background:#f3f5f9}
*{box-sizing:border-box}body{margin:0}.wrap{max-width:980px;margin:36px auto;padding:0 18px}
header{margin-bottom:22px}h1{margin:0 0 6px;font-size:30px}p{color:#647084}
nav{display:flex;gap:8px;margin:18px 0}button,.tab{border:0;border-radius:9px;padding:10px 15px;background:#e2e7f0;color:#182238;font-weight:650;cursor:pointer}
.tab.active,button.primary{background:#2858c5;color:white}button.danger{background:#fee8e8;color:#a21c1c}
.panel,.card{background:white;border:1px solid #e3e7ef;border-radius:14px;padding:18px;margin:12px 0;box-shadow:0 3px 12px #17203308}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:12px}
label{display:block;font-size:13px;font-weight:650;margin-bottom:5px;color:#46536a}
input,select,textarea{width:100%;padding:11px;border:1px solid #ccd3df;border-radius:9px;font:inherit;background:white}
textarea{min-height:92px;resize:vertical}.field{margin-bottom:12px}
.row{display:flex;gap:9px;align-items:end;flex-wrap:wrap}.row .field{flex:1;min-width:160px}
.item{display:flex;justify-content:space-between;gap:15px;align-items:center;padding:13px 0;border-bottom:1px solid #edf0f5}
.item:last-child{border:0}.muted{color:#6b7588;font-size:13px}.hidden{display:none}
.actions{display:flex;gap:7px;flex-wrap:wrap}.pill{background:#edf2ff;color:#2858c5;padding:4px 8px;border-radius:20px;font-size:12px}
.notice{padding:10px 12px;border-radius:9px;background:#fff6dc;color:#795500;margin:10px 0}
.modal-backdrop{position:fixed;inset:0;background:#10182799;display:flex;align-items:center;justify-content:center;padding:18px;z-index:20}
.modal-backdrop.hidden{display:none}.modal{width:min(100%,480px);background:white;border-radius:16px;padding:22px;box-shadow:0 18px 60px #0004}
.modal textarea{min-height:130px}.modal-actions{display:flex;justify-content:flex-end;gap:8px;margin-top:18px}
.modal h2{margin:0 0 7px}.modal .muted{margin:0 0 18px}.modal-actions{display:flex;justify-content:flex-end;gap:8px;margin-top:18px}
footer{text-align:center;color:#8a93a3;font-size:12px;margin:32px 0 18px}
@media(max-width:600px){.item{align-items:flex-start;flex-direction:column}.wrap{margin:22px auto}}
</style></head><body><main class="wrap">
<header><h1>RoboStock</h1><p class="muted" style="margin:0">Ewidencja sali robotycznej</p><p>Prosta ewidencja rzeczy pobieranych do projektów.</p></header>
<nav><button class="tab active" data-tab="things">Lista rzeczy</button><button class="tab" data-tab="add">Dodaj rzecz</button><button class="tab" data-tab="projects">Projekty</button></nav>
<section id="things">
<div class="panel"><div class="row"><div class="field"><label for="search">Szukaj rzeczy</label><input id="search" placeholder="Wpisz nazwę lub miejsce"></div></div><div id="items"></div></div>
</section>
<section id="add" class="hidden">
<div class="panel"><h2>Dodaj rzecz do ewidencji</h2><form id="itemForm"><div class="grid">
<div class="field"><label for="itemName">Nazwa</label><input id="itemName" required maxlength="100" placeholder="np. Arduino Uno"></div>
<div class="field"><label for="itemQty">Ilość</label><input id="itemQty" type="number" min="1" max="100000" value="1" required></div>
<div class="field"><label for="itemPlace">Miejsce</label><input id="itemPlace" maxlength="100" placeholder="np. szafka A"></div>
</div><button class="primary">Dodaj rzecz</button></form></div>
</section>
<section id="projects" class="hidden">
<div class="panel"><h2>Utwórz projekt</h2><form id="projectForm">
<div class="field"><label for="projectName">Nazwa projektu</label><input id="projectName" required maxlength="120" placeholder="np. Robot line follower"></div>
<div class="field"><label for="members">Imię i nazwisko osób (każda osoba w osobnej linii)</label><textarea id="members" required placeholder="Jan Kowalski&#10;Anna Nowak"></textarea></div>
<button class="primary">Utwórz projekt</button></form></div>
<div id="projectsList"></div>
</section>
<div id="takeModal" class="modal-backdrop hidden" role="dialog" aria-modal="true" aria-labelledby="takeTitle">
<div class="modal"><h2 id="takeTitle">Pobierz rzecz</h2><p id="takeSubtitle" class="muted"></p>
<form id="takeForm">
<div class="field"><label for="takeProject">Projekt</label><select id="takeProject" required></select></div>
<div class="field"><label for="takePerson">Osoba</label><select id="takePerson" required></select></div>
<div class="field"><label for="takeQuantity">Ilość</label><input id="takeQuantity" type="number" min="1" value="1" required></div>
<div class="modal-actions"><button type="button" id="cancelTake">Anuluj</button><button class="primary" type="submit">Potwierdź pobranie</button></div>
</form></div></div>
<div id="returnModal" class="modal-backdrop hidden" role="dialog" aria-modal="true"><div class="modal"><h2>Zwrot rzeczy</h2><p id="returnSubtitle" class="muted"></p><form id="returnForm"><div class="field"><label for="returnQty">Ilość do zwrotu</label><input id="returnQty" type="number" min="1" value="1" required></div><div class="modal-actions"><button type="button" id="cancelReturn">Anuluj</button><button class="primary" type="submit">Potwierdź zwrot</button></div></form></div></div>
<div id="editProjectModal" class="modal-backdrop hidden" role="dialog" aria-modal="true"><div class="modal"><h2>Edytuj projekt</h2><form id="editProjectForm"><div class="field"><label for="editProjectName">Nazwa projektu</label><input id="editProjectName" required maxlength="120"></div><div class="field"><label for="editProjectMembers">Osoby — każda w osobnej linii</label><textarea id="editProjectMembers" required placeholder="Jan Kowalski&#10;Krzysiek Kowalski"></textarea><div class="muted">Każdy wiersz to osobna osoba. Możesz też rozdzielać osoby średnikiem.</div></div><div class="modal-actions"><button type="button" id="cancelEditProject">Anuluj</button><button class="primary" type="submit">Zapisz zmiany</button></div></form></div></div>
<div id="messageModal" class="modal-backdrop hidden" role="dialog" aria-modal="true"><div class="modal"><h2>Informacja</h2><p id="messageText"></p><div class="modal-actions"><button class="primary" id="closeMessage">OK</button></div></div></div>
<footer>RoboStock · made by bosswvw</footer></main>
<script>
const $=s=>document.querySelector(s);
let data={items:[],projects:[]};
async function api(path,method='GET',body){const r=await fetch('/api'+path,{method,headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined});const d=await r.json();if(!r.ok)throw Error(d.error||'Błąd serwera');return d}
function esc(s){return String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function notify(e){showMessage(e.message||String(e))}
async function refresh(){data=await api('/data');renderItems();renderProjects()}
function renderItems(){const q=$('#search').value.toLowerCase();const found=data.items.filter(x=>(x.name+' '+x.place).toLowerCase().includes(q));
$('#items').innerHTML=found.length?found.map(x=>`<div class="item"><div><b>${esc(x.name)}</b><div class="muted">${esc(x.place||'Bez przypisanego miejsca')} · dostępne: <b>${x.available}</b> / ${x.quantity}</div></div><div class="actions"><button class="primary" onclick="openTake(${x.id})" ${x.available<1?'disabled':''}>Weź</button></div></div>`).join(''):'<p class="muted">Brak rzeczy na liście.</p>'}
function renderProjects(){$('#projectsList').innerHTML=data.projects.length?data.projects.map(p=>`<div class="card"><div class="row" style="justify-content:space-between"><div><h3>${esc(p.name)}</h3><div class="muted">Osoby: ${p.members.map(esc).join(', ')}</div></div><button onclick="openEditProject(${p.id})">Edytuj projekt</button></div><h4>Pobrane rzeczy</h4>${p.loans.length?p.loans.map(l=>`<div class="item"><div><b>${esc(l.item_name)}</b><div class="muted">${esc(l.person)} · ${l.quantity} szt.</div></div><button onclick="openReturn(${l.id})">Zwróć</button></div>`).join(''):'<p class="muted">Jeszcze nic nie pobrano.</p>'}</div>`).join(''):'<p class="muted">Nie ma jeszcze projektów.</p>'}
let selectedItemId=null;
function openTake(id){
 const item=data.items.find(x=>x.id===id);
 if(!item)return;
 if(!data.projects.length){showMessage('Najpierw utwórz projekt w zakładce Projekty.');return}
 selectedItemId=id;
 $('#takeSubtitle').textContent=`${item.name} — dostępne: ${item.available} szt.`;
 $('#takeQuantity').max=item.available;
 $('#takeQuantity').value=1;
 $('#takeProject').innerHTML=data.projects.map(p=>`<option value="${p.id}">${esc(p.name)}</option>`).join('');
 updateTakePeople();
 $('#takeModal').classList.remove('hidden');
}
function closeTake(){$('#takeModal').classList.add('hidden');selectedItemId=null}
function updateTakePeople(){
 const project=data.projects.find(p=>p.id===Number($('#takeProject').value));
 $('#takePerson').innerHTML=project?project.members.map(m=>`<option value="${esc(m)}">${esc(m)}</option>`).join(''):'';
}
$('#takeProject').addEventListener('change',updateTakePeople);
$('#cancelTake').addEventListener('click',closeTake);
$('#takeModal').addEventListener('click',e=>{if(e.target===$('#takeModal'))closeTake()});
$('#takeForm').addEventListener('submit',async e=>{
 e.preventDefault();
 const qty=Number($('#takeQuantity').value);
 const person=$('#takePerson').value;
 try{
  await api('/take','POST',{item_id:selectedItemId,project_id:Number($('#takeProject').value),person,quantity:qty});
  closeTake();await refresh();showMessage('Zapisano pobranie.');
 }catch(err){notify(err)}
});
let selectedLoanId=null;
function openReturn(id){const project=data.projects.find(p=>p.loans.some(l=>l.id===id));const loan=project.loans.find(l=>l.id===id);selectedLoanId=id;$('#returnSubtitle').textContent=`${loan.item_name} — ${loan.person}; do zwrotu: ${loan.quantity} szt.`;$('#returnQty').max=loan.quantity;$('#returnQty').value=loan.quantity;$('#returnModal').classList.remove('hidden')}
function closeReturn(){$('#returnModal').classList.add('hidden');selectedLoanId=null}
$('#cancelReturn').addEventListener('click',closeReturn);
$('#returnForm').addEventListener('submit',async e=>{e.preventDefault();try{await api('/return','POST',{loan_id:selectedLoanId,quantity:Number($('#returnQty').value)});closeReturn();await refresh();showMessage('Zapisano zwrot.')}catch(err){notify(err)}});
let editingProjectId=null;
function openEditProject(id){const p=data.projects.find(x=>x.id===id);if(!p)return;editingProjectId=id;$('#editProjectName').value=p.name;$('#editProjectMembers').value=p.members.join('\n');$('#editProjectModal').classList.remove('hidden')}
function closeEditProject(){$('#editProjectModal').classList.add('hidden');editingProjectId=null}
$('#cancelEditProject').addEventListener('click',closeEditProject);
$('#editProjectForm').addEventListener('submit',async e=>{e.preventDefault();try{await api('/projects/update','POST',{project_id:editingProjectId,name:$('#editProjectName').value.trim(),members:$('#editProjectMembers').value.split(/\r?\n|;|,/).map(x=>x.trim()).filter(Boolean)});closeEditProject();await refresh();showMessage('Zapisano zmiany projektu.')}catch(err){notify(err)}});
function showMessage(message){$('#messageText').textContent=message;$('#messageModal').classList.remove('hidden')}
function closeMessage(){$('#messageModal').classList.add('hidden')}
$('#closeMessage').addEventListener('click',closeMessage);
$('#itemForm').addEventListener('submit',async e=>{e.preventDefault();try{await api('/items','POST',{name:$('#itemName').value.trim(),quantity:Number($('#itemQty').value),place:$('#itemPlace').value.trim()});e.target.reset();$('#itemQty').value=1;await refresh()}catch(x){notify(x)}});
$('#projectForm').addEventListener('submit',async e=>{e.preventDefault();try{await api('/projects','POST',{name:$('#projectName').value.trim(),members:$('#members').value.split(/\r?\n|;|,/).map(x=>x.trim()).filter(Boolean)});e.target.reset();await refresh()}catch(x){notify(x)}});
$('#search').addEventListener('input',renderItems);
document.querySelectorAll('.tab').forEach(b=>b.onclick=()=>{document.querySelectorAll('.tab').forEach(x=>x.classList.toggle('active',x===b));['things','add','projects'].forEach(id=>$('#'+id).classList.toggle('hidden',b.dataset.tab!==id))});
refresh().catch(notify);
</script></body></html>"""

def connect():
    con = sqlite3.connect(DB_PATH, timeout=15)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    con.execute("PRAGMA busy_timeout=15000")
    return con

def init_db():
    with LOCK, connect() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS items(id INTEGER PRIMARY KEY, name TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity>0), place TEXT NOT NULL DEFAULT '');
        CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY, name TEXT NOT NULL, members TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS loans(id INTEGER PRIMARY KEY, item_id INTEGER NOT NULL REFERENCES items(id), project_id INTEGER NOT NULL REFERENCES projects(id), person TEXT NOT NULL, quantity INTEGER NOT NULL CHECK(quantity>0));
        """)

def snapshot():
    with connect() as c:
        items=[]
        for r in c.execute("SELECT i.*, i.quantity-COALESCE((SELECT SUM(quantity) FROM loans WHERE item_id=i.id),0) available FROM items i ORDER BY name"):
            items.append(dict(r))
        projects=[]
        for p in c.execute("SELECT * FROM projects ORDER BY id DESC"):
            loans=[dict(x) for x in c.execute("""SELECT l.id,l.person,l.quantity,i.name item_name FROM loans l JOIN items i ON i.id=l.item_id WHERE l.project_id=? ORDER BY l.id""",(p["id"],))]
            projects.append({"id":p["id"],"name":p["name"],"members":json.loads(p["members"]),"loans":loans})
        return {"items":items,"projects":projects}

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        raw=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status);self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Content-Length",str(len(raw)));self.send_header("Cache-Control","no-store");self.end_headers();self.wfile.write(raw)
    def body(self):
        n=int(self.headers.get("Content-Length","0"))
        if n>1000000: raise ValueError("Żądanie jest za duże.")
        return json.loads(self.rfile.read(n) or b"{}")
    def do_GET(self):
        path=urlparse(self.path).path
        if path=="/":
            raw=HTML.encode();self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8");self.send_header("Content-Length",str(len(raw)));self.end_headers();self.wfile.write(raw)
        elif path=="/api/data": self.send_json(200,snapshot())
        else:self.send_json(404,{"error":"Nie znaleziono adresu."})
    def do_POST(self):
        path=urlparse(self.path).path
        try:
            d=self.body()
            with LOCK, connect() as c:
                if path=="/api/items":
                    name=str(d.get("name","")).strip();qty=d.get("quantity");place=str(d.get("place","")).strip()
                    if not name or not isinstance(qty,int) or qty<1 or qty>100000: raise ValueError("Podaj nazwę i poprawną ilość (1–100000).")
                    c.execute("INSERT INTO items(name,quantity,place) VALUES(?,?,?)",(name,qty,place));out={"ok":True}
                elif path=="/api/projects":
                    name=str(d.get("name","")).strip();members=d.get("members")
                    if not name or not isinstance(members,list) or not members or any(not isinstance(x,str) or not x.strip() for x in members): raise ValueError("Podaj nazwę projektu i co najmniej jedną osobę.")
                    members=list(dict.fromkeys(x.strip() for x in members))
                    c.execute("INSERT INTO projects(name,members) VALUES(?,?)",(name,json.dumps(members,ensure_ascii=False)));out={"ok":True}
                elif path=="/api/projects/update":
                    project_id=int(d.get("project_id",0));name=str(d.get("name","")).strip();members=d.get("members")
                    if not name or not isinstance(members,list) or not members or any(not isinstance(x,str) or not x.strip() for x in members):
                        raise ValueError("Podaj nazwę projektu i co najmniej jedną osobę.")
                    members=list(dict.fromkeys(x.strip() for x in members))
                    existing=c.execute("SELECT id FROM projects WHERE id=?",(project_id,)).fetchone()
                    if not existing: raise ValueError("Nie znaleziono projektu.")
                    c.execute("UPDATE projects SET name=?,members=? WHERE id=?",(name,json.dumps(members,ensure_ascii=False),project_id))
                    out={"ok":True}
                elif path=="/api/take":
                    item_id=int(d.get("item_id",0));project_id=int(d.get("project_id",0));person=str(d.get("person","")).strip();qty=d.get("quantity")
                    if not isinstance(qty,int) or qty<1 or not person: raise ValueError("Podaj osobę i ilość większą od zera.")
                    item=c.execute("SELECT quantity FROM items WHERE id=?",(item_id,)).fetchone()
                    project=c.execute("SELECT members FROM projects WHERE id=?",(project_id,)).fetchone()
                    if not item or not project: raise ValueError("Nie znaleziono rzeczy lub projektu.")
                    if person not in json.loads(project["members"]): raise ValueError("Ta osoba nie należy do wybranego projektu.")
                    borrowed=c.execute("SELECT COALESCE(SUM(quantity),0) n FROM loans WHERE item_id=?",(item_id,)).fetchone()["n"]
                    available=item["quantity"]-borrowed
                    if qty>available: raise ValueError(f"Za mało sztuk. Dostępne: {available}.")
                    c.execute("INSERT INTO loans(item_id,project_id,person,quantity) VALUES(?,?,?,?)",(item_id,project_id,person,qty));out={"ok":True}
                elif path=="/api/return":
                    loan_id=int(d.get("loan_id",0));qty=d.get("quantity")
                    if not isinstance(qty,int) or qty<1: raise ValueError("Ilość zwrotu musi być większa od zera.")
                    loan=c.execute("SELECT quantity FROM loans WHERE id=?",(loan_id,)).fetchone()
                    if not loan: raise ValueError("Nie znaleziono wypożyczenia.")
                    if qty>loan["quantity"]: raise ValueError(f"Można zwrócić maksymalnie {loan['quantity']} szt.")
                    if qty==loan["quantity"]:c.execute("DELETE FROM loans WHERE id=?",(loan_id,))
                    else:c.execute("UPDATE loans SET quantity=quantity-? WHERE id=?",(qty,loan_id))
                    out={"ok":True}
                else: self.send_json(404,{"error":"Nie znaleziono adresu."});return
            self.send_json(200,out)
        except (ValueError,TypeError,json.JSONDecodeError,sqlite3.IntegrityError) as e:self.send_json(400,{"error":str(e)})
        except Exception:self.send_json(500,{"error":"Wystąpił błąd serwera."})
    def log_message(self,fmt,*args): print("%s - %s"%(self.address_string(),fmt%args))

def main():
    init_db()
    server=ThreadingHTTPServer(("0.0.0.0",8000),Handler)
    print("RoboStock działa: http://localhost:8000")
    print("Możesz też użyć własnej nazwy, np. http://example.local:8000")
    print("Dostęp z sieci lokalnej: http://IP_TEGO_KOMPUTERA:8000")
    try:server.serve_forever()
    except KeyboardInterrupt:print("\\nZamykanie serwera...")
    finally:server.server_close()

if __name__=="__main__":main()
