const STORAGE_KEY = 'phys103_second_v1';

const DEFAULT_UI = Object.freeze({
  activeTab: 'lessons',
  activeChapter: 'ch4',
  bankFilter: 'past_exam',
  bankChapter: 'all',
  showMastered: false,
});

function cloneDefaultState() {
  return {
    version: 1,
    completedSlides: {},
    questionHistory: {},
    mistakesQueue: {},
    examAttempts: [],
    ui: { ...DEFAULT_UI },
  };
}

let memoryFallback = null;

function isStorageAvailable() {
  try {
    if (typeof window === 'undefined' || !window.localStorage) {
      return false;
    }
    const probeKey = `${STORAGE_KEY}__probe`;
    window.localStorage.setItem(probeKey, '1');
    window.localStorage.removeItem(probeKey);
    return true;
  } catch {
    return false;
  }
}

function normalizeCompletedSlides(raw) {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    return {};
  }
  const result = {};
  for (const [ch, list] of Object.entries(raw)) {
    if (Array.isArray(list)) {
      result[ch] = Array.from(new Set(list.filter((id) => typeof id === 'string' && id.trim())));
    }
  }
  return result;
}

function normalizeQuestionHistory(raw) {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    return {};
  }
  const result = {};
  for (const [id, item] of Object.entries(raw)) {
    if (!item || typeof item !== 'object') {
      continue;
    }
    result[id] = {
      questionId: typeof item.questionId === 'string' ? item.questionId : id,
      chapter: typeof item.chapter === 'string' ? item.chapter : 'unknown',
      source: typeof item.source === 'string' ? item.source : 'bank',
      firstAttemptCorrect: Boolean(item.firstAttemptCorrect),
      status:
        item.status === 'mastered' || item.status === 'needs_review'
          ? item.status
          : 'unseen',
      attemptsCount: Number.isFinite(item.attemptsCount) ? item.attemptsCount : 0,
      correctCount: Number.isFinite(item.correctCount) ? item.correctCount : 0,
      lastSelectedIndex:
        typeof item.lastSelectedIndex === 'number' ? item.lastSelectedIndex : null,
      lastAttemptAt: typeof item.lastAttemptAt === 'string' ? item.lastAttemptAt : null,
    };
  }
  return result;
}

function normalizeMistakesQueue(raw) {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    return {};
  }
  const result = {};
  for (const [id, entry] of Object.entries(raw)) {
    if (!entry || typeof entry !== 'object') {
      continue;
    }
    if (entry.resolved === true) {
      continue;
    }
    result[id] = {
      id: typeof entry.id === 'string' ? entry.id : id,
      selectedIndex:
        typeof entry.selectedIndex === 'number' ? entry.selectedIndex : null,
      timestamp: typeof entry.timestamp === 'string' ? entry.timestamp : new Date().toISOString(),
      sourceTag: typeof entry.sourceTag === 'string' ? entry.sourceTag : 'bank',
      chapter: typeof entry.chapter === 'string' ? entry.chapter : 'unknown',
      wrongCount: Number.isFinite(entry.wrongCount) && entry.wrongCount > 0 ? entry.wrongCount : 1,
    };
  }
  return result;
}

function normalizeExamAttempts(raw) {
  if (!Array.isArray(raw)) {
    return [];
  }
  return raw
    .filter((a) => a && typeof a === 'object' && typeof a.examId === 'string')
    .map((a) => ({
      attemptId: typeof a.attemptId === 'string' ? a.attemptId : `attempt_${Date.now()}`,
      examId: a.examId,
      examTitleAr: typeof a.examTitleAr === 'string' ? a.examTitleAr : a.examId,
      score: Number.isFinite(a.score) ? a.score : 0,
      maxScore: Number.isFinite(a.maxScore) && a.maxScore > 0 ? a.maxScore : 30,
      correctCount: Number.isFinite(a.correctCount) ? a.correctCount : 0,
      totalQuestions: Number.isFinite(a.totalQuestions) ? a.totalQuestions : 15,
      timeSpentSeconds: Number.isFinite(a.timeSpentSeconds) ? a.timeSpentSeconds : 0,
      completedAt: typeof a.completedAt === 'string' ? a.completedAt : new Date().toISOString(),
      breakdown: Array.isArray(a.breakdown) ? a.breakdown : [],
    }));
}

function normalizeUi(raw, legacyLastTab) {
  const src = raw && typeof raw === 'object' && !Array.isArray(raw) ? raw : {};
  return {
    activeTab:
      typeof src.activeTab === 'string'
        ? src.activeTab
        : typeof legacyLastTab === 'string'
          ? legacyLastTab
          : DEFAULT_UI.activeTab,
    activeChapter:
      typeof src.activeChapter === 'string' ? src.activeChapter : DEFAULT_UI.activeChapter,
    bankFilter: typeof src.bankFilter === 'string' ? src.bankFilter : DEFAULT_UI.bankFilter,
    bankChapter: typeof src.bankChapter === 'string' ? src.bankChapter : DEFAULT_UI.bankChapter,
    showMastered: Boolean(src.showMastered),
  };
}

export function normalizeState(raw) {
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) {
    return cloneDefaultState();
  }
  const source = raw.state && typeof raw.state === 'object' ? raw.state : raw;
  return {
    version: 1,
    completedSlides: normalizeCompletedSlides(source.completedSlides),
    questionHistory: normalizeQuestionHistory(source.questionHistory || source.attempts),
    mistakesQueue: normalizeMistakesQueue(source.mistakesQueue || source.mistakes),
    examAttempts: normalizeExamAttempts(source.examAttempts || source.examResults),
    ui: normalizeUi(source.ui, source.lastTab),
  };
}

export function loadState() {
  if (isStorageAvailable()) {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) {
        return cloneDefaultState();
      }
      return normalizeState(JSON.parse(raw));
    } catch {
      return cloneDefaultState();
    }
  }
  return normalizeState(memoryFallback);
}

export function saveState(state) {
  const normalized = normalizeState(state);
  if (isStorageAvailable()) {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(normalized));
      return normalized;
    } catch {
      memoryFallback = normalized;
      return normalized;
    }
  }
  memoryFallback = normalized;
  return normalized;
}

export function updateState(updater) {
  const current = loadState();
  const next = typeof updater === 'function' ? updater(current) : current;
  return saveState(next);
}

export function resetState() {
  const empty = cloneDefaultState();
  if (isStorageAvailable()) {
    try {
      window.localStorage.removeItem(STORAGE_KEY);
    } catch {
      // ignore storage cleanup errors
    }
  }
  memoryFallback = empty;
  return empty;
}

export function markSlideCompleted(chapterId, slideId) {
  if (!chapterId || !slideId) {
    return loadState();
  }
  return updateState((state) => {
    const existing = Array.isArray(state.completedSlides[chapterId])
      ? state.completedSlides[chapterId]
      : [];
    if (existing.includes(slideId)) {
      return state;
    }
    return {
      ...state,
      completedSlides: {
        ...state.completedSlides,
        [chapterId]: [...existing, slideId],
      },
    };
  });
}

export function saveUiPrefs(partialUi) {
  if (!partialUi || typeof partialUi !== 'object') {
    return loadState();
  }
  return updateState((state) => ({
    ...state,
    ui: {
      ...state.ui,
      ...partialUi,
    },
  }));
}

export function recordExamAttempt(attempt) {
  if (!attempt || typeof attempt !== 'object') {
    return loadState();
  }
  return updateState((state) => ({
    ...state,
    examAttempts: [...state.examAttempts, attempt],
  }));
}

export function exportProgressBackup() {
  const payload = {
    app: 'phys103_second',
    schemaVersion: 1,
    exportedAt: new Date().toISOString(),
    state: loadState(),
  };
  return JSON.stringify(payload, null, 2);
}

export function importProgressBackup(jsonString) {
  if (typeof jsonString !== 'string' || !jsonString.trim()) {
    throw new Error('ملف النسخة الاحتياطية فارغ.');
  }
  let parsed;
  try {
    parsed = JSON.parse(jsonString);
  } catch {
    throw new Error('صيغة JSON غير صالحة — تأكد من لصق أو اختيار ملف نسخة احتياطية صحيح.');
  }
  if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) {
    throw new Error('بنية ملف النسخة الاحتياطية غير صحيحة.');
  }
  const candidate = parsed.state && typeof parsed.state === 'object' ? parsed.state : parsed;
  const hasKnownKey =
    'completedSlides' in candidate ||
    'questionHistory' in candidate ||
    'mistakesQueue' in candidate ||
    'examAttempts' in candidate ||
    'ui' in candidate;
  if (!hasKnownKey) {
    throw new Error('هذا الملف لا يحتوي على بيانات تقدم صالحة لتطبيق Phys 103 Second.');
  }
  return saveState(normalizeState(candidate));
}
