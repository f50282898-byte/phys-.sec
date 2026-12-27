import React, { useEffect, useMemo, useState } from 'react';
import MathText from '../components/MathText.jsx';
import QuestionCard from '../components/QuestionCard.jsx';
import SessionMistakeLoop from '../components/SessionMistakeLoop.jsx';
import { BANK_CATEGORIES } from '../data/dataRegistry.js';
import { CHAPTER_LIST } from '../engine/readinessScore.js';
import { filterActiveBankQuestions } from '../engine/mistakeTracker.js';
import { filterQuestions } from '../engine/quizEngine.js';

export default function BankView({
  bankQuestions,
  appState,
  onUpdateUi,
  onRecordAnswer,
}) {
  const activeFilter = appState.ui?.bankFilter || 'past_exam';
  const activeChapter = appState.ui?.bankChapter || 'all';
  const showMastered = Boolean(appState.ui?.showMastered);

  const [sessionState, setSessionState] = useState(null);
  // sessionState = { questions, index, answers: { [qid]: idx }, missed: [{ question, selectedIndex }], phase: 'solving' | 'summary' | 'mistake_loop' }

  const matchingByFilters = useMemo(
    () =>
      filterQuestions(bankQuestions, {
        source: activeFilter,
        chapter: activeChapter,
      }),
    [bankQuestions, activeFilter, activeChapter]
  );

  // RULE D: Hide mastered questions from active feed unless showMastered is enabled
  const { visibleQuestions, masteredCount, totalMatching } = useMemo(
    () => filterActiveBankQuestions(matchingByFilters, { showMastered }, appState),
    [matchingByFilters, showMastered, appState]
  );

  const allTheoryQuestions = useMemo(
    () => filterQuestions(bankQuestions, { source: 'theory', chapter: 'all' }),
    [bankQuestions]
  );

  function startSession(questionsToRun) {
    if (!questionsToRun.length) {
      return;
    }
    setSessionState({
      questions: questionsToRun,
      index: 0,
      answers: {},
      missed: [],
      phase: 'solving',
    });
  }

  function handleSelectOption(optionIdx) {
    if (!sessionState || sessionState.phase !== 'solving') {
      return;
    }
    const q = sessionState.questions[sessionState.index];
    if (!q || Object.prototype.hasOwnProperty.call(sessionState.answers, q.id)) {
      return;
    }
    const isCorrect = optionIdx === q.correctIndex;
    onRecordAnswer(q.id, isCorrect, {
      selectedIndex: optionIdx,
      chapter: q.chapter,
      sourceTag: q.source || activeFilter,
      context: 'bank',
    });

    setSessionState((prev) => ({
      ...prev,
      answers: { ...prev.answers, [q.id]: optionIdx },
      missed: isCorrect
        ? prev.missed
        : [...prev.missed, { question: q, selectedIndex: optionIdx }],
    }));
  }

  function handleNextInSession() {
    if (!sessionState) {
      return;
    }
    if (sessionState.index < sessionState.questions.length - 1) {
      setSessionState((prev) => ({ ...prev, index: prev.index + 1 }));
    } else {
      setSessionState((prev) => ({ ...prev, phase: 'summary' }));
    }
  }

  // Desktop keyboard shortcuts inside active bank practice (1-4 options, Enter/ArrowLeft next)
  useEffect(() => {
    if (!sessionState || sessionState.phase !== 'solving') {
      return undefined;
    }
    function onKeyDown(e) {
      const tag = e.target?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') {
        return;
      }
      const q = sessionState.questions[sessionState.index];
      if (!q) {
        return;
      }
      const answered = Object.prototype.hasOwnProperty.call(sessionState.answers, q.id);
      if (!answered && ['1', '2', '3', '4'].includes(e.key)) {
        const idx = Number(e.key) - 1;
        if (idx < (q.options?.length || 0)) {
          e.preventDefault();
          handleSelectOption(idx);
        }
      } else if (answered && (e.key === 'Enter' || e.key === 'ArrowLeft')) {
        e.preventDefault();
        handleNextInSession();
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [sessionState]);

  // Active Bank Practice Session
  if (sessionState) {
    if (sessionState.phase === 'mistake_loop') {
      return (
        <section className="page-section">
          <SessionMistakeLoop
            missedItems={sessionState.missed}
            onRecordAnswer={onRecordAnswer}
            onDone={() => setSessionState(null)}
            titleAr="مراجعة أخطاء هذه الجلسة (بنك الأسئلة)"
          />
        </section>
      );
    }

    if (sessionState.phase === 'summary') {
      const total = sessionState.questions.length;
      const missedCount = sessionState.missed.length;
      const correctCount = total - missedCount;
      return (
        <section className="page-section">
          <div className="section-header">
            <h2 className="section-title">نتيجة جلسة بنك الأسئلة</h2>
          </div>
          <div className="grid-stats">
            <div className="stat-card">
              <div className="stat-card__label">الإجابات الصحيحة</div>
              <div className="stat-card__value">
                {correctCount} / {total}
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-card__label">أخطاء الجلسة</div>
              <div className="stat-card__value">{missedCount}</div>
            </div>
          </div>

          <div className="card card--paper">
            {missedCount > 0 ? (
              <>
                <h3 className="card__title">
                  لديك {missedCount} خطأ في هذه الجلسة — تم حفظها تلقائيًا في «أخطائي»
                </h3>
                <p className="card__body">
                  ابدأ الآن حلقة مراجعة أخطاء هذه الجلسة لإعادة حل الأسئلة التي أخطأت فيها فقط
                  حتى تصل إلى صفر أخطاء.
                </p>
                <div className="action-row" style={{ marginTop: 16 }}>
                  <button
                    type="button"
                    className="btn btn--primary"
                    onClick={() =>
                      setSessionState((prev) => ({ ...prev, phase: 'mistake_loop' }))
                    }
                  >
                    مراجعة أخطاء هذه الجلسة ({missedCount})
                  </button>
                  <button
                    type="button"
                    className="btn"
                    onClick={() => setSessionState(null)}
                  >
                    العودة إلى بنك الأسئلة
                  </button>
                </div>
              </>
            ) : (
              <>
                <h3 className="card__title">أداء ممتاز — صفر أخطاء في هذه الجلسة</h3>
                <p className="card__body">
                  تم تعليم جميع أسئلة هذه الجلسة كمتقنة وإخفاؤها تلقائيًا من القائمة النشطة.
                </p>
                <div className="action-row" style={{ marginTop: 16 }}>
                  <button
                    type="button"
                    className="btn btn--primary"
                    onClick={() => setSessionState(null)}
                  >
                    العودة إلى بنك الأسئلة
                  </button>
                </div>
              </>
            )}
          </div>
        </section>
      );
    }

    const currentQ = sessionState.questions[sessionState.index];
    const answered = Object.prototype.hasOwnProperty.call(sessionState.answers, currentQ.id);
    const selectedIdx = answered ? sessionState.answers[currentQ.id] : null;

    return (
      <section className="page-section">
        <div className="row-between">
          <button type="button" className="btn" onClick={() => setSessionState(null)}>
            إنهاء الجلسة والعودة
          </button>
          <span className="status-tag">
            سؤال {sessionState.index + 1} من {sessionState.questions.length}
          </span>
        </div>

        <QuestionCard
          question={currentQ}
          selectedIndex={selectedIdx}
          showFeedback={answered}
          disabled={answered}
          onSelect={handleSelectOption}
          showAllWhyWrong={answered}
        />

        {answered ? (
          <div className="row-between">
            <button type="button" className="btn btn--primary" onClick={handleNextInSession}>
              {sessionState.index === sessionState.questions.length - 1
                ? 'عرض ملخص الجلسة'
                : 'السؤال التالي'}
            </button>
            <span className="kbd-hint">
              اضغط <span className="kbd-key">Enter</span> أو <span className="kbd-key">←</span> للتالي
            </span>
          </div>
        ) : (
          <div className="row-between">
            <span className="kbd-hint">
              اختيار سريع: <span className="kbd-key">1</span>–<span className="kbd-key">4</span>
            </span>
          </div>
        )}
      </section>
    );
  }

  return (
    <section className="page-section">
      <div className="section-header">
        <h2 className="section-title">بنك الأسئلة</h2>
        <p className="section-description">
          الأسئلة باللغة الإنجليزية كما في امتحان الجامعة مع شرح عربي مفصّل وإخفاء تلقائي للأسئلة
          التي أتقنتها.
        </p>
      </div>

      {/* Category Filter Tabs */}
      <div className="filter-tabs" role="tablist" aria-label="تصنيف بنك الأسئلة">
        {BANK_CATEGORIES.map((cat) => {
          const count = filterQuestions(bankQuestions, {
            source: cat.id,
            chapter: activeChapter,
          }).length;
          const isSelected = activeFilter === cat.id;
          return (
            <button
              key={cat.id}
              type="button"
              role="tab"
              aria-selected={isSelected}
              className={`filter-tab ${isSelected ? 'filter-tab--active' : ''}`}
              onClick={() => onUpdateUi({ bankFilter: cat.id })}
            >
              <span>{cat.labelAr}</span>
              <span className="nav-tab__count">{count}</span>
            </button>
          );
        })}
      </div>

      {/* Chapter Filter + Show Mastered Toggle */}
      <div className="toolbar">
        <div className="toolbar__group">
          <label htmlFor="bankChapterSelect" className="toolbar__label">
            الفصل:
          </label>
          <select
            id="bankChapterSelect"
            className="select-input"
            value={activeChapter}
            onChange={(e) => onUpdateUi({ bankChapter: e.target.value })}
          >
            <option value="all">كل الفصول (Ch 4 – Ch 11)</option>
            {CHAPTER_LIST.map((ch) => (
              <option key={ch.id} value={ch.id}>
                {ch.labelAr}
              </option>
            ))}
          </select>
        </div>

        <label className="checkbox-toggle">
          <input
            type="checkbox"
            checked={showMastered}
            onChange={(e) => onUpdateUi({ showMastered: e.target.checked })}
          />
          <span>إظهار الأسئلة المتقنة ({masteredCount})</span>
        </label>

        {activeFilter === 'theory' && allTheoryQuestions.length > 0 && (
          <button
            type="button"
            className="btn btn--primary"
            onClick={() => startSession(allTheoryQuestions)}
          >
            ابدأ امتحان الحفظ الشامل ({allTheoryQuestions.length})
          </button>
        )}
      </div>

      {/* Bank Feed / Empty State */}
      {totalMatching === 0 ? (
        <div className="card card--paper">
          <h3 className="card__title">لا توجد أسئلة مضافة في هذا التصنيف بعد</h3>
          <p className="card__body">
            محرك التصفية وإخفاء الأسئلة المتقنة ومراجعة أخطاء الجلسة جاهز. ستُضاف الأسئلة
            المتحقَّق منها عبر Python في ملفات <code>src/data/questions/</code> في المراحل
            القادمة.
          </p>
        </div>
      ) : visibleQuestions.length === 0 ? (
        <div className="card card--paper">
          <h3 className="card__title">أتقنت جميع الأسئلة في هذا القسم ({masteredCount})</h3>
          <p className="card__body">
            تم إخفاء الأسئلة المتقنة تلقائيًا حتى لا تتكرر عليك. فعّل خيار «إظهار الأسئلة
            المتقنة» أعلاه إذا أردت مراجعتها من جديد.
          </p>
        </div>
      ) : (
        <div className="card">
          <div className="row-between" style={{ marginBottom: 16 }}>
            <div>
              <h3 className="card__title" style={{ marginBottom: 4 }}>
                جاهز للتدريب ({visibleQuestions.length} سؤال نشط من أصل {totalMatching})
              </h3>
              <p className="card__body">
                أي خطأ يُنقل مباشرة إلى «أخطائي» وتظهر لك حلقة مراجعة فورية نهاية الجلسة.
              </p>
            </div>
            <button
              type="button"
              className="btn btn--primary"
              onClick={() => startSession(visibleQuestions)}
            >
              ابدأ جلسة التدريب
            </button>
          </div>

          <div className="question-preview-list">
            {visibleQuestions.slice(0, 8).map((q, idx) => (
              <div key={q.id} className="question-preview-item">
                <span className="status-tag mono-num">{idx + 1}</span>
                <span className="question-preview-item__stem ltr-block" dir="ltr">
                  <MathText text={q.stem} />
                </span>
                <button
                  type="button"
                  className="btn btn--sm"
                  onClick={() => startSession([q])}
                >
                  حل الآن
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </section>
  );
}
