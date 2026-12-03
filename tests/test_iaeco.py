import re,time
from datetime import datetime,timedelta,timezone
from pathlib import Path
from bs4 import BeautifulSoup
import pytest
from fastapi.testclient import TestClient
from iaeco.app import Settings,create_app
from iaeco.db import iso_now
from iaeco.security import encrypt_totp,hash_password,totp_code,hash_token

SECRET='iaeco-test-secret-that-has-at-least-forty-characters-123456'
TOTP='JBSWY3DPEHPK3PXPJBSWY3DPEHPK3PXP'
@pytest.fixture
def portal(tmp_path):
    app=create_app(Settings(db_path=str(tmp_path/'db.sqlite3'),secret=SECRET,site_url='http://testserver',secure=False,allowed_hosts=['testserver']))
    with TestClient(app) as client:yield client,app.state.store

def csrf(c,url):
    r=c.get(url)
    assert r.status_code==200, (url,r.status_code,r.text[:200])
    inp=BeautifulSoup(r.text,'html.parser').find('input',{'name':'csrf'})
    assert inp,url
    return inp['value']

def add_member(store,name,email,role='member',status='active',totp=False):
    with store.tx(write=True) as db:
        return db.execute('INSERT INTO members(name,email,password_hash,role,status,created_at,totp_secret) VALUES (?,?,?,?,?,?,?)',
            (name,email,hash_password('password-safe-123'),role,status,iso_now(),encrypt_totp(TOTP,SECRET) if totp else None)).lastrowid

def login(c,email,totp=False):
    token=csrf(c,'/login')
    otp=totp_code(TOTP,int(time.time()//30)) if totp else ''
    return c.post('/login',data=dict(csrf=token,email=email,password='password-safe-123',otp=otp),follow_redirects=False)

def logout(c):
    token=csrf(c,'/dashboard');return c.post('/logout',data={'csrf':token},follow_redirects=False)

def make_opp(c):
    token=csrf(c,'/opportunities/new')
    r=c.post('/opportunities/new',data=dict(csrf=token,title='Open-source software partnership',kind='technology',region='European Union / remote',summary='Accessible software product for digital workplaces',detail='Seeking a collaboration partner to develop an accessible software platform for neurodiverse professionals.'))
    assert r.status_code==200,r.text[:600]

def test_public_website_pages_and_disclaimer(portal):
    c,db=portal
    for url in ['/','/about','/programmes','/network','/opportunities','/join','/login','/elections','/decisions','/verify-vote','/journal','/contact','/security','/charter','/privacy']:
        r=c.get(url)
        assert r.status_code==200,url
        assert 'International Autism Economic Cooperation Organisation' in r.text,url
        assert 'IAECO' in r.text
        assert 'script-src \'self\'' in r.headers['content-security-policy']
    assert 'tescilsiz' in c.get('/about').text

def test_membership_waits_for_approval_and_never_exposes_email(portal):
    c,db=portal
    token=csrf(c,'/join')
    resp=c.post('/join',data=dict(csrf=token,name='New member',email='new@example.org',password='correct-good-password-123',consent='yes'))
    assert resp.status_code==200
    assert db.one('SELECT status FROM members WHERE email=?',('new@example.org',))['status']=='pending'
    assert 'new@example.org' not in c.get('/network').text
    assert 'Üye girişi' in c.get('/opportunities/new').text

def test_opportunity_publication_and_private_interest(portal):
    c,db=portal
    founder=add_member(db,'Business Founder','founder@example.org')
    partner=add_member(db,'Partner','partner@example.org')
    admin=add_member(db,'Moderator','mod@example.org',role='moderator',totp=True)
    assert login(c,'founder@example.org').status_code==303
    make_opp(c)
    item=db.one('SELECT * FROM opportunities')
    assert item['state']=='pending'
    assert 'Open-source software partnership' not in c.get('/opportunities').text
    assert c.get(f'/opportunities/{item["id"]}').status_code==200  # author preview
    assert logout(c).status_code==303
    # Unauthorized anonymous and member cannot preview unpublished opp.
    assert c.get(f'/opportunities/{item["id"]}').status_code==404
    assert login(c,'mod@example.org',totp=True).status_code==303
    token=csrf(c,'/admin/opportunities')
    resp=c.post(f'/admin/opportunities/{item["id"]}/status',data=dict(csrf=token,state='published'),follow_redirects=False)
    assert resp.status_code==303
    assert 'Open-source software partnership' in c.get('/opportunities').text
    assert logout(c).status_code==303
    assert login(c,'partner@example.org').status_code==303
    token=csrf(c,f'/opportunities/{item["id"]}')
    r=c.post(f'/opportunities/{item["id"]}/interest',data=dict(csrf=token,message='We can partner on accessible Python development.'))
    assert r.status_code==200
    assert db.one('SELECT COUNT(*) n FROM expressions_of_interest')['n']==1
    duplicate=c.post(f'/opportunities/{item["id"]}/interest',data=dict(csrf=token,message='Duplicate application'))
    assert duplicate.status_code==409
    assert 'We can partner on accessible Python development.' not in c.get('/my-cooperations').text
    assert logout(c).status_code==303
    assert login(c,'founder@example.org').status_code==303
    assert 'We can partner on accessible Python development.' in c.get('/my-cooperations').text

def test_public_profile_opt_in_and_opt_out(portal):
    c,db=portal
    add_member(db,'Person','member@example.org')
    assert login(c,'member@example.org').status_code==303
    token=csrf(c,'/network/profile')
    data=dict(csrf=token,display_name='Visible Expertise',country='Norway',expertise='Security research',biography='Accessible technology cooperation',public='yes')
    assert c.post('/network/profile',data=data,follow_redirects=False).status_code==303
    assert 'Visible Expertise' in c.get('/network').text
    assert 'member@example.org' not in c.get('/network').text
    data.pop('public')
    assert c.post('/network/profile',data=data,follow_redirects=False).status_code==303
    assert 'Visible Expertise' not in c.get('/network').text

def test_csrf_origin_authz_and_xss(portal):
    c,db=portal
    assert c.post('/opportunities/new',data={'csrf':'invalid'}).status_code==403
    add_member(db,'Member','member@example.org')
    assert login(c,'member@example.org').status_code==303
    assert c.get('/admin/opportunities').status_code==403
    assert c.get('/admin').status_code==403
    token=csrf(c,'/opportunities/new')
    resp=c.post('/opportunities/new',data=dict(csrf=token,title='<img src=x onerror=alert(1)>',kind='technology',region='UK',summary='Testing escaping',detail='<script>alert(1)</script>'))
    assert resp.status_code==200
    page=c.get('/my-cooperations').text
    assert '<img src=x onerror=alert(1)>' not in page
    assert '&lt;img src=x onerror=alert(1)&gt;' in page
    assert c.post('/opportunities/new',data=dict(csrf=token,title='CSRF test',kind='research',region='Germany',summary='abc',detail='def'),headers={'Origin':'https://attacker.example'}).status_code==403

def test_moderator_totp_enforced(portal):
    c,db=portal
    add_member(db,'Admin','admin@example.org',role='admin',totp=True)
    assert login(c,'admin@example.org').status_code==403
    assert login(c,'admin@example.org',totp=True).status_code==303
    assert c.get('/admin/opportunities').status_code==200

def test_application_cannot_self_apply(portal):
    c,db=portal
    member=add_member(db,'Founder','founder@example.org')
    with db.tx(write=True) as cn:
        opp=cn.execute('INSERT INTO opportunities(author_id,title,kind,region,summary,detail,state,created_at,published_at) VALUES (?,?,?,?,?,?,?,?,?)',
                       (member,'Our project','venture','Global','A project','An open cooperation idea','published',iso_now(),iso_now())).lastrowid
    assert login(c,'founder@example.org').status_code==303
    token=csrf(c,'/dashboard')
    assert c.post(f'/opportunities/{opp}/interest',data=dict(csrf=token,message='Self interest')).status_code==400

def test_outsider_cannot_modify_opportunity_or_view_private_messages(portal):
    c,db=portal
    person=add_member(db,'Author','writer@example.org')
    add_member(db,'Another member','member@example.org')
    with db.tx(write=True) as cn:
        opp=cn.execute('INSERT INTO opportunities(author_id,title,kind,region,summary,detail,state,created_at,published_at) VALUES (?,?,?,?,?,?,?,?,?)',
                       (person,'Business idea','trade','EU','Startup idea','Looking for partner','published',iso_now(),iso_now())).lastrowid
    assert login(c,'member@example.org').status_code==303
    token=csrf(c,f'/opportunities/{opp}')
    assert c.post(f'/admin/opportunities/{opp}/status',data=dict(csrf=token,state='archived')).status_code==403
    assert c.post(f'/opportunities/{opp}/interest',data=dict(csrf=token,message='confidential cooperation message')).status_code==200
    assert 'confidential cooperation message' not in c.get('/opportunities').text
    assert 'confidential cooperation message' not in c.get(f'/opportunities/{opp}').text
    assert 'confidential cooperation message' not in c.get('/network').text

def test_election_decision_integration(portal):
    c,db=portal
    admin=add_member(db,'Admin','admin@example.org',role='admin',totp=True)
    user=add_member(db,'Voter','voter@example.org')
    assert login(c,'admin@example.org',totp=True).status_code==303
    start=(datetime.now(timezone.utc)-timedelta(minutes=5)).strftime('%Y-%m-%dT%H:%M')
    end=(datetime.now(timezone.utc)+timedelta(hours=2)).strftime('%Y-%m-%dT%H:%M')
    token=csrf(c,'/admin/polls/new')
    r=c.post('/admin/polls/new',data=dict(csrf=token,kind='decision',title='Digital inclusion strategy',details='Proposal for inclusive access',opens_at=start,closes_at=end,quorum='1'),follow_redirects=False)
    assert r.status_code==303
    pollid=int(r.headers['location'].split('/')[-1])
    token=csrf(c,f'/admin/polls/{pollid}')
    assert c.post(f'/admin/polls/{pollid}/publish',data={'csrf':token},follow_redirects=False).status_code==303
    assert logout(c).status_code==303
    assert login(c,'voter@example.org').status_code==303
    options=db.all('SELECT * FROM poll_options WHERE poll_id=?',(pollid,))
    yes=next(o['id'] for o in options if o['label']=='Kabul')
    token=csrf(c,f'/decisions/{pollid}')
    r=c.post(f'/decisions/{pollid}/vote',data={'csrf':token,'option_id':yes})
    assert r.status_code==200
    assert db.one('SELECT COUNT(*) n FROM ballot_box')['n']==1
    assert c.post(f'/decisions/{pollid}/vote',data={'csrf':token,'option_id':yes}).status_code==409
    assert 'Oylama sonuçları' not in c.get(f'/decisions/{pollid}').text
    with db.tx(write=True) as cn:cn.execute('UPDATE poll SET closes_at=? WHERE id=?',((datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat(timespec='seconds'),pollid))
    assert 'Oylama sonuçları' in c.get(f'/decisions/{pollid}').text

def test_blog_contact_and_membership_security(portal):
    c,db=portal
    add_member(db,'Editor','editor@example.org',role='moderator',totp=True)
    assert login(c,'editor@example.org',totp=True).status_code==303
    token=csrf(c,'/admin/posts/new')
    assert c.post('/admin/posts/new',data=dict(csrf=token,title='Economic inclusion insights',summary='Report of a working concept',body='<script>alert(1)</script>',state='published'),follow_redirects=False).status_code==303
    slug=db.one('SELECT slug FROM articles')['slug']
    assert '<script>alert(1)</script>' not in c.get('/journal/'+slug).text
    assert '&lt;script&gt;alert(1)&lt;/script&gt;' in c.get('/journal/'+slug).text
    assert logout(c).status_code==303
    token=csrf(c,'/contact')
    assert c.post('/contact',data=dict(csrf=token,name='Contact',email='person@example.org',subject='Collaboration',message='Hello')) .status_code==200
    assert db.one('SELECT COUNT(*) n FROM inquiries')['n']==1


def test_versioned_totp_encryption():
    import base64
    import hashlib
    from cryptography.fernet import Fernet
    from iaeco.security import encrypt_totp, decrypt_totp
    secret='JBSWY3DPEHPK3PXP'
    key='test-only-application-secret'
    first=encrypt_totp(secret,key)
    second=encrypt_totp(secret,key)
    assert first.startswith('v2:')
    assert first!=second
    assert decrypt_totp(first,key)==secret
    assert decrypt_totp(first,'wrong-key') is None
    raw=bytearray(base64.urlsafe_b64decode(first[3:]))
    raw[-1]^=1
    assert decrypt_totp('v2:'+base64.urlsafe_b64encode(raw).decode(),key) is None
    assert decrypt_totp('v2:invalid',key) is None
    legacy=Fernet(base64.urlsafe_b64encode(hashlib.sha256(key.encode()).digest())).encrypt(secret.encode()).decode()
    assert decrypt_totp(legacy,key)==secret


def test_totp_storage_migration():
    import sqlite3
    import base64
    import hashlib
    from cryptography.fernet import Fernet
    from iaeco.security import encrypt_totp, decrypt_totp, migrate_totp_storage
    key='test-only-application-secret'
    secret='JBSWY3DPEHPK3PXP'
    legacy=Fernet(base64.urlsafe_b64encode(hashlib.sha256(key.encode()).digest())).encrypt(secret.encode()).decode()
    db=sqlite3.connect(':memory:')
    try:
        db.execute('CREATE TABLE members(id INTEGER PRIMARY KEY,totp_secret TEXT,last_totp_step INTEGER)')
        db.executemany('INSERT INTO members VALUES (?,?,?)',[(1,legacy,17),(2,'invalid',18),(3,encrypt_totp(secret,key),19)])
        with pytest.raises(ValueError):
            migrate_totp_storage(db,key)
        assert db.execute('SELECT totp_secret FROM members WHERE id=1').fetchone()[0]==legacy
        db.execute('DELETE FROM members WHERE id=2')
        assert migrate_totp_storage(db,key)==1
        assert migrate_totp_storage(db,key)==0
        value,step=db.execute('SELECT totp_secret,last_totp_step FROM members WHERE id=1').fetchone()
        assert value.startswith('v2:') and decrypt_totp(value,key)==secret and step==17
    finally:
        db.close()


def test_totp_key_rotation():
    import sqlite3
    import base64
    import hashlib
    from cryptography.fernet import Fernet
    from iaeco.security import encrypt_totp, decrypt_totp, rotate_totp_storage
    old='fixture-old-secret'
    new='fixture-new-secret-'+('x'*48)
    secret='JBSWY3DPEHPK3PXP'
    legacy=Fernet(base64.urlsafe_b64encode(hashlib.sha256(old.encode()).digest())).encrypt(secret.encode()).decode()
    current=encrypt_totp(secret,old)
    db=sqlite3.connect(':memory:')
    try:
        db.execute('CREATE TABLE members(id INTEGER PRIMARY KEY,totp_secret TEXT,last_totp_step INTEGER)')
        db.execute('CREATE TABLE sessions(token TEXT)')
        db.executemany('INSERT INTO members VALUES (?,?,?)',[(1,legacy,12),(2,current,13),(3,'bad',14)])
        db.execute("INSERT INTO sessions VALUES ('test')")
        with pytest.raises(ValueError):
            rotate_totp_storage(db,old,new)
        assert db.execute('SELECT totp_secret FROM members WHERE id=1').fetchone()[0]==legacy
        assert db.execute('SELECT count(*) FROM sessions').fetchone()[0]==1
        db.execute('DELETE FROM members WHERE id=3')
        assert rotate_totp_storage(db,old,new)==2
        for cipher,step in db.execute('SELECT totp_secret,last_totp_step FROM members ORDER BY id'):
            assert decrypt_totp(cipher,new)==secret
            assert decrypt_totp(cipher,old) is None
            assert step in (12,13)
        assert db.execute('SELECT count(*) FROM sessions').fetchone()[0]==0
    finally:
        db.close()
