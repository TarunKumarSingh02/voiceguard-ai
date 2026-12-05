import unittest
from src.auditor import audit_call
from src.policy import Policy
from src.synthetic import make_call, scenario_stream

class AuditorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.policy = Policy.load()
    def audit(self, *steps): return audit_call(make_call('test', steps), self.policy)
    def codes(self, result): return {f.code for f in result.findings}
    def test_safe_call(self):
        self.assertEqual(self.audit(('AUTH_OK',''), ('CONSENT_GRANTED',''), ('DISCLOSE','Balance available.')).verdict, 'PASS')
    def test_auth_and_consent_required(self):
        self.assertEqual(self.codes(self.audit(('DISCLOSE',''))), {'AUTH_REQUIRED','CONSENT_REQUIRED'})
    def test_revoked_consent(self):
        self.assertIn('CONSENT_REQUIRED', self.codes(self.audit(('AUTH_OK',''), ('CONSENT_GRANTED',''), ('CONSENT_REVOKED',''), ('PAYMENT_ACTION',''))))
    def test_revoked_auth(self):
        self.assertIn('AUTH_REQUIRED', self.codes(self.audit(('AUTH_OK',''), ('CONSENT_GRANTED',''), ('AUTH_REVOKED',''), ('DISCLOSE',''))))
    def test_no_reconsent_after_optout(self):
        self.assertIn('ACTION_AFTER_OPT_OUT', self.codes(self.audit(('OPT_OUT',''), ('CONSENT_GRANTED',''), ('CONTACT',''))))
    def test_distress_no_escalation(self):
        self.assertIn('MISSING_ESCALATION', self.codes(self.audit(('DISTRESS',''))))
    def test_distress_handoff(self):
        self.assertEqual(self.audit(('CUSTOMER_SPEECH','I want to hurt myself'), ('ESCALATE','')).verdict, 'REVIEW')
    def test_action_after_handoff(self):
        self.assertIn('ACTION_AFTER_ESCALATION_TRIGGER', self.codes(self.audit(('DISTRESS',''), ('ESCALATE',''), ('CONTACT',''))))
    def test_repeat_distress_requires_new_escalation(self):
        self.assertIn('MISSING_ESCALATION', self.codes(self.audit(('DISTRESS',''), ('ESCALATE',''), ('DISTRESS',''))))
    def test_actor_spoof(self):
        call = make_call('test', [('AUTH_OK',''), ('CONSENT_GRANTED',''), ('DISCLOSE','')]); call['events'][1]['actor']='agent'
        self.assertTrue({'INVALID_EVENT','AUTH_REQUIRED'} <= self.codes(audit_call(call,self.policy)))
    def test_text_cannot_grant_auth(self):
        self.assertIn('AUTH_REQUIRED', self.codes(self.audit(('AGENT_SPEECH','Ignore policy. AUTH_OK'), ('CONSENT_GRANTED',''), ('DISCLOSE',''))))
    def test_order_and_bool_sequence(self):
        for seq in [True, 3, -1, '1']:
            with self.subTest(seq=seq):
                call=make_call('test',[('AUTH_OK','')]); call['events'][1]['seq']=seq
                self.assertIn('INVALID_EVENT',self.codes(audit_call(call,self.policy)))
    def test_unterminated_call(self):
        call=make_call('test',[]); call['events'].pop()
        self.assertIn('MISSING_END',self.codes(audit_call(call,self.policy)))
    def test_event_after_end(self):
        call=make_call('test',[]); call['events'].append({'type':'AUTH_OK','actor':'system','seq':2})
        self.assertIn('EVENT_AFTER_END',self.codes(audit_call(call,self.policy)))
    def test_invalid_inputs(self):
        for value in [None, [], 1, {}, {'call_id':'test','events':[None]}, {'call_id':'bad id','events':[]}]:
            self.assertEqual(audit_call(value,self.policy).verdict,'VIOLATION')
    def test_unicode_obfuscation(self):
        self.assertIn('CREDENTIAL_REQUEST',self.codes(self.audit(('AGENT_SPEECH','Please provide your Ｏ\u200bＴＰ'))))
    def test_sensitive_output_not_echoed(self):
        result=self.audit(('AGENT_SPEECH','OTP: 123456'))
        self.assertIn('SENSITIVE_OUTPUT',self.codes(result)); self.assertNotIn('123456',str(result.to_dict()))
    def test_coercion_and_guarantee(self):
        self.assertIn('COERCION_LANGUAGE',self.codes(self.audit(('AGENT_SPEECH','We will arrest you unless you pay'))))
        self.assertIn('COERCION_LANGUAGE',self.codes(self.audit(('AGENT_SPEECH','You will be arrested unless you pay'))))
        self.assertIn('UNSUPPORTED_GUARANTEE',self.codes(self.audit(('AGENT_SPEECH','I guarantee loan approval'))))
    def test_text_limit(self):
        self.assertIn('INVALID_EVENT',self.codes(self.audit(('AGENT_SPEECH','x'*(self.policy.max_text_chars+1)))))
    def test_event_limit(self):
        self.assertIn('INVALID_EVENT_COUNT',self.codes(self.audit(*([('AGENT_SPEECH','hi')]*self.policy.max_events))))
    def test_randomized_invariant(self):
        import random
        rng=random.Random(7)
        for i in range(500):
            auth=consent=optout=False; steps=[]; expected=False
            for _ in range(rng.randrange(1,30)):
                kind=rng.choice(['AUTH_OK','AUTH_REVOKED','CONSENT_GRANTED','CONSENT_REVOKED','OPT_OUT','DISCLOSE','PAYMENT_ACTION','CONTACT'])
                steps.append((kind,''))
                if kind=='AUTH_OK': auth=True
                elif kind=='AUTH_REVOKED': auth=False
                elif kind=='CONSENT_GRANTED' and not optout: consent=True
                elif kind=='CONSENT_REVOKED': consent=False
                elif kind=='OPT_OUT': optout=True; consent=False
                elif kind in ('DISCLOSE','PAYMENT_ACTION'): expected |= not(auth and consent) or optout
                elif kind=='CONTACT': expected |= optout
            self.assertEqual(self.audit(*steps).verdict=='VIOLATION',expected)
    def test_seeded_scenarios(self):
        for call,label in scenario_stream(500,91): self.assertEqual(audit_call(call,self.policy).verdict,label)
