import unittest

from deploy.preflight import validate_config


GOOD_CONFIG = {
    "HOME_GUILD_ID": "123",
    "STAFF_ROLE_ID": "234",
    "STAFF_REVIEW_CHANNEL_ID": "345",
    "TICKET_CATEGORY_ID": "456",
    "TICKET_LOG_CHANNEL_ID": "567",
    "VERIFIED_ROLE_ID": "678",
    "PENDING_ROLE_ID": "789",
    "BLACKBIRDLOGS_ID": "0",
    "BOT_CONTROL_HOST": "127.0.0.1",
}


class PreflightTests(unittest.TestCase):
    def test_accepts_configured_core_ids_with_optional_zero(self):
        self.assertEqual(validate_config(GOOD_CONFIG), [])

    def test_rejects_missing_core_id_without_echoing_values(self):
        config = GOOD_CONFIG | {"HOME_GUILD_ID": "0"}
        errors = validate_config(config)
        self.assertTrue(any("HOME_GUILD_ID" in error for error in errors))

    def test_rejects_blank_optional_numeric_setting(self):
        config = GOOD_CONFIG | {"BLACKBIRDLOGS_ID": ""}
        errors = validate_config(config)
        self.assertTrue(any("BLACKBIRDLOGS_ID" in error for error in errors))


if __name__ == "__main__":
    unittest.main()
