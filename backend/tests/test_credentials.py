import unittest

from app.security.credentials import CredentialDecryptionError, decrypt_api_key, encrypt_api_key


class CredentialTests(unittest.TestCase):
    def test_api_key_round_trip_uses_ciphertext(self) -> None:
        api_key = "sk-secret-test-123456"
        ciphertext = encrypt_api_key(api_key, "test-secret-key-with-32-characters-min")
        self.assertNotIn(api_key, ciphertext)
        self.assertEqual(decrypt_api_key(ciphertext, "test-secret-key-with-32-characters-min"), api_key)

    def test_another_secret_cannot_decrypt_credentials(self) -> None:
        ciphertext = encrypt_api_key("sk-secret-test-123456", "first-secret-key-with-32-characters")
        with self.assertRaises(CredentialDecryptionError):
            decrypt_api_key(ciphertext, "other-secret-key-with-32-characters")


if __name__ == "__main__":
    unittest.main()
