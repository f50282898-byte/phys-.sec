import React, { useEffect, useState } from 'react';
import MathText from './MathText.jsx';

/**
 * Interactive Active-Recall Flashcard Deck (60-second memory lock per slide
 * & comprehensive rapid recall deck inside each Chapter Master Review Slide).
 * Automatically loops forgotten cards until 100% mastered.
 */
export default function MemoryFlashcards({
  deckId,
  cards = [],
  title = 'قفل الحفظ السريع (60 ثانية — تسميع نشط)',
  subtitle = 'فكّر بالإجابة 3 ثوانٍ في ذهنك ثم اكشف البطاقة لتثبيت القانون والمفهوم 100%.',
}) {
  const [activeIndices, setActiveIndices] = useState(() =>
    Array.isArray(cards) ? cards.map((_, i) => i) : []
  );
  const [cursor, setCursor] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [masteredSet, setMasteredSet] = useState({});
  const [retryQueue, setRetryQueue] = useState([]);
  const [roundDone, setRoundDone] = useState(false);

  useEffect(() => {
    const initial = Array.isArray(cards) ? cards.map((_, i) => i) : [];
    setActiveIndices(initial);
    setCursor(0);
    setFlipped(false);
    setMasteredSet({});
    setRetryQueue([]);
    setRoundDone(false);
  }, [deckId, cards]);

  if (!Array.isArray(cards) || cards.length === 0) {
    return null;
  }

  const totalCards = cards.length;
  const masteredCount = Object.keys(masteredSet).length;
  const percent = Math.round((masteredCount / totalCards) * 100);
  const currentCardIndex = activeIndices[cursor];
  const currentCard =
    typeof currentCardIndex === 'number' ? cards[currentCardIndex] : null;

  function advance(nextRetryQueue) {
    if (cursor < activeIndices.length - 1) {
      setCursor((prev) => prev + 1);
      setFlipped(false);
    } else {
      setRoundDone(true);
      setFlipped(false);
      setRetryQueue(nextRetryQueue);
    }
  }

  function handleKnowIt() {
    if (typeof currentCardIndex !== 'number') {
      return;
    }
    setMasteredSet((prev) => ({ ...prev, [currentCardIndex]: true }));
    const nextRetry = retryQueue.filter((i) => i !== currentCardIndex);
    setRetryQueue(nextRetry);
    advance(nextRetry);
  }

  function handleNeedReview() {
    if (typeof currentCardIndex !== 'number') {
      return;
    }
    const nextRetry = retryQueue.includes(currentCardIndex)
      ? retryQueue
      : [...retryQueue, currentCardIndex];
    setRetryQueue(nextRetry);
    advance(nextRetry);
  }

  function handleStartRetryRound() {
    if (retryQueue.length === 0) {
      return;
    }
    setActiveIndices(retryQueue);
    setRetryQueue([]);
    setCursor(0);
    setFlipped(false);
    setRoundDone(false);
  }

  function handleRestartDeck() {
    setActiveIndices(cards.map((_, i) => i));
    setCursor(0);
    setFlipped(false);
    setMasteredSet({});
    setRetryQueue([]);
    setRoundDone(false);
  }

  return (
    <div className="flashcard-box">
      <div className="flashcard-box__head">
        <div>
          <div className="wb-block__label" style={{ marginBottom: 2 }}>
            {title}
          </div>
          <div className="flashcard-box__sub">{subtitle}</div>
        </div>
        <span
          className={`status-tag ${
            masteredCount === totalCards ? 'status-tag--correct' : 'status-tag--accent'
          }`}
        >
          تم التثبيت: {masteredCount} / {totalCards} ({percent}%)
        </span>
      </div>

      <div className="progress-track" aria-label="تقدم التسميع السريع">
        <div className="progress-track__fill" style={{ width: `${percent}%` }} />
      </div>

      {roundDone ? (
        <div className="flashcard-summary">
          {retryQueue.length === 0 ? (
            <>
              <div className="flashcard-summary__title">
                ممتاز — تم تثبيت جميع البطاقات بنسبة 100% ({totalCards} / {totalCards})
              </div>
              <p className="card__body">
                أصبحت هذه القوانين والأفكار جاهزة للاستدعاء الفوري في الامتحان.
              </p>
              <div className="action-row" style={{ marginTop: 10 }}>
                <button type="button" className="btn btn--sm" onClick={handleRestartDeck}>
                  إعادة التسميع مرة أخرى
                </button>
              </div>
            </>
          ) : (
            <>
              <div className="flashcard-summary__title">
                تبقّت {retryQueue.length} بطاقة تحتاج تثبيتًا سريعًا لتصل إلى 100%
              </div>
              <p className="card__body">
                أعد البطاقات التي تردّدت فيها فقط — تكرارها الآن هو ما يرسّخها في الذاكرة طويلة المدى.
              </p>
              <div className="action-row" style={{ marginTop: 10 }}>
                <button
                  type="button"
                  className="btn btn--primary btn--sm"
                  onClick={handleStartRetryRound}
                >
                  أعد البطاقات غير المثبّتة فقط ({retryQueue.length})
                </button>
                <button type="button" className="btn btn--sm" onClick={handleRestartDeck}>
                  تسميع الكل من البداية
                </button>
              </div>
            </>
          )}
        </div>
      ) : (
        currentCard && (
          <div className="flashcard-card">
            <div className="flashcard-card__meta">
              <span className="status-tag mono-num">
                {cursor + 1} / {activeIndices.length}
              </span>
              {currentCard.tagAr && (
                <span className="status-tag">{currentCard.tagAr}</span>
              )}
            </div>

            <div className="flashcard-card__prompt">
              <MathText as="div" text={currentCard.promptAr} />
            </div>

            {!flipped ? (
              <div className="action-row">
                <button
                  type="button"
                  className="btn btn--primary btn--sm"
                  onClick={() => setFlipped(true)}
                >
                  اكشف الإجابة الصحيحة
                </button>
              </div>
            ) : (
              <div className="flashcard-card__answer">
                <div className="flashcard-card__answer-label">الإجابة النموذجية للحفظ:</div>
                <MathText as="div" className="whiteboard__prose" text={currentCard.answerAr} />
                <div className="action-row" style={{ marginTop: 12 }}>
                  <button
                    type="button"
                    className="btn btn--success btn--sm"
                    onClick={handleKnowIt}
                  >
                    حفظتها 100% — التالي
                  </button>
                  <button
                    type="button"
                    className="btn btn--warn btn--sm"
                    onClick={handleNeedReview}
                  >
                    أعدها لي آخر الجولة
                  </button>
                </div>
              </div>
            )}
          </div>
        )
      )}
    </div>
  );
}
