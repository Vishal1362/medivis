"""MediTrack. All schedule times use India Standard Time."""
import os, sqlite3, secrets, re
from pathlib import Path
from datetime import datetime, timedelta, timezone, date
from flask import Flask, request, session, redirect, render_template, flash, abort, g, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
root = Path(os.getenv('DATA_DIR',app.instance_path))
root.mkdir(parents=True, exist_ok=True)
key = root/'session.key'
if not key.exists():
    key.write_text(secrets.token_hex(32))
app.config.update(SECRET_KEY=key.read_text(),SESSION_COOKIE_SAMESITE='Lax',
    SESSION_COOKIE_SECURE=os.getenv('HTTPS_ONLY')=='1',MAX_CONTENT_LENGTH=32768,
    PERMANENT_SESSION_LIFETIME=timedelta(hours=12))
IST = timezone(timedelta(hours=5,minutes=30))
fields = [('water','Water','ml',20000),('sleep','Sleep','hours',24),('steps','Steps','steps',200000),
          ('weight','Weight','kg',1000),('pulse','Pulse','bpm',400),('sys','Systolic','mmHg',500),('dia','Diastolic','mmHg',500)]

def connect():
    db=sqlite3.connect(root/'meditrack.db',timeout=10)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    return db

def initialize():
    db=connect()
    db.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT,email TEXT UNIQUE,password TEXT);
    CREATE TABLE IF NOT EXISTS meds(id INTEGER PRIMARY KEY AUTOINCREMENT,uid INTEGER REFERENCES users ON DELETE CASCADE,
       name TEXT,dose TEXT,clock TEXT,start TEXT,finish TEXT,archived INTEGER DEFAULT 0);
    CREATE INDEX IF NOT EXISTS owner ON meds(uid,start);
    CREATE TABLE IF NOT EXISTS logs(mid INTEGER REFERENCES meds ON DELETE CASCADE,day TEXT,state TEXT,PRIMARY KEY(mid,day));
    CREATE TABLE IF NOT EXISTS health(uid INTEGER REFERENCES users ON DELETE CASCADE,day TEXT,
       water REAL,sleep REAL,steps INTEGER,weight REAL,pulse INTEGER,sys INTEGER,dia INTEGER,PRIMARY KEY(uid,day));
    """)
    db.close()
initialize()

def sql(q,*args):
    return g.db.execute(q,args)

@app.before_request
def setup():
    g.db=connect()
    g.now=datetime.now(IST)
    g.today=g.now.date().isoformat()
    g.uid=session.get('uid')
    g.user=sql('SELECT name,email FROM users WHERE id=?',g.uid).fetchone()
    if request.method=='POST' and (not session.get('token') or request.form.get('token')!=session['token']):
        abort(400,'Session changed. Reload the page and try again.')
    session.setdefault('token',secrets.token_hex(24))
    if not g.user and request.endpoint not in ('auth','static','status'):
        return redirect('/login')

@app.teardown_request
def close(error):
    if 'db' in g: g.db.close()

@app.after_request
def headers(r):
    r.headers['Cache-Control']='no-store'
    r.headers['Content-Security-Policy']="default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; form-action 'self'; base-uri 'none'"
    r.headers['X-Content-Type-Options']='nosniff'
    r.headers['Referrer-Policy']='no-referrer'
    return r

@app.get('/ready')
def status():
    sql('SELECT id FROM users LIMIT 1')
    return 'OK'

@app.route('/login',methods=['GET','POST'])
@app.route('/register',methods=['GET','POST'])
def auth():
    if g.user: return redirect('/')
    signup=request.path=='/register'
    if request.method=='POST':
        f=request.form
        email=f['email'].strip().lower()
        pw=f['password']
        if signup:
            name=f['name'].strip()
            if not 1<=len(name)<=40 or not 8<=len(pw)<=128 or len(email)>200 or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email):
                flash('Enter a name, valid email and an 8–128 character password.')
                return redirect('/register')
            try:
                sql('INSERT INTO users(name,email,password) VALUES(?,?,?)',name,email,generate_password_hash(pw))
                g.db.commit()
            except sqlite3.IntegrityError:
                flash('Email already registered. Please sign in.')
                return redirect('/login')
        user=sql('SELECT * FROM users WHERE email=?',email).fetchone()
        if user and check_password_hash(user['password'],pw):
            session.clear()
            session.permanent=True
            session['uid']=user['id']
            return redirect('/')
        flash('Check your email and password.')
    return render_template('page.html',signup=signup)

def schedule(day):
    return sql("""SELECT m.*,coalesce(l.state,'Pending') state FROM meds m LEFT JOIN logs l
        ON m.id=l.mid AND l.day=? WHERE uid=? AND start<=? AND finish>=? ORDER BY clock,id""",
        day,g.uid,day,day).fetchall()

@app.get('/due')
def due():
    now=g.now.strftime('%H:%M')
    return jsonify(uid=g.uid,day=g.today,clock=now,ids=[r['id'] for r in schedule(g.today)
        if r['clock']==now and r['state']=='Pending'])

@app.get('/')
@app.get('/medicines')
@app.get('/health')
@app.get('/history')
@app.get('/profile')
def view():
    page=request.path[1:] or 'today'
    day=request.args.get('day',g.today) if page in ['history','health'] else g.today
    try:
        if not '1900-01-01'<=day<=g.today or date.fromisoformat(day).isoformat()!=day: raise ValueError
    except ValueError: abort(400,'Invalid date')
    week=[(date.fromisoformat(day)-timedelta(days=i)).isoformat() for i in reversed(range(7))]
    records={r['day']:dict(r) for r in sql('SELECT * FROM health WHERE uid=? AND day BETWEEN ? AND ?',g.uid,week[0],day)}
    plans=sql('SELECT * FROM meds WHERE uid=? AND finish>=? AND archived=0 ORDER BY clock',g.uid,g.today).fetchall()
    edit=next((p for p in plans if str(p['id'])==request.args.get('edit')),None)
    return render_template('page.html',page=page,day=day,week=week,records=records,fields=fields,
        plans=plans,edit=edit,rows=schedule(day),clock=g.now.strftime('%H:%M'),title=date.fromisoformat(day).strftime('%A, %d %B'))

def valid_day(s):
    if date.fromisoformat(s).isoformat()!=s or s<'1900-01-01': raise ValueError
    return s

@app.post('/save/<action>')
def save(action):
    f=request.form
    dest='/'
    try:
        if action=='logout':
            session.clear()
            return redirect('/login')
        if action=='profile':
            name=f['name'].strip()
            if not 1<=len(name)<=40: raise ValueError
            sql('UPDATE users SET name=? WHERE id=?',name,g.uid)
            dest='/profile'
        elif action=='health':
            day=valid_day(f['day'])
            if day>g.today: raise ValueError
            values=[]
            for k,_,__,limit in fields:
                v=float(f[k]) if f.get(k) else None
                if v is not None and (not 0<=v<=limit or (k not in ['weight','sleep'] and not v.is_integer())): raise ValueError
                values.append(v)
            if (values[-1] is None)!=(values[-2] is None): raise ValueError
            if all(v is None for v in values): raise ValueError
            sql('INSERT OR REPLACE INTO health VALUES(?,?,?,?,?,?,?,?,?)',g.uid,day,*values)
            dest='/history?day='+day
        elif action=='clear':
            day=valid_day(f['day'])
            sql('DELETE FROM health WHERE uid=? AND day=?',g.uid,day)
            dest='/history?day='+day
        elif action=='log':
            day=valid_day(f['day'])
            state=f['state']
            if day>g.today or state not in ('Taken','Missed','Pending'): raise ValueError
            if not any(str(r['id'])==f['mid'] for r in schedule(day)): abort(404)
            sql('INSERT OR REPLACE INTO logs VALUES(?,?,?)',f['mid'],day,state)
            if day!=g.today or f.get('history'): dest='/history?day='+day
        elif action in ('medicine','stop'):
            dest='/medicines'
            if action=='medicine':
                name,dose,t=f['name'].strip(),f['dose'].strip(),f['clock']
                start,end=valid_day(f['start']),valid_day(f['finish'] or '9999-12-31')
                if not (0<len(name)<=60 and 0<len(dose)<=100 and g.today<=start<=end and re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d',t)): raise ValueError
            if f.get('mid'):
                old=sql('SELECT * FROM meds WHERE uid=? AND id=? AND archived=0 AND finish>=?',g.uid,f['mid'],g.today).fetchone()
                if not old: abort(404)
                logged=sql("SELECT 1 FROM logs WHERE mid=? AND day=? AND state!='Pending'",old['id'],g.today).fetchone()
                cutoff=g.today if logged else (g.now.date()-timedelta(days=1)).isoformat()
                if logged and action=='medicine' and start==g.today:
                    flash('Today is already logged. Start the replacement tomorrow or later.')
                    return redirect(dest)
                sql('UPDATE meds SET archived=1,finish=? WHERE id=?',cutoff,old['id'])
                if logged and action=='stop': flash('Today’s record stays in history. Future reminders stopped.')
            elif action=='stop': abort(400)
            if action=='medicine':
                sql('INSERT INTO meds(uid,name,dose,clock,start,finish) VALUES(?,?,?,?,?,?)',g.uid,name,dose,t,start,end)
        else: abort(404)
        g.db.commit()
        flash('Changes saved.')
    except (ValueError,OverflowError):
        g.db.rollback()
        flash('Check the dates and values. Enter both blood pressure readings together.')
        dest={'medicine':'/medicines','health':'/health','profile':'/profile'}.get(action,'/')
    return redirect(dest)

@app.get('/calendar/<int:mid>')
def calendar_export(mid):
    m=sql('SELECT * FROM meds WHERE uid=? AND id=? AND archived=0 AND finish>=?',g.uid,mid,g.today).fetchone()
    if not m: abort(404)
    def utc(day):
        return datetime.fromisoformat(day+'T'+m['clock']).replace(tzinfo=IST).astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    rule='RRULE:FREQ=DAILY'
    if m['finish']!='9999-12-31': rule+=';UNTIL='+utc(m['finish'])
    lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//MediTrack//EN','BEGIN:VEVENT',
        f'UID:meditrack-{mid}@local','DTSTAMP:'+g.now.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ'),
        'DTSTART:'+utc(max(m['start'],g.today)),'DURATION:PT5M',rule,'SUMMARY:Check MediTrack',
        'BEGIN:VALARM','TRIGGER:PT0S','ACTION:DISPLAY','DESCRIPTION:Check MediTrack',
        'END:VALARM','END:VEVENT','END:VCALENDAR','']
    return app.response_class('\r\n'.join(lines),mimetype='text/calendar',headers={'Content-Disposition':f'attachment; filename=reminder-{mid}.ics'})

if __name__=='__main__':
    from waitress import serve
    host=os.getenv('BIND','127.0.0.1')
    port=int(os.getenv('PORT','5000'))
    print(f'MediTrack running at http://{host}:{port}',flush=True)
    serve(app,host=host,port=port)
