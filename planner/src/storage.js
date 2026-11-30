import { CATEGORIES, validateEvent, validateTemplate } from './model.js';

export const STORAGE_KEY = 'week-planner.schedule';
export const TEMPLATE_STORAGE_KEY = 'week-planner.templates';
export const THEME_KEY = 'week-planner.theme';
export const DATA_VERSION = 1;

export function readSchedule(storage) {
  try {
    storage ??= globalThis.localStorage;
    const raw = storage.getItem(STORAGE_KEY);
    if (!raw) return { events: [], warning: '' };
    const parsed = JSON.parse(raw);
    if (parsed?.version !== DATA_VERSION || !Array.isArray(parsed.events)
      || !parsed.events.every(isValidStoredEvent)) {
      return { events: [], warning: 'Сохранённое расписание повреждено или имеет неизвестный формат. Начато новое.' };
    }
    return { events: parsed.events, warning: '' };
  } catch {
    return { events: [], warning: 'Не удалось прочитать расписание из браузера. Проверьте настройки хранилища.' };
  }
}

export function writeSchedule(events, storage) {
  try {
    storage ??= globalThis.localStorage;
    storage.setItem(STORAGE_KEY, JSON.stringify({ version: DATA_VERSION, events }));
    return { ok: true, error: '' };
  } catch {
    return { ok: false, error: 'Не удалось сохранить изменения. Проверьте свободное место и настройки браузера.' };
  }
}

export function readTemplates(storage) {
  try {
    storage ??= globalThis.localStorage;
    const raw = storage.getItem(TEMPLATE_STORAGE_KEY);
    if (!raw) return { templates: [], warning: '' };
    const parsed = JSON.parse(raw);
    if (parsed?.version !== DATA_VERSION || !Array.isArray(parsed.templates)
      || !parsed.templates.every(isValidStoredTemplate)) {
      return { templates: [], warning: 'Шаблон недели повреждён. Начато новое повторяющееся расписание.' };
    }
    return { templates: parsed.templates, warning: '' };
  } catch {
    return { templates: [], warning: 'Не удалось прочитать шаблон недели из браузера.' };
  }
}

export function writeTemplates(templates, storage) {
  try {
    storage ??= globalThis.localStorage;
    storage.setItem(TEMPLATE_STORAGE_KEY, JSON.stringify({ version: DATA_VERSION, templates }));
    return { ok: true, error: '' };
  } catch {
    return { ok: false, error: 'Не удалось сохранить шаблон недели.' };
  }
}

export function encodeSchedule(events, templates = []) {

  return JSON.stringify({ version: DATA_VERSION, exportedAt: new Date().toISOString(), events, templates }, null, 2);
}

export function decodeSchedule(text) {
  let parsed;
  try {
    parsed = JSON.parse(text);
  } catch {
    return { ok: false, error: 'Файл не является корректным JSON.' };
  }
  if (parsed?.version !== DATA_VERSION || !Array.isArray(parsed.events)
    || !parsed.events.every(isValidStoredEvent)
    || (parsed.templates !== undefined && (!Array.isArray(parsed.templates) || !parsed.templates.every(isValidStoredTemplate)))) {
    return { ok: false, error: 'Формат файла или данные расписания не поддерживаются.' };
  }
  return { ok: true, events: parsed.events, templates: parsed.templates ?? null };
}

export function readTheme(storage) {
  try {
    storage ??= globalThis.localStorage;
    const theme = storage.getItem(THEME_KEY);
    return theme === 'light' || theme === 'dark' ? theme : 'light';
  } catch {
    return 'light';
  }
}

export function writeTheme(theme, storage) {
  try {
    storage ??= globalThis.localStorage;
    storage.setItem(THEME_KEY, theme);
    return true;
  } catch {
    return false;
  }
}

function isValidStoredEvent(event) {
  return !validateEvent(event) && Object.keys(event).every((key) =>
    ['id', 'date', 'start', 'end', 'title', 'note', 'category'].includes(key))
    && Object.hasOwn(CATEGORIES, event.category);
}

function isValidStoredTemplate(template) {
  return !validateTemplate(template) && Object.keys(template).every((key) =>
    ['id', 'weekday', 'start', 'end', 'title', 'note', 'category'].includes(key))
    && Object.hasOwn(CATEGORIES, template.category);
}
