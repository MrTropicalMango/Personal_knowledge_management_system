import io, unittest
from unittest.mock import Mock, patch
from urllib.error import HTTPError
from pkm_instapaper import request_me, keychain_token, ConnectorError, NoRedirect
class Tests(unittest.TestCase):
    def opener(self, body):
        op=Mock(); op.open.return_value=io.BytesIO(body); return op
    def test_success(self):
        op=self.opener(b'{"id":42,"username":"test","premium":true}')
        self.assertTrue(request_me('fake',op)['premium'])
        req=op.open.call_args.args[0]
        self.assertEqual(req.get_method(),'GET')
        self.assertEqual(req.get_header('Authorization'),'Bearer fake')
        self.assertTrue(req.full_url.endswith('/api/2/me'))
    def test_invalid_token(self):
        with self.assertRaises(ConnectorError): request_me('')
    def test_http(self):
        for code in (401,403,429,500):
            op=Mock(); op.open.side_effect=HTTPError('',code,'',{},None)
            with self.assertRaisesRegex(ConnectorError,str(code)): request_me('fake',op)
    def test_bad_json(self):
        with self.assertRaises(ConnectorError): request_me('fake',self.opener(b'bad'))
    def test_bad_schema(self):
        with self.assertRaises(ConnectorError): request_me('fake',self.opener(b'{}'))
    def test_no_redirect(self):
        self.assertIsNone(NoRedirect().redirect_request(None,None,302,'',{},'https://other.example'))
    @patch('pkm_instapaper.subprocess.run')
    def test_keychain(self,run):
        run.return_value=Mock(returncode=0,stdout='fake\n'); self.assertEqual(keychain_token(),'fake')
        run.return_value=Mock(returncode=1); self.assertRaises(ConnectorError,keychain_token)
