import React, { useEffect, useMemo, useState } from 'react';
import MathText from '../components/MathText.jsx';
import { KeywordGlossaryStrip } from '../components/KeywordBadge.jsx';
import QuestionCard from '../components/QuestionCard.jsx';
import FormulaRecallBoard from '../components/FormulaRecallBoard.jsx';
import MemoryFlashcards from '../components/MemoryFlashcards.jsx';
import { CHAPTER_LIST } from '../engine/readinessScore.js';

export default function LessonsView({
  lessonsByChapter,
  bankQuestions = [],
  appState,
  onSelectChapter,
  onMarkSlideCompleted,
  onRecordAnswer,
  onJumpToBankChapter,
  onJumpToExams,
}) {
  const activeChapterId = appState.ui?.activeChapter || 'ch4';
  const currentLesson = lessonsByChapter[activeChapterId] || {
    chapter: activeChapterId,
    titleAr: activeChapterId,
    titleEn: activeChapterId,
    slides: [],
    checkQuestions: [],
  };

  const slides = Array.isArray(currentLesson.slides) ? currentLesson.slides : [];
  const checkQuestions = Array.isArray(currentLesson.checkQuestions)
    ? currentLesson.checkQuestions
    : [];

  const [slideIndex, setSlideIndex] = useState(0);
  const [drillSelections, setDrillSelections] = useState({});

  useEffect(() => {
    setSlideIndex(0);
  }, [activeChapterId]);

  const completedList = Array.isArray(appState.completedSlides?.[activeChapterId])
    ? appState.completedSlides[activeChapterId]
    : [];
  const completedSet = new Set(completedList);

  const safeIndex = slides.length > 0 ? Math.min(slideIndex, slides.length - 1) : 0;
  const activeSlide = slides[safeIndex] || null;
  const reviewSlideIndex = useMemo(
    () => slides.findIndex((s) => Boolean(s?.isReviewSlide)),
    [slides]
  );
  const progressPercent =
    slides.length > 0 ? Math.round((completedSet.size / slides.length) * 100) : 0;

  // Desktop keyboard navigation between slides (RTL: ArrowLeft = Next, ArrowRight = Prev)
  useEffect(() => {
    if (slides.length <= 1) {
      return undefined;
    }
    function onKeyDown(e) {
      const tag = e.target?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') {
        return;
      }
      if (e.key === 'ArrowLeft') {
        if (safeIndex < slides.length - 1) {
          e.preventDefault();
          if (activeSlide && onMarkSlideCompleted) {
            onMarkSlideCompleted(activeChapterId, activeSlide.id);
          }
          setSlideIndex(safeIndex + 1);
        }
      } else if (e.key === 'ArrowRight') {
        if (safeIndex > 0) {
          e.preventDefault();
          setSlideIndex(safeIndex - 1);
        }
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [slides.length, safeIndex, activeSlide, activeChapterId, onMarkSlideCompleted]);

  const inlineDrill = activeSlide
    ? activeSlide.miniDrill ||
      (activeSlide.checkQuestionId
        ? checkQuestions.find((q) => q.id === activeSlide.checkQuestionId)
        : null)
    : null;

  const linkedBankDrills = useMemo(() => {
    if (!activeSlide || !Array.isArray(bankQuestions) || bankQuestions.length === 0) {
      return [];
    }
    if (activeSlide.isReviewSlide) {
      // On the Chapter Master Review slide, pull 4 high-yield questions across past/theory/calc from this chapter
      const chQs = bankQuestions.filter((q) => q && q.chapter === activeChapterId);
      const picked = [];
      const seen = new Set();
      for (const src of ['past_exam', 'theory', 'slide', 'predicted_calc']) {
        const match = chQs.find((q) => q.source === src && !seen.has(q.id));
        if (match) {
          picked.push(match);
          seen.add(match.id);
        }
      }
      for (const q of chQs) {
        if (picked.length >= 4) break;
        if (!seen.has(q.id)) {
          picked.push(q);
          seen.add(q.id);
        }
      }
      return picked;
    }
    const matching = bankQuestions.filter(
      (q) => q && q.lessonSlideRef === activeSlide.id && q.id !== inlineDrill?.id
    );
    const priorityOrder = { past_exam: 0, slide: 1, theory: 2, predicted_calc: 3 };
    const sorted = [...matching].sort(
      (a, b) => (priorityOrder[a.source] ?? 9) - (priorityOrder[b.source] ?? 9)
    );
    return sorted.slice(0, 4);
  }, [activeSlide, activeChapterId, bankQuestions, inlineDrill]);

  function handleMarkComplete(slideId) {
    if (slideId && onMarkSlideCompleted) {
      onMarkSlideCompleted(activeChapterId, slideId);
    }
  }

  function handleNextSlide() {
    if (activeSlide) {
      handleMarkComplete(activeSlide.id);
    }
    if (safeIndex < slides.length - 1) {
      setSlideIndex(safeIndex + 1);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }

  function handlePrevSlide() {
    if (safeIndex > 0) {
      setSlideIndex(safeIndex - 1);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }

  function handleJumpToReviewSlide() {
    if (reviewSlideIndex >= 0) {
      setSlideIndex(reviewSlideIndex);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }

  function handleDrillSelect(question, optionIdx) {
    if (Object.prototype.hasOwnProperty.call(drillSelections, question.id)) {
      return;
    }
    setDrillSelections((prev) => ({ ...prev, [question.id]: optionIdx }));
    const isCorrect = optionIdx === question.correctIndex;
    if (onRecordAnswer) {
      onRecordAnswer(question.id, isCorrect, {
        selectedIndex: optionIdx,
        chapter: question.chapter || activeChapterId,
        sourceTag: question.source || 'lesson_check',
        context: 'lesson',
      });
    }
  }

  // Build ordered numbered whiteboard steps for normal slides
  const whiteboardSteps = useMemo(() => {
    if (!activeSlide || activeSlide.isReviewSlide) {
      return [];
    }
    const list = [];
    if (activeSlide.intuition) {
      list.push({ key: 'intuition', label: 'افهمها 100% — الفكرة الفيزيائية بعمق', type: 'intuition' });
    }
    if (activeSlide.imagePath || activeSlide.svgDiagram) {
      list.push({ key: 'visual', label: 'الرسم التوضيحي', type: 'visual' });
    }
    if (Array.isArray(activeSlide.formulaBoard) && activeSlide.formulaBoard.length > 0) {
      list.push({ key: 'formula', label: 'لوحة القوانين — قفل الحفظ 100%', type: 'formula' });
    }
    if (Array.isArray(activeSlide.solveRecipe) && activeSlide.solveRecipe.length > 0) {
      list.push({ key: 'recipe', label: 'خوارزمية الحل السريع في الامتحان (3 خطوات ثابتة)', type: 'recipe' });
    }
    if (activeSlide.doctorTrap) {
      list.push({ key: 'trap', label: 'فخ دكاترة التكنو — وكيف تصيده فورًا', type: 'trap' });
    }
    if (activeSlide.workedMiniExample) {
      list.push({ key: 'example', label: 'مثال محلول خطوة بخطوة', type: 'example' });
    }
    if (Array.isArray(activeSlide.memoryCards) && activeSlide.memoryCards.length > 0) {
      list.push({ key: 'memory', label: 'قفل الحفظ السريع (60 ثانية — تسميع نشط)', type: 'memory' });
    }
    return list;
  }, [activeSlide]);

  const slideNumLabel = activeSlide?.isReviewSlide
    ? 'مراجعة الفصل'
    : `${String(safeIndex + 1).padStart(2, '0')} / ${String(slides.length).padStart(2, '0')}`;

  return (
    <section className="page-section">
      <div className="section-header">
        <h2 className="section-title">الشرح</h2>
        <p className="section-description">
          شرح مكثّف لفهم 100% وحفظ القوانين 100% بأقل من 10 دقائق لكل شريحة — مع شريحة مراجعة شاملة في نهاية كل فصل.
        </p>
      </div>

      <div className="chapter-selector" role="tablist" aria-label="اختيار الفصل">
        {CHAPTER_LIST.map((ch) => {
          const chLesson = lessonsByChapter[ch.id];
          const total = Array.isArray(chLesson?.slides) ? chLesson.slides.length : 0;
          const done = Array.isArray(appState.completedSlides?.[ch.id])
            ? appState.completedSlides[ch.id].length
            : 0;
          const isSelected = activeChapterId === ch.id;
          return (
            <button
              key={ch.id}
              type="button"
              role="tab"
              aria-selected={isSelected}
              className={`chapter-btn ${isSelected ? 'chapter-btn--active' : ''}`}
              onClick={() => onSelectChapter(ch.id)}
            >
              <span className="chapter-btn__title">{ch.labelAr}</span>
              <span className="chapter-btn__meta">
                {total > 0 ? `${done} / ${total} شريحة مكتملة` : 'قيد التجهيز'}
              </span>
            </button>
          );
        })}
      </div>

      {slides.length === 0 ? (
        <div className="card card--paper">
          <h3 className="card__title">{currentLesson.titleAr}</h3>
          <p className="card__body ltr-block" dir="ltr">
            {currentLesson.titleEn}
          </p>
        </div>
      ) : (
        <article className={`whiteboard ${activeSlide.isReviewSlide ? 'whiteboard--review' : ''}`}>
          <div className="whiteboard__header">
            <div>
              <div className="whiteboard__chapter-meta">
                <span
                  className={`whiteboard__slide-num ${
                    activeSlide.isReviewSlide ? 'whiteboard__slide-num--review' : ''
                  }`}
                >
                  {slideNumLabel}
                </span>
                <h3 className="whiteboard__chapter">{currentLesson.titleAr}</h3>
                {activeSlide.estimatedMinutes && (
                  <span className="status-tag">
                    الوقت: {activeSlide.estimatedMinutes} دقائق
                  </span>
                )}
              </div>
              <div className="whiteboard__slide-counter">
                المكتمل في هذا الفصل: {completedSet.size} من {slides.length} ({progressPercent}%)
              </div>
            </div>

            <div className="action-row">
              {reviewSlideIndex >= 0 && !activeSlide.isReviewSlide && (
                <button
                  type="button"
                  className="btn btn--sm btn--secondary"
                  onClick={handleJumpToReviewSlide}
                >
                  مراجعة الفصل السريعة (80%)
                </button>
              )}
              <button
                type="button"
                className={`btn btn--sm ${
                  completedSet.has(activeSlide.id) ? 'btn--success' : 'btn--secondary'
                }`}
                onClick={() => handleMarkComplete(activeSlide.id)}
              >
                {completedSet.has(activeSlide.id) ? 'شريحة مكتملة' : 'تحديد كمكتملة'}
              </button>
            </div>
          </div>

          <div className="progress-track" aria-label="تقدم الشرائح">
            <div className="progress-track__fill" style={{ width: `${progressPercent}%` }} />
          </div>

          <div className="whiteboard__body">
            <div className="whiteboard__title-bar">
              {activeSlide.titleAr && (
                <h4 className="whiteboard__slide-title">
                  <MathText text={activeSlide.titleAr} />
                </h4>
              )}
              {activeSlide.titleEn && (
                <div className="whiteboard__slide-title-en ltr-block" dir="ltr">
                  {activeSlide.titleEn}
                </div>
              )}
            </div>

            {/* Golden One-Line Core Summary (الزبدة بـ 30 ثانية) */}
            {activeSlide.coreSummary && (
              <div className="wb-core-summary">
                <div className="wb-core-summary__label">
                  {activeSlide.isReviewSlide
                    ? 'خلاصة المراجعة المكثفة (80% من علامات الفصل):'
                    : 'الزبدة بـ 30 ثانية (القاعدة الذهبية):'}
                </div>
                <MathText as="div" className="wb-core-summary__text" text={activeSlide.coreSummary} />
              </div>
            )}

            {activeSlide.keywords && (
              <div style={{ marginTop: 14 }}>
                <KeywordGlossaryStrip
                  chapter={activeChapterId}
                  explicitKeywords={activeSlide.keywords}
                />
              </div>
            )}

            {/* DEDICATED CHAPTER MASTER REVIEW SLIDE LAYOUT (80% High-Yield Rapid Recall) */}
            {activeSlide.isReviewSlide ? (
              <div className="review-sheet">
                {/* 1. Decision Map Table: English Trigger -> Instant Formula */}
                {Array.isArray(activeSlide.decisionMap) && activeSlide.decisionMap.length > 0 && (
                  <div className="wb-block">
                    <div className="wb-block__label">
                      1. خريطة القرار الفورية (اقرأ الكلمة الإنجليزية في السؤال ← اختر القانون في ثانيتين)
                    </div>
                    <div className="table-scroll">
                      <table className="decision-table">
                        <thead>
                          <tr>
                            <th>إذا رأيت في السؤال الإنجليزي...</th>
                            <th>المعنى والقرار الفوري</th>
                            <th>القانون الجاهز للتعويض</th>
                          </tr>
                        </thead>
                        <tbody>
                          {activeSlide.decisionMap.map((row, idx) => (
                            <tr key={idx}>
                              <td className="ltr-block" dir="ltr">
                                <strong><MathText text={row.triggerEn} /></strong>
                              </td>
                              <td>
                                <MathText text={row.actionAr} />
                              </td>
                              <td className="ltr-block" dir="ltr">
                                <MathText text={row.formula} />
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  </div>
                )}

                {/* 2. Full Chapter Formula Sheet with 1-Click Hide-to-Recall Lock */}
                {Array.isArray(activeSlide.formulaBoard) && activeSlide.formulaBoard.length > 0 && (
                  <FormulaRecallBoard
                    slideId={activeSlide.id}
                    items={activeSlide.formulaBoard}
                    title="2. جميع قوانين الفصل في لوحة واحدة — اختبر حفظك 100%"
                  />
                )}

                {/* 3. Mandatory Units & Conversions Card */}
                {Array.isArray(activeSlide.unitCheatSheet) &&
                  activeSlide.unitCheatSheet.length > 0 && (
                    <div className="wb-block">
                      <div className="wb-block__label">
                        3. بطاقة الوحدات والتحويلات الذهبية (لا تدخل الامتحان بدونها)
                      </div>
                      <div className="unit-grid">
                        {activeSlide.unitCheatSheet.map((u, idx) => (
                          <div key={idx} className="unit-card">
                            <div className="unit-card__title">
                              <MathText text={u.label} />
                            </div>
                            <div className="unit-card__rule">
                              <MathText text={u.rule} />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                {/* 4. Top Doctor Traps in this Chapter */}
                {Array.isArray(activeSlide.topTraps) && activeSlide.topTraps.length > 0 && (
                  <div className="wb-block wb-block--trap">
                    <div className="wb-block__label">
                      4. أشهر أفخاخ دكاترة التكنو في هذا الفصل (درع الـ 30/30)
                    </div>
                    <ol className="trap-list">
                      {activeSlide.topTraps.map((trap, idx) => (
                        <li key={idx}>
                          <MathText text={trap} />
                        </li>
                      ))}
                    </ol>
                  </div>
                )}

                {/* 5. Final Rapid Recall Flashcard Deck */}
                {Array.isArray(activeSlide.memoryCards) && activeSlide.memoryCards.length > 0 && (
                  <MemoryFlashcards
                    deckId={activeSlide.id}
                    cards={activeSlide.memoryCards}
                    title="5. جولة التسميع النهائية السريعة — تثبيت 80% من الفصل في 3 دقائق"
                    subtitle="أجب عن كل بطاقة في ذهنك خلال 3 ثوانٍ؛ أي بطاقة تتردد فيها ستعود لك تلقائيًا حتى تصل إلى 100%."
                  />
                )}

                {/* Direct Action Bar to Bank & Exams */}
                <div className="review-cta-bar">
                  <div>
                    <strong>أنهيت مراجعة الفصل؟</strong> انتقل مباشرة للتطبيق العملي على أسئلة الامتحانات.
                  </div>
                  <div className="action-row">
                    {onJumpToBankChapter && (
                      <button
                        type="button"
                        className="btn btn--primary btn--sm"
                        onClick={() => onJumpToBankChapter(activeChapterId)}
                      >
                        تدرّب على بنك هذا الفصل
                      </button>
                    )}
                    {onJumpToExams && (
                      <button
                        type="button"
                        className="btn btn--sm"
                        onClick={onJumpToExams}
                      >
                        الانتقال إلى الامتحانات الموقّتة
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ) : (
              /* STANDARD LESSON SLIDE — Vertical Editorial Guide Line */
              <div className="wb-flow">
                {whiteboardSteps.map((step, idx) => (
                  <div key={step.key} className="wb-step">
                    <span
                      className={`wb-step__marker ${
                        step.type === 'trap' ? 'wb-step__marker--trap' : ''
                      }`}
                      aria-hidden="true"
                    >
                      {idx + 1}
                    </span>

                    {step.type === 'intuition' && (
                      <div className="wb-block">
                        <div className="wb-block__label">{step.label}</div>
                        <MathText
                          as="div"
                          className="whiteboard__prose"
                          text={activeSlide.intuition}
                        />
                      </div>
                    )}

                    {step.type === 'visual' && (
                      <figure className="wb-figure">
                        <div className="wb-figure__canvas" dir="ltr">
                          {activeSlide.imagePath ? (
                            <img
                              src={activeSlide.imagePath}
                              alt={activeSlide.titleEn || activeSlide.id}
                              className="diagram-box__img"
                              loading="lazy"
                            />
                          ) : (
                            <div
                              className="diagram-box--svg"
                              dangerouslySetInnerHTML={{ __html: activeSlide.svgDiagram }}
                            />
                          )}
                        </div>
                        <figcaption className="wb-figure__caption">
                          {activeSlide.visualCaption || activeSlide.titleEn || 'شكل توضيحي للمفهوم'}
                        </figcaption>
                      </figure>
                    )}

                    {step.type === 'formula' && (
                      <FormulaRecallBoard
                        slideId={activeSlide.id}
                        items={activeSlide.formulaBoard}
                        title={step.label}
                      />
                    )}

                    {step.type === 'recipe' && (
                      <div className="wb-block wb-block--recipe">
                        <div className="wb-block__label">{step.label}</div>
                        <ol className="recipe-list">
                          {activeSlide.solveRecipe.map((line, rIdx) => (
                            <li key={rIdx}>
                              <MathText text={line} />
                            </li>
                          ))}
                        </ol>
                      </div>
                    )}

                    {step.type === 'trap' && (
                      <div className="wb-block wb-block--trap">
                        <div className="wb-block__label">{step.label}</div>
                        <MathText
                          as="div"
                          className="whiteboard__prose"
                          text={activeSlide.doctorTrap}
                        />
                      </div>
                    )}

                    {step.type === 'example' && (
                      <div className="wb-block wb-block--example">
                        <div className="wb-block__label">{step.label}</div>
                        {activeSlide.workedMiniExample.promptEn && (
                          <div className="wb-example__prompt ltr-block" dir="ltr">
                            <MathText text={activeSlide.workedMiniExample.promptEn} />
                          </div>
                        )}
                        {activeSlide.workedMiniExample.stepsAr && (
                          <MathText
                            as="div"
                            className="whiteboard__prose"
                            text={activeSlide.workedMiniExample.stepsAr}
                          />
                        )}
                      </div>
                    )}

                    {step.type === 'memory' && (
                      <MemoryFlashcards
                        deckId={activeSlide.id}
                        cards={activeSlide.memoryCards}
                        title={step.label}
                      />
                    )}
                  </div>
                ))}
              </div>
            )}

            {activeSlide.contentAr && (
              <div className="whiteboard__prose" style={{ marginTop: 16 }}>
                <MathText as="div" text={activeSlide.contentAr} />
              </div>
            )}

            {/* Inline Check Question */}
            {inlineDrill && (
              <div className="whiteboard__drill">
                <div className="whiteboard__subhead">
                  <span>تأكّد من فهمك — سؤال تحقق فوري</span>
                  <span className="status-tag status-tag--accent">سؤال فريد داخل الشرح</span>
                </div>
                <QuestionCard
                  question={inlineDrill}
                  selectedIndex={
                    Object.prototype.hasOwnProperty.call(drillSelections, inlineDrill.id)
                      ? drillSelections[inlineDrill.id]
                      : null
                  }
                  showFeedback={Object.prototype.hasOwnProperty.call(
                    drillSelections,
                    inlineDrill.id
                  )}
                  disabled={Object.prototype.hasOwnProperty.call(drillSelections, inlineDrill.id)}
                  onSelect={(idx) => handleDrillSelect(inlineDrill, idx)}
                  showAllWhyWrong={Object.prototype.hasOwnProperty.call(
                    drillSelections,
                    inlineDrill.id
                  )}
                />
              </div>
            )}

            {/* Linked Bank Drills */}
            {linkedBankDrills.length > 0 && (
              <div className="whiteboard__drill">
                <div className="whiteboard__subhead">
                  <span>
                    {activeSlide.isReviewSlide
                      ? `تطبيق سريع على مراجعة الفصل (${linkedBankDrills.length} أسئلة مختارة)`
                      : `تدريبات مرتبطة بهذه الشريحة (${linkedBankDrills.length} أسئلة)`}
                  </span>
                  {onJumpToBankChapter && (
                    <button
                      type="button"
                      className="btn btn--sm"
                      onClick={() => onJumpToBankChapter(activeChapterId)}
                    >
                      عرض كل أسئلة الفصل في البنك
                    </button>
                  )}
                </div>
                <div className="lesson-drills-list">
                  {linkedBankDrills.map((drillQ) => {
                    const hasLocal = Object.prototype.hasOwnProperty.call(drillSelections, drillQ.id);
                    const historyEntry = appState.questionHistory?.[drillQ.id];
                    const selectedIdx = hasLocal
                      ? drillSelections[drillQ.id]
                      : typeof historyEntry?.lastSelectedIndex === 'number'
                        ? historyEntry.lastSelectedIndex
                        : null;
                    const answered = hasLocal || (historyEntry && historyEntry.attemptsCount > 0);
                    return (
                      <QuestionCard
                        key={drillQ.id}
                        question={drillQ}
                        selectedIndex={selectedIdx}
                        showFeedback={Boolean(answered)}
                        disabled={Boolean(answered)}
                        onSelect={(idx) => handleDrillSelect(drillQ, idx)}
                        showAllWhyWrong={Boolean(answered)}
                      />
                    );
                  })}
                </div>
              </div>
            )}
          </div>

          <div className="whiteboard__footer">
            <button
              type="button"
              className="btn"
              disabled={safeIndex === 0}
              onClick={handlePrevSlide}
            >
              الشريحة السابقة
            </button>
            <div className="slide-dots" aria-label="التنقل بين الشرائح">
              {slides.map((s, idx) => (
                <button
                  key={s.id || idx}
                  type="button"
                  className={`slide-dot ${s.isReviewSlide ? 'slide-dot--review' : ''} ${
                    idx === safeIndex ? 'slide-dot--current' : ''
                  } ${completedSet.has(s.id) ? 'slide-dot--done' : ''}`}
                  onClick={() => {
                    setSlideIndex(idx);
                    window.scrollTo({ top: 0, behavior: 'smooth' });
                  }}
                  aria-label={s.isReviewSlide ? 'مراجعة الفصل السريعة' : `شريحة ${idx + 1}`}
                >
                  {s.isReviewSlide ? 'مراجعة' : idx + 1}
                </button>
              ))}
            </div>
            <button
              type="button"
              className="btn btn--primary"
              onClick={handleNextSlide}
            >
              {safeIndex === slides.length - 1 ? 'إتمام الفصل' : 'الشريحة التالية'}
            </button>
          </div>
          <div className="row-between">
            <span className="kbd-hint">
              تنقل سريع: <span className="kbd-key">→</span> السابقة ·{' '}
              <span className="kbd-key">←</span> التالية
            </span>
          </div>
        </article>
      )}
    </section>
  );
}
