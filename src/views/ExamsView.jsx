import React, { useEffect, useRef, useState } from 'react';
import QuestionCard from '../components/QuestionCard.jsx';
import SessionMistakeLoop from '../components/SessionMistakeLoop.jsx';
import { CHAPTER_LIST } from '../engine/readinessScore.js';
import {
  JUST_EXAM_DURATION_SECONDS,
  createSession,
  formatCountdown,
  gradeSession,
  selectAnswer,
  toggleFlagQuestion,
} from '../engine/quizEngine.js';

export default function ExamsView({
  exams,
  appState,
  onExamSubmitted,
  onRecordAnswer,
  onExamFocusChange,
}) {
  const [activeExamSession, setActiveExamSession] = useState(null);
  const [secondsLeft, setSecondsLeft] = useState(JUST_EXAM_DURATION_SECONDS);
  const [confirmSubmit, setConfirmSubmit] = useState(false);
  const [reviewResult, setReviewResult] = useState(null);
  const [inMistakeLoop, setInMistakeLoop] = useState(false);

  const sessionRef = useRef(null);
  sessionRef.current = activeExamSession;

  const secondsLeftRef = useRef(secondsLeft);
  secondsLeftRef.current = secondsLeft;

  function submitCurrentExam() {
    const current = sessionRef.current;
    if (!current || current.submitted) {
      return;
    }
    const totalDuration = current.durationSeconds || JUST_EXAM_DURATION_SECONDS;
    const spent = Math.max(0, totalDuration - secondsLeftRef.current);
    const graded = gradeSession(current, spent);

    setActiveExamSession(null);
    setConfirmSubmit(false);
    setReviewResult({
      graded,
      questions: current.questions,
    });
    setInMistakeLoop(false);

    if (onExamSubmitted) {
      onExamSubmitted(graded);
    }
  }

  useEffect(() => {
    if (!activeExamSession || activeExamSession.submitted) {
      return undefined;
    }
    const timer = window.setInterval(() => {
      setSecondsLeft((prev) => {
        if (prev <= 1) {
          window.clearInterval(timer);
          window.setTimeout(() => submitCurrentExam(), 0);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);
    return () => window.clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeExamSession?.id]);

  useEffect(() => {
    if (onExamFocusChange) {
      onExamFocusChange(Boolean(activeExamSession));
    }
    return () => {
      if (onExamFocusChange) {
        onExamFocusChange(false);
      }
    };
  }, [activeExamSession, onExamFocusChange]);

  // Desktop keyboard shortcuts during timed exam (1-4 options, ArrowLeft next, ArrowRight prev)
  useEffect(() => {
    if (!activeExamSession || activeExamSession.submitted) {
      return undefined;
    }
    function onKeyDown(e) {
      const tag = e.target?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') {
        return;
      }
      const q = activeExamSession.questions[activeExamSession.currentIndex];
      if (!q) {
        return;
      }
      if (['1', '2', '3', '4'].includes(e.key)) {
        const idx = Number(e.key) - 1;
        if (idx < (q.options?.length || 0)) {
          e.preventDefault();
          setActiveExamSession((prev) => selectAnswer(prev, q.id, idx));
        }
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        setActiveExamSession((prev) => ({
          ...prev,
          currentIndex: Math.min(prev.questions.length - 1, prev.currentIndex + 1),
        }));
      } else if (e.key === 'ArrowRight') {
        e.preventDefault();
        setActiveExamSession((prev) => ({
          ...prev,
          currentIndex: Math.max(0, prev.currentIndex - 1),
        }));
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [activeExamSession]);

  function startExam(exam) {
    if (!exam || !Array.isArray(exam.questions) || exam.questions.length === 0) {
      return;
    }
    const duration = exam.durationSeconds || JUST_EXAM_DURATION_SECONDS;
    const session = createSession({
      mode: 'exam',
      examId: exam.id,
      examTitleAr: exam.titleAr,
      questions: exam.questions,
      durationSeconds: duration,
    });
    setSecondsLeft(duration);
    setConfirmSubmit(false);
    setReviewResult(null);
    setInMistakeLoop(false);
    setActiveExamSession(session);
  }

  // Post-exam Session Mistake Review Loop (RULE B)
  if (reviewResult && inMistakeLoop) {
    return (
      <section className="page-section">
        <SessionMistakeLoop
          missedItems={reviewResult.graded.missedQuestions}
          onRecordAnswer={onRecordAnswer}
          onDone={() => setInMistakeLoop(false)}
          titleAr={`مراجعة أخطاء ${reviewResult.graded.examTitleAr}`}
        />
      </section>
    );
  }

  // Post-exam Deep Review Screen
  if (reviewResult) {
    const { graded, questions } = reviewResult;
    const missedCount = graded.missedQuestions.length;

    const chapterStats = CHAPTER_LIST.map((ch) => {
      const items = graded.breakdown.filter((b) => b.chapter === ch.id);
      const correct = items.filter((b) => b.isCorrect).length;
      return {
        ...ch,
        total: items.length,
        correct,
        marks: correct * 2,
        maxMarks: items.length * 2,
      };
    }).filter((c) => c.total > 0);

    return (
      <section className="page-section">
        <div className="section-header">
          <h2 className="section-title">نتيجة {graded.examTitleAr}</h2>
          <p className="section-description">
            تمت مزامنة جميع الأخطاء تلقائيًا مع قسم «أخطائي» وتحديث مؤشر الجاهزية.
          </p>
        </div>

        <div className="grid-stats">
          <div className="stat-card">
            <div className="stat-card__label">العلامة النهائية</div>
            <div className="stat-card__value">
              {graded.score} / {graded.maxScore}
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-card__label">الأسئلة الصحيحة</div>
            <div className="stat-card__value">
              {graded.correctCount} / {graded.totalQuestions}
            </div>
          </div>
          <div className="stat-card">
            <div className="stat-card__label">الوقت المستغرق</div>
            <div className="stat-card__value">{formatCountdown(graded.timeSpentSeconds)}</div>
          </div>
          <div className="stat-card">
            <div className="stat-card__label">الأخطاء للمراجعة</div>
            <div className="stat-card__value">{missedCount}</div>
          </div>
        </div>

        {/* Per-chapter Breakdown */}
        {chapterStats.length > 0 && (
          <div className="card card--paper">
            <h3 className="card__title">الأداء حسب الفصل في هذا الامتحان</h3>
            <div className="chapter-breakdown">
              {chapterStats.map((ch) => {
                const pct = Math.round((ch.correct / ch.total) * 100);
                return (
                  <div key={ch.id} className="chapter-row">
                    <div className="chapter-row__head">
                      <span className="chapter-row__title">{ch.labelAr}</span>
                      <span className="status-tag">
                        {ch.correct} / {ch.total} ({ch.marks} / {ch.maxMarks} علامة)
                      </span>
                    </div>
                    <div className="progress-track">
                      <div className="progress-track__fill" style={{ width: `${pct}%` }} />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        <div className="action-row">
          {missedCount > 0 && (
            <button
              type="button"
              className="btn btn--primary"
              onClick={() => setInMistakeLoop(true)}
            >
              إعادة حل أخطاء الامتحان فقط ({missedCount})
            </button>
          )}
          <button
            type="button"
            className="btn"
            onClick={() => setReviewResult(null)}
          >
            العودة إلى قائمة الامتحانات
          </button>
        </div>

        <div className="review-list">
          {questions.map((q, idx) => {
            const item = graded.breakdown[idx];
            return (
              <div key={q.id} className="review-list__item">
                <div className="review-list__head">
                  <strong>سؤال {idx + 1}</strong>
                  <span
                    className={`status-tag ${
                      item.isCorrect ? 'status-tag--correct' : 'status-tag--wrong'
                    }`}
                  >
                    {item.isCorrect ? 'صحيح (+2)' : 'خطأ (0)'}
                  </span>
                </div>
                <QuestionCard
                  question={q}
                  selectedIndex={item.selectedIndex}
                  showFeedback
                  disabled
                  showAllWhyWrong
                />
              </div>
            );
          })}
        </div>
      </section>
    );
  }

  // Active Timed Exam Runner (40:00 timer + 1-15 navigator strip + Flag button)
  if (activeExamSession) {
    const q = activeExamSession.questions[activeExamSession.currentIndex];
    const selectedIdx = Object.prototype.hasOwnProperty.call(activeExamSession.answers, q.id)
      ? activeExamSession.answers[q.id]
      : null;
    const isFlagged = Boolean(activeExamSession.flagged[q.id]);
    const answeredCount = Object.keys(activeExamSession.answers).length;
    const isLowTime = secondsLeft <= 300;

    return (
      <section className="page-section">
        <div className="exam-topbar">
          <div>
            <h2 className="exam-topbar__title">{activeExamSession.examTitleAr}</h2>
            <div className="exam-topbar__meta">
              تمت الإجابة على {answeredCount} من {activeExamSession.questions.length}
            </div>
          </div>
          <div className="exam-topbar__controls">
            <div
              className={`exam-timer ${isLowTime ? 'exam-timer--danger' : ''}`}
              dir="ltr"
              aria-label="الوقت المتبقي"
            >
              {formatCountdown(secondsLeft)}
            </div>
            <button
              type="button"
              className="btn btn--primary"
              onClick={() => setConfirmSubmit(true)}
            >
              تسليم الامتحان
            </button>
          </div>
        </div>

        {confirmSubmit && (
          <div className="card card--paper" role="alertdialog" aria-label="تأكيد تسليم الامتحان">
            <div className="row-between">
              <div>
                <h3 className="card__title" style={{ marginBottom: 4 }}>
                  تأكيد تسليم الامتحان
                </h3>
                <p className="card__body">
                  تمت الإجابة على {answeredCount} من {activeExamSession.questions.length} سؤالًا
                  {answeredCount < activeExamSession.questions.length
                    ? ` (يتبقى ${activeExamSession.questions.length - answeredCount} دون إجابة).`
                    : ' — جميع الأسئلة مجابة.'}
                </p>
              </div>
              <div className="action-row">
                <button
                  type="button"
                  className="btn btn--danger"
                  onClick={submitCurrentExam}
                >
                  تأكيد التسليم الآن
                </button>
                <button
                  type="button"
                  className="btn"
                  onClick={() => setConfirmSubmit(false)}
                >
                  متابعة الحل
                </button>
              </div>
            </div>
          </div>
        )}

        {/* 1-15 Question Navigator Strip */}
        <div className="exam-nav-strip" aria-label="شريط التنقل بين أسئلة الامتحان">
          {activeExamSession.questions.map((item, idx) => {
            const itemAnswered = Object.prototype.hasOwnProperty.call(
              activeExamSession.answers,
              item.id
            );
            const itemFlagged = Boolean(activeExamSession.flagged[item.id]);
            const isCurrent = idx === activeExamSession.currentIndex;
            return (
              <button
                key={item.id}
                type="button"
                className={`exam-nav-num ${isCurrent ? 'exam-nav-num--current' : ''} ${
                  itemAnswered ? 'exam-nav-num--answered' : ''
                } ${itemFlagged ? 'exam-nav-num--flagged' : ''}`}
                onClick={() =>
                  setActiveExamSession((prev) => ({ ...prev, currentIndex: idx }))
                }
              >
                {idx + 1}
              </button>
            );
          })}
        </div>

        <QuestionCard
          question={q}
          selectedIndex={selectedIdx}
          showFeedback={false}
          disabled={false}
          hideKeywords
          onSelect={(idx) =>
            setActiveExamSession((prev) => selectAnswer(prev, q.id, idx))
          }
          headerRight={
            <button
              type="button"
              className={`btn btn--sm ${isFlagged ? 'btn--warn' : ''}`}
              onClick={() =>
                setActiveExamSession((prev) => toggleFlagQuestion(prev, q.id))
              }
            >
              {isFlagged ? 'مميز للمراجعة' : 'تمييز للمراجعة'}
            </button>
          }
        />

        <div className="row-between">
          <button
            type="button"
            className="btn"
            disabled={activeExamSession.currentIndex === 0}
            onClick={() =>
              setActiveExamSession((prev) => ({
                ...prev,
                currentIndex: Math.max(0, prev.currentIndex - 1),
              }))
            }
          >
            السؤال السابق
          </button>
          <button
            type="button"
            className="btn btn--primary"
            disabled={
              activeExamSession.currentIndex === activeExamSession.questions.length - 1
            }
            onClick={() =>
              setActiveExamSession((prev) => ({
                ...prev,
                currentIndex: Math.min(prev.questions.length - 1, prev.currentIndex + 1),
              }))
            }
          >
            السؤال التالي
          </button>
        </div>

        <div className="row-between">
          <span className="kbd-hint">
            اختصارات لوحة المفاتيح: <span className="kbd-key">1</span>–<span className="kbd-key">4</span> للخيارات ·{' '}
            <span className="kbd-key">→</span> السابق · <span className="kbd-key">←</span> التالي
          </span>
        </div>
      </section>
    );
  }

  // 4 Timed Exam Cards Dashboard
  const examAttempts = Array.isArray(appState.examAttempts) ? appState.examAttempts : [];

  return (
    <section className="page-section">
      <div className="section-header">
        <h2 className="section-title">الامتحانات</h2>
        <p className="section-description">
          أربعة نماذج رسمية بوقت حقيقي 40:00 دقيقة (15 سؤالًا × علامتان = 30 علامة) مع تداخل 0%
          بين النماذج المتوقعة وبنك الأسئلة.
        </p>
      </div>

      <div className="exam-grid">
        {exams.map((exam) => {
          const attemptsForExam = examAttempts.filter((a) => a.examId === exam.id);
          const bestAttempt = attemptsForExam.reduce(
            (best, cur) => (!best || cur.score > best.score ? cur : best),
            null
          );
          const lastAttempt = attemptsForExam[attemptsForExam.length - 1] || null;
          const isReady = Array.isArray(exam.questions) && exam.questions.length > 0;

          return (
            <article key={exam.id} className="card exam-card">
              <div className="row-between">
                <h3 className="card__title" style={{ marginBottom: 0 }}>
                  {exam.titleAr}
                </h3>
                <span className={`status-tag ${isReady ? 'status-tag--accent' : ''}`}>
                  {isReady ? `${exam.questions.length} سؤال · 40:00` : 'قيد التجهيز'}
                </span>
              </div>
              <p className="card__body">{exam.subtitleAr}</p>

              <div className="exam-card__stats">
                <span>المحاولات: {attemptsForExam.length}</span>
                <span>
                  أعلى علامة:{' '}
                  {bestAttempt ? `${bestAttempt.score} / ${bestAttempt.maxScore}` : '—'}
                </span>
                {lastAttempt && (
                  <span>الوقت: {formatCountdown(lastAttempt.timeSpentSeconds)}</span>
                )}
              </div>

              <div className="action-row">
                <button
                  type="button"
                  className="btn btn--primary"
                  disabled={!isReady}
                  onClick={() => startExam(exam)}
                >
                  {attemptsForExam.length > 0 ? 'إعادة الامتحان' : 'ابدأ الامتحان (40:00)'}
                </button>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
