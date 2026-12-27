import React, { useState } from 'react';
import QuestionCard from './QuestionCard.jsx';

/**
 * RULE B: Post-session / post-exam mistake-zeroing loop.
 * Re-solves ONLY questions missed in the finished session until errors = 0.
 */
export default function SessionMistakeLoop({
  missedItems = [],
  onRecordAnswer,
  onDone,
  titleAr = 'مراجعة أخطاء هذه الجلسة',
}) {
  const [queue, setQueue] = useState(() =>
    missedItems.map((item) => ({
      question: item.question,
      lastWrongIndex: item.selectedIndex,
    }))
  );
  const [selectedIndex, setSelectedIndex] = useState(null);
  const [checked, setChecked] = useState(false);

  if (queue.length === 0) {
    return (
      <div className="card card--paper">
        <h3 className="card__title">تم تصفير أخطاء هذه الجلسة بالكامل</h3>
        <p className="card__body">
          أعدت حل كل سؤال أخطأت فيه بنجاح، وتم تحديث حالة الأسئلة إلى «متقن» وإزالتها من
          قائمة أخطائك.
        </p>
        {onDone && (
          <div className="action-row" style={{ marginTop: 16 }}>
            <button type="button" className="btn btn--primary" onClick={onDone}>
              العودة
            </button>
          </div>
        )}
      </div>
    );
  }

  const current = queue[0];
  const isCorrect = checked && selectedIndex === current.question.correctIndex;

  function handleSelect(idx) {
    if (checked) {
      return;
    }
    setSelectedIndex(idx);
    setChecked(true);
    const correct = idx === current.question.correctIndex;
    if (onRecordAnswer) {
      onRecordAnswer(current.question.id, correct, {
        selectedIndex: idx,
        chapter: current.question.chapter,
        sourceTag: current.question.source || 'session_review',
        context: 'session_review',
      });
    }
  }

  function handleNext() {
    if (isCorrect) {
      setQueue((prev) => prev.slice(1));
    } else {
      // Push to the end of the session queue so the student must solve it correctly before finishing
      setQueue((prev) => [
        ...prev.slice(1),
        { question: current.question, lastWrongIndex: selectedIndex },
      ]);
    }
    setSelectedIndex(null);
    setChecked(false);
  }

  return (
    <div className="page-section">
      <div className="card card--paper">
        <div className="row-between">
          <div>
            <h3 className="card__title">{titleAr}</h3>
            <p className="card__body">
              أعد حل الأسئلة التي أخطأت فيها حتى يصل عدد أخطاء الجلسة إلى صفر.
            </p>
          </div>
          <span className="status-tag status-tag--warn">
            المتبقي للتصفير: {queue.length}
          </span>
        </div>
      </div>

      <QuestionCard
        question={current.question}
        selectedIndex={selectedIndex}
        previousWrongIndex={current.lastWrongIndex}
        showFeedback={checked}
        disabled={checked}
        onSelect={handleSelect}
        showAllWhyWrong={checked}
      />

      {checked && (
        <div className="action-row">
          <button type="button" className="btn btn--primary" onClick={handleNext}>
            {isCorrect
              ? queue.length === 1
                ? 'إنهاء تصفير أخطاء الجلسة'
                : 'السؤال التالي'
              : 'إعادة المحاولة لاحقًا في هذه الجلسة'}
          </button>
        </div>
      )}
    </div>
  );
}
