import { CATEGORIES, findOverlaps, findTemplateOverlaps, normalizeEvent, normalizeTemplate, sortEvents, sortTemplates, validateEvent, validateTemplate } from './model.js';
import { dateKey, formatWeekRange, minutesToTime, startOfWeek, timeToMinutes } from './time.js';
import { decodeSchedule, encodeSchedule, readSchedule, readTemplates, readTheme, writeSchedule, writeTemplates, writeTheme } from './storage.js';
import { renderMobile, renderTemplates, renderWeek } from './render.js';

const $ = (selector) => document.querySelector(selector);
const weekRoot = $('#week-view');
const mobileRoot = $('#mobile-view');
const weeklyRoot = $('#weekly-view');
const dialog = $('#event-dialog');
const templateDialog = $('#template-dialog');
const duplicateDialog = $('#duplicate-dialog');
const state = {
  events: [],
  templates: [],
  viewMode: 'weekly',
  selectedWeekday: (new Date().getDay() + 6) % 7,
  weekStart: startOfWeek(new Date()),
  selectedDate: dateKey(new Date()),
  formContext: null,
  duplicateId: null,
  toastTimer: null,
};

const loaded = readSchedule();
const loadedTemplates = readTemplates();
state.events = loaded.events;
state.templates = loadedTemplates.templates;
applyTheme(readTheme());
if (loaded.warning) showToast(loaded.warning);
if (loadedTemplates.warning) showToast(loadedTemplates.warning);
render();

$('#weekly-tab').addEventListener('click', () => switchView('weekly'));
$('#calendar-tab').addEventListener('click', () => switchView('calendar'));
$('#add-template-button').addEventListener('click', () => openTemplateForm({ weekday: state.selectedWeekday, start: '09:00' }));
$('#close-template').addEventListener('click', () => templateDialog.close());
$('#delete-template').addEventListener('click', deleteCurrentTemplate);
$('#template-form').addEventListener('submit', saveTemplate);
$('#previous-week').addEventListener('click', () => changeWeek(-7));
$('#next-week').addEventListener('click', () => changeWeek(7));
$('#today-button').addEventListener('click', () => {
  const today = new Date();
  state.weekStart = startOfWeek(today);
  state.selectedDate = dateKey(today);
  render();
});
$('#theme-toggle').addEventListener('click', toggleTheme);
$('#add-button').addEventListener('click', () => openEventForm({ date: state.selectedDate, start: '09:00' }));
$('#close-dialog').addEventListener('click', () => dialog.close());
$('#close-duplicate').addEventListener('click', () => duplicateDialog.close());
$('#delete-event').addEventListener('click', deleteCurrentEvent);
$('#duplicate-event').addEventListener('click', () => {
  const id = $('#event-id').value;
  dialog.close();
  openDuplicateForm(id);
});
$('#event-form').addEventListener('submit', saveEvent);
$('#duplicate-form').addEventListener('submit', duplicateEvent);
$('#export-button').addEventListener('click', exportSchedule);
$('#import-button').addEventListener('click', () => $('#import-file').click());
$('#import-file').addEventListener('change', importSchedule);

mobileRoot.addEventListener('planner:select-day', (event) => {
  state.selectedDate = event.detail;
  render();
});
mobileRoot.addEventListener('planner:add-event', (event) => openEventForm(event.detail));

function switchView(mode) {
  state.viewMode = mode;
  $('#weekly-tab').classList.toggle('active', mode === 'weekly');
  $('#calendar-tab').classList.toggle('active', mode === 'calendar');
  $('#weekly-panel').classList.toggle('hidden', mode !== 'weekly');
  $('#weekly-heading').classList.toggle('hidden', mode !== 'weekly');
  $('#calendar-panel').classList.toggle('hidden', mode !== 'calendar');
  $('#calendar-heading').classList.toggle('hidden', mode !== 'calendar');
  $('#calendar-actions').classList.toggle('hidden', mode !== 'calendar');
  $('#add-template-button').classList.toggle('hidden', mode !== 'weekly');
  $('#add-button').classList.toggle('hidden', mode === 'weekly');
  render();
}

function switchViewState() {
  const mode = state.viewMode;
  $('#weekly-tab').classList.toggle('active', mode === 'weekly');
  $('#calendar-tab').classList.toggle('active', mode === 'calendar');
  $('#weekly-panel').classList.toggle('hidden', mode !== 'weekly');
  $('#weekly-heading').classList.toggle('hidden', mode !== 'weekly');
  $('#calendar-panel').classList.toggle('hidden', mode !== 'calendar');
  $('#calendar-heading').classList.toggle('hidden', mode !== 'calendar');
  $('#calendar-actions').classList.toggle('hidden', mode !== 'calendar');
  $('#add-template-button').classList.toggle('hidden', mode !== 'weekly');
  $('#add-button').classList.toggle('hidden', mode === 'weekly');
}

function render() {
  const templateOverlaps = findTemplateOverlaps(state.templates);
  renderTemplates(weeklyRoot, {
    templates: sortTemplates(state.templates), overlaps: templateOverlaps, selectedWeekday: state.selectedWeekday,
    onQuickAdd: (weekday, start) => openTemplateForm({ weekday, start }), onEdit: openExistingTemplate,
  });
  const events = sortEvents(state.events);
  const overlaps = findOverlaps(events);
  const days = Array.from({ length: 7 }, (_, index) => {
    const day = new Date(state.weekStart);
    day.setDate(state.weekStart.getDate() + index);
    return day;
  });
  $('#week-label').textContent = formatWeekRange(state.weekStart);
  renderWeek(weekRoot, {
    weekStart: state.weekStart, events, selectedDate: state.selectedDate, overlaps,
    onQuickAdd: (date, start) => openEventForm({ date, start }),
    onEdit: openExistingEvent,
    onDuplicate: openDuplicateForm,
  });
  renderMobile(mobileRoot, {
    days, events, selectedDate: state.selectedDate, overlaps,
    onEdit: openExistingEvent,
    onDuplicate: openDuplicateForm,
  });
  switchViewState();
  const overlappingCount = new Set(overlaps.flat()).size;
  if (overlappingCount) {
    $('#week-view').setAttribute('aria-label', `Расписание на неделю. Есть пересечения у ${overlappingCount} событий.`);
  } else {
    $('#week-view').setAttribute('aria-label', 'Расписание на неделю без пересечений.');
  }
}

function changeWeek(offset) {
  state.weekStart.setDate(state.weekStart.getDate() + offset);
  const selected = new Date(`${state.selectedDate}T12:00:00`);
  selected.setDate(selected.getDate() + offset);
  state.selectedDate = dateKey(selected);
  render();
}

function openEventForm(context = {}) {
  state.formContext = context;
  $('#event-form').reset();
  $('#event-id').value = '';
  $('#dialog-title').textContent = 'Добавить занятие';
  $('#delete-event').classList.add('hidden');
  $('#duplicate-event').classList.add('hidden');
  $('#event-date').value = context.date || state.selectedDate;
  $('#event-start').value = context.start || '09:00';
  const start = timeToMinutes($('#event-start').value);
  $('#event-end').value = minutesToTime(Math.min(start + 60, 23 * 60 + 45));
  $('#event-category').value = 'personal';
  $('#form-message').textContent = '';
  dialog.showModal();
  $('#event-title').focus();
}

function openExistingEvent(id) {
  const item = state.events.find((event) => event.id === id);
  if (!item) return;
  state.formContext = null;
  $('#event-form').reset();
  $('#dialog-title').textContent = 'Изменить занятие';
  $('#event-id').value = item.id;
  $('#event-title').value = item.title;
  $('#event-date').value = item.date;
  $('#event-start').value = item.start;
  $('#event-end').value = item.end;
  $('#event-category').value = item.category;
  $('#event-note').value = item.note;
  $('#delete-event').classList.remove('hidden');
  $('#duplicate-event').classList.remove('hidden');
  $('#form-message').textContent = '';
  dialog.showModal();
  $('#event-title').focus();
}

function saveEvent(event) {
  event.preventDefault();
  const item = normalizeEvent({
    id: $('#event-id').value || crypto.randomUUID(),
    date: $('#event-date').value,
    start: $('#event-start').value,
    end: $('#event-end').value,
    title: $('#event-title').value,
    note: $('#event-note').value,
    category: $('#event-category').value,
  });
  const error = validateEvent(item);
  if (error) {
    $('#form-message').textContent = error;
    return;
  }
  const previous = state.events;
  const current = state.events.find((saved) => saved.id === item.id);
  const overlaps = findOverlaps(state.events.filter((saved) => saved.id !== item.id).concat(item));
  const collided = overlaps.some((pair) => pair.includes(item.id));
  state.events = current
    ? state.events.map((saved) => saved.id === item.id ? item : saved)
    : state.events.concat(item);
  if (!persistEvents()) {
    state.events = previous;
    return;
  }
  state.selectedDate = item.date;
  dialog.close();
  render();
  showToast(collided ? 'Сохранено. Обратите внимание: время пересекается с другим событием.' : 'Занятие сохранено.');
}

function deleteCurrentEvent() {
  const id = $('#event-id').value;
  if (!id) return;
  const previous = state.events;
  state.events = state.events.filter((item) => item.id !== id);
  if (!persistEvents()) {
    state.events = previous;
    return;
  }
  dialog.close();
  render();
  showToast('Занятие удалено.');
}

function openDuplicateForm(id) {
  const item = state.events.find((event) => event.id === id);
  if (!item) return;
  state.duplicateId = id;
  $('#duplicate-date').value = item.date;
  $('#duplicate-message').textContent = '';
  duplicateDialog.showModal();
}

function duplicateEvent(event) {
  event.preventDefault();
  const original = state.events.find((item) => item.id === state.duplicateId);
  const date = $('#duplicate-date').value;
  if (!original || !date) {
    $('#duplicate-message').textContent = 'Выберите день для копии.';
    return;
  }
  const copy = { ...original, id: crypto.randomUUID(), date };
  const error = validateEvent(copy);
  if (error) {
    $('#duplicate-message').textContent = error;
    return;
  }
  const collision = findOverlaps(state.events.concat(copy)).some((pair) => pair.includes(copy.id));
  const previous = state.events;
  state.events = state.events.concat(copy);
  if (!persistEvents()) {
    state.events = previous;
    return;
  }
  state.selectedDate = date;
  duplicateDialog.close();
  render();
  showToast(collision ? 'Копия создана. В это время уже есть событие.' : 'Копия создана.');
}

function openTemplateForm(context = {}) {
  $('#template-form').reset();
  $('#template-id').value = '';
  $('#template-dialog-title').textContent = 'Добавить в план';
  $('#delete-template').classList.add('hidden');
  $('#duplicate-template').classList.add('hidden');
  $('#template-weekday').value = String(context.weekday ?? state.selectedWeekday);
  $('#template-start').value = context.start || '09:00';
  $('#template-end').value = minutesToTime(Math.min(timeToMinutes($('#template-start').value) + 60, 23 * 60 + 45));
  $('#template-category').value = 'personal';
  $('#template-message').textContent = '';
  templateDialog.showModal();
  $('#template-title').focus();
}

function openExistingTemplate(id) {
  const item = state.templates.find((template) => template.id === id);
  if (!item) return;
  $('#template-id').value = item.id;
  $('#template-dialog-title').textContent = 'Изменить пункт плана';
  $('#template-title').value = item.title;
  $('#template-weekday').value = String(item.weekday);
  $('#template-start').value = item.start;
  $('#template-end').value = item.end;
  $('#template-category').value = item.category;
  $('#template-note').value = item.note;
  $('#delete-template').classList.remove('hidden');
  $('#template-message').textContent = '';
  templateDialog.showModal();
  $('#template-title').focus();
}

function saveTemplate(event) {
  event.preventDefault();
  const item = normalizeTemplate({
    id: $('#template-id').value || crypto.randomUUID(), weekday: Number($('#template-weekday').value),
    start: $('#template-start').value, end: $('#template-end').value, title: $('#template-title').value,
    note: $('#template-note').value, category: $('#template-category').value,
  });
  const error = validateTemplate(item);
  if (error) {
    $('#template-message').textContent = error;
    return;
  }
  const previous = state.templates;
  const overlaps = findTemplateOverlaps(state.templates.filter((saved) => saved.id !== item.id).concat(item));
  const collided = overlaps.some((pair) => pair.includes(item.id));
  state.templates = state.templates.some((saved) => saved.id === item.id)
    ? state.templates.map((saved) => saved.id === item.id ? item : saved) : state.templates.concat(item);
  if (!persistTemplates()) {
    state.templates = previous;
    return;
  }
  state.selectedWeekday = item.weekday;
  templateDialog.close();
  render();
  showToast(collided ? 'Сохранено. В этот день есть пересечение.' : 'Пункт добавлен в еженедельный план.');
}

function deleteCurrentTemplate() {
  const id = $('#template-id').value;
  const previous = state.templates;
  state.templates = state.templates.filter((item) => item.id !== id);
  if (!persistTemplates()) {
    state.templates = previous;
    return;
  }
  templateDialog.close();
  render();
  showToast('Пункт удалён из плана.');
}

function persistTemplates() {
  const result = writeTemplates(state.templates);
  if (!result.ok) {
    showToast(result.error);
    return false;
  }
  return true;
}

function persistEvents() {
  const result = writeSchedule(state.events);
  if (!result.ok) {
    showToast(result.error);
    return false;
  }
  return true;
}

function toggleTheme() {
  const theme = document.documentElement.dataset.theme === 'light' ? 'dark' : 'light';
  applyTheme(theme);
  if (!writeTheme(theme)) showToast('Тема применена, но браузер не смог её запомнить.');
}

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $('#theme-toggle').innerHTML = `${theme === 'light' ? '◐' : '☼'} <span>${theme === 'light' ? 'Тёмная тема' : 'Светлая тема'}</span>`;
  $('#theme-toggle').setAttribute('aria-label', theme === 'light' ? 'Включить тёмную тему' : 'Включить светлую тему');
}

function exportSchedule() {
  const blob = new Blob([encodeSchedule(state.events, state.templates)], { type: 'application/json' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `raspisanie-${dateKey(new Date())}.json`;
  link.click();
  URL.revokeObjectURL(url);
  showToast('Копия расписания скачана.');
}

async function importSchedule(event) {
  const file = event.target.files?.[0];
  event.target.value = '';
  if (!file) return;
  try {
    const result = decodeSchedule(await file.text());
    if (!result.ok) {
      showToast(result.error);
      return;
    }
    const previous = { events: state.events, templates: state.templates };
    state.events = result.events;
    if (result.templates) state.templates = result.templates;
    if (!persistEvents() || (result.templates && !persistTemplates())) {
      state.events = previous.events;
      state.templates = previous.templates;
      return;
    }
    render();
    showToast('Расписание импортировано.');
  } catch {
    showToast('Не удалось прочитать файл расписания.');
  }
}

function showToast(message) {
  const toast = $('#toast');
  toast.textContent = message;
  toast.classList.add('visible');
  clearTimeout(state.toastTimer);
  state.toastTimer = setTimeout(() => toast.classList.remove('visible'), 4200);
}
