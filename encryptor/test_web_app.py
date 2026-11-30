"""Route tests for the loopback web interface."""

import base64
import io
import unittest

from web_app import create_app


class WebAppTests(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def test_home_page_renders(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Зашифровать".encode(), response.data)

    def test_text_encrypt_and_decrypt_round_trip(self):
        encrypted = self.client.post("/api/text/encrypt", data={"text": "secret text"}).get_json()
        self.assertEqual(len(base64.b64decode(encrypted["key"])), 32)
        decrypted = self.client.post("/api/text/decrypt", data={"ciphertext": encrypted["ciphertext"], "key": encrypted["key"]})
        self.assertEqual(decrypted.status_code, 200)
        self.assertEqual(decrypted.get_json()["text"], "secret text")

    def test_invalid_text_key_returns_clear_error(self):
        response = self.client.post("/api/text/decrypt", data={"ciphertext": "!!!", "key": "bad"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_text_size_limit(self):
        response = self.client.post("/api/text/encrypt", data={"text": "a" * (1024 * 1024 + 1)})
        self.assertEqual(response.status_code, 413)

    def test_file_encrypt_decrypt_round_trip(self):
        encrypted_response = self.client.post(
            "/api/file/encrypt",
            data={"file": (io.BytesIO(b"binary input" * 100), "source.bin")},
            content_type="multipart/form-data",
        )
        self.assertEqual(encrypted_response.status_code, 200)
        self.assertIn("source.bin.enc", encrypted_response.headers["Content-Disposition"])
        key = base64.b64decode(encrypted_response.headers["X-Encryption-Key"])
        encrypted = encrypted_response.data
        encrypted_response.close()
        decrypted = self.client.post(
            "/api/file/decrypt",
            data={"file": (io.BytesIO(encrypted), "source.bin.enc"), "key_file": (io.BytesIO(base64.b64encode(key)), "key.key")},
            content_type="multipart/form-data",
        )
        self.assertEqual(decrypted.status_code, 200)
        self.assertEqual(decrypted.data, b"binary input" * 100)
        decrypted.close()

    def test_folder_encrypt_list_verify_decrypt_all(self):
        encrypted = self.client.post("/api/folder/encrypt", data={
            "files": [(io.BytesIO(b"alpha"), "a.txt"), (io.BytesIO(b"beta"), "nested/b.txt")],
            "relative_paths": ["a.txt", "nested/b.txt"], "output_name": "my-folder",
        }, content_type="multipart/form-data")
        self.assertEqual(encrypted.status_code, 200, encrypted.get_data(as_text=True))
        operation = encrypted.get_json()
        archive_response = self.client.get(f"/api/folder/{operation['operation_id']}/archive")
        key_response = self.client.get(f"/api/folder/{operation['operation_id']}/key")
        self.assertIn("my-folder.zip", archive_response.headers["Content-Disposition"])
        archive_data, key = archive_response.data, key_response.data
        listing = self.client.post("/api/folder/list", data={
            "archive": (io.BytesIO(archive_data), "folder.zip"), "key_file": (io.BytesIO(key), "folder.key")
        }, content_type="multipart/form-data")
        self.assertEqual(listing.status_code, 200, listing.get_data(as_text=True))
        self.assertEqual(len(listing.get_json()["entries"]), 2)
        verify = self.client.post("/api/folder/verify", data={
            "archive": (io.BytesIO(archive_data), "folder.zip"), "key_file": (io.BytesIO(key), "folder.key")
        }, content_type="multipart/form-data")
        self.assertTrue(verify.get_json()["valid"])
        one = listing.get_json()["entries"][0]["id"]
        single = self.client.post("/api/folder/decrypt-one", data={
            "archive": (io.BytesIO(archive_data), "folder.zip"), "key_file": (io.BytesIO(key), "folder.key"), "entry_id": one
        }, content_type="multipart/form-data")
        self.assertEqual(single.status_code, 200)
        self.assertEqual(single.data, b"alpha")
        full = self.client.post("/api/folder/decrypt-all", data={
            "archive": (io.BytesIO(archive_data), "folder.zip"), "key_file": (io.BytesIO(key), "folder.key")
        }, content_type="multipart/form-data")
        self.assertEqual(full.status_code, 200)
        import zipfile
        with zipfile.ZipFile(io.BytesIO(full.data)) as restored:
            self.assertEqual(restored.read("nested/b.txt"), b"beta")
        for response in (archive_response, key_response, single, full):
            response.close()

    def test_bad_encrypted_file_does_not_return_partial_plaintext(self):
        response = self.client.post(
            "/api/file/decrypt",
            data={"file": (io.BytesIO(b"bad data"), "bad.enc"), "key_file": (io.BytesIO(b"x" * 32), "key.key")},
            content_type="multipart/form-data",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())


if __name__ == "__main__":
    unittest.main()
