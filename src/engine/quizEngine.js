export const JUST_EXAM_QUESTION_COUNT = 15;
export const JUST_EXAM_DURATION_SECONDS = 40 * 60;
export const JUST_EXAM_POINTS_PER_QUESTION = 2;

export function filterQuestions(questions = [], filters = {}) {
  const { chapter = 'all', source = 'all', isNumerical = 'all' } = filters;

  return questions.filter((q) => {
    if (chapter !== 'all' && q.chapter !== chapter) {
      return false;
    }
    if (source !== 'all' && q.source !== source) {
      return false;
    }
    if (isNumerical === true && q.isNumerical !== true) {
      return false;
    }
    if (isNumerical === false && q.isNumerical !== false) {
      return false;
    }
    return true;
  });
}

export function formatCountdown(totalSeconds) {
  const safe = Math.max(0, Math.floor(Number(totalSeconds) || 0));
  const mins = Math.floor(safe / 60);
  const secs = safe % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

export function createSession({
  mode = 'practice',
  examId = null,
  examTitleAr = '',
  questions = [],
  durationSeconds = null,
} = {}) {
  const isExam = mode === 'exam';
  const sessionQuestions = isExam
    ? questions.slice(0, JUST_EXAM_QUESTION_COUNT)
    : questions.slice();

  return {
    id: `session_${Date.now()}`,
    mode,
    examId,
    examTitleAr,
    questions: sessionQuestions,
    answers: {},
    flagged: {},
    currentIndex: 0,
    startedAt: Date.now(),
    durationSeconds:
      typeof durationSeconds === 'number'
        ? durationSeconds
        : isExam
          ? JUST_EXAM_DURATION_SECONDS
          : null,
    submitted: false,
    result: null,
  };
}

export function selectAnswer(session, questionId, optionIndex) {
  if (!session || session.submitted) {
    return session;
  }
  return {
    ...session,
    answers: {
      ...session.answers,
      [questionId]: optionIndex,
    },
  };
}

export function toggleFlagQuestion(session, questionId) {
  if (!session || session.submitted) {
    return session;
  }
  const nextFlagged = { ...session.flagged };
  if (nextFlagged[questionId]) {
    delete nextFlagged[questionId];
  } else {
    nextFlagged[questionId] = true;
  }
  return {
    ...session,
    flagged: nextFlagged,
  };
}

export function gradeSession(session, timeSpentSeconds = null) {
  if (!session) {
    return null;
  }

  let correctCount = 0;
  let unansweredCount = 0;
  const breakdown = [];
  const missedQuestions = [];

  for (const question of session.questions) {
    const selectedIndex =
      Object.prototype.hasOwnProperty.call(session.answers, question.id)
        ? session.answers[question.id]
        : null;

    const isAnswered = typeof selectedIndex === 'number';
    const isCorrect = isAnswered && selectedIndex === question.correctIndex;

    if (!isAnswered) {
      unansweredCount += 1;
    } else if (isCorrect) {
      correctCount += 1;
    }

    if (!isCorrect) {
      missedQuestions.push({
        question,
        selectedIndex,
      });
    }

    breakdown.push({
      questionId: question.id,
      chapter: question.chapter,
      source: question.source,
      selectedIndex,
      correctIndex: question.correctIndex,
      isAnswered,
      isCorrect,
    });
  }

  const totalQuestions = session.questions.length;
  const wrongCount = totalQuestions - correctCount - unansweredCount;
  const maxScore = totalQuestions * JUST_EXAM_POINTS_PER_QUESTION;
  const score = correctCount * JUST_EXAM_POINTS_PER_QUESTION;
  const percent = totalQuestions > 0 ? Math.round((correctCount / totalQuestions) * 100) : 0;
  const elapsed =
    typeof timeSpentSeconds === 'number'
      ? Math.max(0, Math.round(timeSpentSeconds))
      : Math.max(0, Math.round((Date.now() - session.startedAt) / 1000));

  return {
    attemptId: session.id,
    examId: session.examId,
    examTitleAr: session.examTitleAr,
    mode: session.mode,
    totalQuestions,
    correctCount,
    wrongCount,
    unansweredCount,
    score,
    maxScore,
    percent,
    timeSpentSeconds: elapsed,
    completedAt: new Date().toISOString(),
    breakdown,
    missedQuestions,
  };
}
