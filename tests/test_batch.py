import io
import json
import unittest
from src.batch import iter_jsonl, audit_batch, summarize, MAX_LINE_BYTES
from src.policy import Policy
from src.synthetic import make_call

class BatchTests(unittest.TestCase):
    def test_bad_lines_do_not_stop_stream(self):
        call = make_call('good', [])
        data = b'not-json\n' + json.dumps(call).encode() + b'\n'
        results = list(audit_batch(iter_jsonl(io.BytesIO(data)), Policy.load()))
        self.assertEqual([r.verdict for r in results], ['VIOLATION','PASS'])
    def test_duplicate_ids(self):
        call = make_call('same', [])
        results = list(audit_batch([call,call],Policy.load()))
        self.assertEqual([r.verdict for r in results], ['PASS','VIOLATION'])
        self.assertEqual(summarize(results)['total'],2)
    def test_oversized_line(self):
        self.assertEqual(list(iter_jsonl(io.BytesIO(b'x'*(MAX_LINE_BYTES+10)+b'\n{}\n'))),[None,{}])
    def test_duplicate_json_keys_rejected(self):
        self.assertEqual(list(iter_jsonl(io.BytesIO(b'{"actor":"agent","actor":"system"}\n'))),[None])
