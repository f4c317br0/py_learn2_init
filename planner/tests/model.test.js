import test from 'node:test';
import assert from 'node:assert/strict';
import { findOverlaps, findTemplateOverlaps, sortEvents, sortTemplates, validateEvent, validateTemplate } from '../src/model.js';
import { minutesToTime, startOfWeek, timeToMinutes } from '../src/time.js';

function item(id, date, start, end, extra = {}) {
  return { id, date, start, end, title: id, note: '', category: 'personal', ...extra };
}

test('converts strict 24-hour times to and from minutes', () => {
  assert.equal(timeToMinutes('00:00'), 0);
  assert.equal(timeToMinutes('23:59'), 1439);
  assert.equal(minutesToTime(555), '09:15');
  assert.throws(() => timeToMinutes('24:00'), RangeError);
  assert.throws(() => timeToMinutes('9:00'), RangeError);
  assert.throws(() => minutesToTime(1440), RangeError);
});

test('week starts on Monday and handles Sunday', () => {
  assert.equal(startOfWeek(new Date(2026, 8, 27)).getDate(), 21);
  assert.equal(startOfWeek(new Date(2026, 8, 27)).getDay(), 1);
});

test('validates event fields and requires an end after start', () => {
  assert.equal(validateEvent(item('a', '2026-10-01', '09:00', '10:00')), '');
  assert.match(validateEvent(item('a', '2026-10-01', '10:00', '10:00')), /позже начала/);
  assert.match(validateEvent(item('a', '2026-10-01', '10:00', '09:00')), /позже начала/);
  assert.notEqual(validateEvent(item('a', '2026-10-01', 'bad', '09:00')), '');
  assert.notEqual(validateEvent(item('a', '2026-10-01', '09:00', '10:00', { category: 'other' })), '');
  assert.notEqual(validateEvent(item('a', '2026-10-01', '09:00', '10:00', { title: '  ' })), '');
});

test('sorts by date, start and end without mutating input', () => {
  const input = [item('late', '2026-10-02', '11:00', '12:00'), item('second', '2026-10-01', '10:00', '11:00'), item('first', '2026-10-01', '09:00', '10:00')];
  assert.deepEqual(sortEvents(input).map((event) => event.id), ['first', 'second', 'late']);
  assert.equal(input[0].id, 'late');
});

test('validates, sorts and detects overlaps in recurring weekly templates', () => {
  const templates = [
    { id: 'later', weekday: 1, start: '11:00', end: '12:00', title: 'later', note: '', category: 'personal' },
    { id: 'first', weekday: 0, start: '09:00', end: '10:00', title: 'first', note: '', category: 'personal' },
    { id: 'overlap', weekday: 0, start: '09:30', end: '10:30', title: 'overlap', note: '', category: 'personal' },
  ];
  assert.equal(validateTemplate(templates[0]), '');
  assert.notEqual(validateTemplate({ ...templates[0], weekday: 7 }), '');
  assert.deepEqual(sortTemplates(templates).map((item) => item.id), ['first', 'overlap', 'later']);
  assert.deepEqual(findTemplateOverlaps(templates), [['first', 'overlap']]);
});

test('reports same-day overlaps but not adjacent events or other days', () => {
  const events = [
    item('one', '2026-10-01', '09:00', '10:00'),
    item('touching', '2026-10-01', '10:00', '11:00'),
    item('overlap', '2026-10-01', '09:30', '10:30'),
    item('other-day', '2026-10-02', '09:30', '10:30'),
  ];
  assert.deepEqual(findOverlaps(events), [['one', 'overlap'], ['overlap', 'touching']]);
});
