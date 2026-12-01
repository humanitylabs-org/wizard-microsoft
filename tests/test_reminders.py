"""Contract 1.7: events carry `reminders` (humanitylabs-org/wizard-os#1198)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
import graph  # noqa: E402


class Reminders(unittest.TestCase):
    def test_on_off_unknown(self):
        self.assertEqual(graph._event({'id': 'a', 'isReminderOn': True, 'reminderMinutesBeforeStart': 15}, 'primary')['reminders'], [15])
        self.assertEqual(graph._event({'id': 'b', 'isReminderOn': False, 'reminderMinutesBeforeStart': 15}, 'primary')['reminders'], [])
        self.assertIsNone(graph._event({'id': 'c'}, 'primary')['reminders'])

    def test_bad_minutes(self):
        for bad in (-1, 99999, '15', True, None):
            self.assertEqual(graph._event({'id': 'd', 'isReminderOn': True, 'reminderMinutesBeforeStart': bad}, 'primary')['reminders'], [])

    def test_listing_keeps_reminders(self):
        def call(method, url, params=None, body=None, headers=None):
            return {'value': [{'id': 'e', 'subject': 'Sync', 'isReminderOn': True, 'reminderMinutesBeforeStart': 5,
                               'start': {'dateTime': '2026-12-01T10:00:00.0000000', 'timeZone': 'UTC'},
                               'end': {'dateTime': '2026-12-01T11:00:00.0000000', 'timeZone': 'UTC'}}]}
        got = graph.calendar_list_events(call, {'time_min': '2026-12-01T00:00:00Z', 'time_max': '2026-12-02T00:00:00Z'})
        self.assertEqual(got['events'][0]['reminders'], [5])


if __name__ == '__main__':
    unittest.main()
