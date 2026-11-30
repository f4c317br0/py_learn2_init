import { timeToMinutes } from './time.js';

export const CATEGORIES = Object.freeze({
  work: 'Работа',
  study: 'Учёба',
  personal: 'Личное',
  rest: 'Отдых',
});

export const WEEKDAYS = Object.freeze(['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']);

export function validateEvent(event) {
  if (!event || typeof event !== 'object') return 'Проверьте данные события.';
  if (typeof event.id !== 'string' || !event.id.trim()) return 'У события должен быть идентификатор.';
  if (typeof event.date !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(event.date)) return 'Выберите день события.';
  if (typeof event.title !== 'string' || !event.title.trim()) return 'Добавьте название занятия.';
  if (event.title.trim().length > 100) return 'Название должно быть короче 100 символов.';
  if (typeof event.note !== 'string' || event.note.length > 500) return 'Заметка должна быть короче 500 символов.';
  if (!Object.hasOwn(CATEGORIES, event.category)) return 'Выберите категорию.';
  try {
    if (timeToMinutes(event.start) >= timeToMinutes(event.end)) return 'Время окончания должно быть позже начала.';
  } catch {
    return 'Проверьте время начала и окончания.';
  }
  return '';
}

export function sortEvents(events) {
  return [...events].sort((a, b) => a.date.localeCompare(b.date)
    || a.start.localeCompare(b.start)
    || a.end.localeCompare(b.end)
    || a.title.localeCompare(b.title, 'ru'));
}

export function findOverlaps(events) {
  const sorted = sortEvents(events);
  const overlaps = [];
  for (let i = 0; i < sorted.length; i += 1) {
    const first = sorted[i];
    const firstEnd = timeToMinutes(first.end);
    for (let j = i + 1; j < sorted.length && sorted[j].date === first.date; j += 1) {
      const second = sorted[j];
      if (timeToMinutes(second.start) >= firstEnd) break;
      overlaps.push([first.id, second.id]);
    }
  }
  return overlaps;
}

export function normalizeEvent(event) {
  return {
    id: event.id,
    date: event.date,
    start: event.start,
    end: event.end,
    title: event.title.trim(),
    note: event.note.trim(),
    category: event.category,
  };
}

export function validateTemplate(template) {
  if (!template || typeof template !== 'object') return 'Проверьте данные занятия.';
  if (typeof template.id !== 'string' || !template.id.trim()) return 'У занятия должен быть идентификатор.';
  if (!Number.isInteger(template.weekday) || template.weekday < 0 || template.weekday > 6) return 'Выберите день недели.';
  const error = validateEvent({ ...template, date: '2026-01-01' });
  return error;
}

export function normalizeTemplate(template) {
  return {
    id: template.id,
    weekday: Number(template.weekday),
    start: template.start,
    end: template.end,
    title: template.title.trim(),
    note: template.note.trim(),
    category: template.category,
  };
}

export function sortTemplates(templates) {
  return [...templates].sort((a, b) => a.weekday - b.weekday
    || a.start.localeCompare(b.start)
    || a.end.localeCompare(b.end)
    || a.title.localeCompare(b.title, 'ru'));
}

export function findTemplateOverlaps(templates) {
  const sorted = sortTemplates(templates);
  const overlaps = [];
  for (let i = 0; i < sorted.length; i += 1) {
    const first = sorted[i];
    const firstEnd = timeToMinutes(first.end);
    for (let j = i + 1; j < sorted.length && sorted[j].weekday === first.weekday; j += 1) {
      const second = sorted[j];
      if (timeToMinutes(second.start) >= firstEnd) break;
      overlaps.push([first.id, second.id]);
    }
  }
  return overlaps;
}
