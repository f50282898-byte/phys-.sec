import React, { useEffect, useState } from 'react';
import MathText from './MathText.jsx';

/**
 * Interactive Formula Board with Active-Recall Lock (وضع التسميع 100%).
 * Allows the student to hide all formulas, read the English exam trigger & meaning,
 * recall the exact formula mentally, reveal to verify, and lock each law at 100%.
 */
export default function FormulaRecallBoard({
  slideId,
  items = [],
  title = 'القوانين والرموز — قفل الحفظ 100%',
  defaultRecallMode = false,
}) {
  const [recallMode, setRecallMode] = useState(defaultRecallMode);
  const [revealedMap, setRevealedMap] = useState({});
  const [lockedMap, setLockedMap] = useState({});

  useEffect(() => {
    setRecallMode(defaultRecallMode);
    setRevealedMap({});
    setLockedMap({});
  }, [slideId, defaultRecallMode]);

  if (!Array.isArray(items) || items.length === 0) {
    return null;
  }

  const lockedCount = items.reduce((acc, _, idx) => acc + (lockedMap[idx] ? 1 : 0), 0);
  const allLocked = lockedCount === items.length;

  function handleToggleRecallMode() {
    if (!recallMode) {
      setRecallMode(true);
      setRevealedMap({});
    } else {
      setRecallMode(false);
    }
  }

  function handleReveal(idx) {
    setRevealedMap((prev) => ({ ...prev, [idx]: true }));
  }

  function handleMarkLocked(idx) {
    setLockedMap((prev) => ({ ...prev, [idx]: true }));
    setRevealedMap((prev) => ({ ...prev, [idx]: true }));
  }

  function handleNeedRetry(idx) {
    setLockedMap((prev) => {
      const next = { ...prev };
      delete next[idx];
      return next;
    });
    setRevealedMap((prev) => {
      const next = { ...prev };
      delete next[idx];
      return next;
    });
  }

  function handleResetAll() {
    setRecallMode(true);
    setRevealedMap({});
    setLockedMap({});
  }

  return (
    <div className="wb-block wb-block--formula">
      <div className="formula-board-head">
        <div className="formula-board-head__title">
          <div className="wb-block__label" style={{ marginBottom: 0 }}>
            {title}
          </div>
          <span
            className={`status-tag ${
              allLocked ? 'status-tag--correct' : 'status-tag--accent'
            }`}
          >
            {allLocked
              ? `تم تثبيت الحفظ 100% (${lockedCount} / ${items.length})`
              : `قفل الحفظ: ${lockedCount} / ${items.length}`}
          </span>
        </div>

        <div className="action-row">
          <button
            type="button"
            className={`btn btn--sm ${recallMode ? 'btn--secondary' : 'btn--primary'}`}
            onClick={handleToggleRecallMode}
          >
            {recallMode ? 'إظهار القوانين للقراءة' : 'وضع التسميع (إخفاء القوانين)'}
          </button>
          {recallMode && (lockedCount > 0 || Object.keys(revealedMap).length > 0) && (
            <button type="button" className="btn btn--sm" onClick={handleResetAll}>
              تسميع من جديد
            </button>
          )}
        </div>
      </div>

      {recallMode && (
        <div className="formula-recall-banner">
          اقرأ <strong>متى أستخدمه</strong> والمعنى، سمّع القانون في ذهنك أو على ورقة خلال 5 ثوانٍ، ثم اكشفه لتثبيت الحفظ بنسبة 100%.
        </div>
      )}

      <div className="formula-board-list">
        {items.map((item, idx) => {
          const isHidden = recallMode && !revealedMap[idx] && !lockedMap[idx];
          const isLocked = Boolean(lockedMap[idx]);

          return (
            <div
              key={idx}
              className={`formula-board-item ${
                isLocked ? 'formula-board-item--locked' : ''
              }`}
            >
              {(item.trigger || item.unit) && (
                <div className="formula-meta-row">
                  {item.trigger && (
                    <div className="formula-trigger">
                      <span className="formula-trigger__label">إشارة الامتحان:</span>{' '}
                      <MathText text={item.trigger} />
                    </div>
                  )}
                  {item.unit && (
                    <span className="status-tag">
                      <MathText text={item.unit} />
                    </span>
                  )}
                </div>
              )}

              {isHidden ? (
                <button
                  type="button"
                  className="formula-mask-btn"
                  onClick={() => handleReveal(idx)}
                >
                  <span className="formula-mask-btn__prompt">
                    سمّع القانون في ذهنك الآن — اضغط هنا للكشف والمقارنة
                  </span>
                </button>
              ) : (
                <div className="formula-revealed-wrap">
                  <MathText as="div" text={item.formula} />
                  {recallMode && (
                    <div className="formula-recall-actions">
                      {isLocked ? (
                        <>
                          <span className="status-tag status-tag--correct">
                            محفوظ 100%
                          </span>
                          <button
                            type="button"
                            className="btn btn--sm"
                            onClick={() => handleNeedRetry(idx)}
                          >
                            أعد اختباره
                          </button>
                        </>
                      ) : (
                        <>
                          <button
                            type="button"
                            className="btn btn--sm btn--success"
                            onClick={() => handleMarkLocked(idx)}
                          >
                            تذكرته صح — ثبّت الحفظ
                          </button>
                          <button
                            type="button"
                            className="btn btn--sm btn--warn"
                            onClick={() => handleNeedRetry(idx)}
                          >
                            نسيته — أخفِه لأعيده
                          </button>
                        </>
                      )}
                    </div>
                  )}
                </div>
              )}

              {item.meaning && (
                <MathText
                  as="div"
                  className="formula-board-item__meaning"
                  text={item.meaning}
                />
              )}

              {item.mnemonic && (
                <div className="formula-mnemonic">
                  <span className="formula-mnemonic__label">رابط الحفظ السريع:</span>{' '}
                  <MathText text={item.mnemonic} />
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
