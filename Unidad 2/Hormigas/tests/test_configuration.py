import os
import unittest
from unittest.mock import patch
from configuration import validate_llm, friendly_error

class ConfigurationTests(unittest.TestCase):
    @patch('configuration.load_environment')
    def test_missing_key_is_rejected_before_crewai(self, _):
        from crew_agents import run_crew
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaisesRegex(ValueError, 'Falta tu clave'):
                run_crew(None, 'BFS')

    @patch('configuration.load_environment')
    def test_valid_configuration(self, _):
        with patch.dict(os.environ, {'OPENAI_API_KEY':'test-key','CREWAI_MODEL':'openai/test-model'}):
            self.assertEqual(validate_llm(), 'openai/test-model')

    def test_error_redacts_key(self):
        with patch.dict(os.environ, {'OPENAI_API_KEY':'secret-test-key'}):
            self.assertNotIn('secret-test-key', friendly_error(Exception('Error secret-test-key')))

    def test_auth_and_quota_explanations(self):
        self.assertIn('clave fue rechazada', friendly_error(Exception('401 authentication')))
        self.assertIn('saldo', friendly_error(Exception('insufficient_quota')))
