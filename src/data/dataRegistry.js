import { CHAPTER_LIST } from '../engine/readinessScore.js';
import glossaryData from './glossary.json';

const lessonModules = import.meta.glob('./lessons/*.json', { eager: true });
const questionModules = import.meta.glob('./questions/*.json', { eager: true });
const examModules = import.meta.glob('./exams/*.json', { eager: true });

export const BANK_CATEGORIES = [
  { id: 'past_exam', labelAr: 'أسئلة السنوات' },
  { id: 'slide', labelAr: 'أسئلة الشباتر' },
  { id: 'predicted_calc', labelAr: 'أسئلة مقترحة (حل)' },
  { id: 'theory', labelAr: 'أسئلة الحفظ' },
];

export const EXAM_BLUEPRINTS = [
  {
    id: 'exam_1',
    titleAr: 'امتحان أسئلة سنوات',
    subtitleAr: '15 سؤالًا بنمط أسئلة السنوات السابقة بأرقام جديدة — 40 دقيقة',
    durationSeconds: 40 * 60,
  },
  {
    id: 'exam_2',
    titleAr: 'امتحان متوقع 1',
    subtitleAr: '15 سؤالًا متوازنًا عبر جميع الفصول (تداخل 0% مع البنك) — 40 دقيقة',
    durationSeconds: 40 * 60,
  },
  {
    id: 'exam_3',
    titleAr: 'امتحان متوقع 2',
    subtitleAr: '15 سؤالًا تركز على أفخاخ التحويلات والإشارات والصدى — 40 دقيقة',
    durationSeconds: 40 * 60,
  },
  {
    id: 'exam_4',
    titleAr: 'امتحان متوقع 3',
    subtitleAr: '15 سؤالًا متدرجة لدرع العلامة الكاملة 30/30 — 40 دقيقة',
    durationSeconds: 40 * 60,
  },
];

function unwrapModule(mod) {
  return mod && typeof mod === 'object' && 'default' in mod ? mod.default : mod;
}

const CATEGORY_TO_SOURCE = {
  past_exam: 'past_exam',
  chapter_slides: 'slide',
  slide: 'slide',
  predicted_calc: 'predicted_calc',
  predicted_calculation: 'predicted_calc',
  theory: 'theory',
  theory_memorization: 'theory',
  memorization: 'theory',
  mock_exam: 'mock_exam',
  lesson_check: 'lesson_check',
};

export function normalizeQuestion(q, defaultSource = 'bank') {
  if (!q || typeof q !== 'object') {
    return null;
  }
  const chapter =
    typeof q.chapter === 'number'
      ? `ch${q.chapter}`
      : typeof q.chapter === 'string' && /^\d+$/.test(q.chapter.trim())
        ? `ch${q.chapter.trim()}`
        : q.chapter || 'unknown';

  const rawCat = q.source || q.category || defaultSource;
  const source = CATEGORY_TO_SOURCE[rawCat] || rawCat;
  const isNumerical =
    typeof q.isNumerical === 'boolean' ? q.isNumerical : q.type === 'calculation';
  const explanationAr = q.explanationAr || q.explanation || '';

  return {
    ...q,
    chapter,
    source,
    isNumerical,
    explanationAr,
  };
}

export function loadAppData() {
  // 1. Lessons by chapter
  const lessonsByChapter = {};
  for (const ch of CHAPTER_LIST) {
    lessonsByChapter[ch.id] = {
      chapter: ch.id,
      titleAr: ch.labelAr,
      titleEn: ch.labelEn,
      slides: [],
      checkQuestions: [],
    };
  }

  for (const rawMod of Object.values(lessonModules)) {
    const data = unwrapModule(rawMod);
    if (!data || typeof data !== 'object' || !data.chapter) {
      continue;
    }
    const slides = Array.isArray(data.slides)
      ? data.slides
      : Array.isArray(data.sections)
        ? data.sections
        : [];
    lessonsByChapter[data.chapter] = {
      chapter: data.chapter,
      titleAr: data.titleAr || lessonsByChapter[data.chapter]?.titleAr || data.chapter,
      titleEn: data.titleEn || lessonsByChapter[data.chapter]?.titleEn || data.chapter,
      slides,
      checkQuestions: Array.isArray(data.checkQuestions)
        ? data.checkQuestions.map((q) => normalizeQuestion(q, 'lesson_check')).filter(Boolean)
        : [],
    };
  }

  // 2. Question Bank
  const bankQuestions = [];
  for (const rawMod of Object.values(questionModules)) {
    const data = unwrapModule(rawMod);
    const list = Array.isArray(data)
      ? data
      : Array.isArray(data?.questions)
        ? data.questions
        : [];
    for (const q of list) {
      if (q && typeof q === 'object' && q.id) {
        const norm = normalizeQuestion(q, 'predicted_calc');
        if (norm) {
          bankQuestions.push(norm);
        }
      }
    }
  }

  // 3. Mock Exams (preserve 4 official slots)
  const loadedExamsById = {};
  for (const rawMod of Object.values(examModules)) {
    const data = unwrapModule(rawMod);
    if (!data || typeof data !== 'object' || !data.id) {
      continue;
    }
    loadedExamsById[data.id] = {
      id: data.id,
      titleAr: data.titleAr || data.id,
      subtitleAr: data.subtitleAr || '',
      durationSeconds: Number.isFinite(data.durationSeconds)
        ? data.durationSeconds
        : 40 * 60,
      questions: Array.isArray(data.questions)
        ? data.questions.map((q) => normalizeQuestion(q, 'mock_exam')).filter(Boolean)
        : [],
    };
  }

  const exams = EXAM_BLUEPRINTS.map((bp) => {
    const loaded = loadedExamsById[bp.id];
    if (loaded) {
      return {
        ...bp,
        ...loaded,
        subtitleAr: loaded.subtitleAr || bp.subtitleAr,
      };
    }
    return {
      ...bp,
      questions: [],
    };
  });

  // 4. Unified Question Map (Lessons + Bank + Exams) for Mistakes tab lookup
  const questionMap = new Map();

  for (const lesson of Object.values(lessonsByChapter)) {
    for (const q of lesson.checkQuestions) {
      if (q && q.id) {
        questionMap.set(q.id, q);
      }
    }
    for (const slide of lesson.slides) {
      if (slide?.miniDrill && slide.miniDrill.id) {
        questionMap.set(slide.miniDrill.id, slide.miniDrill);
      }
    }
  }
  for (const q of bankQuestions) {
    if (q && q.id) {
      questionMap.set(q.id, q);
    }
  }
  for (const exam of exams) {
    for (const q of exam.questions) {
      if (q && q.id) {
        questionMap.set(q.id, q);
      }
    }
  }

  return {
    lessonsByChapter,
    bankQuestions,
    exams,
    questionMap,
    glossary: Array.isArray(glossaryData) ? glossaryData : [],
  };
}
