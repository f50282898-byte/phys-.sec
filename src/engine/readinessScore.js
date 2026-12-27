export const CHAPTER_LIST = [
  { id: 'ch4', labelAr: 'الفصل 4: الاحتكاك والسطح المائل', labelEn: 'Ch 4: Friction & Inclines' },
  { id: 'ch6', labelAr: 'الفصل 6: الشغل والطاقة', labelEn: 'Ch 6: Work & Energy' },
  { id: 'ch8', labelAr: 'الفصل 8: الحركة الدورانية', labelEn: 'Ch 8: Rotational Motion' },
  { id: 'ch9', labelAr: 'الفصل 9: الاتزان السكوني والمرونة', labelEn: 'Ch 9: Static Equilibrium & Elasticity' },
  { id: 'ch10', labelAr: 'الفصل 10: الموائع', labelEn: 'Ch 10: Fluids' },
  { id: 'ch11', labelAr: 'الفصل 11: الاهتزازات والموجات', labelEn: 'Ch 11: Vibrations & Waves' },
];

export const OFFICIAL_EXAM_IDS = ['exam_1', 'exam_2', 'exam_3', 'exam_4'];

const WEIGHT_LESSONS = 25;
const WEIGHT_BANK_MASTERY = 30;
const WEIGHT_MOCK_EXAMS = 30;
const WEIGHT_MISTAKE_ZEROING = 15;

function getStatusLabelAr(percent, hasAnyActivity, unresolvedMistakes) {
  if (!hasAnyActivity) {
    return 'لم تبدأ التدريب بعد';
  }
  if (percent >= 90 && unresolvedMistakes === 0) {
    return 'جاهز للعلامة الكاملة 30/30';
  }
  if (percent >= 75) {
    return unresolvedMistakes > 0
      ? 'تقدم قوي — صفّر أخطاءك للوصول إلى 30/30'
      : 'تقدم قوي — أكمل الامتحانات التجريبية';
  }
  if (percent >= 50) {
    return 'مستوى متوسط — ركّز على الفصول الأضعف';
  }
  return 'بداية الطريق — أكمل الشرح وتدرّب بالتدريج';
}

/**
 * Transparent 4-pillar Readiness Calculator:
 *  - 25% Lesson slides completed across all 6 chapters (equal chapter weight)
 *  - 30% Mastery rate across Question Bank + Chapter Slide questions (equal weight across Ch 4, 6, 8, 9, 10, 11)
 *  - 30% Average score across the 4 timed mock exams (15 Qs, 40 min)
 *  - 15% Mistake-Zeroing ratio (deducts points for every unresolved mistake in أخطائي)
 */
export function calculateReadiness({
  state = {},
  lessonsByChapter = {},
  bankQuestions = [],
} = {}) {
  const completedSlides = state.completedSlides || {};
  const questionHistory = state.questionHistory || {};
  const mistakesQueue = state.mistakesQueue || {};
  const examAttempts = Array.isArray(state.examAttempts) ? state.examAttempts : [];

  const totalAnsweredCount = Object.keys(questionHistory).length;
  const unresolvedCount = Object.keys(mistakesQueue).length;
  const totalSlidesDoneAll = Object.values(completedSlides).reduce(
    (sum, arr) => sum + (Array.isArray(arr) ? arr.length : 0),
    0
  );
  const hasAnyActivity =
    totalAnsweredCount > 0 || totalSlidesDoneAll > 0 || examAttempts.length > 0;

  // Group bank + chapter-slide questions per chapter
  const bankByChapter = {};
  for (const ch of CHAPTER_LIST) {
    bankByChapter[ch.id] = [];
  }
  for (const q of bankQuestions) {
    if (q && bankByChapter[q.chapter]) {
      bankByChapter[q.chapter].push(q);
    }
  }

  let sumSlideRatios = 0;
  let sumBankMasteryRatios = 0;

  const chapterBreakdown = CHAPTER_LIST.map((ch) => {
    const lesson = lessonsByChapter[ch.id];
    const slides = Array.isArray(lesson?.slides) ? lesson.slides : [];
    const slidesTotal = slides.length;
    const validSlideIds = new Set(slides.map((s) => s.id));
    const doneRaw = Array.isArray(completedSlides[ch.id]) ? completedSlides[ch.id] : [];
    const slidesDone =
      slidesTotal > 0 ? doneRaw.filter((id) => validSlideIds.has(id)).length : doneRaw.length;
    const slideRatio = slidesTotal > 0 ? Math.min(1, slidesDone / slidesTotal) : 0;

    const chBank = bankByChapter[ch.id] || [];
    const bankTotal = chBank.length;
    let bankMastered = 0;
    let bankAttempted = 0;
    for (const q of chBank) {
      const h = questionHistory[q.id];
      if (h && h.attemptsCount > 0) {
        bankAttempted += 1;
      }
      if (h && h.status === 'mastered' && !mistakesQueue[q.id]) {
        bankMastered += 1;
      }
    }
    const bankMasteryRatio = bankTotal > 0 ? Math.min(1, bankMastered / bankTotal) : 0;

    const chMistakes = Object.values(mistakesQueue).filter((m) => m.chapter === ch.id).length;

    sumSlideRatios += slideRatio;
    sumBankMasteryRatios += bankMasteryRatio;

    // Chapter strength combines slide progress (40%) + bank mastery (60%) minus mistake drag
    const rawChapterScore =
      slidesTotal === 0 && bankTotal === 0
        ? 0
        : Math.max(
            0,
            Math.round((slideRatio * 40 + bankMasteryRatio * 60) - Math.min(25, chMistakes * 5))
          );

    const status =
      slidesDone === 0 && bankAttempted === 0 && chMistakes === 0
        ? 'unstarted'
        : rawChapterScore >= 80 && chMistakes === 0
          ? 'strong'
          : rawChapterScore >= 50
            ? 'medium'
            : 'weak';

    return {
      id: ch.id,
      labelAr: ch.labelAr,
      labelEn: ch.labelEn,
      slidesDone,
      slidesTotal,
      slidePercent: Math.round(slideRatio * 100),
      bankMastered,
      bankAttempted,
      bankTotal,
      bankPercent: Math.round(bankMasteryRatio * 100),
      unresolvedMistakes: chMistakes,
      chapterScorePercent: rawChapterScore,
      status,
    };
  });

  // Pillar 1: 25% Lesson slides completed across all 6 chapters
  const lessonsRatio = CHAPTER_LIST.length > 0 ? sumSlideRatios / CHAPTER_LIST.length : 0;
  const lessonsEarned = Math.round(lessonsRatio * WEIGHT_LESSONS * 10) / 10;

  // Pillar 2: 30% Bank + Slides mastery equally weighted across all 6 chapters
  const bankRatio = CHAPTER_LIST.length > 0 ? sumBankMasteryRatios / CHAPTER_LIST.length : 0;
  const bankEarned = Math.round(bankRatio * WEIGHT_BANK_MASTERY * 10) / 10;

  // Pillar 3: 30% Average score across the 4 official mock exams
  const bestRatioByExam = {};
  for (const examId of OFFICIAL_EXAM_IDS) {
    bestRatioByExam[examId] = 0;
  }
  for (const attempt of examAttempts) {
    if (!Object.prototype.hasOwnProperty.call(bestRatioByExam, attempt.examId)) {
      continue;
    }
    const ratio =
      attempt.maxScore > 0 ? Math.min(1, Math.max(0, attempt.score / attempt.maxScore)) : 0;
    if (ratio > bestRatioByExam[attempt.examId]) {
      bestRatioByExam[attempt.examId] = ratio;
    }
  }
  const examsCompletedCount = OFFICIAL_EXAM_IDS.filter((id) =>
    examAttempts.some((a) => a.examId === id)
  ).length;
  const mockExamsRatio =
    OFFICIAL_EXAM_IDS.reduce((sum, id) => sum + bestRatioByExam[id], 0) /
    OFFICIAL_EXAM_IDS.length;
  const mockExamsEarned = Math.round(mockExamsRatio * WEIGHT_MOCK_EXAMS * 10) / 10;

  // Pillar 4: 15% Mistake-Zeroing ratio (deducts for EVERY unresolved item in أخطائي)
  let mistakeZeroRatio = 0;
  if (totalAnsweredCount > 0) {
    const penaltyStep = 1 / Math.max(10, totalAnsweredCount);
    mistakeZeroRatio = Math.max(0, 1 - unresolvedCount * Math.max(0.1, penaltyStep));
  }
  const mistakeZeroEarned = Math.round(mistakeZeroRatio * WEIGHT_MISTAKE_ZEROING * 10) / 10;

  const rawPercent = lessonsEarned + bankEarned + mockExamsEarned + mistakeZeroEarned;
  const percent = Math.max(0, Math.min(100, Math.round(rawPercent)));
  const expectedScoreOutOf30 = Math.round((rawPercent / 100) * 30 * 10) / 10;
  const expectedQuestionsOutOf15 = Math.round((rawPercent / 100) * 15);

  const weakChapters = chapterBreakdown.filter(
    (ch) => ch.status === 'weak' || ch.unresolvedMistakes > 0
  );

  return {
    percent,
    expectedScoreOutOf30,
    expectedQuestionsOutOf15,
    totalAnsweredCount,
    unresolvedMistakes: unresolvedCount,
    examsCompletedCount,
    pillars: {
      lessons: {
        earned: lessonsEarned,
        max: WEIGHT_LESSONS,
        percent: Math.round(lessonsRatio * 100),
      },
      bankMastery: {
        earned: bankEarned,
        max: WEIGHT_BANK_MASTERY,
        percent: Math.round(bankRatio * 100),
      },
      mockExams: {
        earned: mockExamsEarned,
        max: WEIGHT_MOCK_EXAMS,
        percent: Math.round(mockExamsRatio * 100),
      },
      mistakeZeroing: {
        earned: mistakeZeroEarned,
        max: WEIGHT_MISTAKE_ZEROING,
        percent: Math.round(mistakeZeroRatio * 100),
      },
    },
    chapterBreakdown,
    weakChapters,
    statusLabelAr: getStatusLabelAr(percent, hasAnyActivity, unresolvedCount),
  };
}
