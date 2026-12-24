import update as u, tempfile,json
from unittest.mock import patch
from pathlib import Path
state=json.loads(u.path.read_text())
w=state[0]
assert len(w['games'])==15
assert all(not g['p'] or abs(sum(g['p'])-1)<.001 for g in w['games'])
with tempfile.TemporaryDirectory() as d:
    u.path=Path(d)/'test.json'
    u.path.write_text(json.dumps(state))
    with patch.object(u,'api',return_value=[dict(id=w['id'],name=w['name'],roundCloseDate=w['close'],isPublished=True)]),patch.object(u,'matches',return_value=[dict(g,result='X') for g in w['games']]),patch.object(u,'datetime') as clock,patch.object(u,'model',side_effect=AssertionError):
        from datetime import datetime
        clock.fromisoformat=datetime.fromisoformat
        clock.now.return_value=datetime.fromisoformat(w['close'])
        u.update()
        new=json.loads(u.path.read_text())[0]['games']
        assert all(a['p']==b['p'] and b['result']=='X' for a,b in zip(w['games'],new))
with patch.object(u,'api',return_value=[]):
    try: u.matches(5)
    except ValueError: pass
    else: raise AssertionError
print('OK')
