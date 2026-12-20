"""Contract 1.9 (wizard-calendar#111): Busy / Free, visibility, the event's one reminder, an online meeting and an end in
another time zone, on Outlook events."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
import graph  # noqa: E402


class Recorder:
    def __init__(self, providers=('teamsForBusiness',), default='teamsForBusiness'):
        self.calls, self.providers, self.default = [], list(providers), default

    def __call__(self, method, url, query=None, body=None, headers=None):
        self.calls.append((method, url, copy.deepcopy(query), copy.deepcopy(body)))
        if method == 'GET':
            return {'allowedOnlineMeetingProviders': self.providers, 'defaultOnlineMeetingProvider': self.default}
        return {'id': 'E1', 'subject': 'x', 'showAs': 'free', 'sensitivity': 'private', 'isReminderOn': True,
                'reminderMinutesBeforeStart': 30, 'onlineMeeting': {'joinUrl': 'https://teams.microsoft.com/l/x'},
                'start': {'dateTime': '2026-11-02T03:00:00.0000000', 'timeZone': 'UTC'},
                'end': {'dateTime': '2026-11-02T04:00:00.0000000', 'timeZone': 'UTC'}}


EVENT = {'title': 'Plan', 'start': '2026-11-02T10:00', 'end': '2026-11-02T11:00', 'time_zone': 'Asia/Bangkok'}


class Details(unittest.TestCase):
    def test_create_with_details(self):
        call = Recorder()
        out = graph.calendar_create_event(call, dict(EVENT, busy=False, visibility='private', reminders=[30], add_meet=True))
        self.assertEqual(call.calls[0][0], 'GET')  # which online meeting kind this calendar allows
        method, url, _, body = call.calls[1]
        self.assertEqual((method, url), ('POST', f'{graph.GRAPH}/me/events'))
        self.assertEqual((body['showAs'], body['sensitivity'], body['isReminderOn'], body['reminderMinutesBeforeStart']),
                         ('free', 'private', True, 30))
        self.assertEqual((body['isOnlineMeeting'], body['onlineMeetingProvider']), (True, 'teamsForBusiness'))
        e = out['event']
        self.assertEqual((e['busy'], e['visibility'], e['reminders'], e['online_meeting'], e['color']),
                         (False, 'private', [30], 'https://teams.microsoft.com/l/x', ''))

    def test_personal_account_uses_its_own_meeting_kind(self):
        call = Recorder(providers=['skypeForConsumer'], default='skypeForConsumer')
        graph.calendar_update_event(call, {'id': 'E1', 'add_meet': True})
        self.assertEqual(call.calls[-1][3]['onlineMeetingProvider'], 'skypeForConsumer')
        with self.assertRaises(graph.BadArgs):
            graph.calendar_update_event(Recorder(providers=[], default=None), {'id': 'E1', 'add_meet': True})

    def test_update_only_what_is_given(self):
        call = Recorder()
        graph.calendar_update_event(call, {'id': 'E1', 'reminders': []})
        self.assertEqual(call.calls[-1][3]['isReminderOn'], False)
        self.assertNotIn('showAs', call.calls[-1][3])
        self.assertNotIn('isOnlineMeeting', call.calls[-1][3])
        self.assertEqual([c[0] for c in call.calls], ['PATCH'], 'no meeting lookup without add_meet')
        graph.calendar_update_event(call, {'id': 'E1', 'reminders': 'default', 'visibility': 'public', 'busy': True})
        body = call.calls[-1][3]
        self.assertEqual((body['isReminderOn'], body['reminderMinutesBeforeStart'], body['sensitivity'], body['showAs']),
                         (True, 15, 'normal', 'busy'))

    def test_end_in_another_zone(self):
        call = Recorder()
        graph.calendar_create_event(call, dict(EVENT, end='2026-11-02T17:30', end_time_zone='Asia/Tokyo'))
        body = call.calls[-1][3]
        self.assertEqual(body['start'], {'dateTime': '2026-11-02T10:00', 'timeZone': 'Asia/Bangkok'})
        self.assertEqual(body['end'], {'dateTime': '2026-11-02T17:30', 'timeZone': 'Asia/Tokyo'})

    def test_reads_defaults(self):
        e = graph._event({'id': 'P', 'start': {'dateTime': '2026-11-02T03:00:00', 'timeZone': 'UTC'},
                          'end': {'dateTime': '2026-11-02T04:00:00', 'timeZone': 'UTC'}, 'showAs': 'tentative',
                          'sensitivity': 'normal'}, 'primary')
        self.assertEqual((e['busy'], e['visibility'], e['color']), (True, 'default', ''))

    def test_bad_values_refused_before_any_call(self):
        call = Recorder()
        for bad in ({'busy': 'yes'}, {'visibility': 'confidential'}, {'reminders': [10, 30]}, {'reminders': [-1]},
                    {'reminders': [True]}, {'add_meet': 'yes'}, {'color': '5'}):
            with self.assertRaises(graph.BadArgs, msg=bad):
                graph.calendar_update_event(call, {'id': 'E1', **bad})
        self.assertEqual(call.calls, [])

    def test_tools_and_features(self):
        schemas = {name: schema for name, _, _, schema in graph.SCHEMAS}
        for tool in ('calendar_create_event', 'calendar_update_event'):
            for key in ('busy', 'visibility', 'reminders', 'add_meet', 'end_time_zone'):
                self.assertIn(key, schemas[tool]['properties'])
        self.assertEqual(graph.FEATURES, ['busy', 'visibility', 'reminders', 'reminders_one', 'meet', 'recurrence', 'series_move_day', 'end_time_zone'])
        self.assertNotIn('color', graph.FEATURES)


if __name__ == '__main__':
    unittest.main()
