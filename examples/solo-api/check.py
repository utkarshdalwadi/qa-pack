#!/usr/bin/env python3
"""Execute a real local HTTP assertion against a tiny synthetic orders service.

Exit 0: assertion passed. Exit 1: product assertion failed. Exit 2: execution error.
This fixture does not represent a production product or browser coverage.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen


def handler(fault):
    class Orders(BaseHTTPRequestHandler):
        store = {}
        keys = {}

        def log_message(self, *_):
            pass

        def reply(self, code, body):
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path == '/health':
                self.reply(200, {'status': 'ok', 'build': 'fixture-v1' if fault == 'none' else 'fixture-v1-with-injected-' + fault + '-fault'})
                return
            key = self.path.removeprefix('/orders/')
            order = self.store.get(key)
            if not order:
                self.reply(404, {'error': 'missing'})
            elif self.headers.get('X-Test-Actor') != order['actor'] and fault != 'tenant':
                self.reply(403, {'error': 'forbidden'})
            else:
                self.reply(200, order)

        def do_POST(self):
            if self.path != '/orders':
                self.reply(404, {'error': 'missing'})
                return
            actor = self.headers.get('X-Test-Actor')
            if actor not in ('alpha', 'beta'):
                self.reply(401, {'error': 'unauthorized'})
                return
            key = (actor, self.headers.get('Idempotency-Key'))
            if not key[1]:
                self.reply(400, {'error': 'idempotency key required'})
                return
            if key in self.keys and fault != 'idempotency':
                self.reply(200, self.store[self.keys[key]])
                return
            order_id = str(len(self.store) + 1)
            order = {'id': order_id, 'actor': actor}
            self.store[order_id] = order
            self.keys[key] = order_id
            self.reply(201, order)
    return Orders


def verify(case, fault, details=None):
    details = details if details is not None else {}
    details.update(case=case, configured_fault=fault)
    service = ThreadingHTTPServer(('127.0.0.1', 0), handler(fault))
    thread = threading.Thread(target=service.serve_forever, daemon=True)
    thread.start()
    base = f'http://127.0.0.1:{service.server_port}'
    def call(path, actor=None, method='GET'):
        headers = {'Idempotency-Key': 'synthetic-order-1'}
        if actor:
            headers['X-Test-Actor'] = actor
        request = Request(base + path, method=method, headers=headers, data=b'{}' if method == 'POST' else None)
        try:
            response = urlopen(request, timeout=2)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response)
    try:
        if case == 'health':
            code, data = call('/health')
            expected = 'fixture-v1' if fault == 'none' else 'fixture-v1-with-injected-' + fault + '-fault'
            assert code == 200 and data['status'] == 'ok' and data['build'] == expected
        elif case == 'auth':
            code, _ = call('/orders', method='POST')
            assert code == 401, 'Unauthenticated write must fail'
        elif case == 'tenant':
            _, data = call('/orders', 'alpha', 'POST')
            code, _ = call('/orders/' + data['id'], 'beta')
            assert code == 403, 'Cross-actor order read must fail'
        elif case == 'idempotency':
            _, first = call('/orders', 'alpha', 'POST')
            _, second = call('/orders', 'alpha', 'POST')
            details.update(expected={'same_response_id': True, 'stored_orders': 1, 'key_mappings': 1},
                           actual={'same_response_id': first['id'] == second['id'],
                                   'stored_orders': len(service.RequestHandlerClass.store),
                                   'key_mappings': len(service.RequestHandlerClass.keys)})
            assert details['actual'] == details['expected'], 'Keyed retry must return one ID and retain one stored order and key mapping'
    finally:
        service.shutdown()
        service.server_close()
        thread.join(timeout=2)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--case', choices=['health', 'auth', 'tenant', 'idempotency'], required=True)
    p.add_argument('--fault', choices=['none', 'tenant', 'idempotency'], default='none')
    p.add_argument('--report', help='Write a synthetic, sanitized JSON assertion report')
    args = p.parse_args()
    details = {}
    try:
        verify(args.case, args.fault, details)
        details['outcome'] = 'pass'
        print('Assertion passed')
        raise SystemExit(0)
    except AssertionError as error:
        details.update(outcome='fail', assertion=str(error))
        print(str(error))
        raise SystemExit(1)
    except Exception:
        details.update(outcome='inconclusive', reason='Execution error; no product attribution')
        print('Execution error; no product attribution')
        raise SystemExit(2)

    finally:
        if args.report:
            report = Path(args.report)
            report.parent.mkdir(parents=True, exist_ok=True)
            report.write_text(json.dumps(details, indent=2) + '\n', encoding='utf-8')
