import { loadState, updateState } from './storage.js';

/**
 * RULE A & C: Unified answer recorder across Lessons, Slides, Bank, Exams,
 * Session Mistake Review, and the Mistakes tab.
 *
 * - Wrong answer ANYWHERE -> immediately adds/updates mistakesQueue[id]
 *   with selectedIndex, timestamp, and sourceTag, and sets status='needs_review'.
 * - Correct answer -> marks status='mastered' and removes id from mistakesQueue
 *   when solved in mistakes/session review OR when not currently flagged wrong.
 */
export function recordQuestionAnswer(
  questionId,
  isCorrect,
  {
    selectedIndex = null,
    chapter = 'unknown',
    sourceTag = 'bank',
    context = 'practice', // 'lesson' | 'bank' | 'exam' | 'session_review' | 'mistakes_tab'
  } = {}
) {
  if (!questionId) {
    throw new Error('recordQuestionAnswer requires a valid questionId');
  }
  const now = new Date().toISOString();

  return updateState((state) => {
    const prev = state.questionHistory[questionId];
    const isFirstAttempt = !prev || prev.attemptsCount === 0;

    const nextQueue = { ...state.mistakesQueue };
    let nextStatus = prev ? prev.status : 'unseen';

    if (!isCorrect) {
      const prevMistake = nextQueue[questionId];
      nextQueue[questionId] = {
        id: questionId,
        selectedIndex: typeof selectedIndex === 'number' ? selectedIndex : null,
        timestamp: now,
        sourceTag: sourceTag || (prevMistake ? prevMistake.sourceTag : 'bank'),
        chapter: chapter || (prevMistake ? prevMistake.chapter : 'unknown'),
        wrongCount: (prevMistake ? prevMistake.wrongCount : 0) + 1,
      };
      nextStatus = 'needs_review';
    } else {
      const canResolveMistake =
        context === 'mistakes_tab' ||
        context === 'session_review' ||
        context === 'bank' ||
        context === 'lesson' ||
        context === 'exam';
      if (canResolveMistake && nextQueue[questionId]) {
        delete nextQueue[questionId];
      }
      nextStatus = 'mastered';
    }

    const nextHistoryEntry = {
      questionId,
      chapter: chapter || (prev ? prev.chapter : 'unknown'),
      source: sourceTag || (prev ? prev.source : 'bank'),
      firstAttemptCorrect: isFirstAttempt ? Boolean(isCorrect) : Boolean(prev.firstAttemptCorrect),
      status: nextStatus,
      attemptsCount: (prev ? prev.attemptsCount : 0) + 1,
      correctCount: (prev ? prev.correctCount : 0) + (isCorrect ? 1 : 0),
      lastSelectedIndex:
        typeof selectedIndex === 'number'
          ? selectedIndex
          : prev
            ? prev.lastSelectedIndex
            : null,
      lastAttemptAt: now,
    };

    return {
      ...state,
      questionHistory: {
        ...state.questionHistory,
        [questionId]: nextHistoryEntry,
      },
      mistakesQueue: nextQueue,
    };
  });
}

/**
 * RULE B: Sync all outcomes from a finished exam or batch session into
 * questionHistory and mistakesQueue in a single atomic localStorage write.
 */
export function syncSessionOutcomes(breakdown = [], sourceTagFallback = 'exam') {
  const now = new Date().toISOString();
  return updateState((state) => {
    const nextHistory = { ...state.questionHistory };
    const nextQueue = { ...state.mistakesQueue };

    for (const item of breakdown) {
      if (!item || !item.questionId) {
        continue;
      }
      const qid = item.questionId;
      const prev = nextHistory[qid];
      const isFirstAttempt = !prev || prev.attemptsCount === 0;
      const isCorrect = Boolean(item.isCorrect);
      const sourceTag = item.source || sourceTagFallback;
      const chapter = item.chapter || (prev ? prev.chapter : 'unknown');

      if (!isCorrect) {
        const prevMistake = nextQueue[qid];
        nextQueue[qid] = {
          id: qid,
          selectedIndex:
            typeof item.selectedIndex === 'number' ? item.selectedIndex : null,
          timestamp: now,
          sourceTag,
          chapter,
          wrongCount: (prevMistake ? prevMistake.wrongCount : 0) + 1,
        };
      } else if (nextQueue[qid]) {
        delete nextQueue[qid];
      }

      nextHistory[qid] = {
        questionId: qid,
        chapter,
        source: sourceTag,
        firstAttemptCorrect: isFirstAttempt
          ? isCorrect
          : Boolean(prev.firstAttemptCorrect),
        status: isCorrect ? 'mastered' : 'needs_review',
        attemptsCount: (prev ? prev.attemptsCount : 0) + 1,
        correctCount: (prev ? prev.correctCount : 0) + (isCorrect ? 1 : 0),
        lastSelectedIndex:
          typeof item.selectedIndex === 'number' ? item.selectedIndex : null,
        lastAttemptAt: now,
      };
    }

    return {
      ...state,
      questionHistory: nextHistory,
      mistakesQueue: nextQueue,
    };
  });
}

export function getMistakeQueue(filters = {}, stateOverride = null) {
  const state = stateOverride || loadState();
  const { chapter = 'all', sourceTag = 'all' } = filters;

  return Object.values(state.mistakesQueue || {})
    .filter((entry) => {
      if (chapter !== 'all' && entry.chapter !== chapter) {
        return false;
      }
      if (sourceTag !== 'all' && entry.sourceTag !== sourceTag) {
        return false;
      }
      return true;
    })
    .sort((a, b) => {
      if (b.wrongCount !== a.wrongCount) {
        return b.wrongCount - a.wrongCount;
      }
      return String(b.timestamp).localeCompare(String(a.timestamp));
    });
}

export function getUnresolvedMistakeCount(stateOverride = null) {
  const state = stateOverride || loadState();
  return Object.keys(state.mistakesQueue || {}).length;
}

export function getMistakesByChapter(stateOverride = null) {
  const state = stateOverride || loadState();
  const counts = {};
  for (const entry of Object.values(state.mistakesQueue || {})) {
    const key = entry.chapter || 'unknown';
    counts[key] = (counts[key] || 0) + 1;
  }
  return counts;
}

export function isQuestionMastered(questionId, stateOverride = null) {
  const state = stateOverride || loadState();
  if (state.mistakesQueue && state.mistakesQueue[questionId]) {
    return false;
  }
  return state.questionHistory?.[questionId]?.status === 'mastered';
}

/**
 * RULE D: Hide mastered questions from active bank feed by default, unless
 * showMastered is toggled on.
 */
export function filterActiveBankQuestions(
  questions = [],
  { showMastered = false } = {},
  stateOverride = null
) {
  const state = stateOverride || loadState();
  let masteredCount = 0;
  const visibleQuestions = [];

  for (const q of questions) {
    const mastered = isQuestionMastered(q.id, state);
    if (mastered) {
      masteredCount += 1;
    }
    if (!mastered || showMastered) {
      visibleQuestions.push(q);
    }
  }

  return {
    visibleQuestions,
    masteredCount,
    totalMatching: questions.length,
  };
}
