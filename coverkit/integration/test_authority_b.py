"""Blocker B (17 Dec 2026): no session approves its own cover. Reviews are signed only for a reviewer proven by a
GitHub OIDC token from a review workflow; a local RSA key stands in for GitHub's signing key."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import authority as A  # noqa: E402

KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
JWK = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(KEY.public_key()))
JWK.update(kid='test-kid', alg='RS256', use='sig')
FETCH = lambda: {'keys': [JWK]}   # noqa: E731
NOW = 1_800_000_000


def token(workflow='.github/workflows/coverkit-view.yml', run_id=555, repo=A.REPO_NAME, aud=A.OIDC_AUD, key=KEY):
    claims = {'iss': A.OIDC_ISS, 'aud': aud, 'sub': f'repo:{repo}:ref:refs/heads/x', 'iat': NOW - 10, 'exp': NOW + 300,
              'repository': repo, 'run_id': str(run_id), 'sha': 'abc', 'ref': 'refs/heads/x',
              'job_workflow_ref': f'{repo}/{workflow}@refs/heads/x'}
    return jwt.encode(claims, key, algorithm='RS256', headers={'kid': 'test-kid'})


class NoSelfApproval(unittest.TestCase):
    def setUp(self):
        A._JWKS.clear()
        self.t = tempfile.TemporaryDirectory()
        self.d = Path(self.t.name) / 'auth'
        A.init(self.d)
        A.sign('s1', 'r1', 'write', 'session-gen', 'PASS', {'session': 'session-gen', 'run_id': '111'}, d=self.d, now=NOW - 50)

    def tearDown(self):
        self.t.cleanup()

    def review(self, tok, viewer=None):
        return A.sign_review('s1', 'r1', 'cover_view', 'PASS', tok, viewer_session=viewer, d=self.d, fetch=FETCH, now=NOW)

    def test_proven_reviewer_signs(self):
        r = self.review(token(), viewer='session-viewer')
        self.assertEqual(r['station'], 'cover_view')

    def test_asserted_name_refused(self):
        with self.assertRaisesRegex(PermissionError, 'proven reviewer'):
            A.sign('s1', 'r1', 'cover_view', 'session-judge', 'PASS', d=self.d, now=NOW)

    def test_proven_flag_in_details_is_not_proof(self):
        with self.assertRaisesRegex(PermissionError, 'proven reviewer'):
            A.sign('s1', 'r1', 'cover_view', 'x', 'PASS', {'proven': True}, d=self.d, now=NOW)

    def test_generator_session_as_viewer_refused(self):
        with self.assertRaisesRegex(PermissionError, 'viewer session is the generator'):
            self.review(token(), viewer='Session-Gen')

    def test_building_run_cannot_review(self):
        with self.assertRaisesRegex(PermissionError, 'built this story'):
            self.review(token(run_id=111))

    def test_other_workflow_refused(self):
        with self.assertRaisesRegex(PermissionError, 'may not review'):
            self.review(token(workflow='.github/workflows/render-live.yml'))

    def test_forged_key_refused(self):
        other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        with self.assertRaisesRegex(PermissionError, 'proof rejected'):
            self.review(token(key=other))

    def test_other_repo_and_audience_refused(self):
        with self.assertRaises(PermissionError):
            self.review(token(repo='someone/else'))
        with self.assertRaises(PermissionError):
            self.review(token(aud='other'))


if __name__ == '__main__':
    unittest.main()
