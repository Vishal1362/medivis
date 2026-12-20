import unittest, tempfile, os
from datetime import datetime,timedelta
tmp=tempfile.TemporaryDirectory()
os.environ['DATA_DIR']=tmp.name
os.environ.pop('HTTPS_ONLY',None)
from app import app,IST,connect

class TestMediTrack(unittest.TestCase):
    def post(self,url,**fields):
        with self.c.session_transaction() as s: fields['token']=s['token']
        return self.c.post(url,data=fields,follow_redirects=True)

    def signup(self,email):
        self.c=app.test_client()
        self.c.get('/register')
        r=self.post('/register',email=email,name='Test',password='test-password')
        self.assertIn(b'Daily'.upper(),r.data)

    def setUp(self):
        self.signup(self._testMethodName+'@example.org')
        now=datetime.now(IST)
        self.day=now.date().isoformat()
        self.plan=dict(clock=now.strftime('%H:%M'),name='Sample',dose='Demo',start=self.day,finish='')
        self.post('/save/medicine',**self.plan)
        self.mid=self.c.get('/due').json['ids'][0]

    def test_isolation(self):
        self.signup('other@example.org')
        self.assertNotIn(b'Sample',self.c.get('/').data)
        self.assertEqual(self.c.get('/calendar/'+str(self.mid)).status_code,404)
        self.assertEqual(self.post('/save/log',mid=self.mid,state='Taken',day=self.day).status_code,404)
        self.assertEqual(self.post('/save/stop',mid=self.mid).status_code,404)

    def test_log(self):
        for state in ['Taken','Pending','Missed']:
            self.post('/save/log',mid=self.mid,state=state,day=self.day)
            self.assertEqual(bool(self.c.get('/due').json['ids']),state=='Pending')
        self.post('/save/stop',mid=self.mid)
        self.assertIn(b'Missed',self.c.get('/history').data)
        self.assertNotIn(b'Sample',self.c.get('/medicines').data)

    def test_edit(self):
        self.plan['name']='Changed'
        r=self.post('/save/medicine',mid=self.mid,**self.plan)
        self.assertIn(b'Changed',r.data)
        self.assertNotIn(b'Sample',r.data)

    def test_health(self):
        self.post('/save/health',day=self.day,water=1377)
        self.post('/save/health',day=self.day,sleep=26)
        self.assertIn(b'1377',self.c.get('/history').data)
        self.post('/save/clear',day=self.day)
        self.assertNotIn(b'1377',self.c.get('/history').data)

    def test_calendar(self):
        r=self.c.get('/calendar/'+str(self.mid))
        self.assertIn(b'BEGIN:VALARM',r.data)
        self.assertNotIn(b'Sample',r.data)

    def test_auth(self):
        self.assertEqual(self.c.post('/save/logout').status_code,400)
        self.post('/save/logout')
        self.assertEqual(self.c.get('/health').status_code,302)
        self.assertIn(b'Check your email',self.post('/login',email='test_auth@example.org',password='bad-password').data)
        self.assertIn(b'DAILY',self.post('/login',email='test_auth@example.org',password='test-password').data)
