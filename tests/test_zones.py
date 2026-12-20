"""Contract 1.9 end_time_zone on Outlook (wizard-calendar#111 part 12): events read back in UTC name the zones they were
made in, Windows names mapped to IANA, so a flight from Bangkok to Tokyo reads as one."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
import graph  # noqa: E402

FLIGHT = {'id': 'F1', 'type': 'singleInstance', 'subject': 'Flight TG 642', 'isAllDay': False,
          'start': {'dateTime': '2027-01-12T03:00:00.0000000', 'timeZone': 'UTC'},
          'end': {'dateTime': '2027-01-12T08:30:00.0000000', 'timeZone': 'UTC'},
          'originalStartTimeZone': 'SE Asia Standard Time', 'originalEndTimeZone': 'Tokyo Standard Time'}


class Zones(unittest.TestCase):
    def test_flight_names_both_zones(self):
        e = graph._event(FLIGHT, 'primary')
        self.assertEqual(e['start'], {'date_time': '2027-01-12T03:00:00Z', 'time_zone': 'Asia/Bangkok'})
        self.assertEqual(e['end'], {'date_time': '2027-01-12T08:30:00Z', 'time_zone': 'Asia/Tokyo'})

    def test_names(self):
        for name, want in (('W. Europe Standard Time', 'Europe/Berlin'), ('Europe/Paris', 'Europe/Paris'), ('UTC', 'UTC'),
                           ('tzone://Microsoft/Utc', 'UTC'), ('tzone://Microsoft/Custom', None), ('Not A Zone', None)):
            with self.subTest(name=name):
                self.assertEqual(graph._iana(name), want)

    def test_unknown_or_missing_zone(self):
        e = graph._event({**FLIGHT, 'originalStartTimeZone': 'tzone://Microsoft/Custom', 'originalEndTimeZone': None}, 'primary')
        self.assertIsNone(e['start']['time_zone'])   # shown in the reader's own zone, as before
        e = graph._event({k: v for k, v in FLIGHT.items() if not k.startswith('original')}, 'primary')
        self.assertEqual(e['start'], {'date_time': '2027-01-12T03:00:00Z', 'time_zone': 'UTC'})
        allday = graph._event({**FLIGHT, 'isAllDay': True, 'start': {'dateTime': '2027-01-12T00:00:00.0000000', 'timeZone': 'UTC'}}, 'primary')
        self.assertEqual(allday['start'], {'date': '2027-01-12'})

    def test_listed(self):
        self.assertIn('end_time_zone', graph.FEATURES)

    def test_writes_keep_each_end_zone(self):
        body = graph._event_body({'title': 'Flight', 'start': '2027-01-12T10:00', 'end': '2027-01-12T17:30',
                                  'time_zone': 'Asia/Bangkok', 'end_time_zone': 'Asia/Tokyo'}, True)
        self.assertEqual((body['start']['timeZone'], body['end']['timeZone']), ('Asia/Bangkok', 'Asia/Tokyo'))


if __name__ == '__main__':
    unittest.main()
