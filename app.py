import os
from threading import Lock
import json
from datetime import datetime, timezone
from urllib.parse import urlencode, unquote
from functools import wraps
import secrets

import requests
from bs4 import BeautifulSoup, SoupStrainer
from flask import Flask, request, jsonify, render_template

app = Flask(__name__)
PASSWORD = os.environ.get('APP_PASSWORD', '')
DB_URL = os.environ.get('TURSO_DATABASE_URL', 'libsql://urll-joeunday.aws-ap-northeast-1.turso.io')
DB_TOKEN = os.environ.get('TURSO_AUTH_TOKEN', '')
DB_ENDPOINT = DB_URL.replace('libsql://', 'https://', 1).rstrip('/') + '/v2/pipeline'
_schema_ready = False
_schema_lock = Lock()

class DatabaseError(Exception):
    pass

def query(sql, args=()):
    if not DB_TOKEN or not DB_ENDPOINT.startswith('https://'):
        raise DatabaseError('Turso configuration missing')
    try:
        res = requests.post(DB_ENDPOINT, headers={'Authorization': 'Bearer ' + DB_TOKEN}, json={'requests': [
            {'type': 'execute', 'stmt': {'sql': sql, 'args': [{'type': 'text', 'value': str(x)} for x in args], 'want_rows': True}},
            {'type': 'close'}]}, timeout=12)
        res.raise_for_status()
        result = res.json()['results'][0]
        if result['type'] != 'ok':
            raise DatabaseError('Turso SQL error')
        return [[cell.get('value') for cell in row] for row in result['response']['result']['rows']]
    except (requests.RequestException, ValueError, KeyError, TypeError, IndexError) as exc:
        raise DatabaseError('Turso request failed') from exc

def db(sql, args=()):
    global _schema_ready
    if not _schema_ready:
        with _schema_lock:
            if not _schema_ready:
                query('CREATE TABLE IF NOT EXISTS presets (user_id TEXT PRIMARY KEY, url TEXT NOT NULL, updated_at TEXT NOT NULL)')
                _schema_ready = True
    return query(sql, args)

@app.errorhandler(DatabaseError)
def database_error(exc):
    return jsonify(success=False, error='Turso DB 연결 또는 저장에 실패했습니다. 환경변수를 확인해주세요.'), 503

def private(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if PASSWORD:
            auth = request.authorization
            if not auth or not secrets.compare_digest(auth.password or '', PASSWORD):
                return ('Private workspace', 401, {'WWW-Authenticate': 'Basic realm="WKBL"'})
        return fn(*args, **kwargs)
    return wrapped

@app.after_request
def no_cache(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['Referrer-Policy'] = 'no-referrer'
    return response

@app.get('/')
@private
def index():
    return render_template('index.html')

@app.get('/api/presets')
@private
def presets():
    rows = db('SELECT user_id, url, updated_at FROM presets ORDER BY updated_at DESC')
    return jsonify([dict(user_id=r[0], url=r[1], updated_at=r[2]) for r in rows])

@app.post('/api/delete')
@private
def delete():
    user_id = request.form.get('user_id', '')
    db('DELETE FROM presets WHERE user_id = ?', (user_id,))
    return jsonify(success=True)

@app.post('/api/generate')
@private
def generate():
    user_id = request.form.get('user_id', '').strip()
    user_pwd = request.form.get('user_pwd', '')
    if not user_id or not user_pwd:
        return jsonify(success=False, error='아이디와 비밀번호를 입력해주세요.'), 400
    try:
        with requests.Session() as session:
            response = session.post('https://www.wkbl.or.kr/member/login/login_v2_proc.asp', data={'moveurl':'/ticket/ticketing.asp', 'user_id':user_id, 'user_pwd':user_pwd}, timeout=15)
            response.raise_for_status()
            if '비밀번호가 일치하지 않습니다' in response.text:
                return jsonify(success=False, error='비밀번호를 확인해주세요.'), 401
            response = session.get('https://www.wkbl.or.kr/ticket/ticketing.asp', timeout=15)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, 'html.parser', parse_only=SoupStrainer(class_='btn_my_reserve'))
            el = soup.select_one('.btn_my_reserve')
            obj = json.loads(el.get('data-obj') or '{}') if el else {}
            partner, member = obj.get('partnerNo'), obj.get('memberIdEnc')
            if not all(isinstance(x, str) and x for x in (partner, member)):
                return jsonify(success=False, error='예약 정보를 찾지 못했습니다. 로그인 상태를 확인해주세요.'), 400
            url = 'https://facility.ticketlink.co.kr/facility/direct/member/reserve?' + urlencode({'partnerNo':unquote(partner), 'memberIdEnc':unquote(member)})
        updated = datetime.now(timezone.utc).isoformat()
        db('INSERT INTO presets VALUES (?, ?, ?) ON CONFLICT(user_id) DO UPDATE SET url=excluded.url, updated_at=excluded.updated_at', (user_id,url,updated))
        return jsonify(success=True, user_id=user_id, url=url, updated_at=updated)
    except requests.RequestException:
        return jsonify(success=False, error='WKBL 서버 통신에 실패했습니다.'), 502
    except (ValueError, TypeError, AttributeError):
        return jsonify(success=False, error='예약 정보 해석에 실패했습니다.'), 502
    except DatabaseError:
        return jsonify(success=False, error='프리셋 저장에 실패했습니다.'), 500

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT', 5000)), debug=False)
