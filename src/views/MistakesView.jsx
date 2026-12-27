import React, { useMemo, useState } from 'react';
import QuestionCard from '../components/QuestionCard.jsx';
import { getMistakeQueue } from '../engine/mistakeTracker.js';
import { CHAPTER_LIST } from '../engine/readinessScore.js';

const SOURCE_AR = {
  past_exam: 'أسئلة السنوات',
  slide: 'أسئلة الشباتر',
  chapter_slides: 'أسئلة الشباتر',
  predicted_calc: 'أسئلة مقترحة',
  theory: 'أسئلة الحفظ',
  theory_memorization: 'أسئلة الحفظ',
  mock_exam: 'امتحان تجريبي',
  lesson_check: 'تدريب داخل الشرح',
  bank: 'بنك الأسئلة',
};

export default function MistakesView({
  appState,
  questionMap,
  onRecordAnswer,
}) {
  const [chapterFilter, setChapterFilter] = useState('all');
  const [activeRetryId, setActiveRetryId] = useState(null);
  const [retrySelection, setRetrySelection] = useState(null);
  const [retryFeedback, setRetryFeedback] = useState(false);

  const queueEntries = useMemo(
    () => getMistakeQueue({ chapter: chapterFilter }, appState),
    [chapterFilter, appState]
  );

  const resolvedList = useMemo(
    () =>
      queueEntries
        .map((entry) => ({
          entry,
          question: questionMap.get(entry.id) || null,
        }))
        .filter((item) => item.question !== null),
    [queueEntries, questionMap]
  );

  const orphanedCount = queueEntries.length - resolvedList.length;

  function beginRetry(qid) {
    setActiveRetryId(qid);
    setRetrySelection(null);
    setRetryFeedback(false);
  }

  function handleRetrySelect(question, optionIdx) {
    if (retryFeedback) {
      return;
    }
    setRetrySelection(optionIdx);
    setRetryFeedback(true);

    const isCorrect = optionIdx === question.correctIndex;
    onRecordAnswer(question.id, isCorrect, {
      selectedIndex: optionIdx,
      chapter: question.chapter,
      sourceTag: question.source || 'mistakes_tab',
      context: 'mistakes_tab',
    });
  }

  return (
    <section className="page-section">
      <div className="section-header">
        <h2 className="section-title">أخطائي</h2>
        <p className="section-description">
          كل سؤال أخطأت فيه في الشرح أو البنك أو الامتحانات يتجمّع هنا. حله بشكل صحيح يرفعه إلى
          «متقن» ويزيله فورًا من قائمة الأخطاء.
        </p>
      </div>

      <div className="toolbar">
        <div className="toolbar__group">
          <label htmlFor="mistakesChapterFilter" className="toolbar__label">
            تصفية حسب الفصل:
          </label>
          <select
            id="mistakesChapterFilter"
            className="select-input"
            value={chapterFilter}
            onChange={(e) => setChapterFilter(e.target.value)}
          >
            <option value="all">كل الفصول ({Object.keys(appState.mistakesQueue || {}).length})</option>
            {CHAPTER_LIST.map((ch) => (
              <option key={ch.id} value={ch.id}>
                {ch.labelAr}
              </option>
            ))}
          </select>
        </div>
      </div>

      {resolvedList.length === 0 ? (
        <div className="card card--paper">
          <h3 className="card__title">
            {orphanedCount > 0
              ? `توجد ${orphanedCount} سجلات أخطاء بانتظار تحميل ملفات الأسئلة`
              : 'ممتاز — لا توجد أخطاء غير محلولة حاليًا'}
          </h3>
          <p className="card__body">
            أي سؤال تخطئ فيه في الشرح أو بنك الأسئلة أو الامتحانات سيظهر هنا فورًا مع سبب خطأ
            خيارك والحل المفصل لتصفيره قبل الامتحان.
          </p>
        </div>
      ) : (
        <div className="review-list">
          {resolvedList.map(({ entry, question }) => {
            const isRetrying = activeRetryId === question.id;

            return (
              <div key={question.id} className="review-list__item">
                <div className="review-list__head">
                  <div className="q-card__tags">
                    <span className="status-tag status-tag--wrong">
                      عدد مرات الخطأ: {entry.wrongCount}
                    </span>
                    <span className="status-tag">
                      المصدر: {SOURCE_AR[entry.sourceTag] || entry.sourceTag}
                    </span>
                  </div>
                  {!isRetrying && (
                    <button
                      type="button"
                      className="btn btn--primary btn--sm"
                      onClick={() => beginRetry(question.id)}
                    >
                      أعد الحل لتصفير الخطأ
                    </button>
                  )}
                </div>

                {isRetrying ? (
                  <>
                    <QuestionCard
                      question={question}
                      selectedIndex={retrySelection}
                      previousWrongIndex={entry.selectedIndex}
                      showFeedback={retryFeedback}
                      disabled={retryFeedback}
                      onSelect={(idx) => handleRetrySelect(question, idx)}
                      showAllWhyWrong={retryFeedback}
                    />
                    {retryFeedback && (
                      <div className="action-row" style={{ marginTop: 10 }}>
                        <button
                          type="button"
                          className="btn"
                          onClick={() => {
                            setActiveRetryId(null);
                            setRetrySelection(null);
                            setRetryFeedback(false);
                          }}
                        >
                          إغلاق المحاولة
                        </button>
                      </div>
                    )}
                  </>
                ) : (
                  <QuestionCard
                    question={question}
                    selectedIndex={entry.selectedIndex}
                    showFeedback
                    disabled
                    showAllWhyWrong
                  />
                )}
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}
