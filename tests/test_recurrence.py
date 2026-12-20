"""Contracts 1.10 and 1.11 on Outlook (wizard-calendar#111 parts 1 and 4): repeats written as Graph patterns, a series'
pattern changed or stopped, and a whole series moved to another day (its weekdays move along)."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
import graph  # noqa: E402

BKK = {'dateTime': '2027-01-04T10:00:00', 'timeZone': 'Asia/Bangkok'}  # a Monday


class Patterns(unittest.TestCase):
    def pat(self, rule, start=BKK):
        return graph._pattern(rule, start)

    def test_what_calendar_sends(self):
        self.assertEqual(self.pat('RRULE:FREQ=DAILY'), {'pattern': {'type': 'daily', 'interval': 1},
                                                         'range': {'type': 'noEnd', 'startDate': '2027-01-04', 'recurrenceTimeZone': 'Asia/Bangkok'}})
        weekly = self.pat('RRULE:FREQ=WEEKLY;BYDAY=MO')['pattern']
        self.assertEqual(weekly, {'type': 'weekly', 'interval': 1, 'daysOfWeek': ['monday'], 'firstDayOfWeek': 'monday'})
        self.assertEqual(self.pat('RRULE:FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR')['pattern']['daysOfWeek'],
                         ['monday', 'tuesday', 'wednesday', 'thursday', 'friday'])
        self.assertEqual(self.pat('RRULE:FREQ=MONTHLY')['pattern'], {'type': 'absoluteMonthly', 'interval': 1, 'dayOfMonth': 4})
        self.assertEqual(self.pat('RRULE:FREQ=YEARLY')['pattern'], {'type': 'absoluteYearly', 'interval': 1, 'dayOfMonth': 4, 'month': 1})
        custom = self.pat('RRULE:FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE,FR;UNTIL=20270131T165900Z')
        self.assertEqual(custom['pattern'], {'type': 'weekly', 'interval': 2, 'daysOfWeek': ['monday', 'wednesday', 'friday'], 'firstDayOfWeek': 'monday'})
        # 16:59 UTC on 31 Jan is 23:59 in Bangkok: the last day is 31 Jan there.
        self.assertEqual(custom['range'], {'type': 'endDate', 'startDate': '2027-01-04', 'endDate': '2027-01-31', 'recurrenceTimeZone': 'Asia/Bangkok'})
        self.assertEqual(self.pat('RRULE:FREQ=DAILY;COUNT=3')['range']['numberOfOccurrences'], 3)
        self.assertEqual(self.pat('RRULE:FREQ=MONTHLY;BYDAY=-1FR')['pattern'], {'type': 'relativeMonthly', 'interval': 1, 'daysOfWeek': ['friday'], 'index': 'last'})
        allday = self.pat('RRULE:FREQ=WEEKLY;BYDAY=SA;UNTIL=20270130', {'dateTime': '2027-01-09T00:00:00', 'timeZone': 'Asia/Bangkok'})
        self.assertEqual((allday['range']['startDate'], allday['range']['endDate']), ('2027-01-09', '2027-01-30'))

    def test_refused(self):
        for rule in ('FREQ=DAILY', 'RRULE:FREQ=HOURLY', 'RRULE:FREQ=DAILY;COUNT=2;UNTIL=20270101', 'RRULE:FREQ=WEEKLY;BYSETPOS=1',
                     'RRULE:FREQ=WEEKLY;BYDAY=2MO', 'RRULE:FREQ=MONTHLY;BYDAY=MO,TU', 'RRULE:FREQ=DAILY;INTERVAL=0',
                     'RRULE:FREQ=DAILY;UNTIL=2027', 'RRULE:FREQ=DAILY;UNTIL=20261201', 'RRULE:FREQ=WEEKLY;BYDAY=XX'):
            with self.subTest(rule=rule), self.assertRaises(graph.BadArgs):
                self.pat(rule)


class Graph:
    """Just enough of Graph: a weekly Monday series (SM1, Asia/Bangkok) with one occurrence, a single event, an all-day
    weekly series."""

    def __init__(self):
        self.items = {
            'SM1': {'id': 'SM1', 'type': 'seriesMaster', 'isAllDay': False, 'originalStartTimeZone': 'Asia/Bangkok',
                    'originalEndTimeZone': 'Asia/Bangkok', 'start': {'dateTime': '2027-01-04T10:00:00.0000000', 'timeZone': 'Asia/Bangkok'},
                    'end': {'dateTime': '2027-01-04T10:30:00.0000000', 'timeZone': 'Asia/Bangkok'},
                    'recurrence': {'pattern': {'type': 'weekly', 'interval': 1, 'daysOfWeek': ['monday', 'wednesday'], 'firstDayOfWeek': 'monday'},
                                   'range': {'type': 'endDate', 'startDate': '2027-01-04', 'endDate': '2027-02-01', 'recurrenceTimeZone': 'Asia/Bangkok'}}},
            'OC1': {'id': 'OC1', 'type': 'occurrence', 'seriesMasterId': 'SM1'},
            'ONE': {'id': 'ONE', 'type': 'singleInstance', 'originalStartTimeZone': 'Asia/Bangkok',
                    'start': {'dateTime': '2027-01-06T09:00:00.0000000', 'timeZone': 'Asia/Bangkok'}},
            'AD': {'id': 'AD', 'type': 'seriesMaster', 'isAllDay': True, 'originalStartTimeZone': 'Asia/Bangkok', 'originalEndTimeZone': 'Asia/Bangkok',
                   'start': {'dateTime': '2027-01-09T00:00:00.0000000', 'timeZone': 'Asia/Bangkok'},
                   'end': {'dateTime': '2027-01-10T00:00:00.0000000', 'timeZone': 'Asia/Bangkok'},
                   'recurrence': {'pattern': {'type': 'weekly', 'interval': 1, 'daysOfWeek': ['saturday']},
                                  'range': {'type': 'noEnd', 'startDate': '2027-01-09', 'endDate': '0001-01-01'}}},
            'MON': {'id': 'MON', 'type': 'seriesMaster', 'isAllDay': False, 'originalStartTimeZone': 'Asia/Bangkok',
                    'start': {'dateTime': '2027-01-04T10:00:00.0000000', 'timeZone': 'Asia/Bangkok'},
                    'end': {'dateTime': '2027-01-04T11:00:00.0000000', 'timeZone': 'Asia/Bangkok'},
                    'recurrence': {'pattern': {'type': 'absoluteMonthly', 'interval': 1, 'dayOfMonth': 4}, 'range': {'type': 'noEnd', 'startDate': '2027-01-04'}}},
        }
        self.calls = []

    def __call__(self, method, url, query=None, body=None, headers=None):
        self.calls.append((method, url, copy.deepcopy(query), copy.deepcopy(body)))
        if method == 'POST':
            return {'id': 'NEW', **copy.deepcopy(body)}
        eid = url.rsplit('/', 1)[-1]
        if method == 'GET':
            return copy.deepcopy(self.items[eid])
        if method == 'PATCH':
            self.items[eid].update(copy.deepcopy(body))
            return copy.deepcopy(self.items[eid])
        raise AssertionError(method)

    def writes(self):
        return [c for c in self.calls if c[0] in ('POST', 'PATCH')]


class Writes(unittest.TestCase):
    def setUp(self):
        self.g = Graph()

    def test_create_weekly(self):
        out = graph.calendar_create_event(self.g, {'title': 'Gym', 'start': '2027-01-04T18:00', 'end': '2027-01-04T19:00',
                                                   'time_zone': 'Asia/Bangkok', 'recurrence': ['RRULE:FREQ=WEEKLY;BYDAY=MO;COUNT=10']}, by='owner')
        body = self.g.writes()[-1][3]
        self.assertEqual(body['recurrence']['pattern']['daysOfWeek'], ['monday'])
        self.assertEqual(body['recurrence']['range'], {'type': 'numbered', 'numberOfOccurrences': 10, 'startDate': '2027-01-04', 'recurrenceTimeZone': 'Asia/Bangkok'})
        self.assertTrue(out['created'])

    def test_single_event_starts_repeating(self):
        graph.calendar_update_event(self.g, {'id': 'ONE', 'recurrence': ['RRULE:FREQ=DAILY;COUNT=3']}, by='owner')
        body = self.g.writes()[-1][3]
        self.assertEqual(body['recurrence']['range']['startDate'], '2027-01-06')
        with self.assertRaises(graph.BadArgs):
            graph.calendar_update_event(self.g, {'id': 'OC1', 'recurrence': ['RRULE:FREQ=DAILY']})
        with self.assertRaises(graph.BadArgs):
            graph.calendar_update_event(self.g, {'id': 'ONE', 'recurrence': []})

    def test_series_pattern_changed_and_stopped(self):
        graph.calendar_update_event(self.g, {'id': 'OC1', 'scope': 'series', 'title': 'Standup', 'recurrence': ['RRULE:FREQ=DAILY;UNTIL=20270115T165900Z']}, by='owner')
        method, url, _, body = self.g.writes()[-1]
        self.assertEqual((method, url.rsplit('/', 1)[-1]), ('PATCH', 'SM1'))
        self.assertEqual(body['recurrence'], {'pattern': {'type': 'daily', 'interval': 1},
                                              'range': {'type': 'endDate', 'startDate': '2027-01-04', 'endDate': '2027-01-15', 'recurrenceTimeZone': 'Asia/Bangkok'}})
        self.assertEqual(body['subject'], 'Standup')
        self.assertNotIn('start', body)
        graph.calendar_update_event(self.g, {'id': 'SM1', 'scope': 'series', 'recurrence': []}, by='owner')
        stopped = self.g.writes()[-1][3]['recurrence']
        self.assertEqual((stopped['range']['type'], stopped['range']['numberOfOccurrences'], stopped['range']['startDate']), ('numbered', 1, '2027-01-04'))

    def test_offset_times_repeat_on_the_local_day(self):
        # 06:00 Bangkok on Monday is 23:00 UTC on Sunday: the pattern must count in Bangkok.
        graph.calendar_create_event(self.g, {'title': 'Run', 'start': '2027-01-04T06:00:00+07:00', 'end': '2027-01-04T07:00:00+07:00',
                                             'time_zone': 'Asia/Bangkok', 'recurrence': ['RRULE:FREQ=WEEKLY']}, by='owner')
        body = self.g.writes()[-1][3]
        self.assertEqual(body['start'], {'dateTime': '2027-01-04T06:00:00', 'timeZone': 'Asia/Bangkok'})
        self.assertEqual((body['recurrence']['pattern']['daysOfWeek'], body['recurrence']['range']['startDate']), (['monday'], '2027-01-04'))
        with self.assertRaises(graph.BadArgs):
            graph.calendar_create_event(self.g, {'title': 'Run', 'start': '2027-01-04T06:00:00+07:00', 'end': '2027-01-04T07:00:00+07:00',
                                                 'recurrence': ['RRULE:FREQ=WEEKLY']})

    def test_series_to_tuesday_moves_its_weekdays(self):
        graph.calendar_update_event(self.g, {'id': 'OC1', 'scope': 'series', 'shift_start_minutes': 1440, 'shift_end_minutes': 1440}, by='owner')
        body = self.g.writes()[-1][3]
        self.assertEqual(body['start'], {'dateTime': '2027-01-05T10:00:00', 'timeZone': 'Asia/Bangkok'})
        self.assertEqual(body['recurrence']['pattern']['daysOfWeek'], ['tuesday', 'thursday'])
        self.assertEqual((body['recurrence']['range']['startDate'], body['recurrence']['range']['endDate']), ('2027-01-05', '2027-02-02'))
        # The same day keeps the pattern as it is.
        graph.calendar_update_event(self.g, {'id': 'SM1', 'scope': 'series', 'shift_start_minutes': 60, 'shift_end_minutes': 60}, by='owner')
        self.assertNotIn('recurrence', self.g.writes()[-1][3])

    def test_all_day_series_moves_by_days(self):
        graph.calendar_update_event(self.g, {'id': 'AD', 'scope': 'series', 'shift_start_minutes': -1440, 'shift_end_minutes': -1440}, by='owner')
        body = self.g.writes()[-1][3]
        self.assertEqual((body['start']['dateTime'], body['recurrence']['pattern']['daysOfWeek']), ('2027-01-08T00:00:00', ['friday']))
        self.assertEqual(body['recurrence']['range'], {'type': 'noEnd', 'startDate': '2027-01-08', 'endDate': '0001-01-01'})
        with self.assertRaises(graph.BadArgs):
            graph.calendar_update_event(self.g, {'id': 'AD', 'scope': 'series', 'shift_start_minutes': 60, 'shift_end_minutes': 60})

    def test_set_dates_refuse_a_day_move(self):
        with self.assertRaises(graph.BadArgs):
            graph.calendar_update_event(self.g, {'id': 'MON', 'scope': 'series', 'shift_start_minutes': 1440, 'shift_end_minutes': 1440})
        self.assertFalse(self.g.writes())

    def test_listed_and_described(self):
        self.assertIn('recurrence', graph.FEATURES)
        self.assertIn('series_move_day', graph.FEATURES)
        tools = {t['name']: t for t in graph.mcp_tools()}
        for name in ('calendar_create_event', 'calendar_update_event'):
            self.assertIn('recurrence', tools[name]['inputSchema']['properties'])


if __name__ == '__main__':
    unittest.main()
