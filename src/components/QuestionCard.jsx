import React from 'react';
import MathText from './MathText.jsx';
import { KeywordGlossaryStrip } from './KeywordBadge.jsx';

const OPTION_LETTERS = ['A', 'B', 'C', 'D', 'E', 'F'];

const SOURCE_LABELS_AR = {
  past_exam: 'أسئلة السنوات',
  slide: 'أسئلة الشباتر',
  predicted_calc: 'أسئلة مقترحة (حل)',
  theory: 'أسئلة الحفظ',
  mock_exam: 'امتحان تجريبي',
  lesson_check: 'تدريب داخل الشرح',
};

function getWhyWrongReason(whyWrong, idx) {
  if (typeof idx !== 'number' || !whyWrong) {
    return null;
  }
  if (Array.isArray(whyWrong)) {
    return typeof whyWrong[idx] === 'string' && whyWrong[idx].trim() ? whyWrong[idx] : null;
  }
  if (typeof whyWrong === 'object') {
    return typeof whyWrong[String(idx)] === 'string' && whyWrong[String(idx)].trim()
      ? whyWrong[String(idx)]
      : null;
  }
  return null;
}

function getAllWhyWrongEntries(whyWrong, correctIndex) {
  if (!whyWrong) {
    return [];
  }
  if (Array.isArray(whyWrong)) {
    return whyWrong
      .map((reason, idx) => [String(idx), reason])
      .filter(([idxKey, reason]) => Number(idxKey) !== correctIndex && typeof reason === 'string' && reason.trim());
  }
  if (typeof whyWrong === 'object') {
    return Object.entries(whyWrong).filter(
      ([idxKey, reason]) => Number(idxKey) !== correctIndex && typeof reason === 'string' && reason.trim()
    );
  }
  return [];
}

export default function QuestionCard({
  question,
  selectedIndex = null,
  previousWrongIndex = null,
  showFeedback = false,
  disabled = false,
  onSelect,
  headerRight = null,
  showAllWhyWrong = false,
  hideKeywords = false,
}) {
  if (!question) {
    return null;
  }

  const options = Array.isArray(question.options) ? question.options : [];
  const isAnswered = typeof selectedIndex === 'number';
  const isCorrect = isAnswered && selectedIndex === question.correctIndex;
  const explanationText = question.explanationAr || question.explanation || '';
  const wrongReason =
    showFeedback && isAnswered && !isCorrect
      ? getWhyWrongReason(question.whyWrong, selectedIndex)
      : null;

  const prevWrongReason =
    typeof previousWrongIndex === 'number' && previousWrongIndex !== question.correctIndex
      ? getWhyWrongReason(question.whyWrong, previousWrongIndex)
      : null;

  const allWhyWrongEntries = showAllWhyWrong
    ? getAllWhyWrongEntries(question.whyWrong, question.correctIndex)
    : [];

  return (
    <article className="q-card">
      <div className="q-card__meta">
        <div className="q-card__tags">
          {question.chapter && (
            <span className="status-tag">{question.chapter.toUpperCase()}</span>
          )}
          {question.source && (
            <span className="status-tag status-tag--accent">
              {SOURCE_LABELS_AR[question.source] || question.source}
            </span>
          )}
          {question.isNumerical && (
            <span className="status-tag">
              {question.gValue ? `g = ${question.gValue}` : 'سؤال حسابي'}
            </span>
          )}
        </div>
        {headerRight}
      </div>

      <div className="q-card__stem ltr-block" dir="ltr">
        <MathText text={question.stem} />
      </div>

      {!hideKeywords && (
        <KeywordGlossaryStrip
          text={question.stem}
          chapter={question.chapter}
          explicitKeywords={question.keywords}
        />
      )}

      {question.imagePath && (
        <div className="diagram-box">
          <img
            src={question.imagePath}
            alt={question.imageAlt || `Diagram for ${question.id}`}
            className="diagram-box__img"
            loading="lazy"
          />
        </div>
      )}

      {!question.imagePath && question.svgDiagram && (
        <div
          className="diagram-box diagram-box--svg"
          dir="ltr"
          dangerouslySetInnerHTML={{ __html: question.svgDiagram }}
        />
      )}

      <div className="q-options" role="radiogroup" aria-label="Answer options">
        {options.map((opt, idx) => {
          const isSelected = selectedIndex === idx;
          const isCorrectOption = idx === question.correctIndex;
          let stateClass = '';
          if (showFeedback) {
            if (isCorrectOption) {
              stateClass = 'q-option--correct';
            } else if (isSelected && !isCorrectOption) {
              stateClass = 'q-option--wrong';
            }
          } else if (isSelected) {
            stateClass = 'q-option--selected';
          }

          return (
            <button
              key={idx}
              type="button"
              role="radio"
              aria-checked={isSelected}
              disabled={disabled}
              className={`q-option ltr-block ${stateClass}`}
              dir="ltr"
              onClick={() => onSelect && onSelect(idx)}
            >
              <span className="q-option__letter">{OPTION_LETTERS[idx] || idx + 1}</span>
              <span className="q-option__text">
                <MathText text={opt} />
              </span>
            </button>
          );
        })}
      </div>

      {!showFeedback && typeof previousWrongIndex === 'number' && (
        <div className="feedback-box feedback-box--warn">
          <div className="feedback-box__title">
            إجابتك السابقة الخاطئة كانت الخيار ({OPTION_LETTERS[previousWrongIndex]})
          </div>
          {prevWrongReason && (
            <div className="feedback-box__text">
              <MathText text={prevWrongReason} />
            </div>
          )}
        </div>
      )}

      {showFeedback && (
        <div
          className={`feedback-box ${
            isCorrect ? 'feedback-box--correct' : 'feedback-box--wrong'
          }`}
        >
          <div className="feedback-box__title">
            {isCorrect
              ? 'إجابة صحيحة — ممتاز'
              : isAnswered
                ? `إجابة غير صحيحة — الإجابة الصحيحة هي (${OPTION_LETTERS[question.correctIndex]})`
                : `لم تُجب على هذا السؤال — الإجابة الصحيحة هي (${OPTION_LETTERS[question.correctIndex]})`}
          </div>

          {wrongReason && (
            <div className="feedback-box__why-wrong">
              <strong>لماذا خيارك ({OPTION_LETTERS[selectedIndex]}) خطأ؟</strong>{' '}
              <MathText text={wrongReason} />
            </div>
          )}

          {explanationText && (
            <div className="feedback-box__explanation">
              <div className="feedback-box__subhead">الشرح المفصل (أسلوب السبورة):</div>
              <MathText as="div" text={explanationText} />
            </div>
          )}

          {allWhyWrongEntries.length > 0 && (
            <div className="feedback-box__all-wrong">
              <div className="feedback-box__subhead">لماذا باقي الخيارات خاطئة؟</div>
              <ul>
                {allWhyWrongEntries.map(([idxKey, reason]) => (
                  <li key={idxKey}>
                    <strong>خيار ({OPTION_LETTERS[Number(idxKey)] || idxKey}):</strong>{' '}
                    <MathText text={reason} />
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </article>
  );
}
