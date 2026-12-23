import http.client
import threading
import unittest
from hub.access import RequestBudget
from hub.http import HubServer, HubHandler, host_allowed
from unittest.mock import patch
from hub.runtime import Fleet


class AccessTests(unittest.TestCase):
    def setUp(self):
        self.fleet = Fleet([])
        self.server = HubServer(('127.0.0.1', 0), self.fleet)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.fleet.close)
        self.addCleanup(self.thread.join)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def request(self, method='GET', path='/api/nodes', headers=None):
        connection = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=2)
        try:
            connection.request(method, path, headers=headers or {})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally: connection.close()

    def test_write_methods_never_grant_admin_even_with_spoofed_identity(self):
        for method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            self.assertEqual(self.request(method, '/api/nodes', {'Authorization':'Bearer fake', 'X-Forwarded-User':'admin'})[0], 405)

    def test_host_bounds_headers_and_redaction(self):
        self.assertEqual(self.request(headers={'Host':'evil.example'})[0], 403)
        self.assertEqual(self.request(path='http://evil.example/api/nodes')[0], 403)
        self.assertEqual(self.request(path='/'+'x'*4096)[0], 431)
        self.assertEqual(self.request(headers={'X-Large':'x'*17000})[0], 431)
        with self.assertLogs('hub.access', 'INFO') as output:
            status, headers, body = self.request(path='/api/events?token=secret-value', headers={'Authorization':'Bearer secret-value'})
        self.assertNotIn('secret-value', ''.join(output.output))
        self.assertEqual(headers['X-Frame-Options'], 'DENY')
        self.assertEqual(headers['Referrer-Policy'], 'no-referrer')
        self.assertIn("default-src 'none'", headers['Content-Security-Policy'])
        self.assertEqual(headers['Cache-Control'], 'no-store')

    def test_rate_budget_and_bounded_admission(self):
        now = [0]
        budget = RequestBudget(rate=1, burst=2, clock=lambda:now[0])
        self.assertTrue(budget.take()); self.assertTrue(budget.take()); self.assertFalse(budget.take())
        now[0] = 1
        self.assertTrue(budget.take()); self.assertFalse(budget.take())
        self.server.request_budget = RequestBudget(rate=0, burst=0)
        self.assertEqual(self.request()[0], 429)
        from test_history import wait_for
        wait_for(lambda: self.server._requests._value == 32)
        for _ in range(32): self.assertTrue(self.server._requests.acquire(False))
        try:
            self.assertEqual(self.request()[0], 503)
            import socket
            import time
            began = time.monotonic()
            with socket.create_connection(('127.0.0.1', self.server.server_port), timeout=2) as slow:
                slow.sendall(b'GET /api/nodes HTTP/1.1\r\nHost: localhost\r\n')
                self.assertEqual(slow.recv(1024), b'')
            self.assertLess(time.monotonic()-began, 2)
        finally:
            for _ in range(32): self.server._requests.release()

    def test_beyond_loopback_only_names_of_this_computer_or_listed_ones(self):
        with patch('hub.http.socket.gethostname', return_value='Monitor'):
            for host in (None, '', '192.0.2.7', '2001:db8::1', 'localhost', 'monitor', 'monitor.local', 'monitor.', 'hub.example.com'):
                self.assertTrue(host_allowed(host, ['Hub.example.com']), host)
            for host in ('evil.example', 'monitor.evil.example', '192.0.2.7.evil.example', 'hub.example.com.evil.example', '.local'):
                self.assertFalse(host_allowed(host, ['hub.example.com']), host)
        self.assertTrue(host_allowed('evil.example', ['*']))
        with patch('hub.http.socket.gethostname', return_value=''):
            self.assertFalse(host_allowed('.local'))

    def test_listener_on_every_interface_checks_the_host(self):
        server = HubServer(('0.0.0.0', 0), self.fleet, allowed_hosts=['hub.example.com'])
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with patch.object(self, 'server', server):
            for host, status in (('192.0.2.7:9787', 200), ('[2001:db8::1]:9787', 200), ('hub.example.com', 200),
                                 ('evil.example', 403), ('evil.example:9787', 403)):
                self.assertEqual(self.request(headers={'Host': host})[0], status, host)

    def test_client_disconnect_releases_slot_without_server_traceback(self):
        from test_history import wait_for
        for failure in (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            with self.subTest(failure=failure.__name__):
                with patch.object(HubHandler, '_reply', side_effect=failure('peer closed')):
                    with patch.object(self.server, 'handle_error') as error:
                        with self.assertRaises(http.client.RemoteDisconnected): self.request()
                        wait_for(lambda: self.server._requests._value == 32)
                        error.assert_not_called()
                self.assertEqual(self.request()[0], 200)

    def test_unexpected_handler_errors_remain_visible(self):
        from test_history import wait_for
        with patch.object(HubHandler, '_reply', side_effect=RuntimeError('unexpected failure')):
            with patch.object(self.server, 'handle_error') as error:
                with self.assertRaises(http.client.RemoteDisconnected): self.request()
                wait_for(lambda: self.server._requests._value == 32)
                error.assert_called_once()
        self.assertEqual(self.request()[0], 200)
