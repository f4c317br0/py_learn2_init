import { CATEGORIES } from './model.js';
import { minutesToTime, timeToMinutes, dateKey } from './time.js';

const HOURS_START = 0;
const HOURS_END = 24;
const HOUR_HEIGHT = 64;
const GRID_HEIGHT = (HOURS_END - HOURS_START) * HOUR_HEIGHT;
const DAY_NAMES = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт', 'Сб', 'Вс'];
const LONG_DAY_NAMES = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье'];
const ruDate = new Intl.DateTimeFormat('ru-RU', { day: 'numeric', month: 'short' });

export function renderWeek(root, { weekStart, events, selectedDate, overlaps, onQuickAdd, onEdit, onDuplicate }) {
  const days = Array.from({ length: 7 }, (_, index) => {
    const date = new Date(weekStart);
    date.setDate(weekStart.getDate() + index);
    return date;
  });
  const overlapIds = new Set(overlaps.flat());
  root.innerHTML = `<div class="week-grid" style="--day-count:7"><div class="time-head"></div>${days.map((day, i) => dayHeader(day, i, selectedDate)).join('')}<div class="time-axis">${Array.from({ length: HOURS_END - HOURS_START + 1 }, (_, i) => `<span style="top:${i * HOUR_HEIGHT}px">${String(HOURS_START + i).padStart(2, '0')}:00</span>`).join('')}</div>${days.map((day) => dayColumn(day, events, overlapIds)).join('')}</div>`;
  root.querySelectorAll('.day-column').forEach((column) => {
    column.addEventListener('click', (event) => {
      if (event.target.closest('.event-card')) return;
      const rect = column.getBoundingClientRect();
      const y = event.clientY - rect.top;
      const minutes = Math.round((y / HOUR_HEIGHT * 60 + HOURS_START * 60) / 15) * 15;
      const bounded = Math.max(HOURS_START * 60, Math.min((HOURS_END - 1) * 60 + 45, minutes));
      onQuickAdd(column.dataset.date, minutesToTime(bounded));
    });
  });
  wireEventCards(root, { onEdit, onDuplicate });
}

function dayHeader(day, index, selectedDate) {
  const today = dateKey(day) === dateKey(new Date());
  const selected = dateKey(day) === selectedDate;
  return `<div class="day-head ${today ? 'is-today' : ''} ${selected ? 'is-selected' : ''}" data-date="${dateKey(day)}"><span class="day-name">${DAY_NAMES[index]}</span><span class="day-number">${day.getDate()}</span></div>`;
}

function dayColumn(day, events, overlapIds) {
  const key = dateKey(day);
  const dayEvents = events.filter((item) => item.date === key);
  const hourLines = Array.from({ length: HOURS_END - HOURS_START }, (_, i) => `<i style="top:${i * HOUR_HEIGHT}px"></i>`).join('');
  const cards = dayEvents.map((event) => {
    const start = timeToMinutes(event.start);
    const end = timeToMinutes(event.end);
    const top = Math.max(0, (start - HOURS_START * 60) / 60 * HOUR_HEIGHT);
    const height = Math.max(27, (end - start) / 60 * HOUR_HEIGHT - 3);
    const overlap = overlapIds.has(event.id);
    return `<button class="event-card category-${event.category} ${overlap ? 'has-overlap' : ''}" type="button" data-event-id="${escapeAttr(event.id)}" style="top:${top}px;height:${height}px" aria-label="${escapeAttr(`${event.start}–${event.end} ${event.title}${overlap ? ', пересечение' : ''}`)}"><span class="event-time">${event.start}–${event.end}</span><span class="event-title">${escapeHtml(event.title)}</span>${overlap ? '<span class="overlap-mark" title="Есть пересечение">!</span>' : ''}</button>`;
  }).join('');
  return `<div class="day-column ${key === dateKey(new Date()) ? 'is-today' : ''}" data-date="${key}" style="height:${GRID_HEIGHT}px">${hourLines}${cards}</div>`;
}

export function renderTemplates(root, { templates, overlaps, selectedWeekday, onQuickAdd, onEdit }) {
  const overlapIds = new Set(overlaps.flat());
  const columns = WEEKDAY_NAMES.map((name, weekday) => {
    const dayTemplates = templates.filter((item) => item.weekday === weekday);
    const cards = dayTemplates.map((item) => templateCard(item, overlapIds.has(item.id))).join('');
    return `<section class="template-day ${weekday === selectedWeekday ? 'is-selected' : ''}" data-weekday="${weekday}"><header><span>${name.short}</span><b>${name.long}</b></header><div class="template-day-body" style="height:${GRID_HEIGHT}px">${Array.from({ length: HOURS_END }, (_, hour) => `<i style="top:${hour * HOUR_HEIGHT}px"></i>`).join('')}${cards || '<p class="template-empty">Свободно</p>'}</div></section>`;
  }).join('');
  root.innerHTML = `<div class="template-grid">${columns}</div>`;
  root.querySelectorAll('.template-day-body').forEach((column) => column.addEventListener('click', (event) => {
    if (event.target.closest('.event-card')) return;
    const day = Number(column.closest('.template-day').dataset.weekday);
    const rect = column.getBoundingClientRect();
    const minutes = Math.round((event.clientY - rect.top) / HOUR_HEIGHT * 60 / 15) * 15;
    onQuickAdd(day, minutesToTime(Math.max(0, Math.min(23 * 60 + 45, minutes))));
  }));
  root.querySelectorAll('[data-template-id]').forEach((button) => button.addEventListener('click', () => onEdit(button.dataset.templateId)));
}

function templateCard(item, overlap) {
  const top = timeToMinutes(item.start) / 60 * HOUR_HEIGHT;
  const height = Math.max(27, (timeToMinutes(item.end) - timeToMinutes(item.start)) / 60 * HOUR_HEIGHT - 3);
  return `<button class="event-card category-${item.category} ${overlap ? 'has-overlap' : ''}" type="button" data-template-id="${escapeAttr(item.id)}" style="top:${top}px;height:${height}px"><span class="event-time">${item.start}–${item.end}</span><span class="event-title">${escapeHtml(item.title)}</span>${overlap ? '<span class="overlap-mark">!</span>' : ''}</button>`;
}

const WEEKDAY_NAMES = [
  { short: 'Пн', long: 'Понедельник' }, { short: 'Вт', long: 'Вторник' }, { short: 'Ср', long: 'Среда' },
  { short: 'Чт', long: 'Четверг' }, { short: 'Пт', long: 'Пятница' }, { short: 'Сб', long: 'Суббота' }, { short: 'Вс', long: 'Воскресенье' },
];

export function renderMobile(root, { days, events, selectedDate, overlaps, onEdit, onDuplicate }) {
  const overlapIds = new Set(overlaps.flat());
  const selected = days.find((day) => dateKey(day) === selectedDate) ?? days[0];
  const date = dateKey(selected);
  const list = events.filter((event) => event.date === date).map((event) => mobileEvent(event, overlapIds.has(event.id))).join('');
  root.innerHTML = `<div class="mobile-day-picker" role="tablist" aria-label="День недели">${days.map((day, index) => `<button class="mobile-day ${dateKey(day) === selectedDate ? 'active' : ''} ${dateKey(day) === dateKey(new Date()) ? 'is-today' : ''}" type="button" role="tab" aria-selected="${dateKey(day) === selectedDate}" data-date="${dateKey(day)}"><span>${DAY_NAMES[index]}</span><b>${day.getDate()}</b></button>`).join('')}</div><section class="mobile-day-content"><div class="mobile-date-heading"><div><span>${LONG_DAY_NAMES[(selected.getDay() + 6) % 7]}</span><strong>${ruDate.format(selected)}</strong></div><button class="small-add" type="button" data-add-date="${date}">＋ Добавить</button></div>${list ? `<div class="mobile-event-list">${list}</div>` : '<p class="empty-day">Пока свободно — можно оставить так или добавить дело.</p>'}</section>`;
  root.querySelectorAll('.mobile-day').forEach((button) => button.addEventListener('click', () => {
    root.dispatchEvent(new CustomEvent('planner:select-day', { detail: button.dataset.date, bubbles: true }));
  }));
  root.querySelector('[data-add-date]')?.addEventListener('click', () => {
    root.dispatchEvent(new CustomEvent('planner:add-event', { detail: { date, start: '09:00' }, bubbles: true }));
  });
  wireEventCards(root, { onEdit, onDuplicate });
}

function mobileEvent(event, overlap) {
  return `<article class="mobile-event category-${event.category} ${overlap ? 'has-overlap' : ''}"><div class="mobile-event-time">${event.start}<span></span>${event.end}</div><button class="mobile-event-body" type="button" data-event-id="${escapeAttr(event.id)}"><span class="mobile-event-heading"><b>${escapeHtml(event.title)}</b>${overlap ? '<i class="overlap-pill">Пересечение</i>' : ''}</span><span class="mobile-event-meta">${CATEGORIES[event.category]}${event.note ? ` · ${escapeHtml(event.note)}` : ''}</span></button><button class="more-button" type="button" data-duplicate-id="${escapeAttr(event.id)}" aria-label="Дублировать событие">•••</button></article>`;
}

function wireEventCards(root, { onEdit, onDuplicate }) {
  root.querySelectorAll('[data-event-id]').forEach((button) => button.addEventListener('click', () => onEdit(button.dataset.eventId)));
  root.querySelectorAll('[data-duplicate-id]').forEach((button) => button.addEventListener('click', (event) => {
    event.stopPropagation();
    onDuplicate(button.dataset.duplicateId);
  }));
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[char]);
}

function escapeAttr(value) {
  return escapeHtml(value);
}
