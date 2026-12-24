from unittest.mock import patch
from web import app

def test_delay_is_limited_to_home():
    with patch.object(app, 'query', return_value=[]), patch.object(app, 'RESPONSE_DELAY', 5), patch.object(app.time, 'sleep') as sleep:
        client = app.app.test_client()
        assert client.get('/').status_code == 200
        assert client.get('/healthz').status_code == 200
        assert client.get('/readyz').status_code == 200
        assert client.get('/notes').status_code == 200
        sleep.assert_called_once_with(5)

def test_note_validation():
    with patch.object(app, 'query') as db:
        client = app.app.test_client()
        response = client.post('/notes', data={'title':' ', 'body':'missing title'})
        assert response.status_code == 302 and 'missing' in response.location
        db.assert_not_called()
        client.post('/notes', data={'title':'Test', 'body':"a'b"})
        assert db.call_args.args[1] == ('Test', "a'b")

def test_submission_value():
    assert app.RESPONSE_DELAY == 0
