import React, { useRef, useState } from 'react';
import {
  exportProgressBackup,
  importProgressBackup,
  resetState,
} from '../engine/storage.js';

const CHAPTER_STATUS_LABELS = {
  strong: { text: 'قوي', cls: 'status-tag--correct' },
  medium: { text: 'متوسط', cls: 'status-tag--warn' },
  weak: { text: 'يحتاج تركيزًا', cls: 'status-tag--wrong' },
  unstarted: { text: 'لم يبدأ', cls: '' },
};

export default function ReadinessView({ readiness, onStateReplaced }) {
  const [backupText, setBackupText] = useState('');
  const [backupMessage, setBackupMessage] = useState(null);
  const [confirmReset, setConfirmReset] = useState(false);
  const fileInputRef = useRef(null);

  function handleExportDownload() {
    const json = exportProgressBackup();
    setBackupText(json);
    try {
      const blob = new Blob([json], { type: 'application/json;charset=utf-8' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `phys103_backup_${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
      setBackupMessage({ type: 'ok', text: 'تم تنزيل ملف النسخة الاحتياطية وعرضه أدناه.' });
    } catch {
      setBackupMessage({ type: 'ok', text: 'تم تجهيز نص النسخة الاحتياطية أدناه — انسخه واحفظه.' });
    }
  }

  function handleCopyBackup() {
    const json = exportProgressBackup();
    setBackupText(json);
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard
        .writeText(json)
        .then(() => setBackupMessage({ type: 'ok', text: 'تم نسخ النسخة الاحتياطية إلى الحافظة.' }))
        .catch(() =>
          setBackupMessage({ type: 'ok', text: 'انسخ النص يدويًا من المربع أدناه.' })
        );
    }
  }

  function handleImportFromText() {
    try {
      const next = importProgressBackup(backupText);
      onStateReplaced(next);
      setBackupMessage({ type: 'ok', text: 'تمت استعادة تقدمك بنجاح.' });
    } catch (err) {
      setBackupMessage({ type: 'err', text: err.message || 'فشل استيراد النسخة الاحتياطية.' });
    }
  }

  function handleImportFile(event) {
    const file = event.target.files?.[0];
    if (!file) {
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const text = String(reader.result || '');
      setBackupText(text);
      try {
        const next = importProgressBackup(text);
        onStateReplaced(next);
        setBackupMessage({ type: 'ok', text: 'تمت استعادة تقدمك من الملف بنجاح.' });
      } catch (err) {
        setBackupMessage({ type: 'err', text: err.message || 'فشل قراءة الملف.' });
      }
    };
    reader.readAsText(file);
    event.target.value = '';
  }

  function handleResetProgress() {
    const empty = resetState();
    onStateReplaced(empty);
    setConfirmReset(false);
    setBackupMessage({ type: 'ok', text: 'تم تصفير جميع بيانات التقدم المحلية.' });
  }

  const { pillars } = readiness;

  return (
    <section className="page-section">
      <div className="section-header">
        <h2 className="section-title">الجاهزية</h2>
        <p className="section-description">
          حساب واقعي لجاهزيتك لامتحان الفيزياء الثاني (30/30) مع توزيع القوة لكل فصل.
        </p>
      </div>

      {/* Top Headline Readiness Metrics */}
      <div className="grid-stats">
        <div className="stat-card">
          <div className="stat-card__label">نسبة الجاهزية الكلية</div>
          <div className="stat-card__value">{readiness.percent}%</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">العلامة المتوقعة (من 30)</div>
          <div className="stat-card__value">{readiness.expectedScoreOutOf30.toFixed(1)} / 30</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">الأسئلة المتوقع حلها (من 15)</div>
          <div className="stat-card__value">{readiness.expectedQuestionsOutOf15} / 15</div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">الحالة الحالية</div>
          <div style={{ marginTop: 6 }}>
            <span className="status-tag status-tag--accent">{readiness.statusLabelAr}</span>
          </div>
        </div>
      </div>

      {/* Transparent 4-Pillar Weight Breakdown */}
      <div className="card">
        <h3 className="card__title">تفصيل حساب الجاهزية (100%)</h3>
        <div className="pillar-list">
          <div className="pillar-row">
            <div className="row-between">
              <span>1. إتمام شرائح الشرح عبر الفصول الستة (25%)</span>
              <strong className="ltr-inline" dir="ltr">
                {pillars.lessons.earned} / {pillars.lessons.max}
              </strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-track__fill"
                style={{ width: `${pillars.lessons.percent}%` }}
              />
            </div>
          </div>

          <div className="pillar-row">
            <div className="row-between">
              <span>2. إتقان بنك الأسئلة والشباتر بوزن متساوٍ لكل فصل (30%)</span>
              <strong className="ltr-inline" dir="ltr">
                {pillars.bankMastery.earned} / {pillars.bankMastery.max}
              </strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-track__fill"
                style={{ width: `${pillars.bankMastery.percent}%` }}
              />
            </div>
          </div>

          <div className="pillar-row">
            <div className="row-between">
              <span>3. متوسط علامة الامتحانات الأربعة الموقّتة (30%)</span>
              <strong className="ltr-inline" dir="ltr">
                {pillars.mockExams.earned} / {pillars.mockExams.max}
              </strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-track__fill"
                style={{ width: `${pillars.mockExams.percent}%` }}
              />
            </div>
          </div>

          <div className="pillar-row">
            <div className="row-between">
              <span>
                4. نسبة تصفير الأخطاء — أخطاء غير محلولة حاليًا: {readiness.unresolvedMistakes} (15%)
              </span>
              <strong className="ltr-inline" dir="ltr">
                {pillars.mistakeZeroing.earned} / {pillars.mistakeZeroing.max}
              </strong>
            </div>
            <div className="progress-track">
              <div
                className="progress-track__fill"
                style={{ width: `${pillars.mistakeZeroing.percent}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      {/* Per-Chapter Strength Breakdown */}
      <div className="card">
        <h3 className="card__title">قوة كل فصل على حدة</h3>
        <p className="card__body" style={{ marginBottom: 12 }}>
          إهمال أي فصل واحد يُنقص جاهزيتك بوضوح ويُظهر هنا مباشرة الفصل الذي قد يكلّفك علامات.
        </p>
        <div className="table-scroll">
          <table className="chapter-table">
            <thead>
              <tr>
                <th>الفصل</th>
                <th>شرائح الشرح</th>
                <th>إتقان البنك</th>
                <th>أخطاء مفتوحة</th>
                <th>التقييم</th>
              </tr>
            </thead>
            <tbody>
              {readiness.chapterBreakdown.map((ch) => {
                const badge = CHAPTER_STATUS_LABELS[ch.status] || CHAPTER_STATUS_LABELS.unstarted;
                return (
                  <tr key={ch.id}>
                    <td>
                      <div>{ch.labelAr}</div>
                      <div className="muted-en ltr-block" dir="ltr">
                        {ch.labelEn}
                      </div>
                    </td>
                    <td className="ltr-inline" dir="ltr">
                      {ch.slidesDone} / {ch.slidesTotal}
                    </td>
                    <td className="ltr-inline" dir="ltr">
                      {ch.bankMastered} / {ch.bankTotal}
                    </td>
                    <td className="ltr-inline" dir="ltr">
                      {ch.unresolvedMistakes}
                    </td>
                    <td>
                      <span className={`status-tag ${badge.cls}`}>{badge.text}</span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Backup / Restore Progress */}
      <div className="card card--paper">
        <h3 className="card__title">نسخ احتياطي / استعادة التقدم</h3>
        <p className="card__body" style={{ marginBottom: 12 }}>
          احفظ تقدمك كملف JSON لتنقله بسهولة بين الهاتف والكمبيوتر دون فقدان إنجازك أو قائمة
          أخطائك.
        </p>

        <div className="action-row" style={{ marginBottom: 12 }}>
          <button type="button" className="btn btn--primary" onClick={handleExportDownload}>
            تصدير نسخة احتياطية (JSON)
          </button>
          <button type="button" className="btn" onClick={handleCopyBackup}>
            نسخ النص
          </button>
          <button
            type="button"
            className="btn"
            onClick={() => fileInputRef.current?.click()}
          >
            استيراد من ملف JSON
          </button>
          <input
            ref={fileInputRef}
            type="file"
            accept="application/json,.json"
            style={{ display: 'none' }}
            onChange={handleImportFile}
          />
        </div>

        <textarea
          className="backup-textarea ltr-block"
          dir="ltr"
          rows={4}
          value={backupText}
          onChange={(e) => setBackupText(e.target.value)}
          placeholder='الصق هنا محتوى ملف النسخة الاحتياطية JSON ثم اضغط "استعادة من النص"...'
        />

        <div className="row-between" style={{ marginTop: 10 }}>
          <button
            type="button"
            className="btn"
            disabled={!backupText.trim()}
            onClick={handleImportFromText}
          >
            استعادة من النص
          </button>

          {!confirmReset ? (
            <button
              type="button"
              className="btn btn--danger-outline"
              onClick={() => setConfirmReset(true)}
            >
              تصفير التقدم
            </button>
          ) : (
            <div className="action-row">
              <button
                type="button"
                className="btn btn--danger"
                onClick={handleResetProgress}
              >
                تأكيد التصفير النهائي
              </button>
              <button
                type="button"
                className="btn"
                onClick={() => setConfirmReset(false)}
              >
                إلغاء
              </button>
            </div>
          )}
        </div>

        {backupMessage && (
          <div
            className={`feedback-box ${
              backupMessage.type === 'err' ? 'feedback-box--wrong' : 'feedback-box--correct'
            }`}
            style={{ marginTop: 12 }}
          >
            {backupMessage.text}
          </div>
        )}
      </div>
    </section>
  );
}
