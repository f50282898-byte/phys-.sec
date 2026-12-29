import React, { useMemo, useState } from 'react';
import { loadAppData } from './data/dataRegistry.js';
import {
  loadState,
  markSlideCompleted,
  recordExamAttempt,
  saveUiPrefs,
} from './engine/storage.js';
import {
  getUnresolvedMistakeCount,
  recordQuestionAnswer,
  syncSessionOutcomes,
} from './engine/mistakeTracker.js';
import { calculateReadiness } from './engine/readinessScore.js';
import LessonsView from './views/LessonsView.jsx';
import BankView from './views/BankView.jsx';
import ExamsView from './views/ExamsView.jsx';
import MistakesView from './views/MistakesView.jsx';
import ReadinessView from './views/ReadinessView.jsx';

const TABS = [
  { id: 'lessons', label: 'الشرح' },
  { id: 'bank', label: 'بنك الأسئلة' },
  { id: 'exams', label: 'الامتحانات' },
  { id: 'mistakes', label: 'أخطائي' },
  { id: 'readiness', label: 'الجاهزية' },
];

export default function App() {
  const appData = useMemo(() => loadAppData(), []);
  const [appState, setAppState] = useState(() => loadState());
  const [examFocusMode, setExamFocusMode] = useState(false);

  const activeTab = TABS.some((t) => t.id === appState.ui?.activeTab)
    ? appState.ui.activeTab
    : 'lessons';

  const unresolvedMistakes = getUnresolvedMistakeCount(appState);

  const readiness = useMemo(
    () =>
      calculateReadiness({
        state: appState,
        lessonsByChapter: appData.lessonsByChapter,
        bankQuestions: appData.bankQuestions,
      }),
    [appState, appData.lessonsByChapter, appData.bankQuestions]
  );

  function handleUpdateUi(partialUi) {
    const next = saveUiPrefs(partialUi);
    setAppState(next);
  }

  function handleTabChange(tabId) {
    handleUpdateUi({ activeTab: tabId });
  }

  function handleMarkSlideCompleted(chapterId, slideId) {
    const next = markSlideCompleted(chapterId, slideId);
    setAppState(next);
  }

  function handleRecordAnswer(questionId, isCorrect, meta) {
    const next = recordQuestionAnswer(questionId, isCorrect, meta);
    setAppState(next);
  }

  function handleExamSubmitted(graded) {
    // 1. Save exam attempt history
    recordExamAttempt({
      attemptId: graded.attemptId,
      examId: graded.examId,
      examTitleAr: graded.examTitleAr,
      score: graded.score,
      maxScore: graded.maxScore,
      correctCount: graded.correctCount,
      totalQuestions: graded.totalQuestions,
      timeSpentSeconds: graded.timeSpentSeconds,
      completedAt: graded.completedAt,
      breakdown: graded.breakdown,
    });
    // 2. Sync all missed/answered exam questions into unified mistakesQueue + questionHistory
    const next = syncSessionOutcomes(graded.breakdown, 'mock_exam');
    setAppState(next);
  }

  return (
    <div className={`app-shell ${examFocusMode ? 'app-shell--exam-focus' : ''}`}>
      <header className="site-header">
        <div className="site-header__inner">
          <div className="brand">
            <h1 className="brand__title">Phys 103 Second</h1>
            <p className="brand__subtitle">
              التحضير الكامل لامتحان الفيزياء الثاني — جامعة العلوم والتكنولوجيا الأردنية
            </p>
          </div>
          <div className="header-meta">
            <span>الامتحان الرسمي: 15 سؤالًا · 40 دقيقة · 30/30</span>
          </div>
        </div>
      </header>

      <nav className="primary-nav" aria-label="التنقل الرئيسي">
        <div className="primary-nav__inner" role="tablist">
          {TABS.map((tab) => {
            const isSelected = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                role="tab"
                aria-selected={isSelected}
                className="nav-tab"
                onClick={() => handleTabChange(tab.id)}
              >
                <span>{tab.label}</span>
                {tab.id === 'mistakes' && (
                  <span
                    className={`nav-tab__count ${
                      unresolvedMistakes > 0
                        ? 'nav-tab__count--alert'
                        : 'nav-tab__count--calm'
                    }`}
                  >
                    {unresolvedMistakes}
                  </span>
                )}
              </button>
            );
          })}
        </div>
      </nav>

      <main className="main-content">
        {activeTab === 'lessons' && (
          <LessonsView
            lessonsByChapter={appData.lessonsByChapter}
            bankQuestions={appData.bankQuestions}
            appState={appState}
            onSelectChapter={(chapterId) => handleUpdateUi({ activeChapter: chapterId })}
            onMarkSlideCompleted={handleMarkSlideCompleted}
            onRecordAnswer={handleRecordAnswer}
            onJumpToBankChapter={(chapterId) =>
              handleUpdateUi({ activeTab: 'bank', bankChapter: chapterId })
            }
            onJumpToExams={() => handleUpdateUi({ activeTab: 'exams' })}
          />
        )}

        {activeTab === 'bank' && (
          <BankView
            bankQuestions={appData.bankQuestions}
            appState={appState}
            onUpdateUi={handleUpdateUi}
            onRecordAnswer={handleRecordAnswer}
          />
        )}

        {activeTab === 'exams' && (
          <ExamsView
            exams={appData.exams}
            appState={appState}
            onExamSubmitted={handleExamSubmitted}
            onRecordAnswer={handleRecordAnswer}
            onExamFocusChange={setExamFocusMode}
          />
        )}

        {activeTab === 'mistakes' && (
          <MistakesView
            appState={appState}
            questionMap={appData.questionMap}
            onRecordAnswer={handleRecordAnswer}
          />
        )}

        {activeTab === 'readiness' && (
          <ReadinessView
            readiness={readiness}
            onStateReplaced={(nextState) => setAppState(nextState)}
          />
        )}
      </main>

      <footer className="site-footer">
        <div className="site-footer__inner">
          <span>Phys 103 Second — جامعة العلوم والتكنولوجيا الأردنية</span>
          <span>يُحفظ تقدمك تلقائيًا على هذا الجهاز</span>
        </div>
      </footer>
    </div>
  );
}
