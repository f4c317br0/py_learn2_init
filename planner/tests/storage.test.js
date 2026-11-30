import test from 'node:test';
import assert from 'node:assert/strict';
import { decodeSchedule, encodeSchedule, readSchedule, readTemplates, readTheme, STORAGE_KEY, TEMPLATE_STORAGE_KEY, THEME_KEY, writeSchedule, writeTemplates, writeTheme } from '../src/storage.js';

class MemoryStorage {
  values = new Map();
  getItem(key) { return this.values.get(key) ?? null; }
  setItem(key, value) { this.values.set(key, String(value)); }
}

const valid = { id: 'id-1', date: '2026-10-01', start: '09:00', end: '10:00', title: 'Планирование', note: '', category: 'work' };
const validTemplate = { id: 'template-1', weekday: 0, start: '07:00', end: '07:30', title: 'Зарядка', note: '', category: 'personal' };

test('reads and writes a versioned schedule', () => {
  const storage = new MemoryStorage();
  assert.deepEqual(readSchedule(storage), { events: [], warning: '' });
  assert.deepEqual(writeSchedule([valid], storage), { ok: true, error: '' });
  assert.deepEqual(readSchedule(storage), { events: [valid], warning: '' });
});

test('recovers from invalid or unknown stored data', () => {
  const storage = new MemoryStorage();
  storage.setItem(STORAGE_KEY, '{broken');
  assert.equal(readSchedule(storage).events.length, 0);
  assert.match(readSchedule(storage).warning, /Не удалось прочитать/);
  storage.setItem(STORAGE_KEY, JSON.stringify({ version: 88, events: [valid] }));
  assert.match(readSchedule(storage).warning, /повреждено|неизвестного формата/);
  storage.setItem(STORAGE_KEY, JSON.stringify({ version: 1, events: [{ ...valid, end: '09:00' }] }));
  assert.match(readSchedule(storage).warning, /повреждено|неизвестного формата/);
});

test('reports storage access and quota failures', () => {
  const failingStorage = { getItem() { throw new Error('blocked'); }, setItem() { throw new Error('quota'); } };
  assert.match(readSchedule(failingStorage).warning, /хранилища/);
  assert.equal(writeSchedule([valid], failingStorage).ok, false);
  assert.equal(writeTheme('dark', failingStorage), false);
});

test('exports and imports schedule while rejecting invalid imports', () => {
  const text = encodeSchedule([valid]);
  assert.deepEqual(decodeSchedule(text), { ok: true, events: [valid], templates: [] });
  assert.equal(decodeSchedule('not json').ok, false);
  assert.equal(decodeSchedule(JSON.stringify({ version: 1, events: [{ ...valid, category: 'unknown' }] })).ok, false);
  assert.equal(decodeSchedule(JSON.stringify({ version: 2, events: [valid] })).ok, false);
});

test('stores recurring templates independently and preserves old schedules', () => {
  const storage = new MemoryStorage();
  assert.deepEqual(readTemplates(storage), { templates: [], warning: '' });
  assert.deepEqual(writeTemplates([validTemplate], storage), { ok: true, error: '' });
  assert.deepEqual(readTemplates(storage), { templates: [validTemplate], warning: '' });
  storage.setItem(TEMPLATE_STORAGE_KEY, JSON.stringify({ version: 1, templates: [{ ...validTemplate, weekday: 9 }] }));
  assert.equal(readTemplates(storage).templates.length, 0);
  writeSchedule([valid], storage);
  assert.deepEqual(readSchedule(storage).events, [valid]);
  assert.equal(storage.getItem(TEMPLATE_STORAGE_KEY) !== null, true);
});

test('exports templates and accepts old event-only imports', () => {
  const text = encodeSchedule([valid], [validTemplate]);
  assert.deepEqual(decodeSchedule(text), { ok: true, events: [valid], templates: [validTemplate] });
  assert.deepEqual(decodeSchedule(JSON.stringify({ version: 1, events: [valid] })), { ok: true, events: [valid], templates: null });
  assert.equal(decodeSchedule(JSON.stringify({ version: 1, events: [valid], templates: [{ ...validTemplate, weekday: 8 }] })).ok, false);
});

test('persists theme independently from schedule', () => {
  const storage = new MemoryStorage();
  assert.equal(readTheme(storage), 'light');
  assert.equal(writeTheme('dark', storage), true);
  assert.equal(readTheme(storage), 'dark');
  assert.equal(storage.getItem(STORAGE_KEY), null);
  assert.equal(storage.getItem(THEME_KEY), 'dark');
});
